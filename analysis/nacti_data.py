import os
VSTUP = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'vstup')
import pandas as pd, csv
rows=[];bad=0
with open(os.path.join(VSTUP, 'RV-data.csv'),encoding='utf-8-sig',newline='') as f:
    lines=f.read().split('\r\n')
hdr=lines[0].split(';')
for l in lines[1:]:
    if not l: continue
    p=next(csv.reader([l],delimiter=';'))
    if len(p)<19: bad+=1; p=p+['']*(19-len(p))
    rows.append(p[:18]+[';'.join(p[18:])])
print('bad',bad)
df=pd.DataFrame(rows,columns=hdr[:18]+['kurz'])
df=df.replace('',pd.NA)
for c in ['id','id_customer','ico','id_movement_cause','accounted','amount','id_organization','course_price','is_replaced','id_replaced_by','season']:
    df[c]=pd.to_numeric(df[c],errors='coerce')
for c in ['birthday','datum']:
    df[c]=pd.to_datetime(df[c],format='%d.%m.%Y %H:%M',errors='coerce')
df['course_date']=pd.to_datetime(df['course_date'],format='%d.%m.%Y',errors='coerce')
df.to_pickle(os.path.join(VSTUP, 'rv.pkl'))
