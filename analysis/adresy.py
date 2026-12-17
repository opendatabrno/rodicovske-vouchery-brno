"""Společné funkce pro práci s adresami: stažení adresních míst Brna (RÚIAN, data.brno.cz),
přiřazení souřadnic k adrese a záložní vyhledání mimo Brno přes Nominatim (OpenStreetMap).
Běží v GitHub Actions (workflow .github/workflows/organizace.yml)."""
import json, os, re, sys, time, unicodedata
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, 'cache'); os.makedirs(CACHE, exist_ok=True)
UA = {'User-Agent': 'rodicovske-vouchery-brno/1.0 (+https://github.com/opendatabrno/rodicovske-vouchery-brno)'}
AP_URL = 'https://services6.arcgis.com/fUWVlHWZNxUvTUh8/arcgis/rest/services/adresni_mista/FeatureServer/0/query'
NOMINATIM = 'https://nominatim.openstreetmap.org/search'
# Vyhledávací služba ČÚZK nad daty RÚIAN (GeocodeSOE, operace find), celostátní
CUZK = 'https://ags.cuzk.gov.cz/arcgis/rest/services/RUIAN/Vyhledavaci_sluzba_nad_daty_RUIAN/MapServer/exts/GeocodeSOE/find'


def strip(s):
    return ''.join(c for c in unicodedata.normalize('NFKD', s or '') if not unicodedata.combining(c))


def nstreet(s):
    s = strip(s).lower().strip()
    s = re.sub(r'\b(trida|tr\.)\b', 'tr', s); s = s.replace('namesti', 'nam').replace('nam.', 'nam')
    s = s.replace('bri ', 'bratri ').replace('generala', 'gen').replace('gen.', 'gen')
    return re.sub(r'[^a-z0-9]', '', s)


def get(url, params=None, retries=4, timeout=120):
    for i in range(retries):
        try:
            r = requests.get(url, params=params, headers=UA, timeout=timeout)
            r.raise_for_status()
            return r
        except Exception as e:  # noqa
            print(f'  pokus {i + 1}/{retries} selhal: {e}', file=sys.stderr)
            time.sleep(10 * (i + 1))
    raise RuntimeError(f'nepodařilo se stáhnout {url}')


def adresni_mista():
    """Všechna adresní místa Brna; v rámci jednoho běhu se ukládají do cache/."""
    path = os.path.join(CACHE, 'adresni_mista.json')
    if os.path.exists(path):
        return json.load(open(path, encoding='utf-8'))
    feats, off = [], 0
    while True:
        d = get(AP_URL, params={'where': '1=1', 'outSR': 4326, 'f': 'json', 'orderByFields': 'ObjectId',
                                'outFields': 'cislo_domovni,cislo_orientacni_hodnota,cislo_orientacni_pismeno,ulice_nazev,cobce_nazev,psc',
                                'resultOffset': off, 'resultRecordCount': 2000}).json()
        if 'error' in d:
            raise RuntimeError(d['error'])
        feats += d['features']
        if not d['features'] or (not d.get('exceededTransferLimit') and len(d['features']) < 2000):
            break
        off += len(d['features'])
    if len(feats) < 50000:
        raise RuntimeError(f'adresní místa: jen {len(feats)} záznamů')
    recs = []
    for ft in feats:
        a, g = ft['attributes'], ft.get('geometry')
        if not g:
            continue
        co = (str(a['cislo_orientacni_hodnota'] or '') + (a['cislo_orientacni_pismeno'] or '')).lower()
        recs.append(dict(ulice=a['ulice_nazev'] or a['cobce_nazev'], cp=str(a['cislo_domovni']), co=co,
                         psc=a['psc'], cast=a['cobce_nazev'], lat=round(g['y'], 6), lon=round(g['x'], 6)))
    json.dump(recs, open(path, 'w', encoding='utf-8'), ensure_ascii=False)
    print('adresní místa Brna:', len(recs))
    return recs


class Brno:
    """Vyhledání adresy v adresních místech Brna (ulice + číslo popisné/orientační)."""
    def __init__(self, recs):
        self.ix, self.ulice = {}, set()
        for r in recs:
            k = nstreet(r['ulice']); self.ulice.add(k)
            self.ix.setdefault((k, r['cp'], r['co']), r); self.ix.setdefault((k, 'cp', r['cp']), r)
            if r['co']:
                self.ix.setdefault((k, 'co', r['co']), r)

    def najdi(self, ulice, cislo):
        k = nstreet(ulice)
        if k not in self.ulice:
            return None
        cislo = re.sub(r'\s+', '', cislo or '').lower()
        cp, co = (cislo.split('/', 1) + [None])[:2] if '/' in cislo else (None, cislo)
        for key in ([(k, cp, co)] if cp else []) + ([(k, 'cp', cp)] if cp else []) + \
                   ([(k, 'co', co), (k, 'cp', co), (k, 'co', re.sub(r'[a-z]$', '', co))] if co else []):
            if key in self.ix:
                return self.ix[key]
        return None


def popis(r):
    cislo = r['cp'] + ('/' + r['co'] if r['co'] else '')
    return f"{r['ulice']} {cislo}, Brno" + ('' if r['cast'] in (None, '', r['ulice']) else f" ({r['cast']})")


_nom = {}
def nominatim(q):
    """Záložní geokódování adres mimo Brno; max. 1 dotaz za sekundu dle pravidel služby."""
    if q in _nom:
        return _nom[q]
    time.sleep(1.1)
    try:
        d = requests.get(NOMINATIM, params={'q': q, 'format': 'jsonv2', 'limit': 1, 'countrycodes': 'cz'}, headers=UA, timeout=30).json()
        _nom[q] = (float(d[0]['lat']), float(d[0]['lon'])) if d else None
    except Exception as e:  # noqa
        print('  nominatim selhal:', q, e, file=sys.stderr); _nom[q] = None
    return _nom[q]


_cuzk = {}
def cuzk(q):
    """Geokódování přes vyhledávací službu ČÚZK nad RÚIAN; vrací (lat, lon) prvního nálezu."""
    if q in _cuzk:
        return _cuzk[q]
    _cuzk[q] = None
    for i in range(3):
        try:
            r = requests.get(CUZK, params={'text': q, 'outSR': 4326, 'maxLocations': 1, 'f': 'json'}, headers=UA, timeout=30)
            d = r.json()
            locs = d.get('locations') or []
            if locs:
                g = (locs[0].get('feature') or {}).get('geometry') or {}
                if 'x' in g and 'y' in g:
                    _cuzk[q] = (float(g['y']), float(g['x']))
                elif locs[0].get('extent'):
                    e = locs[0]['extent']; _cuzk[q] = ((e['ymin'] + e['ymax']) / 2, (e['xmin'] + e['xmax']) / 2)
            break
        except Exception as e:  # noqa
            print('  ČÚZK selhal:', q, str(e)[:120], file=sys.stderr); time.sleep(3)
    return _cuzk[q]
