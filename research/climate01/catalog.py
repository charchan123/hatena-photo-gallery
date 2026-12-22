"""Publish counts and document coverage, excluding images, exact localities and GBIF tokens."""
from weather import R,sites
from pathlib import Path
import pandas as pd,json,re
read=lambda f:json.loads((R/f).read_bytes())
regions=dict(re.findall(r'"id":"(\d{5})","name":"([^"]+)"',(R/'bnd').read_text()))
assert len(regions)==62
e=pd.read_csv(R/'events.csv')
assert all(v in regions for v in e.area if v.isdigit())
d=read('display.json')
s=sorted({i for r in e.refs.dropna() for i in r.split('|')})
pd.DataFrame([{'id':i,**d['sources'][i]} for i in s]).to_csv(R/'ecology-sources.csv',index=False)
pd.DataFrame([{'id':k,'region':name,'events':int(e.area.eq(k).sum())} for k,name in regions.items()]).to_csv(R/'regions.csv',index=False)
o=read('portal-data.json')
master={i['mushroom_id']:i['canonical_name_ja'] for group in ('mushroom_master','guide_expansion') for i in o['reference_data'][group]['entries']}
assert all(v==master[k] for k,v in zip(e.species,e.name))
guide={i['mushroom_master_id'] for i in o['subjects'] if i['knowledge_available']}
v=[]
for f in sorted((R/'gbif-v3').glob('*.json')):
    x=json.loads(f.read_bytes())
    v.append([f.stem,master.get(f.stem),x['name_match'],x.get('accepted'),x['utc'],sum(y['returned'] for y in x['searches'].values())])
pd.DataFrame(v,columns=['species','name','match','acceptedKey','queryUTC','returned']).to_csv(R/'voucher_search.csv',index=False)
a=read('p/results.json')['external_guide']
b=json.loads(Path('vouchers-guide.json').read_bytes())
pd.DataFrame([dict(provider=k,phase3=a['providers'][k].get('day',0),now=b['providers'][k].get('day',0)) for k in sorted(a['providers']) if k!='iNaturalist']).to_csv('gbif-change.csv',index=False)
pd.DataFrame([dict(species=k,name=n,guide=k in guide,n=int(e.species.eq(k).sum()),days_2025=int(((e.species==k)&(e.year==2025)).sum()),days_2026=int(((e.species==k)&(e.year==2026)).sum())) for k,n in sorted(master.items())]).to_csv(R/'species.csv',index=False)
print('region keys',len(regions),'ecology refs',len(s),'queries checked',len(v),'unique guide concepts',len(master))
