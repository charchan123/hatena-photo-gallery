"""Public fixtures and synthetic overlays only. No live geolocation."""
import os,json,time,tempfile,secrets,hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(os.getenv('APP',Path(__file__).resolve().parents[1])).resolve()
bases=Path(os.environ['BASES']).resolve()
screens=Path(os.environ['SHOTS']);screens.mkdir(exist_ok=True)
legacy=Path(os.environ['LEGACY'])
def ok(m):print('PASS',m,flush=True)
def wait(exp):
 deadline=time.monotonic()+180
 while time.monotonic()<deadline:
  if p.evaluate(exp):return
  p.wait_for_timeout(200)
 raise RuntimeError(exp+' '+p.inner_text('#status')[:100])
def shot(name):
 p.wait_for_timeout(200)
 p.screenshot(path=screens/(name+'.png'),full_page=True)
def file(id,path):
 p.set_input_files('#'+id,path);wait('!lock')
def click(id):p.click('#'+id)
def ui():p.goto((root/'index.html').as_uri());wait('!lock&&M!=null')
def width(w,h):
 p.set_viewport_size(dict(width=w,height=h));p.wait_for_timeout(250)
 assert p.evaluate('document.documentElement.scrollWidth')<=w
def load(name,data):
 file('load',dict(name=name,mimeType='application/octet-stream',buffer=data))
