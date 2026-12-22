from weather import R
import pandas as pd,numpy as np,json
f=pd.read_csv(R/'features.csv')
e=pd.read_csv(R/'events.csv')
g=f[f.source=='JMA'].copy()
assert g.event.is_unique
g['p4_7']=g.p7-g.p3;g['p8_14']=g.p14-g.p7
g['p15_30']=g.p30-g.p14
print(g.date.nunique(),g.name.nunique(),g.photos.sum())
print('missing',g[['p1','p30','t7','trend','wet_run','dry_run','lag1mm','lag10mm','delta_nml','sun7','rh7']].isna().sum())
def describe(z,group):
    cols=['t7','trend','p3','p7','p14','p30','p4_7','p8_14','p15_30','lag1mm','lag10mm','rh7','sun7','delta_nml']
    data=[]
    for k,a in z.groupby(group):
        d=a.drop_duplicates(['date','station'])
        data.append({'group':group,'key':k,'events':len(a),'dates':len(d),'t_days':d.t7.count(),'species':a.species.nunique(),**{col:d[col].median() if d[col].notna().any() else np.nan for col in cols},'p14q1':d.p14.quantile(.25),'p14q3':d.p14.quantile(.75)})
    return pd.DataFrame(data).round(2)
stats=pd.concat([describe(g,k) for k in ['year','month','station','guild','link','name']])
stats.to_csv(R/'statistics.csv',index=False)
stats[(stats.group.isin(['month','year','guild','link']))].to_csv('summary.csv',index=False)
print(stats[(stats.group.isin(['year','guild','month']))|((stats.group=='name')&(stats.dates>=4))].iloc[:,:11].to_string(index=False))
print(g.groupby('year').agg({'p14':'median','t7':'median'}))
print(g.groupby('link').agg({'date':'nunique','photos':'sum'}))
print(g.groupby(['year','guild']).date.nunique())
print('counts',e.groupby('species').size().value_counts())
print('days',pd.read_csv('quality.csv').sum(numeric_only=True))
print(g[g.name.isin(['アカヤマドリ','ヤマドリタケモドキ','シイタケ'])].groupby(['name','year','station']).size())
print('unmatched',e[e.level.isin(['multi','unknown'])].groupby('level').photos.sum())
print(g.drop_duplicates('date').p14.describe())
print(g.drop_duplicates('date').groupby('year').month.agg(['min','max']))
