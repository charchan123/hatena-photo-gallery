"""Check public JSON rendering / explicit URL change; no external navigation."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import os
with sync_playwright() as w:
 b=w.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
 c=b.new_context(offline=True);p=c.new_page();errors=[];net=[]
 p.on('pageerror',lambda e:errors.append(str(e)));p.on('request',lambda r:net.append(r.url) if r.url.startswith('http') else None);p.on('dialog',lambda d:d.accept())
 p.goto((Path(__file__).parent.resolve()/'index.html').as_uri());p.wait_for_selector('.card')
 assert p.evaluate("""async()=>{
 let x=structuredClone(S().snapshot),p=x.photos.find(o=>o.id===sel),old=p.url;
 x.revision='b'.repeat(40);x.capturedAt='2030-01-01T00:00:00Z';
 p.url='https://cdn-ak.f.st-hatena.com/images/fotolife/e/exsudoporus_ruber/20300101/20300101010101.jpg';
 p.thumbKey=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(p.url))),v=>v.toString(16).padStart(2,'0')).join('');
 p.label='<img src=x onerror=alert(1)>';x.articles.find(a=>a.id===p.articles[0].articleId).title='<script>test</script>';
 await approvePublic(x);if(!pending.diff.change.includes(p.id))return false;
 document.querySelector('[data-act=applyDiff]').click();setTab(0);return get(p.id).url!==old && !document.querySelector('[onerror],#right script')&&document.querySelector('#right').textContent.includes('<script>test</script>')
 }""")
 print('PASS changed URL with key + explicit confirmation, escaped labels and titles')
 assert not net and not errors
 b.close()
