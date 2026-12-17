"""Analýza rodičovských voucherů Brno – data pro web podle sedmi témat.
Vstup: RV-data.csv (export Brno iD), RV_organizace.xlsx. Výstup: site/data.json + site/data/*.csv"""
import sys, json, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd, numpy as np
from common import USED, classify, orgtype, norm

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..'); VSTUP = os.path.join(HERE, '..', 'vstup'); os.makedirs(OUT + '/data', exist_ok=True)
S = [2024, 2025, 2026]
CUT = pd.Timestamp('2026-12-07')
df = pd.read_pickle(os.path.join(VSTUP, 'rv.pkl'))
org = pd.read_excel(os.path.join(VSTUP, 'RV_organizace.xlsx')); org.columns = ['nazev', 'ico', 'email', 'spoluucast', 'sidlo']
don = df[df.type == 'DONATED'].copy(); can = df[df.type == 'CANCELED']
u = df[df.type.isin(USED)].copy(); u['kr'] = -u.amount
u['cat'] = [classify(k, o) for k, o in zip(u.kurz, u.name)]
# nezařazený kurz dostane kategorii organizace jen tehdy, když má organizace jasně převažující zaměření (aspoň 70 % kurzů)
_vc = u[u.cat != 'Ostatní / nezařazeno'].groupby('ico').cat.agg(lambda x: x.value_counts(normalize=True).head(1))
dom = u[u.cat != 'Ostatní / nezařazeno'].groupby('ico').cat.agg(lambda x: x.value_counts().index[0] if x.value_counts(normalize=True).iloc[0] >= 0.7 else 'Ostatní / nezařazeno')
m = u.cat == 'Ostatní / nezařazeno'; u.loc[m, 'cat'] = u.loc[m, 'ico'].map(dom).fillna('Ostatní / nezařazeno')
u['ot'] = u.name.map(orgtype)
u['cena_ok'] = u.course_price.where(u.course_price <= 20000)

# --- bilance na dítě a ročník
iss = pd.concat([don, can]).groupby(['season', 'id_customer']).amount.sum().rename('iss')
used = u.groupby(['season', 'id_customer']).kr.sum().rename('used')
bal = pd.concat([iss, used], axis=1).fillna(0); bal = bal[bal.iss > 0]; bal['rest'] = (bal.iss - bal.used).clip(lower=0)
don['vek'] = np.floor((don.datum - don.birthday).dt.days / 365.25)
# katastrální území; názvy sjednocené s oficiálními názvy na mapě (data.brno.cz)
KU_NAZVY = {'Brno-město': 'Město Brno', 'Útěchov': 'Útěchov u Brna'}
don['cast'] = np.where(don.nazev_obce == 'Brno', don.nazev_casti_obce.replace(KU_NAZVY), np.where(don.nazev_obce.isna(), '(neuvedeno)', '(mimo Brno)'))
don['mesic'] = np.where(don.datum.dt.year < don.season, 0, don.datum.dt.month)
B = bal.reset_index().merge(don[['season', 'id_customer', 'vek', 'cast', 'mesic']].drop_duplicates(['season', 'id_customer']), on=['season', 'id_customer'], how='left')
B['vyuzil'] = B.used > 0
D = {}

# ===== 1. Kolik dětí podporu skutečně využilo
D['t1_rocniky'] = [dict(rocnik=s, deti_s_voucherem=int((B.season == s).sum()), deti_vyuzily=int(B[(B.season == s)].vyuzil.sum()),
                        podil_vyuzilo=round(B[B.season == s].vyuzil.mean(), 4)) for s in S]
# „celkem“ = součet za všechny ročníky (dítě, které mělo voucher ve více ročnících, se počítá v každém z nich)
def s_celkem(frame, keys, agg):
    x = frame.groupby(['season'] + keys).agg(**agg).reset_index(); x['rocnik'] = x.season.astype(str)
    y = frame.groupby(keys).agg(**agg).reset_index(); y['rocnik'] = 'celkem'
    return pd.concat([x.drop(columns='season'), y], ignore_index=True)