with tempfile.TemporaryDirectory() as tmp,sync_playwright() as w:
 b=w.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox','--disable-background-timer-throttling','--disable-renderer-backgrounding'])
 c=b.new_context(offline=True,accept_downloads=True,viewport={'width':1440,'height':945},service_workers='block')
 net=[];errors=[];logs=[]
 c.on('request',lambda r:net.append(r.url[:8]) if not r.url.startswith(('data:','file:','blob:')) else None)
 def page():
  a=c.new_page();a.on('pageerror',lambda e:errors.append(str(e)[:150]));a.on('console',lambda s:logs.append(s.type))
  a.on('dialog',lambda d:d.accept("地図B") if d.type=='prompt' else d.accept());return a
 p=page();ui();E=p.evaluate
 assert E('P.count>0 && M.names.length===1048');shot('01-start')
 for i,j in [(1280,720),(1920,1080),(980,725),(390,844)]:
  width(i,j);shot('size-'+str(i))
 width(1440,945);ok('体験版起動・PC3幅と狭幅・日本語')
 p.fill('#search','本栖');assert p.locator('#matches button').count()>0;shot('02-search');p.locator('#matches button').first.click()
 assert E('B[0]>138&&B[2]<139')
 click('rect');r=p.locator('#map').bounding_box()
 p.mouse.move(r['x']+r['width']*.42,r['y']+r['height']*.36);p.mouse.down()
 p.mouse.move(r['x']+r['width']*.61,r['y']+r['height']*.54,steps=5);p.mouse.up()
 assert E("P&&P.w!=P.h&&num('width')===0");shot('03-rect')
 p.select_option('#style','relief');click('build');wait('!lock')
 assert E('active&&active.h.common.style==="relief"&&active.grid.length===65536')
 ok('地名検索・矩形・地形重視・地図読戻し')
 click('reuse');assert E('B.every((x,i)=>Math.abs(x-active.B[i])<1e-6)')
 p.select_option('#width','8');p.select_option('#pref','山梨県');p.select_option('#city','本栖湖');p.select_option('#quality',index=2);p.select_option('#style','normal')
 click('build');wait('!lock')
 assert E('library.length===2&&active.h.common.counts.lake>0')
 click('plus');wait('cache.s.z===active.s.max');shot('04-lake')
 p.locator('#map').click();assert '推定' in p.inner_text('#where')
 for mode in range(1,4):
  p.select_option('#mode',index=mode)
  if mode==2:click('follow')
  shot('overlay-'+str(mode))
  click('reset')
 p.select_option('#mode',index=2);width(390,844);shot('05-mobile');width(1440,945)
 assert E('''()=>{for(let a=0;a<50;a++){let x=map.width*a/50,y=map.height*a/50,[i,j]=project(...position(x,y));if(Math.hypot(x-i,y-j)>1e-6)return false}return true}''')
 ok('本栖湖・範囲再利用・写真、円、多角形、経路追従、発生候補の合成表示・50点投影往復')
 click('rename');wait('!lock');assert E('active.h.title==="地図B"')
 E("window.showSaveFilePicker=undefined")
 pw=secrets.token_urlsafe(24)
 p.fill('#pw',pw)
 with p.expect_download(timeout=60000) as d:click('seal')
 path=Path(tmp)/'file.kmenc';d.value.save_as(path);wait('!lock')
 cipher=path.read_bytes();assert cipher[:8]==b'KMAPENC1' and '地図B'.encode() not in cipher and b'KNMAP42' not in cipher
 digest=E('active.hash')
 with p.expect_download() as d:click('plain')
 src=Path(tmp)/'file.kmap';d.value.save_as(src);wait('!lock')
 assert hashlib.sha256(src.read_bytes()).hexdigest()==digest
 click('remove');assert E('library.length===1') and src.exists()
 ok('名称変更・暗号文と平文の別出力・一覧解除・元ファイル非破壊')
 p.reload();wait('!lock');assert E('library.length===0')
 p.evaluate('window.showSaveFilePicker=undefined');click('view')
 for i in [0,1,2]:
  p.fill('#pw',pw if i else secrets.token_urlsafe(20))
  if i==1:load('damaged.kmenc',cipher[:-1]+bytes([cipher[-1]^1]))
  else:file('load',path)
  if i!=2:assert E('!active')
 assert E('active.hash')==digest and p.input_value('#pw')==''
 file('load',src);assert E('library.length===1')
 ok('再起動・誤パスワード/改変拒否・復号一致・重複防止')
 raw=src.read_bytes();n=int.from_bytes(raw[8:12],'little')
 h=json.loads(raw[12:12+n]);h['common']['version']=2
 def mutate(h):
  t=json.dumps(h).encode();return raw[:8]+len(t).to_bytes(4,'little')+t+raw[12+n:]
 bad=[mutate(h),raw[:18],raw[:-1],raw[:-1]+bytes([raw[-1]^1]),b'PK\x03\x04../../outside'+b'x'*70,b'KNMAP42\n\xff\xff\xff\xff'+raw[:30],b'<svg onload=alert(1)></svg>']
 h['tiles'][0]['offset']=5;bad.append(mutate(h))
 for data in bad:
  load('wrong.kmap',data);assert E('active.hash')==digest and p.locator('#status.error').count()
 ok('壊れた索引・版・長さ・タイル・ZIP風・SVG等8例を拒否し現行地図を保護')
 E("window.showSaveFilePicker=async()=>({getFile:async()=>new Blob([]),createWritable:async()=>({write:async()=>{throw new DOMException('full','QuotaExceededError')},abort:async()=>window.aborted=true})})")
 click('plain');wait('!lock');assert E("window.aborted&&active.hash")==digest
 E("window.showSaveFilePicker=async()=>({getFile:async()=>new Blob(['existing']),createWritable:async()=>{window.touched=true}})")
 click('plain');wait('!lock');assert E('!window.touched') and p.locator('#status.error').count()
 ok('容量不足モデル・既存内容の上書き防止')
 for f in sorted(legacy.glob('*.kmap')):
  file('load',f);assert E('active.legacy') and E('active.hash')==hashlib.sha256(f.read_bytes()).hexdigest()
 assert E('library.length===7')
 ok('Ver.1.4の地図6点を検査・切替')
 click('create')
 for a in ['91','-1','']:
  p.fill('#lat',a);assert p.is_disabled('#build')
 assert E('''()=>{let r=0;for(let b of [[NaN,1,0,2],square(138.6,35.4,500),square(140,36,2)]){try{plan(M,b,1)}catch{r++}}return r===3}''')
 file('source',dict(name='corrupt.kbase',mimeType='application/octet-stream',buffer=b'KBASE01\n'+b'0'*84))
 assert E('M.names.length===1048') and p.locator('#status.error').count()
 ok('不正座標・過大範囲・資料不足・壊れた広域更新を拒否')
 file('source',bases/'chubu.kbase');assert E('M.names.length===9143')
 p.select_option('#city','静岡市');p.select_option('#width','32');shot('06-chubu')
 click('build');click('cancel');wait('!lock')
 assert E('library.length===7') and '中断' in p.inner_text('#status')
 p.select_option('#width','4');p.select_option('#style','land');click('build');wait('!lock')
 assert E('active.h.common.style==="land"');shot('07-city')
 click('create');p.select_option('#style','route');p.select_option('#width','2');click('build');wait('!lock');assert E('active.h.common.style==="route"')
 ok('広域交換・32km中断・4km再試行・2km経路重視・森林重視')
 click('guide');shot('08-guide');p.keyboard.press('Escape')
 assert E('localStorage.length===0&&sessionStorage.length===0')
 click('create');p.select_option('#width','32');click('build');p.close()
 p=page();ui();assert p.evaluate('!active && library.length===0')
 click('view');file('load',src);assert p.evaluate('active.hash')==digest
 ok('生成中タブ終了と再起動・既存ファイルの再読込')
 print('net',net,'JS errors',errors,'console types',logs)
 assert not net and not errors and not logs
 ok('オフライン・外部要求0・例外0・ログ0・Web Storage書込なし')
 b.close()
