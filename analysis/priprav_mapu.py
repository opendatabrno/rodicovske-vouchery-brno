"""Zjednoduší hranice katastrálních území Brna pro kartogram.
Vstup: vstup/katastralni_uzemi.geojson (data.brno.cz – katastrální území, WGS 84;
stejný soubor stahuje repozitář opendatabrno/ubytovaci-kapacity do data/zdroje/).
Výstup: data/katastralni_uzemi.geojson (sdílené hranice zůstanou bez mezer)."""
import json, os
import shapely
from shapely.geometry import shape, mapping
from shapely.ops import polylabel

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'vstup', 'katastralni_uzemi.geojson')
DST = os.path.join(HERE, '..', 'data', 'katastralni_uzemi.geojson')
g = json.load(open(SRC, encoding='utf-8'))
geoms = [shape(f['geometry']) for f in g['features']]
simple = shapely.coverage_simplify(geoms, tolerance=0.0004)

def rnd(c):
    return [rnd(x) for x in c] if isinstance(c[0], (list, tuple)) else [round(c[0], 5), round(c[1], 5)]

out = {'type': 'FeatureCollection', 'features': [
    {'type': 'Feature', 'properties': {'kod': f['properties']['kod'], 'nazev': f['properties']['nazev'],
                                       # bod pro popisek: nejvzdálenější vnitřní bod od hranice
                                       'popisek': [round(c, 5) for c in polylabel(s, tolerance=0.0001).coords[0]]},
     'geometry': {'type': m['type'], 'coordinates': rnd(m['coordinates'])}}
    for f, s, m in ((f, s, mapping(s)) for f, s in zip(g['features'], simple))]}
json.dump(out, open(DST, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('ok', len(out['features']), os.path.getsize(DST))