c = s_celkem(B, ['cast'], dict(vouchery=('vyuzil', 'size'), vyuzily=('vyuzil', 'sum')))
c['podil_vyuzilo'] = (c.vyuzily / c.vouchery).round(4)
D['t1_uzemi'] = c.rename(columns={'cast': 'katastralni_uzemi'}).sort_values(['rocnik', 'vyuzily'], ascending=[True, False])[['rocnik', 'katastralni_uzemi', 'vouchery', 'vyuzily', 'podil_vyuzilo']].to_dict('records')
a = s_celkem(B[(B.vek >= 0) & (B.vek < 18)], ['vek'], dict(vouchery=('vyuzil', 'size'), vyuzily=('vyuzil', 'sum')))
a['podil_vyuzilo'] = (a.vyuzily / a.vouchery).round(4); a['vek'] = a.vek.astype(int)
D['t1_vek'] = a[['rocnik', 'vek', 'vouchery', 'vyuzily', 'podil_vyuzilo']].to_dict('records')
AG = [(0, 2, '0–2'), (3, 5, '3–5'), (6, 10, '6–10'), (11, 14, '11–14'), (15, 17, '15–17')]
D['t1_vek_skupiny'] = []
for s in S + ['celkem']:
    for lo, hi, lab in AG:
        x = B[((B.season == s) if s != 'celkem' else True) & (B.vek >= lo) & (B.vek <= hi)]
        D['t1_vek_skupiny'].append(dict(rocnik=str(s), skupina=lab, vouchery=len(x), vyuzily=int(x.vyuzil.sum()), podil_vyuzilo=round(x.vyuzil.mean(), 4)))

# ===== 2. Nevyužité kredity
r2 = []
for s in S:
    x = B[B.season == s]
    r2.append(dict(rocnik=s, prideleno=int(x.iss.sum()), vyuzito=int(x.used.sum()), nevyuzito=int(x.rest.sum()),
                   podil_nevyuzito=round(x.rest.sum() / x.iss.sum(), 4),
                   nevyuzito_deti_bez_cerpani=int(x[~x.vyuzil].rest.sum()), nevyuzito_zbytky=int(x[x.vyuzil].rest.sum()),
                   zbytky_pod_300=int(x[x.vyuzil & (x.rest < 300)].rest.sum()), deti_zbytek_pod_300=int((x.vyuzil & (x.rest > 0) & (x.rest < 300)).sum()),
                   deti_bez_cerpani=int((~x.vyuzil).sum())))
D['t2_rocniky'] = r2

# ===== 3. Důvody nevyužití (co data ukazují)
off = df[df.id_organization.notna() & (df.type != 'CANCELED')].copy()
lab = {'REIMBURSED': 'Proplaceno', 'IN_FORCE': 'Přijato, čeká na proplacení', 'ACCEPTED_RECEIVED': 'Přijato, čeká na proplacení', 'ACCEPTED_PARTIALLY': 'Přijato, čeká na proplacení',
       'OFFERED': 'Nevyřízená nabídka', 'REJECTED': 'Odmítnuto organizací', 'EXPIRED': 'Propadlo – organizace nereagovala', 'RETURNED': 'Vráceno po dohodě', 'VOIDED': 'Propadlo – VOID'}
order = list(dict.fromkeys(lab.values())); off['vysledek'] = off.type.map(lab)
o = off.groupby(['season', 'vysledek']).agg(nabidek=('id', 'size'), kredity=('amount', lambda x: int(x.abs().sum()))).reset_index()
o['podil'] = (o.nabidek / o.groupby('season').nabidek.transform('sum')).round(4)
o['poradi'] = o.vysledek.map({k: i for i, k in enumerate(order)}); o = o.sort_values(['season', 'poradi'])
D['t3_nabidky'] = o.rename(columns={'season': 'rocnik'}).to_dict('records')
# neúspěšná nabídka -> skončilo dítě bez čerpání?
fail = off[off.type.isin(['REJECTED', 'EXPIRED', 'RETURNED', 'VOIDED'])].groupby(['season', 'id_customer']).size().rename('fail')
B2 = B.set_index(['season', 'id_customer']).join(fail).fillna({'fail': 0}).reset_index()
r3 = []
for s in S:
    x = B2[B2.season == s]; nz = x[~x.vyuzil]
    r3.append(dict(rocnik=s, deti_bez_cerpani=len(nz), z_toho_s_neuspesnou_nabidkou=int((nz.fail > 0).sum()),
                   z_toho_bez_jakekoli_nabidky=int((nz.fail == 0).sum())))
