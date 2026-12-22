from weather import R,sites
import re,sys,json,datetime,hashlib
from collections import Counter
import pandas as pd
sys.path.insert(0,str(R/'p'))
import live_model as old
def read(x):return json.loads((R/(x+'.json')).read_bytes())
o=read('portal-data')
snapshot=read('article-sync-snapshot')
s=snapshot['payload']
def canonical_digest(obj):
    return hashlib.sha256(json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
assert canonical_digest(s)==snapshot['sha256']
assert canonical_digest(o)==s['portal_sha256']
display=read('display')
master={i['mushroom_id']:i for i in read('master')['entries']}
guide={i['mushroom_master_id']:i['gallery_name'] for i in o['subjects'] if i['knowledge_available']}
rows=o['observations']
baseline,taken,q=old.inventory(o,guide,datetime.date(2026,12,23))
ids=Counter(r['observation_id'] for r in rows)
urls=Counter(r['src'].split('?')[0] for r in rows)
cities={'浜松市':'22130','掛川市':'22213','静岡市':'22100','三島市':'22206','磐田市':'22211','北杜市':'19209','笛吹市':'19211','山中湖村':'19425','沼津市':'22203','伊豆の国市':'22225','森町':'22461'}
def area(title):
    token=old.EDITION.sub('',title.strip()).strip()
    for side,code in [('山梨','yamanashi'),('静岡','shizuoka')]:
        if token.endswith('富士山('+side+'県)'):return 'fuji_'+code
    token=re.sub(r'(?:浜松市・浜松市|浜松市3カ所)$','浜松市',token)
    if re.search('[&・〜～]',token.split('日')[-1]) and '5月下旬' not in token:return 'multi'
    for city,v in cities.items():
        if token.endswith(('山梨県' if v.startswith('19') else '静岡県')+city):return v
    return 'unknown'
audit=[]; keep=[]
for r in rows:
    key=r['mushroom_master_id']; title=r['article']['title']; a=area(title)
    d=old.civil(r['capture']['date']) if r['capture']['date_source']=='exif' else None
    day,_=old.headline(title)
    _,_,z=old.inventory({'observations':[r]},guide,datetime.date(2026,12,23))
    reason=next(iter(z))
    if ids[r['observation_id']]!=1 or urls[r['src'].split('?')[0]]!=1:reason='duplicate'
    audit.append([r['observation_id'],key,a,str(d or ''),reason])
    if reason=='accepted':keep.append([key,str(d),a])
audit=pd.DataFrame(audit,columns=['id','species','area','date','status'])
audit.to_csv(R/'audit.csv',index=False)
events=[]
for (k,d),g in pd.DataFrame(keep,columns=['species','date','area']).groupby(['species','date']):
    area_id=g.area.iloc[0] if g.area.nunique()==1 else 'conflict'
    rec=display['entries'].get(k,{})
    field=rec.get('fields',{}).get('ecology',{}) if rec.get('expected',{}).get('name')==guide[k] else {}
    eco=field.get('value','')
    guild='菌根' if '菌根' in eco else '腐生' if re.search('腐生|分解|腐朽',eco) else '不詳'
    events.append([k,guide[k],d,area_id,len(g),guild,'|'.join(field.get('sources',[]))])
e=pd.DataFrame(events,columns=['species','name','date','area','photos','guild','refs'])
assert {(k,str(d)) for k,d,_,_ in baseline}==set(zip(e.species,e.date))
e['year']=e.date.str[:4];e['month']=e.date.str[5:7]
e['level']=e.area.map(lambda a:'regional' if a.startswith('fuji_') else 'municipality' if a.isdigit() else a)
e.sort_values(['date','species']).to_csv(R/'events.csv',index=False)
e.groupby(['name','year','area']).agg(events=('date','size'),photos=('photos','sum')).to_csv(R/'counts.csv')
summary=dict(public_photos=len(rows),articles=len(s['articles']),articles_linked=len(set(r['article']['article_id'] for r in rows)),exif=int(audit.date.ne('').sum()),title_match=sum(bool(d) and d==str(old.headline(r['article']['title'])[0]) for r,d in zip(rows,audit.date)),source_status=Counter(r['classification']['status'] for r in rows),dup_id=len(rows)-len(ids),dup_url=len(rows)-len(urls),guide=len(guide),master=len(master),published_master=len(o['reference_data']['mushroom_master']['entries']),strict_filter=q,events=len(e),distinct_dates=e.date.nunique(),species=e.species.nunique(),year=Counter(e.year),level=Counter(e.level),guild=Counter(e.guild),prior_4city=sum(bool(i[-1]) for i in baseline),hashes={f:hashlib.sha256((R/f).read_bytes()).hexdigest() for f in ['master.json','portal-data.json','display.json','article-sync-snapshot.json']})
print(summary); print(e.groupby(['area','year']).date.agg(['nunique','size']));print(e.name.value_counts().head(10))
open('inventory.json','w').write(json.dumps(summary,ensure_ascii=False,indent=2))
