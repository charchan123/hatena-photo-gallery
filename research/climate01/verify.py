"""Run in the analysis directory. No network, personal records or live databases."""
from weather import R
from features import make
import pandas as pd,numpy as np,json,sqlite3,re,hashlib
from pathlib import Path
for script in ['public.sql','device.sql']:
    db=sqlite3.connect(':memory:')
    db.executescript(Path(script).read_text())
    assert not db.execute('PRAGMA foreign_key_check').fetchall()
    assert db.execute('PRAGMA integrity_check').fetchone()==('ok',)
    db.close()
print('SQLite schema and integrity OK')
df=pd.DataFrame(dict(date=pd.date_range('2025-01-01',periods=42),station='test',p=0.,t=15.,tn=12.,tx=18.))
df.loc[35:36,'p']=11
y=make(df)
assert y.loc[37,'p14']==22 and y.loc[37,'lag1mm']==1 and y.loc[37,'wet_run']==2
assert y.loc[39,'dry_run']==2 and y.loc[39,'lag10mm']==3 and y.loc[39,'gdd5_30']==300
df.loc[39:,['t','p']]=97
z=make(df)
for col in ['p1','p3','p7','p14','p21','p30','t1','t3','t7','t14','t30','trend','gdd5_30','joint','lag1mm','lag10mm']:
    assert y.loc[39,col]==z.loc[39,col]
assert np.isnan(make(df.drop(27)).loc[39,'p14'])
print('Calendar gaps, daily cutoffs, windows, lags, threshold and trend OK')
def read(s):return pd.read_csv(R/(s+'.csv'))
f=read('features');e=read('events');d=read('daily')
assert len(e)==173 and e.photos.sum()==362 and e.species.nunique()==69
assert not e.duplicated(['species','date']).any()
assert len(f)==292 and f.event.nunique()==173 and f[f.p30.notna()].event.nunique()==155
assert len(f[f.source=='JMA'])==155 and len(f[f.source=='ERA'])==119
assert len(d[d.source=='JMA'])==1619 and len(d[d.source=='ERA'])==3*4717
assert not d.duplicated(['source','station','date']).any()
assert (f.source.isna()==f.link.eq('excluded')).all()
assert f[(f.station=='掛川')&(f.source=='JMA')].t.isna().all()
for _,r in f[f.source.notna()].iterrows():
    part=d[(d.station==r.station)&(d.source==r.source)&(d.date<r.date)].sort_values('date').tail(30)
    assert list(part.date)==list(pd.date_range(end=pd.Timestamp(r.date)-pd.Timedelta(days=1),periods=30).strftime('%Y-%m-%d'))
    for k in [3,7,14,21,30]:assert np.isclose(part.p.tail(k).sum(min_count=k),r['p'+str(k)])
    if pd.notna(r.t7):assert np.isclose(part.t.tail(7).mean(),r.t7,atol=.00001)
print('All 274 matched rows checked against preceding 30 consecutive days')
ranks=read('ranks')
assert len(ranks[(ranks.fold=='2026')&(ranks.model=='C')])==61
assert not ranks.duplicated(['fold','date','species','model']).any()
assert sum(json.loads(Path('vouchers-'+s+'.json').read_text())['day_vouchers'] for s in ['guide','extra'])==8584
assert read('voucher_counts').query("has_day and collection!='iNaturalist'").iloc[:,-1].sum()==8584
print('Rank samples, GBIF daily totals OK')