D['t3_bez_cerpani'] = r3
# nevyužití podle měsíce žádosti (uzavřený ročník 2025 + 2026)
mm = B.groupby(['season', 'mesic']).agg(deti=('vyuzil', 'size'), bez_cerpani=('vyuzil', lambda x: int((~x).sum())), iss=('iss', 'sum'), used=('used', 'sum')).reset_index()
mm['podil_bez_cerpani'] = (mm.bez_cerpani / mm.deti).round(4); mm['mira_cerpani'] = (mm.used / mm.iss).round(4)
D['t3_mesic_zadosti'] = mm[mm.mesic > 0].drop(columns=['iss', 'used']).rename(columns={'season': 'rocnik'}).to_dict('records')

# ===== 4. Nová aktivita vs. pokračování (proxy)
REG_EX = ['Tábory', 'Škola v přírodě a výlety']
ch = u.groupby(['season', 'id_customer']).agg(orgs=('ico', lambda x: set(x)), cats=('cat', lambda x: set(x)))
r4 = []
for s in [2025, 2026]:
    cur = ch.loc[s]; prev = ch.loc[s - 1] if s - 1 in ch.index.get_level_values(0) else None
    allprev = set(B[B.season < s].id_customer)
    usedprev = set(ch.loc[[p for p in S if p < s]].index.get_level_values(1))
    first = [i for i in cur.index if i not in usedprev]
    cont = [i for i in cur.index if i in usedprev]
    prev_orgs = u[u.season < s].groupby('id_customer').ico.agg(set)
    new_org = sum(1 for i in cont if cur.loc[i, 'orgs'] - prev_orgs.get(i, set()))
    same_only = len(cont) - new_org
    r4.append(dict(rocnik=s, deti_cerpajici=len(cur), poprve_cerpali=len(first), uz_drive_cerpali=len(cont),
                   z_nich_nova_organizace=new_org, z_nich_jen_stejne_organizace=same_only))
D['t4'] = r4

# ===== 5. Pokračování po šesti měsících (proxy z dalšího čerpání u stejné organizace)
reg = u[~u.cat.isin(REG_EX) & u.course_date.notna()][['id_customer', 'ico', 'course_date', 'cat', 'season']].copy()
reg = reg[reg.course_date <= CUT - pd.Timedelta(days=183)]
allu = u[u.course_date.notna()][['id_customer', 'ico', 'course_date']]
mg = reg.reset_index().merge(allu, on=['id_customer'], suffixes=('', '_n'))
dd = (mg.course_date_n - mg.course_date).dt.days
mg['same'] = (mg.ico == mg.ico_n) & dd.between(90, 270)
mg['any'] = dd.between(90, 270)
g = mg.groupby('index').agg(same=('same', 'any'), any_=('any', 'any'))
reg = reg.join(g)
reg['pololeti'] = np.where(reg.course_date.dt.month <= 6, '1. pololetí (leden–červen)', '2. pololetí (červenec–prosinec)')
reg['obdobi'] = reg.course_date.dt.year.astype(str) + ' · ' + reg.pololeti
r5 = reg.groupby('obdobi').agg(aktivit=('same', 'size'), pokracuje_stejna_org=('same', 'sum'), pokracuje_jakakoli=('any_', 'sum')).reset_index()
r5['podil_stejna_org'] = (r5.pokracuje_stejna_org / r5.aktivit).round(4); r5['podil_jakakoli'] = (r5.pokracuje_jakakoli / r5.aktivit).round(4)
D['t5_obdobi'] = r5.to_dict('records')
c5 = reg.groupby('cat').agg(aktivit=('same', 'size'), pokracuje=('same', 'sum')).reset_index()
c5['podil'] = (c5.pokracuje / c5.aktivit).round(4)
D['t5_kategorie'] = c5[c5.aktivit >= 100].sort_values('podil', ascending=False).rename(columns={'cat': 'kategorie'}).to_dict('records')
D['t5_celkem'] = dict(aktivit=len(reg), pokracuje_stejna_org=int(reg.same.sum()), podil_stejna_org=round(reg.same.mean(), 4),
                      pokracuje_jakakoli=int(reg.any_.sum()), podil_jakakoli=round(reg.any_.mean(), 4))

