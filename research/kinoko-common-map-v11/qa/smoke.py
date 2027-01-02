import time
def wait(p,s):
 for _ in range(240):
  if p.evaluate("!!("+s+")"):return
  p.wait_for_timeout(50)
 raise Exception((s,p.locator("#status").inner_text()))
from playwright.sync_api import sync_playwright
from pathlib import Path as P
import os
with sync_playwright() as w:
 b=w.chromium.launch(executable_path=os.environ['CHROMIUM'])
 for folder in ['old',os.getenv('APP','src')]:
  p=b.new_page(offline=True);p.on('pageerror',lambda e:print('ERROR',e));p.on('dialog',lambda d:d.accept());p.goto((P(folder)/'index.html').resolve().as_uri())
  if folder!='old':p.click('#secure')
  wait(p,'M && !lock');p.select_option('#width','2');p.fill('#name','CASE11-REMOVED')
  p.click('#build');wait(p,'active && !lock')
  p.click('#reuse');p.click('#view');p.click('#remove')
  if folder!='old':p.click('#ok')
  wait(p,'!library.length');print(folder,p.evaluate('[library.length,val("name")==="CASE11-REMOVED",!!B]'))
  if folder!='old':
   assert p.evaluate('!B&&!val("name")&&!val("search")');p.click('#wipe');p.wait_for_url('**/locked.html');print('locked',p.locator('canvas,input').count())
  p.close()
 b.close()
