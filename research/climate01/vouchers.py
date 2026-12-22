"""Use #211 and #209 exact filters on current published guide, no images or localities."""
from weather import R
import sys,json,secrets,time,datetime,concurrent.futures
sys.path.insert(0,str(R/'p'))
import external,collect,analyze
from collections import Counter
from pathlib import Path
import pandas as pd
o=json.loads((R/'portal-data.json').read_bytes())
M={x['mushroom_id']:x for group in ['mushroom_master','guide_expansion'] for x in o['reference_data'][group]['entries']}
ids={x['mushroom_master_id'] for x in o['subjects'] if x['knowledge_available']}
k=R/'gbif-v3'
k.mkdir(exist_ok=True,mode=0o700)
salt=k/'.salt'
if not salt.exists():salt.write_text(secrets.token_hex(32))
def one(i):
    f=k/(i+'.json')
    if f.exists():return
    time.sleep(4 if '--retry' in sys.argv else 1)
    try:
        data=collect.query_species((i,M[i]['scientific_name']['value'] or ''),external,salt.read_text())
        f.write_text(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),**data)))
        print(i,data['name_match'],len(data['rows']),flush=True)
    except Exception as e:print(i,type(e).__name__,str(e)[:54],flush=True)
if '--fetch' in sys.argv:
    with concurrent.futures.ThreadPoolExecutor(1 if '--retry' in sys.argv else 3) as pool:
        list(pool.map(one,sorted(ids)+list(collect.UNLISTED)))
records=[]
for group,keys in [('guide',ids),('extra',set(collect.UNLISTED))]:
    raw,rows,copies=analyze.load_observations(R,sorted(ids|set(collect.UNLISTED)))
    import live_model
    summary=analyze.summarize(raw,rows,copies,keys,live_model)
    print(group,summary)
    Path('vouchers-'+group+'.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2,sort_keys=True))
    for i in sorted(keys):
        for r in rows[i]:
            records.append([group,i,r['agency'],r['stamp'][:4],r['province'],len(r['stamp'])==10])
if records:
    pd.DataFrame(records,columns=['scope','species','collection','year','region','has_day']).groupby(['scope','species','collection','year','region','has_day']).size().rename('records').to_csv(R/'voucher_counts.csv')