# ===== 6. Doplatky rodin a doby vyřízení
r6 = []
for s in S:
    x = u[(u.season == s) & u.cena_ok.notna()]; dop = (x.cena_ok - x.kr).clip(lower=0)
    r6.append(dict(rocnik=s, aktivit=len(x), cena_celkem=int(x.cena_ok.sum()), kredity=int(x.kr.sum()), doplatky=int(dop.sum()),
                   podil_doplatku=round(dop.sum() / x.cena_ok.sum(), 4), prum_doplatek=round(dop.mean()), median_doplatek=float(dop.median()),
                   prum_cena=round(x.cena_ok.mean()), median_cena=float(x.cena_ok.median())))
D['t6_doplatky'] = r6
x = u[u.cena_ok.notna()].copy(); x['dop'] = (x.cena_ok - x.kr).clip(lower=0)
k6 = s_celkem(x, ['cat'], dict(aktivit=('dop', 'size'), prum_cena=('cena_ok', 'mean'), prum_kredity=('kr', 'mean'), prum_doplatek=('dop', 'mean')))
k6 = k6[k6.aktivit >= 50].round({'prum_cena': 0, 'prum_kredity': 0, 'prum_doplatek': 0})
D['t6_kategorie'] = k6.sort_values(['rocnik', 'prum_doplatek'], ascending=[True, False]).rename(columns={'cat': 'kategorie'})[['rocnik', 'kategorie', 'aktivit', 'prum_cena', 'prum_kredity', 'prum_doplatek']].to_dict('records')
# doby: čas vzniku nabídky odhadnut z chronologických ID záznamů
srt = df[df.type != 'EXPIRED'].sort_values('id')
xi = srt.id.values.astype(float); yi = np.maximum.accumulate(srt.datum.values.astype('datetime64[s]').astype('int64').astype(float))
idt = lambda ids: pd.to_datetime(np.interp(ids, xi, yi), unit='s')
r6t = []
for t, lbl, col in [('REIMBURSED', 'Od zadání nabídky po proplacení organizaci', 'datum'), ('REIMBURSED', 'Od zadání nabídky po začátek aktivity', 'course_date'),
                    ('REJECTED', 'Od zadání nabídky po odmítnutí organizací', 'datum'), ('ACCEPTED_RECEIVED', 'Od zadání nabídky po přijetí organizací (prosinec 2026)', 'datum')]:
    s_ = df[(df.type == t) & df.id_movement_cause.notna()]
    dd = ((s_[col] - idt(s_.id_movement_cause.values)).dt.total_seconds() / 86400).clip(lower=0)
    r6t.append(dict(krok=lbl, pripadu=len(s_), median_dni=round(dd.median(), 1), ))
D['t6_doby'] = r6t

