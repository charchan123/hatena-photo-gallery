"""Contact book of manually selected, published observations."""
from pathlib import Path as P
from html import escape as esc
from lxml import html
import json,base64
here=P(__file__).parent
choice=json.loads((here/'candidates.json').read_text())
picks=json.loads((here.parents[1]/'design43/picks.json').read_text())
data=json.load(open('base/portal-data.json'))
obs={x['observation_id']:x for x in data['observations']}
best={url for f in P('base').glob('best-shots-????.html') for url in html.fromstring(f.read_text()).xpath('//a[contains(@class,"best-shot-photo")]/@href')}
lab={u:x.xpath('.//h2')[0].text_content().strip() for x in html.fromstring(P('base/research.html').read_text()).xpath('//*[@id="research-open-cases"]//article') for u in x.xpath('.//a[contains(@class,"research-photo")]/@href')}
names=['キノコ図鑑','Best Shot','不明キノコ研究室']
comments=[
['傘を下から見上げると、ひだと柄の色がよく分かります。','苔の中に並ぶ赤褐色の傘が目を引きます。','傘が重なる様子が横長の枠に収まります。','柄から傘の裏まで続くひだを横から見られます。','網目状の傘が小さな枠でも見分けやすい一枚です。','星のように開いた形が中心に残ります。'],
['木漏れ日に透ける傘と、奥の緑が印象的です。','二本の傘が斜めに並び、奥行きが出ます。','暗い落ち葉の上に淡い紫色が浮かびます。','明るい傘と暗い背景の差が、縮小しても残ります。','オレンジ色のひとかたまりが、深緑の中で引き立ちます。','白い傘と緑の草の対比が鮮やかです。'],
['白い柄と傘の裏が見えます。縦の原図との違いも見比べてください。','網目が並ぶ形に目を向けやすい正面の構図です。','重なる二つの傘を横から見比べられます。','傘の下と柄が大きく写っています。','同じ候補名の別カット。こちらは傘の表面が主役です。','黄色い傘と細い柄がまとまって見える一枚です。']]
s="""<!DOCTYPE html><html lang=ja><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1"><title>表紙の写真を選ぶ｜キノコと田舎遊び</title><style>
*{box-sizing:border-box}body{margin:auto;color:#173b2c;font:15px/1.75 system-ui;background:#fafbf8}main{max-width:1040px;margin:auto;padding:20px}h1,h2,h3{font-family:'Yu Mincho',serif;line-height:1.4}h1{font-size:clamp(25px,4vw,38px)}a{color:#19593b;text-underline-offset:4px}section{padding:14px 0 26px;border-top:1px solid #a0b2a6}article{padding:14px 0 20px;border-bottom:1px solid #d7e0d8;break-inside:avoid}h3{font-size:18px}small{background:#1c5139;color:white;padding:4px 8px;font:12px system-ui}nav{display:flex;gap:12px;flex-wrap:wrap;margin:16px 0}details{margin:8px 0}summary{cursor:pointer}code{overflow-wrap:anywhere;font-size:12px}.group{display:grid;gap:8px 28px;grid-template-columns:repeat(2,minmax(0,1fr))}.row{display:grid;grid-template-columns:1.22fr 1fr;gap:12px;align-items:end}img{display:block;width:100%;margin:5px 0}figure{margin:0;color:#516256;font-size:13px}figure img{aspect-ratio:1.23;object-fit:cover}figure+figure img{aspect-ratio:1.48}section:target h2{color:#38794a}label{cursor:pointer}input{accent-color:#19593b;width:18px;height:18px;vertical-align:middle}aside{position:sticky;bottom:0;background:#11271f;color:white;padding:12px;text-align:center;font-size:14px}article:has(:checked) h3{text-decoration:underline;text-underline-offset:5px} @media(max-width:690px){.group{display:block}main{padding:16px}}
</style><main><p>キノコと田舎遊び　／　表紙 C-4.3</p><h1>入口の写真を選ぶ</h1><p>左はPC、右はスマホの切り抜き範囲です。各欄で気に入った番号を選ぶと下に並びます。選択はこの画面だけで、サイトには反映されません。</p><p>公開目録938枚から、図鑑は特徴が分かるもの、展示は選定17作品、研究室は調査中の106枚に絞って各6枚を選びました。研究室の「？」は未確定の候補名です。</p><nav><a href=#guide>キノコ図鑑</a><a href=#best>Best Shot</a><a href=#lab>研究室</a></nav>"""
for j,(key,ids) in enumerate(choice.items()):
 assert ids[0]==picks[key][0]
 s+=f'<section id="{key}"><h2>{names[j]}</h2><div class=group>'
 for i,oid in enumerate(ids):
  o=obs[oid];src=o['src'];a=o['article'];label='ABC'[j]+str(i+1)
  if j==0:assert (P('base')/(o['gallery_name']+'.html')).is_file() and o['gallery_name']!='不明'
  if j==1:assert src in best
  name=esc(lab[src] if j==2 else o['gallery_name'])
  img='data:image/webp;base64,'+base64.b64encode((P('photos')/(P(src).stem+'.webp')).read_bytes()).decode()
  badge='' if i else '<small>仮採用</small>'
  s+=f'''<article><h3><label><input type=radio name="{key}" value="{label}" {'checked' if not i else ''}> {label}　{name}</label> {badge}</h3><div class=row><figure>PC<img alt="{name}" src="{img}"></figure><figure>スマホ<img alt="{name}" src="{img}"></figure></div><p>{comments[j][i]}</p><a href="{esc(a['url'])}">{esc(a['title'])}</a><br><code>{oid}</code><details><summary>写真全体を見る</summary><a href="{src}"><img loading=lazy src="{img}" alt="{name}">公開画像を開く ↗</a></details></article>'''
 s+='</div></section>'
s+='''</main><aside>選んだ写真　<output>A1　B1　C1</output></aside><script>onchange=()=>document.querySelector('output').textContent=[...document.querySelectorAll(':checked')].map(e=>e.value).join('　')</script></html>'''
P('kinoko-design-renewal-photo-candidates.html').write_text(s,encoding='utf8')
