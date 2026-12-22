"""Retrospective analysis. Daily complete JST data. No use of D0 in any prior window."""
from weather import *
import numpy as np
def era():
    dfs=[]; meta=[]
    for name,b,x,y,h,a in sites[:3]:
        frames=[]
        for model in ('era5','era5_land'):
            blob=(R/(b+model+'.json')).read_bytes()
            raw=json.loads(blob)
            assert raw['utc_offset_seconds']==32400
            d=pd.DataFrame(raw['daily']).rename(columns={'time':'date',**V}).set_index('date')
            assert list(d.index)==list(pd.date_range('2014-01-01','2026-11-30').strftime('%Y-%m-%d'))
            meta.append([name,model,raw['latitude'],raw['longitude'],raw['elevation'],len(d),int(d.isna().sum().sum()),hashlib.sha256(blob).hexdigest()])
            frames.append(d)
        z=pd.concat(frames,axis=1).reset_index()
        z['sun']/=3600
        z['station']=name
        dfs.append(z)
    pd.DataFrame(meta,columns=['station','model','grid_lat','grid_lon','grid_m','days','missing_cells','sha256']).to_csv('era-meta.csv',index=False)
    r=pd.concat(dfs,ignore_index=True)
    r['year']=r.date.str[:4]
    r[r.year<'2026'].groupby(['station','year']).agg(T=('t','mean'),P=('p','sum'),soil=('soil','mean'),days=('t','count')).round(4).to_csv('era-annual.csv')
    return r.drop(columns='year')
def make(d):
    x=d.copy()
    x.index=pd.to_datetime(x.pop('date'))
    x=x.sort_index().asfreq('D')
    prev=x.p.shift()
    t=x.t.shift()
    x['md']=x.index.strftime('%m-%d')
    x['dtr']=x.tx-x.tn
    x['p1']=prev
    x['t1']=t
    for n in [3,7,14,21,30]:
        x[f'p{n}']=prev.rolling(n).sum()
        x[f't{n}']=t.rolling(n).mean()
    x['trend']=x.t7-x.t7.shift(7)
    x['gdd5_30']=(t-5).clip(lower=0).rolling(30).sum()
    x['joint']=x.t7*np.log1p(x.p14)
    for col in ['sun','rh','soil','et0','wind']:
        if col in x:x[col+'7']=x[col].shift().rolling(7).mean()
    # consecutive days ending D-1, no assumption beyond first gap
    for thresh in (1,10):
        wet=prev.ge(thresh).where(prev.notna())
        count=0;last=None;past=None;runs=[];ago=[]
        for i,w in enumerate(wet):
            if pd.isna(w):
                count=None;last=None;past=None
            else:
                if w: last=i
                if past is not None and w!=past:count=1
                elif count is not None:count+=1
                past=w
            runs.append(count)
            ago.append(i-last+1 if last is not None else None)
        x[f'lag{thresh}mm']=ago
        if thresh==1:
            x['wet_run']=np.where(prev.isna(),np.nan,np.where(prev>=1,runs,0))
            x['dry_run']=np.where(prev.isna(),np.nan,np.where(prev<1,runs,0))
    phase=pd.to_datetime('2000-'+x.index.strftime('%m-%d')).dayofyear*2*np.pi/366
    x['sin']=np.sin(phase);x['cos']=np.cos(phase)
    x.index.name='date'
    return x.reset_index().dropna(subset=['station'])
def run():
    g=era()
    j=pd.concat([pd.read_csv(R/v) for v in ('jma.csv','extra.csv')],ignore_index=True)
    assert not j.duplicated(['station','date']).any()
    j['md']=j.date.str[5:]
    j=j.merge(pd.read_csv(R/'normals.csv').drop(columns='url'),on=['station','md'],how='left',validate='m:1')
    j['delta_nml']=j.t-j.nml
    daily=[]
    for src,tbl in [('JMA',j),('ERA',g)]:
        for stat,frame in tbl.groupby('station'):
            zz=make(frame);zz['source']=src;daily.append(zz)
    z=pd.concat(daily,ignore_index=True)
    z.date=z.date.dt.strftime('%Y-%m-%d')
    z.round(5).to_csv(R/'daily.csv',index=False)
    e=pd.read_csv(R/'events.csv')
    stations={a:n for n,b,x,y,h,a in sites}
    stations.update({'22203':'三島','22225':'三島'})
    e['station']=e.area.map(stations)
    e['link']=np.select([e.area.isin(['19211','22203','22225']),e.level=='regional',e.station.notna()],['neighbor','broad','municipal'],default='excluded')
    e['event']=range(1,len(e)+1)
    out=e.merge(z,on=['date','station'],how='left',validate='m:m')
    assert not out.duplicated(['event','source']).any()
    out['status']=np.select([out.station.isna(),out.source.isna(),out.p30.isna(),out.t30.isna()],['no_area','no_data','missing_p','precip_only_or_missing_t'],default='complete_tp')
    out.round(5).to_csv(R/'features.csv',index=False)
    out[out.status!='complete_tp'].to_csv(R/'exceptions.csv',index=False)
    print(out.groupby(['source','link','status'],dropna=False).size())
    print('events covered',out[out.p30.notna()].event.nunique(),out[out.t30.notna()&out.p30.notna()].event.nunique())
    print('normal',out.delta_nml.count())
    desc=[]
    for key,df in out[out.source.notna()].groupby(['source','station']):
        desc.append([*key,len(df),df.date.nunique(),df.p30.count(),df.t30.count(),df.delta_nml.count()])
    pd.DataFrame(desc,columns=['source','station','events','dates','p30','t30','normal']).to_csv('coverage.csv',index=False)
    j.groupby('station')[['p','t','tx','tn','rh','wind','sun','snowfall_cm','depth_cm','nml']].count().assign(days=j.groupby('station').size()).to_csv('quality.csv')
    both=z[z.source=='JMA'].merge(z[z.source=='ERA'],on=['date','station'],suffixes=('_j','_e'))
    compare=[]
    for st,h in both.groupby('station'):
        for k in ['p','t','p14','t7']:
            v=h[k+'_e']-h[k+'_j']
            compare.append([st,k,v.count(),v.mean(),v.abs().mean()])
    pd.DataFrame(compare,columns=['station','measure','paired_days','bias_era_minus_jma','mae']).round(3).to_csv('differences.csv',index=False)
    pd.concat([pd.read_csv(R/f) for f in ['jma-sources.csv','extra-sources.csv']]).to_csv('jma-manifest.csv',index=False)
if __name__=='__main__':run()