# ===== 7. Druhy aktivit, sporty a organizace
AGG7 = dict(aktivit=('id', 'size'), deti=('id_customer', 'nunique'), kredity=('kr', 'sum'))  # u „celkem“ jsou děti počítané jednou za všechny ročníky
k = s_celkem(u, ['cat'], AGG7)
k['podil_kreditu'] = (k.kredity / k.groupby('rocnik').kredity.transform('sum')).round(4)
D['t7_kategorie'] = k.rename(columns={'cat': 'kategorie'}).to_dict('records')
SP = [('Fotbal a futsal', ['fotbal', 'futsal', 'kopan']), ('Florbal', ['florbal', 'floorbal']), ('Gymnastika', ['gymnast', 'gym ', 'gymnathlon', 'sportovni gym']),
      ('Bojová umění a sebeobrana', ['judo', 'karate', 'aikido', 'taekwon', 'box', 'kickbox', 'krav maga', 'sebeobran', 'bojov', 'jiu', 'kung', 'sambo', 'zapas', 'capoeira', 'serm']),
      ('Atletika', ['atlet']), ('Bruslení a hokej', ['brusl', 'hokej']), ('Parkour', ['parkour', 'parkur', 'freerun']), ('Tenis', ['tenis']),
      ('Basketbal', ['basket']), ('Volejbal', ['volejbal']), ('Házená', ['hazen']), ('Lezení', ['lezen', 'lezec']), ('Baseball a softball', ['baseball', 'softbal']),
      ('Ragby', ['rugby', 'ragby']), ('Cyklistika', ['cyklo', 'kolo', 'bike', 'bmx', 'bikros']), ('Jezdectví', ['jezd', 'kone', 'konick', 'konsk']), ('Badminton', ['badminton']), ('Lyžování', ['lyz']), ('Vodní sporty', ['vesl', 'kanoe', 'akvabel', 'vodni', 'jacht']),
      ('Všestranná příprava a cvičení', ['vsestran', 'sportovk', 'sportik', 'pohyb', 'sportovni priprav', 'miniatlet', 'sokol', 'cvic', 'hopsan', 'sportac', 'sport+', 'micov', 'sportovni krouzek', 'sportovni tyden', 'aerobik', 'fitko', 'silov', 'orel', 'akrobat', 'trampol', 'cirkus', 'ninja'])]
def sport(k_, o_):
    s_ = norm(k_) + ' ' + norm(o_)
    for n_, kw in SP:
        if any(w in s_ for w in kw): return n_
    return 'Ostatní sporty'
sp = u[u.cat == 'Sport'].copy(); sp['sport'] = [sport(a_, b_) for a_, b_ in zip(sp.kurz, sp.name)]
z = s_celkem(sp, ['sport'], AGG7)
D['t7_sporty'] = z.to_dict('records')
tops = []
for s in S + ['celkem']:
    x = u if s == 'celkem' else u[u.season == s]
    g = x.groupby('ico').agg(organizace=('name', 'last'), typ=('ot', 'last'), deti=('id_customer', 'nunique'), aktivit=('id', 'size'), kredity=('kr', 'sum')).sort_values('kredity', ascending=False)
    g['podil'] = (g.kredity / g.kredity.sum()).round(4)
    g['organizace'] = g.organizace.str.replace(r',\s*[^,]*\d{3}\s?\d{2}.*$', '', regex=True).str.replace(r'\s+,', ',', regex=True).str.strip()
    g = g.head(20).reset_index(drop=True); g.insert(0, 'poradi', range(1, 21)); g.insert(0, 'rocnik', str(s))
    tops.append(g)
D['t7_top_org'] = pd.concat(tops).to_dict('records')
ty = s_celkem(u, ['ot'], dict(organizaci=('ico', 'nunique'), kredity=('kr', 'sum')))
ty['podil_kreditu'] = (ty.kredity / ty.groupby('rocnik').kredity.transform('sum')).round(4)
D['t7_typy'] = ty.rename(columns={'ot': 'typ'}).to_dict('records')
act = set(u[u.season == 2026].ico)
D['t7_organizace'] = dict(registrovano=len(org), aktivnich_2026=int(org.ico.isin(act).sum()), aktivnich_2025=int(u[u.season == 2025].ico.nunique()),
                          aktivnich_2024=int(u[u.season == 2024].ico.nunique()),
                          podil_top10=round(u[u.season == 2026].groupby('ico').kr.sum().nlargest(10).sum() / u[u.season == 2026].kr.sum(), 4))

