import time
def wait(page,expr,timeout=40000):
 end=time.monotonic()+timeout/1000
 while time.monotonic()<end:
  try:
   if page.evaluate(expr):return
  except Exception as e:
   if 'destroyed' not in str(e) and 'context' not in str(e):raise
  page.wait_for_timeout(75)
 raise RuntimeError(expr+' '+page.locator('body').inner_text()[:180]+' '+page.locator('#vaultMsg').first.inner_text(timeout=400) if page.locator('#vaultMsg').count() else expr)
"""Offline integration, fault injection and measurement. No user credentials or private samples."""
from pathlib import Path
import json,os,secrets,tempfile,shutil,time
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parent
shots=Path(os.getenv('SHOTS','screens'));shots.mkdir(exist_ok=True)
pw,new,wrong=[secrets.token_urlsafe(24) for _ in range(3)]
errors=[];requests=[]
def ok(s):print('PASS',s,flush=True)
def setup(c,n='index.html',r=root):
 p=c.new_page();p.set_default_timeout(35000);p.on('pageerror',lambda e:errors.append(str(e)))
 p.on('console',lambda e: errors.append(e.text) if e.type=='error' else None)
 p.on('dialog',lambda d:d.accept());p.goto((r/n).as_uri());return p
def v(p,n):p.click('[data-vault="'+n+'"]')
def btn(p,n,k=None):p.locator('[data-act="'+n+'"]'+('' if k==None else '[data-arg="'+str(k)+'"]')).first.click()
def shot(p,name):p.wait_for_timeout(110);p.screenshot(path=str(shots/(name+'.png')))
def saved(p):wait(p,"document.querySelector('#vbar strong')?.textContent.includes('保存済み')")
def rejected(p):wait(p,"document.querySelector('#vaultMsg')?.textContent.includes('処理できません')")
def login(p,secret,initial=False,legacy=False,fail=False):
 if not legacy:p.click('#switchMode')
 p.fill('#vp',secret)
 if initial:p.fill('#vp2',secret)
 v(p,'init' if initial else 'unlock')
 if fail:rejected(p);return
 saved(p)
def ticks():return round(time.perf_counter()*1000)
def restore(p,f,secret,fail=False):
 p.set_input_files('#vfile',str(f));p.fill('#backPass',secret);v(p,'restore')
 if fail:rejected(p)
 else:
  v(p,'confirmCopy');wait(p,"/復元完了|移行完了/.test(document.querySelector('#vpanel h2')?.textContent)")
def lock(p):
 with p.expect_navigation():v(p,'lock')
 p.wait_for_selector('.card')
def context(profile):
 c=w.chromium.launch_persistent_context(str(profile),executable_path=os.environ['CHROMIUM'],args=['--no-sandbox','--disable-background-networking'],viewport={'width':1440,'height':950},offline=True,locale='ja-JP')
 c.on('request',lambda r:requests.append(r.url) if r.url.startswith(('http:','https:','ws:','wss:')) else None);return c
