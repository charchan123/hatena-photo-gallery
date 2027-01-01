"""Build an offline edition in a separate directory from fixed public inputs."""
from pathlib import Path as P
import sys, shutil, json, re, html
from urllib.parse import urlparse
from bs4 import BeautifulSoup as Soup
from design43 import BLOG, DIARY, header, current_photos
from records_ui import build_observation_records
HERE=P(__file__).parent
root=P('fresh')
preview=P('preview')
preview.mkdir(exist_ok=True)
for folder in ['assets','lightgallery']:shutil.copytree(root/folder,preview/folder,dirs_exist_ok=True)
shutil.copytree('photos',preview/'photos',dirs_exist_ok=True)
for f in [HERE/'sandbox.js',HERE/'local.css',P('imagesloaded.js')]:shutil.copyfile(f,preview/'assets'/f.name)
for file in ('gallery.js','research-comments.js'):
 path=preview/'assets'/file
 path.write_text(path.read_text().replace('lg_favorites','preview43_favorites').replace('kinoko-research-comments-v1','preview43-comments'))
policy="""<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'self' 'unsafe-inline' file:; style-src 'self' file: 'unsafe-inline'; img-src 'self' file: data: blob:; font-src 'self' file: data:; connect-src 'none'; frame-src 'none'; form-action 'none'; base-uri 'none'"><meta name="robots" content="noindex,nofollow"><link rel="stylesheet" href="assets/local.css"><script src="assets/sandbox.js"></script>"""
data=json.loads((root/'portal-data.json').read_text())
photos=current_photos(root,data)
records=build_observation_records(data)
posts={o['article']['url']:o['article']['article_id'].split('-')[-1] for o in data['observations']}
def picture(s):
 return re.sub(r'https://cdn-ak\.f\.st-hatena\.com/images/fotolife/e/exsudoporus_ruber/\d+/(\d+)\.jpg(?:\?width=\d+)?',r'photos/\1.webp',s)
def save(name,s):
 s=picture(s).replace('<head>','<head>'+policy,1)
 s=re.sub('https://cdn.jsdelivr.net/npm/lightgallery@2.8.3/(?:css/|plugins/[^/]+/)?','lightgallery/',s)
 s=s.replace('https://unpkg.com/imagesloaded@5/imagesloaded.pkgd.min.js','assets/imagesloaded.js')
 s=re.sub('<script src="https://s.hatena.ne.jp/[^"]+" defer></script>', '', s)
 s=s.replace('href="'+DIARY+'"','href="diary.html"')
 s=re.sub(r'href="https://exsudoporus-ruber.hatenablog.jp/entry/[^"]+"',lambda m:'href="post-'+posts[m[0][6:-1]]+'.html"' if m[0][6:-1] in posts else m[0],s)
 s=re.sub(r'(<a class="record-stars-total [^"]+" href=")post-(\d+).html"',lambda m:m[1]+urls[m[2]]+'"',s)
 if name=='research.html':
  s=s.replace('<section class="research-hub"', '<p class="preview-only">コメントは模擬操作です。外部には送信されません。</p><section class="research-hub"')
 (preview/name).write_text(s)
urls={v:k for k,v in posts.items()}
for f in root.glob('*.html'):save(f.name,f.read_text())
print('pages',flush=True)
esc=html.escape
months=sorted({d['datetime'][:7] for f in P().glob('archive*.html') for d in Soup(f.read_text(),'lxml').select('.archive-entry time')},reverse=True)
aside='<aside class="local-aside"><h3>月別アーカイブ</h3>'+''.join(f'<a href="diary.html?month={m}">{m[:4]}年{int(m[5:])}月</a>'for m in months)+'</aside>'
def page(t,content):
 return f'''<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(t)}</title><link rel="stylesheet" href="assets/forest.css"><script src="assets/forest.js" defer></script></head><body class="k43"><main id="gallery-content-root">{header(photos['cover'],'diary')}<div class="local-wrap">{content}{aside}</div></main></body></html>'''
