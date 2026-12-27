"""Offline extraction from pinned, already published GitHub Pages files.
No network or private GPS; URL metadata only, source text narrowed to public article title
and dictionary-matched place mentions. Incomplete snapshots fail closed."""
import argparse, collections, datetime as dt, hashlib, json, re, sys
from pathlib import Path
from lxml import html
from urllib.parse import urlsplit
H=lambda t:hashlib.sha256(t.encode()).hexdigest()
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def digest(x):return H(canonical(x))
def day(v):
 try:return dt.date.fromisoformat(v).isoformat()
 except (TypeError,ValueError):return None
def clean_url(u):
 assert isinstance(u,str)
 u=u.split('?')[0]
 assert re.fullmatch(r'https://cdn-ak\.f\.st-hatena\.com/images/fotolife/e/exsudoporus_ruber/\d{8}/\d{14}\.(jpg|jpeg|png)',u,re.I),u
 return u
def text(el):return ' '.join(el.text_content().split())
def cl(name):return "contains(concat(' ',normalize-space(@class),' '),' "+name+" ')"
def extract(raw,rev):
 p=json.loads((raw/'portal-data.json').read_bytes());snap=json.loads((raw/'article-sync-snapshot.json').read_bytes());s=snap['payload']
 status=json.loads((raw/'status.json').read_bytes())
 assert digest(s)==snap['sha256'] and digest(p)==s['portal_sha256']
 assert status['result']=='SUCCESS' and status['fetch_audit']['pagination_complete'] and status['published_article_count']==len(s['articles'])
 assert status['last_success_at']==s['last_success_at']
 assert not status['missing_published_photo_keys'] and not status['missing_published_article_ids']
 rows=p['observations']; assert len(rows)==p['summary']['production_image_count']==status['candidate_gallery_photo_count']
 regions=set(re.findall(r'"id":"\d{5}","name":"([^"]+)"',(raw/'boundaries.js').read_text()))
 regions.update(['山中湖町','森町'])
 # Coarse explicit labels only. No coordinate generation or reverse geocoding.
 pattern=re.compile('|'.join(map(re.escape,sorted(regions,key=lambda x:(-len(x),x))))+'|富士山(?:[（(](?:山梨|静岡)県[）)])?|静岡県|山梨県')
 def candidates(title,excerpt):
  def matched(v):
   vals=list(dict.fromkeys(m.group(0) for m in pattern.finditer(v or '')))
   has_specific=any(x not in ('静岡県','山梨県') for x in vals)
   if has_specific: vals=[x for x in vals if x not in ('静岡県','山梨県')]
   return vals
  def kind(n):return '山域' if n.startswith('富士山') else '広域' if n.endswith('県') else '市町村'
  result=[{'label':x,'kind':kind(x),'basis':'記事タイトル','scope':'article'} for x in matched(title)]
  for x in matched(excerpt):
   if x not in [y['label'] for y in result]:
    result.append({'label':x,'kind':kind(x),'basis':'本文抜粋の地名（訪問先とは限らない）','scope':'mention'})
  return result
 master={q['mushroom_id']:q for key in ('mushroom_master','guide_expansion') for q in p['reference_data'][key]['entries']}
 a={}
 for row in rows:
  v=row['article']; k=H(v['article_id'])
  value={'id':k,'sourceId':v['article_id'],'url':v['url'],'title':v['title'],'published':v['published'],'updated':v['updated'],'candidates':candidates(v['title'],v.get('excerpt'))}
  if k in a:assert a[k]==value
  a[k]=value
 for k,val in s['articles'].items():
  a.setdefault(k,{'id':k,'sourceId':None,'url':None,'title':None,'published':None,'updated':None,'candidates':[]})
  a[k]['revision']=val['updated_hash']
 # Match all existing article placements by URL hash, not by title.
 article_links=collections.defaultdict(list)
 for k,v in s['articles'].items():
  for i,im in enumerate(v['images']):
   article_links[im['url_hash']].append({'articleId':k,'position':i+1,'ordinal':im['ordinal']})
 rlinks=collections.defaultdict(list); blinks=collections.defaultdict(list); cases={}
 tree=html.fromstring((raw/'research.html').read_bytes())
 for c in tree.xpath('//article['+cl('research-case')+']'):
  id=c.xpath('.//*[@data-research-thread]/@data-research-thread')[0]; name=text(c.xpath('.//h2')[0]);st=text(c.xpath('.//*['+cl('research-status')+']')[0])
  urls=[clean_url(u) for u in c.xpath('.//a['+cl('research-photo')+']/@href')]
  cases[id]={'id':id,'name':name,'state':st,'photoCount':len(urls)}
  for i,u in enumerate(urls):rlinks[u].append({'caseId':id,'position':i+1})
 for filename in ('best-shots.html','best-shots-2025.html'):
  tree=html.fromstring((raw/filename).read_bytes())
  for c in tree.xpath('//article[@data-selection-id]'):
   if not c.xpath('.//a['+cl('best-shot-photo')+']/@href'):continue
   u=clean_url(c.xpath('.//a['+cl('best-shot-photo')+']/@href')[0])
   blinks[u].append({'selectionId':c.get('data-selection-id'),'page':filename})
 photos=[]; seen_id=set();seen_url=set(); missing_order=0
 for o in rows:
  id=o['observation_id']; u=clean_url(o['src']);assert id not in seen_id and u not in seen_url;seen_id.add(id);seen_url.add(u)
  k=H(o['article']['article_id']); links=article_links[H(u)]
  if not any(x['articleId']==k for x in links):
   missing_order+=1;links=links+[{'articleId':k,'position':None,'ordinal':None}]
  capture=o['capture']; d=day(capture['date']) if capture['date_source']=='exif' else None
  mid=o['mushroom_master_id'] if o['mushroom_master_id'] in master else None
  sci=master[mid]['scientific_name']['value'] if mid else None
  rec={'id':id,'url':u,'thumbKey':H(u),'label':o['gallery_name'],'nameState':o['classification']['status'],'guideId':mid,'scientific':sci,'date':d,'dateSource':'published_exif_date' if d else None,'time':None,'camera':capture.get('camera',{}).get('model') if capture.get('camera') else None,'articles':links,'research':rlinks.get(u,[]),'best':blinks.get(u,[])}
  photos.append(rec)
 assert set(rlinks)<=seen_url and set(blinks)<=seen_url
 # Candidate proposals: existing case memberships; adjacent confirmed same name AND EXIF date within one article, never auto-approve.
 proposals=[]; used=set()
 for id,c in cases.items():
  ids=[x['id'] for x in photos if any(y['caseId']==id for y in x['research'])]
  if len(ids)>1:
   proposals.append({'id':'case:'+id,'basis':'公開研究ケースの既存写真構成（同定未確定）','photos':ids});used.update(ids)
 by=collections.defaultdict(list)
 for r in photos:
  if r['id'] in used or r['nameState']!='confirmed_named_mushroom' or not r['date']:continue
  if len(r['articles'])!=1:continue
  v=r['articles'][0]
  if v['position'] is not None:by[v['articleId']].append((v['position'],r))
 for k,b in by.items():
  b.sort(key=lambda x:x[0]);run=[]
  def flush():
   if len(run)>1:
    ids=[x[1]['id'] for x in run]
    proposals.append({'id':'adj:'+H('|'.join(ids)),'basis':'同一記事で隣接・確定名・Exif日付一致（別個体の可能性あり）','photos':ids});used.update(ids)
  for v in b:
   if run and (v[0]!=run[-1][0]+1 or (v[1]['label'],v[1]['date'])!=(run[-1][1]['label'],run[-1][1]['date'])):flush();run=[]
   run.append(v)
  flush()
 result={'format':'kinoko-public-snapshot-1','revision':rev,'capturedAt':s['last_success_at'],'complete':True,'articles':list(a.values()),'photos':photos,'cases':list(cases.values()),'proposals':proposals}
 stats={'revision':rev,'sync':s['last_success_at'],'articles':len(a),'articles_with_photo_metadata':sum(bool(x['title']) for x in a.values()),'photos':len(photos),'detected_images_in_sync':status['detected_image_count'],'publication_labels':sum(bool(r['label']) for r in photos),'name_states':dict(collections.Counter(r['nameState'] for r in photos)),'exif_dates':sum(bool(r['date']) for r in photos),'date_unknown':sum(not r['date'] for r in photos),'times':0,'guide_linked':sum(bool(r['guideId']) for r in photos),'scientific':sum(bool(r['scientific']) for r in photos),'master_entries':len(p['reference_data']['mushroom_master']['entries']),'guide_concepts':len(master),'research_cases':len(cases),'research_photos':len(rlinks),'best_unique':len(blinks),'best_placements':sum(len(v) for v in blinks.values()),'article_placements':sum(len(r['articles']) for r in photos),'article_order_unknown':missing_order,'multi_article_photos':sum(len({x['articleId'] for x in r['articles']})>1 for r in photos),'place_candidates':sum(any(a[i['articleId']]['candidates'] for i in r['articles']) for r in photos),'place_title_candidates':sum(any(any(c['scope']=='article' for c in a[i['articleId']]['candidates']) for i in r['articles']) for r in photos),'multi_candidates':sum(len({c['label'] for i in r['articles'] for c in a[i['articleId']]['candidates']})>1 for r in photos),'place_candidate_kinds':dict(collections.Counter(c['kind'] for x in a.values() for c in x['candidates'])),'auto_confirmed_discoveries':0,'proposal_groups':len(proposals),'proposal_photos':len(used),'unproposed_photos':len(photos)-len(used),'confirmed_places':0,'manual_place_review':len(photos),'source_digest':digest(p),'snapshot_digest':snap['sha256']}
 return result,stats
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('raw',type=Path);ap.add_argument('--revision',required=True);ap.add_argument('--out',type=Path,default=Path(__file__).resolve().parent);args=ap.parse_args()
 x,s=extract(args.raw,args.revision)
 args.out.mkdir(parents=True,exist_ok=True)
 (args.out/'public-snapshot.json').write_text(canonical(x),encoding='utf-8')
 (args.out/'PUBLIC-RESULTS.json').write_text(json.dumps(s,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 # Chunked offline JS to stay within ordinary source limits; no fetch in local viewer.
 meta={k:v for k,v in x.items() if k!='photos'}
 (args.out/'public-head.js').write_text('globalThis.PUBLIC_HEAD='+canonical(meta)+';\nglobalThis.PUBLIC_ROWS=[];\n',encoding='utf-8')
 for i in range(0,len(x['photos']),75):
  (args.out/f'public-part-{i//75:02}.js').write_text('PUBLIC_ROWS.push(...'+canonical(x['photos'][i:i+75])+');\n',encoding='utf-8')
 print(json.dumps(s,ensure_ascii=False,indent=2))
