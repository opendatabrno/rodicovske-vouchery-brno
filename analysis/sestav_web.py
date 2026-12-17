"""Sestaví statický web (index.html) z data.json. Spuštění: python build_site.py"""
import json, html, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
D = json.load(open(ROOT / 'data.json', encoding='utf-8'))
NB = ' '
def n(v): return f'{round(v):,}'.replace(',', NB)
def p(v, d=1): return f'{v*100:.{d}f}'.replace('.', ',') + NB + '%'
def mil(v): return f'{v/1e6:.1f}'.replace('.', ',') + NB + 'mil.' + NB + 'Kč'
def kc(v): return n(v) + NB + 'Kč'
def dny(v): return f'{v:.1f}'.replace('.', ',') + NB + 'dne' if v < 5 else f'{round(v)}' + NB + 'dní'
by = lambda key, **kw: [r for r in D[key] if all(r.get(k) == v for k, v in kw.items())]
one = lambda key, **kw: by(key, **kw)[0]

t1 = {r['rocnik']: r for r in D['t1_rocniky']}
t2 = {r['rocnik']: r for r in D['t2_rocniky']}
t3b = {r['rocnik']: r for r in D['t3_bez_cerpani']}
t4 = {r['rocnik']: r for r in D['t4']}
t5 = D['t5_celkem']
t6 = {r['rocnik']: r for r in D['t6_doplatky']}
doby = {r['krok']: r for r in D['t6_doby']}
org = D['t7_organizace']
vs = {r['skupina']: r for r in by('t1_vek_skupiny', rocnik='2026')}
vmax = max(vs.values(), key=lambda r: r['podil_vyuzilo']); vmin = min(vs.values(), key=lambda r: r['podil_vyuzilo'])
uz = [r for r in D['t1_uzemi'] if r['rocnik'] == '2026' and not r['katastralni_uzemi'].startswith('(') and r['vouchery'] >= 100]
uz_lo = min(uz, key=lambda r: r['podil_vyuzilo']); uz_hi = max(uz, key=lambda r: r['podil_vyuzilo'])
geo = json.load(open(ROOT / 'data' / 'katastralni_uzemi.geojson', encoding='utf-8'))
def nacti(name):  # výstupy workflow .github/workflows/organizace.yml; dokud neproběhne, mapy čekají
    f = ROOT / 'data' / name
    return json.load(open(f, encoding='utf-8')) if f.exists() else None
org_sidla, org_pobocky, pob_stav = nacti('organizace_sidla.geojson'), nacti('organizace_pobocky.geojson'), nacti('pobocky_stav.json')
nab = lambda y, v: one('t3_nabidky', rocnik=y, vysledek=v)
kat26 = sorted(by('t7_kategorie', rocnik='2026'), key=lambda r: -r['kredity'])
kat = {r['kategorie']: r for r in kat26}
sp26 = sorted([r for r in by('t7_sporty', rocnik='2026') if r['sport'] != 'Ostatní sporty'], key=lambda r: -r['kredity'])
t5k = D['t5_kategorie']; t5k_named = [r for r in t5k if r['kategorie'] != 'Ostatní / nezařazeno']
k6 = {r['kategorie']: r for r in D['t6_kategorie']}
top = D['t7_top_org']
typ26 = {r['typ']: r for r in by('t7_typy', rocnik='2026')}

def table(cols, rows, cls=''):
    h = ''.join(f'<th class="{"l" if a else ""}">{html.escape(t)}</th>' for t, _, a in cols)
    b = ''.join('<tr>' + ''.join(f'<td class="{"l" if a else ""}">{html.escape(f(r))}</td>' for _, f, a in cols) + '</tr>' for r in rows)
    return f'<div class="tw {cls}"><table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>'

nab_tab = table([('Výsledek nabídky', lambda r: r['vysledek'], 1), ('2024', lambda r: r['a'], 0), ('2025', lambda r: r['b'], 0), ('2026', lambda r: r['c'], 0)],
                [dict(vysledek=v, **{k: (lambda x: f"{n(x['nabidek'])} ({p(x['podil'])})" if x else '—')(next(iter(by('t3_nabidky', rocnik=y, vysledek=v)), None)) for k, y in zip('abc', [2024, 2025, 2026])})
                 for v in dict.fromkeys(r['vysledek'] for r in D['t3_nabidky'])])
dop_tab = table([('Ročník', lambda r: str(r['rocnik']), 1), ('Aktivit', lambda r: n(r['aktivit']), 0), ('Celková cena', lambda r: mil(r['cena_celkem']), 0),
                 ('Kredity', lambda r: mil(r['kredity']), 0), ('Doplatky rodin', lambda r: mil(r['doplatky']), 0), ('Podíl doplatků', lambda r: p(r['podil_doplatku']), 0),
                 ('Průměrný doplatek', lambda r: kc(r['prum_doplatek']), 0), ('Medián doplatku', lambda r: kc(r['median_doplatek']), 0)], D['t6_doplatky'])
