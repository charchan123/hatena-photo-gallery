"""Build one offline HTML outside the repo. Template plus public-derived facts only."""
from weather import *
def read(name):return pd.read_csv(R/name)
def records(frame):return json.loads(frame.round(4).to_json(orient='records',force_ascii=False))
f=read('features.csv')
j=f[f.source=='JMA']
z=read('daily.csv')
dates={}
for (st,day),g in j.groupby(['station','date']):
    period=pd.date_range(end=day,periods=31).strftime('%Y-%m-%d')
    frame=z[(z.station==st)&z.date.isin(period)].sort_values('date')
    data={}
    for src,days in frame.groupby('source'):
        assert list(days.date)==list(period)
        data[src]=dict(series=records(days[['date','p','t']].iloc[:-1]),metric=records(days[['p3','p7','p14','p30','t7','trend','lag1mm','rh7','soil7','delta_nml','t','p','sun7']].tail(1))[0])
    dates.setdefault(st,{})[day]={'data':data,'link':g.link.iloc[0],'names':list(g.name)}
stats=read('statistics.csv')
payload=dict(days=dates,stats=records(stats[stats.group=='name']),env=records(pd.read_csv('environment.csv')),layers=json.loads((R/'layers.json').read_bytes()),models=records(pd.read_csv('models.csv').query("fold=='2026'")))
body=Path('template.html').read_text().replace('/*PAYLOAD*/',json.dumps(payload,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c'))
(R/'index.html').write_text(body)