if '--pages' in sys.argv:sys.exit()
popular=[posts[a['href']] for f in sorted(P().glob('popular*.html')) for a in Soup(f.read_text(),'lxml').select('.archive-entry .entry-title-link')]
assert len(set(popular))==len(records)
journal=[]
newest=[a['href'] for f in sorted(P().glob('archive*.html')) for a in Soup(f.read_text(),'lxml').select('.archive-entry .entry-title-link')]
assert set(newest)=={r['url'] for r in records} and len(newest)==len(records)
records.sort(key=lambda r:newest.index(r['url']))
byurl={r['url']:i for i,r in enumerate(records)}
for url,key in posts.items():
 raw=(P('articles')/(key+'.html')).read_text()
 dom=Soup(raw,'lxml')
 assert dom.select_one('link[rel=canonical]')['href']==url
 article=dom.select_one('.entry-content')
 original=article.get_text()
 order=[img['src'] for img in article.select('img')]
 for node in article.select('*'):
  assert node.name in ['img','br','a','span','p','strong','em','h2','h3','h4','div','b','i','u','s','small','ul','ol','li','blockquote','hr','del','sub','sup','table','tbody','tr','td','th','pre','code'],node.name
  node.attrs={k:v for k,v in node.attrs.items() if k in ('id','class','alt','width','height','title','href','src','loading')}
  if node.has_attr('href'):assert not node['href'].lower().strip().startswith('javascript:')
  if node.name=='img':
   node['loading']='lazy'
   assert (preview/picture(node['src'])).is_file(),node['src']
 assert article.get_text()==original and [img['src'] for img in article.select('img')]==order
 i=byurl.get(url)
 t=dom.select_one('.entry-title-link').get_text(strip=True)
 day=dom.select_one('.entry-date time').get_text(strip=True)
 assert re.fullmatch(r'\d{4}-\d{2}-\d{2}',day),day
 tags=[a.get_text(strip=True) for a in dom.select('.entry-categories a')]
 link='<a href="diary.html">← 探索日記</a>'
 if i is not None:
  r=records[i]
  if day!=r['published'][:10]:print('article and portal dates',key,day,r['published'][:10])
  journal.append(dict(id=key,url=url,title=t,tags=tags,text=original,date=day,excerpt=r['excerpt'],img=picture(r['cover_src'])))
  for j,label in [(i-1,'新しい記事'),(i+1,'前の記事')]:
   if 0<=j<len(records):link+=f'<a href="{records[j]["url"]}">{label}</a>'
 taghtml=''.join('<a href="diary.html?category='+__import__('urllib.parse').parse.quote(a)+'">'+esc(a)+'</a>' for a in tags)
 save('post-'+key+'.html',page(t,f'<article><a href="diary.html">← 探索日記</a><h1>{esc(t)}</h1><time>{day}</time><div class="local-tags">{taghtml}</div><a class="local-star" target="_blank" href="{url}#comment">元記事でスター・コメントを見る</a><div class="local-body">{article.decode_contents()}</div><nav class="local-sort">{link}</nav></article>'))
journal.sort(key=lambda a:byurl[a['url']])
(preview/'assets/journal.js').write_text('window.journal='+json.dumps(dict(articles=journal,popular=popular),ensure_ascii=False))
save('diary.html',page('キノコ探索日記','<section id="local-list"></section><script src="assets/journal.js"></script>'))
(preview/'README.txt').write_text('キノコと田舎遊び　C-4.3　未公開確認版\nZIPをすべて展開し、new-top.html を Chrome または Edge で開きます。\n記事一覧は探索日記84件を収録。検索はこの84件が対象です。記事のスター・コメント、出典、自己紹介、日常等は外部の公開先へのリンクです。リンク先では投稿や操作をしないでください。研究室のコメントはローカルの模擬操作で再読み込みで消えます。お気に入りは本番と別の保存名です。ブラウザーのファイル保存制限で別ページに引き継げない場合があります。\n写真は配布用に縮小・メタデータ削除したWebPです。無断転載・再配布不可。\n',encoding='utf-8-sig')
print('posts',len(posts),len(journal))
