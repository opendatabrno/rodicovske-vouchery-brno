"""Pobočky organizací dohledané na jejich webech (automatický scraping).
Vstup: data/organizace_2026.csv (doména webu odvozená z kontaktního e-mailu).
Výstup: data/organizace_pobocky.geojson a data/pobocky_stav.json.

Postup: u každé organizace s vlastní doménou se načte úvodní stránka a nejvýše 10 podstránek, jejichž
adresa nebo text odkazu napovídá kontakty, pobočky, místa konání, rozvrhy apod. V textu se hledají brněnské
adresy (ulice a číslo, za nimi PSČ 60x–64x nebo „Brno“) a ponechají se jen ty, které existují v adresních
místech RÚIAN. Respektuje se robots.txt, mezi dotazy na jeden web je pauza. Domény sdílené třemi a více
organizacemi (např. celostátní svazy) se přeskakují, protože jejich weby neodpovídají konkrétní organizaci."""
import csv, html, json, os, re, time, datetime
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser
import requests
from adresy import ROOT, UA, adresni_mista, Brno, popis, strip

KLIC = ['kontakt', 'pobock', 'kde-nas', 'kde nas', 'kdenas', 'misto', 'mista', 'lokalit', 'adres', 'provozov', 'telocvic', 'sportovi', 'hala',
        'haly', 'studi', 'krouzk', 'rozvrh', 'trenin', 'kurz', 'oddil', 'skupin', 'o-nas', 'o nas', 'onas', 'pobyt', 'mapa', 'kde-cvicime',
        'kde cvicime', 'kde-hrajeme', 'zazemi', 'plavan', 'bazen', 'vyuk', 'lekce', 'rozpis', 'harmonogram']
VELKE = 'A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ'; MALE = 'a-záčďéěíňóřšťúůýž'
ADR = re.compile(rf'((?:[{VELKE}{MALE}0-9][{VELKE}{MALE}0-9\.\-]*\s+){{0,4}}[{VELKE}{MALE}][{VELKE}{MALE}\.\-]+)\s+(\d{{1,4}}[a-zA-Z]?(?:\s*/\s*\d{{1,4}}[a-zA-Z]?)?)(?=[\s,;\)])')
BRNO_PO = re.compile(r'^[\s,;\-–]{0,3}(?:\(?\s*)?(?:6[0-4]\d\s?\d\d\s*)?(?:,\s*)?Brn[oaě]', re.I)
MAX_STRANEK, PAUZA, MAX_B = 10, 0.7, 3_000_000


def text(h):
    h = re.sub(r'(?is)<(script|style|noscript|svg)\b.*?</\1>', ' ', h)
    h = re.sub(r'(?i)<br\s*/?>|</(p|div|li|td|h\d)>', ', ', h)
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h)))


def stahni(s, url):
    try:
        r = s.get(url, headers=UA, timeout=(6, 15), stream=True, allow_redirects=True)
        if r.status_code != 200 or 'html' not in r.headers.get('content-type', ''):
            return None, None
        b = r.raw.read(MAX_B, decode_content=True)
        return r.url, b.decode(r.encoding or r.apparent_encoding or 'utf-8', errors='replace')
    except Exception:
        return None, None


def adresy_v(t, B):
    out = []
    for m in ADR.finditer(t):
        if not BRNO_PO.match(t[m.end():m.end() + 40]):
            continue
        slova, cislo = m.group(1).split(), m.group(2)
        for i in range(len(slova)):  # zkracování zleva: „Adresa: Kotlanova 13“ -> „Kotlanova 13“
            r = B.najdi(' '.join(slova[i:]), cislo)
            if r:
                out.append(r); break
    return out


def zpracuj(o, B):
    dom = o['domena']; host_ok = lambda u: urlparse(u).hostname and (urlparse(u).hostname == dom or urlparse(u).hostname.endswith('.' + dom))
    s = requests.Session(); start, h = None, None
    for base in (f'https://www.{dom}/', f'https://{dom}/', f'http://www.{dom}/'):
        start, h = stahni(s, base)
        if h:
            break
    if not h:
        return o, False, []
    rp = RobotFileParser()
    try:
        rr = s.get(urljoin(start, '/robots.txt'), headers=UA, timeout=10)
        rp.parse(rr.text.splitlines() if rr.status_code == 200 else [])
    except Exception:
        rp.parse([])
    if not rp.can_fetch(UA['User-Agent'], start):
        return o, False, []
    odkazy = []
    for m in re.finditer(r'''(?is)<a\b[^>]*href=["']([^"'#]+)["'][^>]*>(.*?)</a>''', h):
        u = urljoin(start, m.group(1).strip())
        if not u.startswith('http') or not host_ok(u) or re.search(r'\.(pdf|jpe?g|png|gif|docx?|xlsx?|zip|mp4)(\?|$)', u, re.I):
            continue
        kl = strip(urlparse(u).path + ' ' + re.sub('<[^>]+>', ' ', m.group(2))).lower()
        skore = sum(k in kl for k in KLIC)
        if skore:
            odkazy.append((-skore, u))
    stranky = [start] + [u for _, u in sorted(set(odkazy))][:MAX_STRANEK]
    nalez, videno = [], set()
    for i, u in enumerate(dict.fromkeys(stranky)):
        if i:
            if not rp.can_fetch(UA['User-Agent'], u):
                continue
            time.sleep(PAUZA)
            _, h = stahni(s, u)
            if not h:
                continue
        for r in adresy_v(text(h), B):
            k = (r['lat'], r['lon'])
            if k not in videno:
                videno.add(k); nalez.append((r, u))
    return o, True, nalez


if __name__ == '__main__':
    orgs = list(csv.DictReader(open(os.path.join(ROOT, 'data', 'organizace_2026.csv'), encoding='utf-8')))
    poc = Counter(o['domena'] for o in orgs if o['domena'])
    kandidati = [o for o in orgs if o['domena'] and poc[o['domena']] < 3]
    B = Brno(adresni_mista())
    sidla = {f['properties']['ico']: f['geometry']['coordinates'] for f in
             json.load(open(os.path.join(ROOT, 'data', 'organizace_sidla.geojson'), encoding='utf-8'))['features']}
    with ThreadPoolExecutor(12) as ex:
        vysl = list(ex.map(lambda o: zpracuj(o, B), kandidati))
    feats, s_webem, s_adresou = [], 0, 0
    for o, ok, nalez in vysl:
        s_webem += ok; s_adresou += bool(nalez)
        for r, u in nalez:
            sid = sidla.get(o['ico'])
            feats.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': [r['lon'], r['lat']]},
                          'properties': {'ico': o['ico'], 'nazev': o['nazev'], 'typ': o['typ'], 'adresa': popis(r), 'zdroj': u,
                                         'je_sidlo': bool(sid and abs(sid[0] - r['lon']) < 1e-5 and abs(sid[1] - r['lat']) < 1e-5)}})
    json.dump({'type': 'FeatureCollection', 'features': feats}, open(os.path.join(ROOT, 'data', 'organizace_pobocky.geojson'), 'w', encoding='utf-8'),
              ensure_ascii=False, separators=(',', ':'))
    stav = dict(datum=datetime.date.today().isoformat(), organizaci=len(orgs), s_vlastni_domenou=len(kandidati), web_nacten=s_webem,
                s_nalezenou_adresou=s_adresou, adres=len(feats), adres_mimo_sidlo=sum(not f['properties']['je_sidlo'] for f in feats))
    json.dump(stav, open(os.path.join(ROOT, 'data', 'pobocky_stav.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(stav)
