"""Pair same station / calendar day across prior years. Never assign absences."""
import pandas as pd,numpy as np
from weather import R
df=pd.read_csv(R/'features.csv',parse_dates=['date'])
d=pd.read_csv(R/'daily.csv',parse_dates=['date'])
j=df[df.source=='JMA'].sort_values('date').copy()
era=df[df.source=='ERA'].drop_duplicates(['station','date']).copy()
past=d[(d.source=='ERA') & (d.date.dt.year.between(2015,2025-1))].copy()
past['md']=past.date.dt.strftime('%m-%d')
era['md']=era.date.dt.strftime('%m-%d')
for v in ['p14','t7','soil7']:
    ref=past.groupby(['station','md'])[v].agg(['count','median'])
    era=era.join(ref.add_prefix(v+'_'),on=['station','md'])
    assert era[v+'_count'].eq(10).all()
    era[v+'_diff']=era[v]-era[v+'_median']
era[['station','date','p14_diff','t7_diff','soil7_diff']].round(4).to_csv(R/'prior_years.csv',index=False)
print(era.groupby('year')[['p14_diff','t7_diff','soil7_diff']].median())
out=[]
for name,g in j.groupby('name'):
    if len(g)<4:continue
    for span in [0,3,7,14]:
        u=g[g.groupby('station').date.diff().dt.days.fillna(366)>span]
        out.append([name,span,len(u),u.p14.median(),u.t7.median() if u.t7.count() else None])
z=pd.DataFrame(out,columns=['name','max_gap','episodes','median_p14','median_t7'])
print(z[z.name.isin(['アカヤマドリ','ヤマドリタケモドキ'])])
z.round(3).to_csv(R/'episodes.csv',index=False)