D['meta'] = dict(stav_dat='7. 12. 2026', vytvoreno=pd.Timestamp.now().strftime('%d. %m. %Y'))

def clean(o):
    if isinstance(o, dict): return {k_: clean(v) for k_, v in o.items()}
    if isinstance(o, list): return [clean(v) for v in o]
    if isinstance(o, (np.integer,)): return int(o)
    if isinstance(o, (np.floating, float)): return None if np.isnan(o) else float(o)
    return o
D = clean(D)
json.dump(D, open(OUT + '/data.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for k_, v in D.items():
    if isinstance(v, list): pd.DataFrame(v).to_csv(f'{OUT}/data/{k_}.csv', index=False, encoding='utf-8-sig')
    else: pd.DataFrame([v]).to_csv(f'{OUT}/data/{k_}.csv', index=False, encoding='utf-8-sig')
for k_ in ['t1_rocniky', 't2_rocniky', 't3_bez_cerpani', 't4', 't5_celkem', 't5_obdobi', 't5_kategorie', 't6_doplatky', 't6_doby', 't6_kategorie', 't7_organizace', 't1_vek_skupiny']:
    print('##', k_); print(pd.DataFrame(D[k_] if isinstance(D[k_], list) else [D[k_]]).to_string())
print(pd.DataFrame(D['t7_sporty']).query('rocnik=="2026"').sort_values('kredity', ascending=False).to_string())
print(pd.DataFrame(D['t3_mesic_zadosti']).to_string())

# ===== Organizace zapojené v roce 2026 (podklad pro mapy v kapitole 7)
# Seznam organizací je veřejný (brnoid.cz/cs/rv-info). Kontaktní e-maily se neukládají,
# jen doména (pokud nejde o obecnou freemailovou službu), která slouží k dohledání webu.
FREEMAIL = {'gmail.com', 'seznam.cz', 'email.cz', 'centrum.cz', 'volny.cz', 'post.cz', 'atlas.cz', 'outlook.com', 'hotmail.com',
            'icloud.com', 'yahoo.com', 'tiscali.cz', 'outlook.cz', 'live.com', 'me.com', 'quick.cz', 'gmail.cz', 'protonmail.com', 'proton.me',
            'azet.sk', 'tiscali.com', 'mail.com', 'googlemail.com', 'hotmail.cz', 'msn.com', 'live.cz', 'email.com', 'post.sk', 'zoznam.sk'}
oz = org.copy()
oz['ico'] = oz.ico.astype('Int64').astype(str).str.zfill(8)
oz['domena'] = oz.email.astype(str).str.strip().str.lower().str.split('@').str[-1].str.strip(' >.')
oz.loc[oz.domena.isin(FREEMAIL) | ~oz.domena.str.contains(r'\.', na=False), 'domena'] = ''
st = u[u.season == 2026].copy(); st['ico'] = st.ico.astype('Int64').astype(str).str.zfill(8)
st = st.groupby('ico').agg(deti_2026=('id_customer', 'nunique'), aktivit_2026=('id', 'size'), kredity_2026=('kr', 'sum')).reset_index()
oz = oz.merge(st, on='ico', how='left').fillna({'deti_2026': 0, 'aktivit_2026': 0, 'kredity_2026': 0})
oz['typ'] = oz.nazev.map(orgtype)
oz['spoluucast'] = (oz.spoluucast * 100).round().astype(int)
for c_ in ['deti_2026', 'aktivit_2026', 'kredity_2026']: oz[c_] = oz[c_].astype(int)
oz[['ico', 'nazev', 'typ', 'sidlo', 'spoluucast', 'domena', 'deti_2026', 'aktivit_2026', 'kredity_2026']].sort_values('nazev') \
    .to_csv(os.path.join(OUT, 'data', 'organizace_2026.csv'), index=False, encoding='utf-8')
print('organizace_2026:', len(oz), 's čerpáním:', int((oz.kredity_2026 > 0).sum()), 's doménou:', int((oz.domena != '').sum()))
