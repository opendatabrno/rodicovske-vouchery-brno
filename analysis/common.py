import pandas as pd, numpy as np, unicodedata, re
USED=['REIMBURSED','IN_FORCE','ACCEPTED_RECEIVED','ACCEPTED_PARTIALLY']
def norm(s):
    if not isinstance(s,str): return ''
    s=unicodedata.normalize('NFKD',s.lower()); return ''.join(c for c in s if not unicodedata.combining(c))
CATS=[
 ('Škola v přírodě a výlety',['skola v prirode','svp','s.v.p','vylet','lyzarsk','lvk','lvvz','exkurz','adaptacni','skolni zajezd','zajezd','ozdravn','skolni pobyt','skoly v prirode']),
 ('Tábory',['tabor','camp','primest','prazdnin','soustredeni','kemp','pobyt','netabor','tabor']),
 ('Plavání',['plav','vodnick','plavec']),
 ('Hudba',['hra na','zpiv','klavir','kytar','flet','housl','zpev','hudb','sbor','violoncel','bici','ukulele','saxofon','trubk','akorde','piano','hudeb','pevecky','violu','klarinet','kontrabas','varhan','pripravn','zus']),
 ('Tanec',['tanec','tanc','tance','balet','street','dance','step','zumba','hip hop','hiphop','mazoret','roztlesk','cheer','pohybova vychova']),
 ('Výtvarné, keramika, divadlo',['vytvar','sperk','kosmet','vareni','cukrar','kuchar','keramik','malov','kresl','divad','drama','fotograf','film','tvori','tvoreni',' art','art ','dilnick','dilny','rukodel','sici','loutk']),
 ('Jazyky a vzdělávání',['anglic','english','nemc','jazyk','spanel','francouz','doucov','matemat','cestin','logoped','priprava','lesni','les ','montessori']),
 ('Věda, technika, šachy',['robot','program','lego','vede','veda','vedci','technik','pocitac','sach','modelar','chemi','elektro','badatel','informat','stem','minecraft','3d']),
 ('Skauti a oddíly',['skaut','junak','pionyr','rangers','oddil','turist','hlidka','sokolik']),
 ('Družina a školní klub',['druzin','skolni klub','sd ','dozor']),
 ('Sport',['fotbal','florbal','gym','atlet','parkour','parkur','judo','karate','tenis','basket','volejbal','hazen','hokej','brusl','baseball','softbal','rugby','sport','lezen','lezec','jezd','kone','konick','konsk','aikido','box','serm','cyklo','triatl','lyz','sokol','pohyb','cvic','joga','yoga','akrobat','trampol','skate','golf','squash','badminton','orient','beh','sebeobran','bojov','taekwon','kickbox','vsestran','ninja','hokejbal','lakros','frisbee','ultimate','wing','krav maga','cirkus','akrobac','ragby','futsal','bikros','micovk','hopsan','sportik','capoeira','kung','sambo','zapas','jiu','in motion','inbalance','fit','balanc','kuzel','bowling','kriket','pozemn','vodni polo','synchron','skok','trenink','pripravka','miniházená','mmn','bmx','koloběž','tenisov','sportík','sportovk','acro','freerun','gymnast']),
 ('Členské příspěvky',['clensk','prispev']),
]
def classify(kurz,org=''):
    k=norm(kurz)
    for cat,kw in CATS:
        if any(w in k for w in kw): return cat
    o=norm(org)
    if 'umelecka skola' in o: return 'Hudba'
    if any(w in o for w in ['plav','aqua']): return 'Plavání'
    if any(w in o for w in ['sport','sokol','tenis','fotbal','florbal','gym','atlet','klub','judo','tj ','tělocv','telocv','hokej','volejbal','basket']): return 'Sport'
    if any(w in o for w in ['skaut','junak','pionyr','rangers']): return 'Skauti a oddíly'
    if 'tan' in o or 'dance' in o or 'balet' in o: return 'Tanec'
    return 'Ostatní / nezařazeno'
def orgtype(name):
    o=norm(name)
    if 'umelecka skola' in o: return 'ZUŠ'
    if any(w in o for w in ['stredisko volneho casu','dum deti','dum deti a mladeze','ddm','svc','lipka']): return 'SVČ / DDM'
    if any(w in o for w in ['zakladni skola','materska skola','gymnazium','stredni skola','skola,','zs ','ms ']) : return 'Školy (MŠ/ZŠ/SŠ)'
    if any(w in o for w in ['s.r.o','s. r. o','a.s.','a. s.','spol. s r','sro']): return 'Firmy (s.r.o., a.s.)'
    if any(w in o for w in ['muzeum','galerie','zoo ','zoo brno','dum umeni','kulturni','vysoke uceni','univerzit','knihovn','hvezdarn','planetari','divadlo']): return 'Kulturní a veřejné instituce'
    if any(w in o for w in ['akademie','skola']): return 'Školy (MŠ/ZŠ/SŠ)'
    if any(w in o for w in ['orel','fc ','p.s.','p. s.','unie','ymca','amavet','kolping','z.s','z. s','spolek','sokol','telocvicna jednota','klub','oddil','junak','pionyr','skaut','hlidka','svaz','asociace','sdruzeni','tj ']): return 'Spolky a kluby'
    if any(w in o for w in ['z.u','z. u','o.p.s','o. p. s','ustav','nadace','fond']): return 'Ústavy, o.p.s.'
    if any(w in o for w in ['cirkev','farnost','salesian','evangel','diakonie','charita','sbor']): return 'Církevní'
    return 'Ostatní (OSVČ aj.)'