doby_tab = table([('Krok', lambda r: r['krok'], 1), ('Případů', lambda r: n(r['pripadu']), 0), ('Medián', lambda r: dny(r['median_dni']), 0)], D['t6_doby'])
t5_tab = table([('Začátek aktivity', lambda r: r['obdobi'], 1), ('Aktivit', lambda r: n(r['aktivit']), 0), ('Pokračovalo u stejné organizace', lambda r: p(r['podil_stejna_org']), 0),
                ('Pokračovalo v jakékoli aktivitě', lambda r: p(r['podil_jakakoli']), 0)], D['t5_obdobi'])

lv, lb = t4[2026], t1[2026]
HTML = f'''<!DOCTYPE html>
<html lang="cs">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Rodičovské vouchery Brno – vyhodnocení 2024–2026</title>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/leaflet@1.9.4/dist/leaflet.css" crossorigin="">
<script src="https://cdn.jsdelivr.net/npm/leaflet@1.9.4/dist/leaflet.js" crossorigin=""></script>
<style>
:root {{ --red: #da2128; --red-soft: #f3b5b8; --grey: #bdbdbd; --grey-d: #595959; --line: #e3e3e3; }}
* {{ box-sizing: border-box; }}
body {{ margin: 0; background: #fff; color: #000; font-family: Arial, Helvetica, sans-serif; font-size: 14px; line-height: 1.5; }}
.wrap {{ max-width: 1080px; margin: 0 auto; padding: 32px 20px 64px; }}
header {{ border-top: 6px solid var(--red); padding-top: 20px; }}
h1 {{ font-size: 28px; line-height: 1.2; margin: 0 0 8px; }}
h2 {{ font-size: 21px; margin: 48px 0 6px; padding-top: 16px; border-top: 2px solid var(--red); }}
h2 .num {{ color: var(--red); margin-right: 6px; }}
h3 {{ font-size: 15px; margin: 0 0 8px; }}
p, li {{ max-width: 80ch; }}
a {{ color: var(--red); }}
.lead {{ font-size: 16px; }}
.muted {{ color: var(--grey-d); }}
.kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 12px; margin: 24px 0; }}
.kpi {{ border: 1px solid var(--line); border-left: 4px solid var(--red); padding: 12px 14px; }}
.kpi b {{ display: block; font-size: 26px; line-height: 1.15; margin: 4px 0; }}
nav.toc {{ background: #fff; border: 1px solid var(--line); padding: 12px 16px; margin: 24px 0; }}
nav.toc ol {{ margin: 6px 0 0; padding-left: 20px; columns: 2; column-gap: 32px; }}
@media (max-width: 700px) {{ nav.toc ol {{ columns: 1; }} }}
.answer {{ border-left: 4px solid var(--red); padding: 4px 0 4px 14px; margin: 12px 0 16px; font-size: 15px; }}
.grid2 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(330px, 1fr)); gap: 16px; }}
.card {{ border: 1px solid var(--line); padding: 16px; margin: 16px 0; min-width: 0; }}
.grid2 .card {{ margin: 0; }}
.chart {{ position: relative; width: 100%; min-height: 60px; }}
.chart svg {{ display: block; width: 100%; overflow: visible; }}
.chart text {{ font-family: Arial, Helvetica, sans-serif; font-size: 12px; fill: #000; }}
.chart text.m {{ fill: var(--grey-d); }}
.chart text.in {{ fill: #fff; font-weight: bold; }}
.legend {{ display: flex; flex-wrap: wrap; gap: 4px 16px; font-size: 12px; margin: 0 0 8px; }}
.legend i {{ display: inline-block; width: 11px; height: 11px; margin-right: 5px; vertical-align: -1px; }}
.tip {{ position: absolute; pointer-events: none; background: #fff; border: 1px solid #000; padding: 4px 8px; font-size: 12px; white-space: nowrap; display: none; z-index: 5; }}
.ctl {{ display: flex; flex-wrap: wrap; gap: 8px 16px; align-items: center; margin: 0 0 10px; }}
.seg {{ display: inline-flex; flex-wrap: wrap; }}
.seg button {{ font: inherit; font-size: 13px; padding: 4px 10px; background: #fff; color: var(--red); border: 1px solid var(--red); margin-left: -1px; cursor: pointer; }}
.seg button:first-child {{ margin-left: 0; }}
.seg button[aria-pressed="true"] {{ background: var(--red); color: #fff; }}
.seg button:focus-visible {{ outline: 2px solid #000; outline-offset: 1px; }}
.map {{ position: relative; width: 100%; max-width: 760px; }}
[hidden] {{ display: none !important; }}
.map svg {{ display: block; width: 100%; height: auto; }}
.map path {{ stroke: #fff; stroke-width: 1; }}
.map path:hover {{ stroke: #000; stroke-width: 2; }}
.scale {{ display: flex; flex-wrap: wrap; gap: 4px 12px; font-size: 12px; margin-top: 8px; }}
.ltitle {{ font-weight: bold; margin: 4px 0 4px; }}
.total {{ margin: 0 0 10px; font-size: 15px; }}
#c6t {{ margin-bottom: 16px; }}
.legend-col {{ flex-direction: column; gap: 6px; }}
.chart text.lab {{ font-size: 10px; }}
.map text {{ font-size: 9px; fill: #000; paint-order: stroke; stroke: #fff; stroke-width: 2.5px; stroke-linejoin: round; pointer-events: none; }}
.lmap {{ height: 580px; border: 1px solid var(--line); background: #f6f6f6; }}
@media (max-width: 700px) {{ .lmap {{ height: 440px; }} }}
.lmap-empty {{ display: flex; align-items: center; justify-content: center; text-align: center; padding: 20px; color: var(--grey-d); height: 160px; }}
.leaflet-container {{ font-family: Arial, Helvetica, sans-serif; font-size: 12px; }}
.leaflet-tooltip.ltip {{ border: 1px solid #000; border-radius: 0; box-shadow: none; }}
.note {{ border-left: 4px solid var(--red); padding: 6px 12px; margin: 8px 0 12px; }}
.search {{ position: relative; flex: 1 1 260px; max-width: 440px; }}
.search input {{ width: 100%; font: inherit; padding: 6px 8px; border: 1px solid #000; border-radius: 0; }}
.search ul {{ position: absolute; z-index: 1001; left: 0; right: 0; margin: 0; padding: 0; list-style: none; background: #fff; border: 1px solid #000; border-top: 0; max-height: 280px; overflow: auto; }}
.search li {{ padding: 6px 8px; cursor: pointer; }} .search li span {{ color: var(--grey-d); font-size: 12px; }}
.search li.act, .search li:hover {{ background: #fbe0e1; }} .search li.none {{ cursor: default; color: var(--grey-d); }}
.btn {{ font: inherit; font-size: 13px; padding: 5px 10px; background: #fff; color: var(--red); border: 1px solid var(--red); cursor: pointer; }}
#ms-legend {{ display: flex; flex-wrap: wrap; align-items: center; gap: 4px 18px; font-size: 12px; margin: 4px 0 8px; }}
#ms-legend span {{ display: inline-flex; align-items: center; gap: 6px; }}
.toolbar {{ display: flex; flex-wrap: wrap; align-items: center; gap: 8px 12px; margin: 0 0 16px; }}
.tbtn {{ font: inherit; font-size: 14px; padding: 7px 14px; background: var(--red); color: #fff; border: 1px solid var(--red); cursor: pointer; }}
.tbtn.alt {{ background: #fff; color: var(--red); }}
.tbtn:focus-visible, .dl:focus-visible {{ outline: 2px solid #000; outline-offset: 2px; }}
.card {{ position: relative; }}
.card > h3 {{ padding-right: 64px; }}
.dl {{ position: absolute; top: 12px; right: 12px; font: inherit; font-size: 12px; padding: 3px 8px; background: #fff; color: var(--red); border: 1px solid var(--red); cursor: pointer; }}
.leaflet-tile-pane {{ filter: grayscale(1) brightness(1.04); }}
.scale i {{ display: inline-block; width: 16px; height: 11px; margin-right: 4px; vertical-align: -1px; }}
.tw {{ overflow: auto; }}
.tw.tall {{ max-height: 460px; }}
table {{ border-collapse: collapse; width: 100%; font-size: 13px; }}
th, td {{ padding: 6px 8px; border-bottom: 1px solid var(--line); text-align: right; white-space: nowrap; }}
th {{ position: sticky; top: 0; background: #fff; border-bottom: 2px solid #000; vertical-align: bottom; white-space: normal; }}
th.l, td.l {{ text-align: left; white-space: normal; min-width: 120px; }}
details {{ margin: 12px 0; }} summary {{ cursor: pointer; font-weight: bold; }}
footer {{ margin-top: 48px; padding-top: 12px; border-top: 1px solid var(--line); color: var(--grey-d); font-size: 12px; }}
.print-note {{ display: none; }}
@media print {{
  .tw.tall {{ max-height: none; overflow: visible; }} h2 {{ break-before: page; }}
  .toolbar, .dl, .search, .btn, .leaflet-control-zoom, nav.toc {{ display: none !important; }}
  .seg button:not([aria-pressed="true"]) {{ display: none; }}
  .print-note {{ display: block; }}
  .card, .kpi {{ break-inside: avoid; }}
  .lmap {{ height: 520px; }}
  a {{ color: #000; text-decoration: none; }}
}}
</style>
</head>
<body>
<div class="wrap">
<div class="toolbar" role="toolbar" aria-label="Export">
<button class="tbtn" id="export-pdf" type="button" title="Otevře tisk; v nabídce tiskárny zvolte „Uložit jako PDF“">Export do PDF</button>
<button class="tbtn alt" id="export-xlsx" type="button">Všechna data (XLSX)</button>
<span class="muted">Data jednotlivých grafů stáhnete tlačítkem XLSX u každého grafu.</span>
</div>
<header>
<h1>Rodičovské vouchery Brno: vyhodnocení ročníků 2024–2026</h1>
<p class="lead">Analýza dat z programu Rodičovské vouchery (Brno iD) rozdělená podle sedmi hlavních otázek. Data jsou ve stavu k {D['meta']['stav_dat']}; ročník 2026 ještě není uzavřený (listopadové aktivity čekají na proplacení, prosincové se teprve přijímají).</p>
<div class="kpis">
<div class="kpi">Děti, které podporu v roce 2026 využily<b>{n(lb['deti_vyuzily'])}</b><span class="muted">z {n(lb['deti_s_voucherem'])} dětí s voucherem ({p(lb['podil_vyuzilo'])})</span></div>
<div class="kpi">Nevyužité kredity v uzavřeném roce 2025<b>{p(t2[2025]['podil_nevyuzito'])}</b><span class="muted">{mil(t2[2025]['nevyuzito'])} propadlo</span></div>
<div class="kpi">Doplatky rodin v roce 2026<b>{mil(t6[2026]['doplatky'])}</b><span class="muted">{p(t6[2026]['podil_doplatku'])} z ceny aktivit</span></div>
<div class="kpi">Organizace s čerpáním v roce 2026<b>{n(org['aktivnich_2026'])}</b><span class="muted">z {n(org['registrovano'])} registrovaných</span></div>
</div>
</header>
<nav class="toc"><b>Obsah</b><ol>
<li><a href="#t1">Kolik dětí podporu skutečně využilo</a></li>
<li><a href="#t2">Kolik kreditů zůstalo nevyužitých</a></li>
<li><a href="#t3">Proč se podpora nevyužije</a></li>
<li><a href="#t4">Nové aktivity a pokračování</a></li>
<li><a href="#t5">Pokračování po šesti měsících</a></li>
<li><a href="#t6">Doplatky rodin, náklady a doby vyřízení</a></li>
<li><a href="#t7">Druhy aktivit, sporty a organizace</a></li>
<li><a href="#metodika">Metodika a kvalita dat</a></li>
</ol></nav>

<section id="t1">
<h2><span class="num">1</span>Kolik dětí podporu skutečně využilo</h2>
<p class="answer">V roce 2026 využilo voucher alespoň na jednu aktivitu <b>{n(lb['deti_vyuzily'])} dětí</b>, tedy {p(lb['podil_vyuzilo'])} dětí, které ho dostaly. V roce 2024 to bylo {n(t1[2024]['deti_vyuzily'])} dětí ({p(t1[2024]['podil_vyuzilo'])}).</p>
<div class="card"><h3>Děti s voucherem a děti, které ho využily</h3>
<div class="legend"><span><i style="background:var(--grey)"></i>Děti s voucherem</span><span><i style="background:var(--red)"></i>Využily alespoň část</span></div>
<div class="chart" id="c1a"></div></div>
<div class="grid2">
<div class="card"><h3>Podíl dětí, které voucher využily, podle věku</h3><div class="ctl"><div class="seg" role="group" aria-label="Ročník" data-for="c1b" data-default="2026"><button data-v="2024">2024</button><button data-v="2025">2025</button><button data-v="2026">2026</button><button data-v="celkem">Celkem</button></div></div><div class="chart" id="c1b"></div>
<p class="muted">Věk v den připsání kreditů. Nejlépe vouchery využívají děti ve věku {vmax['skupina']} let ({p(vmax['podil_vyuzilo'])}), nejméně ve věku {vmin['skupina']} let ({p(vmin['podil_vyuzilo'])}).</p></div>
<div class="card"><h3>Počet dětí, které voucher využily, podle věku</h3><div class="ctl"><div class="seg" role="group" aria-label="Ročník" data-for="c1c" data-default="2026"><button data-v="2024">2024</button><button data-v="2025">2025</button><button data-v="2026">2026</button><button data-v="celkem">Celkem</button></div></div><div class="chart" id="c1c"></div>
<p class="muted">Vodorovná osa: věk dítěte v letech v den připsání kreditů. Celkem = součet za ročníky 2024–2026; dítě s voucherem ve více ročnících se započítá v každém z nich.</p></div>
</div>
<div class="card" id="uzemi"><h3>Územní rozložení podle katastrálního území</h3>
<p class="muted">Podle aktuální adresy dítěte. V roce 2026 je mezi katastrálními územími s alespoň 100 vouchery podíl využití nejvyšší v k. ú. {uz_hi['katastralni_uzemi']} ({p(uz_hi['podil_vyuzilo'])}) a nejnižší v k. ú. {uz_lo['katastralni_uzemi']} ({p(uz_lo['podil_vyuzilo'])}). Bez počtu dětí v jednotlivých územích nelze říct, kde program oslovuje málo rodin.</p>
<div class="ctl"><div class="seg" role="group" aria-label="Zobrazení" data-for="uzemi" data-key="view" data-default="tabulka"><button data-v="tabulka">Tabulka</button><button data-v="kartogram">Kartogram</button></div>
<div class="seg" role="group" aria-label="Ročník" data-for="uzemi" data-default="2026"><button data-v="2024">2024</button><button data-v="2025">2025</button><button data-v="2026">2026</button><button data-v="celkem">Celkem</button></div>
<div class="seg" role="group" aria-label="Ukazatel" data-for="uzemi" data-key="metric" data-default="vyuzily" id="uz-metric"><button data-v="vyuzily">Počet dětí, které využily</button><button data-v="podil_vyuzilo">Podíl využití</button></div></div>
<div id="uz-table"></div>
<div id="uz-map" hidden><p class="ltitle" id="uz-ltitle"></p><div class="scale" id="uz-scale"></div><div class="map" id="uz-svg"></div>
<p class="muted" id="uz-mimo"></p></div></div>
</section>

<section id="t2">
<h2><span class="num">2</span>Kolik přidělených kreditů zůstalo nevyužitých</h2>
<p class="answer">V uzavřeném roce 2025 zůstalo nevyužito <b>{p(t2[2025]['podil_nevyuzito'])}</b> přidělených kreditů ({mil(t2[2025]['nevyuzito'])}), v roce 2024 to bylo {p(t2[2024]['podil_nevyuzito'])}. Rok 2026 je zatím na {p(t2[2026]['podil_nevyuzito'])}, ale ještě se může zlepšit prosincovým čerpáním.</p>
<div class="card"><h3>Přidělené kredity: využité a nevyužité (mil. Kč)</h3>
<div class="legend"><span><i style="background:var(--red)"></i>Využito</span><span><i style="background:var(--grey)"></i>Nevyužito</span></div>
<div class="chart" id="c2a"></div></div>
<div class="card"><h3>Odkud se nevyužité kredity berou</h3>
<div class="legend"><span><i style="background:var(--red)"></i>Děti, které nevyužily nic</span><span><i style="background:var(--red-soft)"></i>Zbytky u dětí, které čerpaly jen část</span></div>
<div class="chart" id="c2b"></div>
<p class="muted">V roce 2025 tvořily {p(t2[2025]['nevyuzito_deti_bez_cerpani']/t2[2025]['nevyuzito'])} nevyužitých peněz vouchery dětí, které nečerpaly vůbec ({n(t2[2025]['deti_bez_cerpani'])} dětí). Zbytek tvoří nevyčerpané zůstatky. Drobné zůstatky pod 300 Kč dělají jen {mil(t2[2025]['zbytky_pod_300'])}, nejde tedy o „nepoužitelné drobné“.</p></div>
</section>

<section id="t3">
<h2><span class="num">3</span>Proč se podpora nevyužije</h2>
<p class="answer">Většina dětí bez čerpání se k zadání nabídky vůbec nedostala: v roce 2026 jde o {n(t3b[2026]['z_toho_bez_jakekoli_nabidky'])} z {n(t3b[2026]['deti_bez_cerpani'])} dětí. Neúspěšná nabídka (odmítnutá, propadlá nebo vrácená) stojí za nevyužitím jen u {n(t3b[2026]['z_toho_s_neuspesnou_nabidkou'])} dětí. Silně souvisí s nevyužitím i pozdní žádost.</p>
<div class="grid2">
<div class="card"><h3>Děti bez čerpání podle toho, zda zadaly nabídku</h3>
<div class="legend"><span><i style="background:var(--red)"></i>Nezadaly žádnou nabídku</span><span><i style="background:var(--grey)"></i>Měly jen neúspěšné nabídky</span></div>
<div class="chart" id="c3a"></div>
<p class="muted">Neúspěšná nabídka = odmítnutá organizací, propadlá nebo vrácená. Děti, které nezadaly žádnou nabídku, tvoří každý rok drtivou většinu nečerpajících.</p></div>
<div class="card"><h3>Podíl dětí bez čerpání podle měsíce žádosti</h3><div class="ctl"><div class="seg" role="group" aria-label="Ročník" data-for="c3b" data-default="2025"><button data-v="2024">2024</button><button data-v="2025">2025</button><button data-v="2026">2026</button></div></div><div class="chart" id="c3b"></div>
<p class="muted" id="c3b-note"></p></div>
</div>
<div class="card" id="karta-nabidky"><h3>Výsledek nabídek kreditů organizacím</h3>
<p class="muted">Rodič zadá nabídku, organizace ji přijme, nebo odmítne. „Propadlo“ znamená, že organizace nereagovala do začátku aktivity. Podíl propadlých nabídek klesl z {p(nab(2024,'Propadlo – organizace nereagovala')['podil'])} v roce 2024 na {p(nab(2026,'Propadlo – organizace nereagovala')['podil'])} v roce 2026.</p>
{nab_tab}</div>
</section>

<section id="t4">
<h2><span class="num">4</span>Začaly děti díky podpoře novou aktivitu, nebo nemusely přerušit stávající?</h2>
<p class="answer">Tuto otázku data přímo nezodpoví, protože neobsahují, zda dítě aktivitu navštěvovalo už předtím bez voucheru. Nabízejí ale náhradní ukazatel: v roce 2026 čerpalo voucher poprvé {n(lv['poprve_cerpali'])} dětí. Z {n(lv['uz_drive_cerpali'])} dětí, které čerpaly už dříve, jich {n(lv['z_nich_nova_organizace'])} ({p(lv['z_nich_nova_organizace']/lv['uz_drive_cerpali'])}) přidalo novou organizaci a {n(lv['z_nich_jen_stejne_organizace'])} zůstalo jen u dosavadních.</p>
<div class="card"><h3>Děti, které čerpaly, podle předchozího čerpání</h3>
<div class="legend"><span><i style="background:var(--red)"></i>Čerpaly poprvé</span><span><i style="background:var(--red-soft)"></i>Už dříve, přidaly novou organizaci</span><span><i style="background:var(--grey)"></i>Už dříve, jen stejné organizace</span></div>
<div class="chart" id="c4"></div></div>
</section>

<section id="t5">
<h2><span class="num">5</span>Pokračují děti v pravidelné činnosti po šesti měsících?</h2>
<p class="answer">U pravidelných aktivit (bez táborů a škol v přírodě) zaplatili rodiče kredity za pokračování u stejné organizace o 3–9 měsíců později v <b>{p(t5['podil_stejna_org'])}</b> případů. Nějakou další aktivitu přes voucher mělo v tomto období {p(t5['podil_jakakoli'])} dětí. Jde o dolní odhad, protože pokračování zaplacené bez voucheru v datech není vidět.</p>
<div class="grid2">
<div class="card"><h3>Pokračování podle období začátku aktivity</h3>
<p class="muted">Základem jsou pravidelné aktivity (kroužky, kurzy; bez táborů a škol v přírodě), které začaly v daném pololetí. Sloupec ukazuje, u jakého podílu z nich rodič zaplatil kredity za další aktivitu, která začala 3–9 měsíců později, tedy zhruba v dalším pololetí.</p>
<div class="legend legend-col"><span><i style="background:var(--red)"></i><b>U stejné organizace</b> – dítě pokračovalo u téže organizace (typicky stejný kroužek i v dalším pololetí)</span><span><i style="background:var(--grey)"></i><b>V jakékoli aktivitě</b> – dítě mělo přes voucher další aktivitu u kterékoli organizace (pokračování nebo přechod jinam)</span></div>
<div class="chart" id="c5a"></div>
<p class="muted">Pololetí, od jehož začátku ještě neuplynulo šest měsíců, se nepočítá. Jde o dolní odhad: pokračování zaplacené bez voucheru v datech vidět není.</p></div>
<div class="card"><h3>Pokračování u stejné organizace podle druhu aktivity</h3><div class="chart" id="c5b"></div>
<p class="muted">Nejčastěji pokračuje kategorie {t5k_named[0]['kategorie']} ({p(t5k_named[0]['podil'])}), nejméně {t5k_named[-1]['kategorie']} ({p(t5k_named[-1]['podil'])}).{' Plavecké kurzy bývají uzavřené kurzy na pololetí.' if t5k_named[-1]['kategorie']=='Plavání' else ''}</p></div>
</div>
<div class="card" id="karta-t5"><h3>Pokračování podle období – tabulka</h3>{t5_tab}</div>
</section>

<section id="t6">
<h2><span class="num">6</span>Doplatky rodin, administrativní náklady a doba vyřízení</h2>
<p class="answer">Rodiny v roce 2026 doplatily k aktivitám hrazeným z voucheru <b>{mil(t6[2026]['doplatky'])}</b>, tedy {p(t6[2026]['podil_doplatku'])} z jejich ceny. Průměrný doplatek je {kc(t6[2026]['prum_doplatek'])} na aktivitu (medián {kc(t6[2026]['median_doplatek'])}). Od zadání nabídky po proplacení organizaci uplyne v mediánu asi {dny(doby['Od zadání nabídky po proplacení organizaci']['median_dni'])}.</p>
<div class="card" id="karta-doplatky"><h3>Doplatky rodin podle ročníku</h3>{dop_tab}
<p class="muted">Doplatek = cena aktivity zadaná rodičem minus použité kredity. Ceny nad 20 000 Kč (zjevné překlepy) jsou vyřazeny.</p></div>
<div class="card"><h3>Průměrný doplatek na aktivitu podle druhu (Kč)</h3><div class="ctl"><div class="seg" role="group" aria-label="Ročník" data-for="c6" data-default="2026"><button data-v="2024">2024</button><button data-v="2025">2025</button><button data-v="2026">2026</button><button data-v="celkem">Celkem</button></div></div><div class="chart" id="c6"></div>
<p class="muted">Zobrazené jsou druhy aktivit s alespoň 50 aktivitami ve zvoleném období.</p></div>
<div class="card"><h3>Doba vyřízení nabídek</h3>
<p class="muted">Jak probíhá čerpání voucheru: rodič požádá o voucher, po schválení mu město připíše kredity. Pak rodič zadá nabídku kreditů konkrétní organizaci, organizace ji přijme (nebo odmítne), aktivita začne a město kredity organizaci proplatí v nejbližší měsíční dávce. Harmonogram ukazuje typickou (mediánovou) délku jednotlivých fází od zadání nabídky.</p>
<div class="chart" id="c6t"></div>
{doby_tab}
<p class="muted">Čas zadání nabídky se v exportu nezachoval, proto je odhadnutý z pořadových čísel záznamů, která přibývají chronologicky. Proplácení probíhá v měsíčních dávkách po začátku aktivity.</p></div>
</section>

<section id="t7">
<h2><span class="num">7</span>Nejčastější druhy aktivit, sporty a zapojené organizace</h2>
<p class="answer">Nejvíc kreditů jde na sport ({p(kat['Sport']['podil_kreditu'])}), tábory ({p(kat['Tábory']['podil_kreditu'])}) a plavání ({p(kat['Plavání']['podil_kreditu'])}). Mezi sporty vedou {sp26[0]['sport'].lower()}, {sp26[1]['sport'].lower()} a {sp26[2]['sport'].lower()}. V roce 2026 čerpalo kredity {n(org['aktivnich_2026'])} organizací; deset největších získalo {p(org['podil_top10'])} kreditů.</p>
<div class="card"><h3>Podíl využitých kreditů podle druhu aktivity</h3><div class="ctl"><div class="seg" role="group" aria-label="Ročník" data-for="c7a" data-default="2026"><button data-v="2024">2024</button><button data-v="2025">2025</button><button data-v="2026">2026</button><button data-v="celkem">Celkem</button></div></div><p class="total" id="c7a-total"></p><div class="chart" id="c7a"></div>
<p class="muted">Druhy jsou odvozené z názvu kurzu, který vyplňuje rodič; kurzy bez rozpoznatelného názvu jsou „nezařazené“.</p></div>
<div class="grid2">
<div class="card"><h3>Sporty podle využitých kreditů (tis. Kč)</h3><div class="ctl"><div class="seg" role="group" aria-label="Ročník" data-for="c7b" data-default="2026"><button data-v="2024">2024</button><button data-v="2025">2025</button><button data-v="2026">2026</button><button data-v="celkem">Celkem</button></div></div><div class="chart" id="c7b"></div></div>
<div class="card"><h3>Typy organizací podle podílu na kreditech</h3><div class="ctl"><div class="seg" role="group" aria-label="Ročník" data-for="c7c" data-default="2026"><button data-v="2024">2024</button><button data-v="2025">2025</button><button data-v="2026">2026</button><button data-v="celkem">Celkem</button></div></div><div class="chart" id="c7c"></div></div>
</div>
<div class="card"><h3>20 organizací s nejvíce využitými kredity</h3><div class="ctl"><div class="seg" role="group" aria-label="Ročník" data-for="top" data-default="2026"><button data-v="2024">2024</button><button data-v="2025">2025</button><button data-v="2026">2026</button><button data-v="celkem">Celkem</button></div></div><div id="top"></div>
<p class="muted">Celkem = součet využitých kreditů za ročníky 2024–2026.</p></div>
<div class="card" id="mapa-sidla"><h3>Mapa sídel organizací zapojených v roce 2026</h3>
<p class="note"><b>Upozornění:</b> body ukazují oficiální sídlo organizace podle seznamu zapojených organizací. Sídlo nemusí být místem, kde aktivity probíhají, a organizace může mít více poboček nebo míst konání. Ta ukazuje doplňková mapa níže.</p>
<p class="muted">Velikost červeného bodu odpovídá výši kreditů využitých u organizace v roce 2026; bílé body s tmavým okrajem jsou zapojené organizace, u kterých v roce 2026 nikdo kredity nevyužil. Po najetí myší se zobrazí podrobnosti, mapu lze posouvat a přibližovat (kolečko myši funguje po kliknutí do mapy).</p>
<div class="ctl"><div class="search" id="ms-search"><input type="search" placeholder="Hledat organizaci podle názvu nebo IČO" aria-label="Hledat organizaci podle názvu nebo IČO" autocomplete="off"><ul hidden></ul></div>
<div class="seg" role="group" aria-label="Zobrazit" data-for="ms" data-key="filtr" data-default="vse"><button data-v="vse">Všechny</button><button data-v="cerp">S čerpáním</button><button data-v="bez">Bez čerpání</button></div></div>
<div id="ms-legend" aria-label="Legenda: využité kredity v roce 2026"></div>
<div class="lmap" id="ms-map"></div>
<p class="muted" id="ms-info"></p></div>
<div class="card" id="mapa-pobocky"><h3>Doplňková mapa: pobočky a místa konání dohledaná na webech organizací</h3>
<p class="muted">Adresy byly automaticky vyhledány na webech organizací (adresa webu odvozená z domény kontaktního e-mailu) a ponechány jen ty, které odpovídají existujícímu adresnímu místu v Brně. Mapa proto nemusí být úplná: organizace bez vlastního webu, s webem na obecné doméně nebo s adresami jen v obrázcích či dokumentech na ní chybí, a naopak se může objevit adresa, která na webu uvedená je, ale pobočkou není. Kliknutím na bod otevřete odkaz na zdrojovou stránku.</p>
<div class="ctl"><div class="search" id="mp-search"><input type="search" placeholder="Hledat organizaci podle názvu nebo IČO" aria-label="Hledat organizaci podle názvu nebo IČO na mapě poboček" autocomplete="off"><ul hidden></ul></div>
<button class="btn" id="mp-reset" hidden>Zobrazit všechny</button></div>
<div class="lmap" id="mp-map"></div>
<p class="muted" id="mp-info"></p></div>
</section>

<section id="metodika">
<h2><span class="num">·</span>Metodika a kvalita dat</h2>
<ul>
<li>Zdroj: export platných záznamů ze systému Brno iD k {D['meta']['stav_dat']} a seznam registrovaných organizací. Nabídky jsou v exportu většinou nahrazené výsledným stavem.</li>
<li>Využité kredity = proplacené (REIMBURSED) a přijaté nabídky čekající na proplacení (IN_FORCE, ACCEPTED_*). Přidělené = DONATED po odečtení zrušených voucherů.</li>
<li>Dítě = účet dítěte; údaje o adrese a datu narození jsou aktuální, ne z doby čerpání. Sloučené účty mohou způsobit drobné nesrovnalosti.</li>
<li>Hranice katastrálních území pro kartogram: data.brno.cz (katastrální území), zjednodušené pro web.</li>
<li>Mapy organizací: sídla ze seznamu organizací zapojených v roce 2026 (brnoid.cz), souřadnice z adresních míst RÚIAN (data.brno.cz), mimo Brno z vyhledávací služby ČÚZK nad RÚIAN a z OpenStreetMap (Nominatim). Pobočky automaticky vyhledané na webech organizací. Podkladová mapa © přispěvatelé OpenStreetMap (ODbL).</li>
<li>Druhy aktivit, sporty a typy organizací jsou odvozené z textu pomocí klíčových slov a jsou orientační.</li>
<li>Témata 4 a 5 počítají s náhradními ukazateli, protože data neobsahují docházku ani informaci o aktivitách placených bez voucheru.</li>
<li>Všechna čísla na stránce jsou souhrnná; soubory v adresáři <code>data/</code> neobsahují údaje o jednotlivých dětech.</li>
</ul>
</section>
<p class="print-note muted">U grafů s přepínačem je v PDF zachycený právě zvolený ročník. Interaktivní verze: https://opendatabrno.github.io/rodicovske-vouchery-brno/</p>
<footer>Vytvořeno {D['meta']['vytvoreno']} z dat Brno iD. Zdrojová data a výpočty: <code>data/</code>, <code>analysis/</code>.</footer>
</div>
<script>window.DATA = {json.dumps(D, ensure_ascii=False)};
window.GEO = {json.dumps(geo, ensure_ascii=False, separators=(',', ':'))};
window.ORG_SIDLA = {json.dumps(org_sidla, ensure_ascii=False, separators=(',', ':'))};
window.ORG_POBOCKY = {json.dumps(org_pobocky, ensure_ascii=False, separators=(',', ':'))};
window.POB_STAV = {json.dumps(pob_stav, ensure_ascii=False)};
window.ORG_POCET = {sum(1 for _ in open(ROOT / 'data' / 'organizace_2026.csv', encoding='utf-8')) - 1};</script>
<script src="charts.js"></script>
<script src="mapy.js"></script>
<script src="export.js"></script>
</body>
</html>
'''
(ROOT / 'index.html').write_text(HTML, encoding='utf-8')
print('ok', len(HTML))
