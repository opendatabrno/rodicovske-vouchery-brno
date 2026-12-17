"""Souřadnice sídel organizací zapojených v roce 2026.
Vstup: data/organizace_2026.csv. Výstup: data/organizace_sidla.geojson.
Brněnské adresy se hledají v adresních místech RÚIAN (data.brno.cz), ostatní přes Nominatim (OSM);
když se nenajde ani adresa, použije se střed obce (pole presnost)."""
import csv, json, os, re
from adresy import ROOT, adresni_mista, Brno, nominatim, cuzk

orgs = list(csv.DictReader(open(os.path.join(ROOT, 'data', 'organizace_2026.csv'), encoding='utf-8')))
B = Brno(adresni_mista())
feats, stat = [], {}
for o in orgs:
    s = o['sidlo'].strip()
    m = re.match(r'^(.*?)\s+(\d+[a-zA-Z]?(?:/\d+[a-zA-Z]?)?)\s*,\s*(\d{3}\s?\d{2})?\s*(.*)$', s)
    ulice, cislo, psc, obec = (m.groups() if m else (None, None, None, s.split(',')[-1].strip()))
    obec = (obec or '').strip()
    pt, presnost = None, None
    if ulice and obec.startswith('Brno'):
        r = B.najdi(ulice, cislo)
        if r:
            pt, presnost = (r['lat'], r['lon']), 'adresní místo RÚIAN'
    # u čísla evidenčního (např. „Jundrov 71/č.ev.“) se hledá jen místo bez čísla
    bez_ev = re.sub(r'\s+(\d+)/č\.\s?ev\.', r' č.ev. \1', s)
    if not pt and ulice:
        q = cuzk(s)
        if q:
            pt, presnost = q, 'adresa (RÚIAN, ČÚZK)'
    if not pt:
        q = nominatim(f"{ulice} {cislo.split('/')[-1] if cislo else ''}, {obec}" if ulice else re.sub(r'\s+\d+/č\.\s?ev\.', '', s))
        if q:
            pt, presnost = q, 'adresa (OpenStreetMap)'
    if not pt and not ulice:
        q = cuzk(bez_ev) or cuzk(re.sub(r'\s+\d+/č\.\s?ev\.', '', s))
        if q:
            pt, presnost = q, 'část obce'
    if not pt and obec:
        q = cuzk(re.sub(r'^\d{3}\s?\d{2}\s*', '', obec)) or nominatim(obec)
        if q:
            pt, presnost = q, 'střed obce'
    stat[presnost] = stat.get(presnost, 0) + 1
    if not pt:
        print('  nenalezeno:', o['nazev'], '|', s)
        continue
    props = {k: o[k] for k in ['ico', 'nazev', 'typ', 'sidlo', 'domena']}
    props.update({k: int(o[k]) for k in ['spoluucast', 'deti_2026', 'aktivit_2026', 'kredity_2026']})
    props.update(presnost=presnost, v_brne=obec.startswith('Brno'))
    feats.append({'type': 'Feature', 'properties': props, 'geometry': {'type': 'Point', 'coordinates': [round(pt[1], 6), round(pt[0], 6)]}})
json.dump({'type': 'FeatureCollection', 'features': feats}, open(os.path.join(ROOT, 'data', 'organizace_sidla.geojson'), 'w', encoding='utf-8'),
          ensure_ascii=False, separators=(',', ':'))
print('sídla:', len(feats), 'z', len(orgs), stat)
