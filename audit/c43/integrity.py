"""Run with PYTHONPATH=repo on the fixed public snapshot and isolated package."""
from pathlib import Path as P
from lxml import html
from urllib.parse import unquote,urlsplit
from collections import Counter
from hashlib import sha256
from design43 import decorate,current_photos
import json,re
digest=lambda p:sha256(p.read_bytes()).hexdigest()
def table(d,mask):return {p.name:digest(p) for p in P(d).glob(mask)}
def doc(p):return html.fromstring(p.read_text(encoding="utf-8"))
def clean(node):return re.sub(r'\s+','',node.text_content())
stats=Counter()
issues=[]
a=table('base','*.json')
assert a and a==table('fresh','*.json')
b=table('fresh','*.html')
decorate('fresh')
assert b==table('fresh','*.html')
data=json.load(open('base/portal-data.json'))
chosen=current_photos(P('fresh'),data)
assert all(chosen.values())
for f in P('base').glob('*.html'):
 old,new=doc(f),doc(P('fresh')/f.name)
 if not new.xpath('//*[@data-k43]'):
  issues.append((f.name,'header'))
 def collect(d,attr):return Counter(d.xpath('//main//'+attr))
 for selector in ('a/@href','*/@id','*/@data-research-thread','img/@alt'):
  missing=collect(old,selector)-collect(new,selector)
  missing.pop('guide-find-title',None)
  if missing:issues.append((f.name,selector,list(missing)[:2]))
  stats[selector]+=sum(collect(old,selector).values())
 for el in new.xpath('//*[@class="k-head" or @class="k-years" or @class="k-doors" or @class="k-read record-external-link"]|//details[@class="k-directory"]/summary'):el.drop_tree()
 for el in old.xpath('//*[@id="guide-find-title"]/following-sibling::p[1] | //*[@id="guide-find-title"]'):
  assert clean(el) in ('キノコを探す','名前を入力して検索するか、五十音順の一覧から探せます。')
  el.drop_tree()
 if clean(old)!=clean(new):issues.append((f.name,'text'))
 stats['pages']+=1
for f in P('articles').glob('*.html'):
 src=doc(f);copy=doc(P('preview')/('post-'+f.name))
 get=lambda d,c:d.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," '+c+' ")]')[0]
 x,y=get(src,'entry-content'),get(copy,'local-body')
 assert clean(x)==clean(y),f
 assert clean(get(src,'entry-title-link'))==clean(copy.xpath('//article/h1')[0]),f
 seq=lambda e:[P(urlsplit(u).path).stem for u in e.xpath('.//img/@src')]
 assert seq(x)==seq(y),f
 assert [(e.tag,clean(e)) for e in x.xpath('.//h2|.//h3|.//h4')]==[(e.tag,clean(e)) for e in y.xpath('.//h2|.//h3|.//h4')]
 stats['articles']+=1;stats['articlePhotos']+=len(seq(x))
for f in P('preview').glob('*.html'):
 tree=doc(f)
 assert tree.xpath('//meta[@http-equiv="Content-Security-Policy"]')
 for u in tree.xpath('//@src|//a/@href|//link[@rel="stylesheet"]/@href'):
  path=urlsplit(u)
  if path.scheme or path.netloc:stats['externalReferences']+=1;continue
  if path.path and not (f.parent/unquote(path.path)).is_file():issues.append((f.name,'path',path.path[:70]))
  stats['localReferences']+=1
 stats['previewPages']+=1
for file in P('base/assets').rglob('*'):
 if file.is_file():assert digest(file)==digest(P('fresh')/file.relative_to('base'))
stats['photos']=len({o['observation_id'] for o in data['observations']})
stats['articleIds']=len({o['article']['article_id'] for o in data['observations']})
stats['linkedSubjects']=sum(bool(s['knowledge_available']) for s in data['subjects'])
stats['bestPlacements']=sum(len(doc(p).xpath('//a[contains(@class,"best-shot-photo")]')) for p in P('base').glob('best-shots-????.html'))
stats['uniqueBest']=len({u for p in P('base').glob('best-shots-????.html') for u in doc(p).xpath('//a[contains(@class,"best-shot-photo")]/@href')})
stats['lab']=len(doc(P('base/research.html')).xpath('//*[@id="research-open-cases"]//*[@data-research-thread]'))
stats['labPhotos']=len(doc(P('base/research.html')).xpath('//*[@id="research-open-cases"]//a[contains(@class,"research-photo")]'))
print(stats,len(issues),issues[:6])
P('integrity.json').write_text(json.dumps(dict(counts=stats,unchangedJson=a,chosen=chosen,issues=issues),ensure_ascii=False,indent=2))
assert not issues
