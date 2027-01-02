from pathlib import Path as P
import json,os,sys,hashlib,base64,random,time,struct
from playwright.sync_api import sync_playwright
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
app=P(os.getenv('APP','src')).resolve()
examples=P(os.getenv('EXAMPLES','../kmwork/unzip/kinoko-map-samples-v1.0'))
legacy=P(os.getenv('LEGACY','../mapkit'))
bases=P(os.getenv('BASES','../kmwork/fixed'))
samples=P(os.getenv('MAPS','maps'));samples.mkdir(exist_ok=True)
pics=P(os.getenv('PICS','pics'));pics.mkdir(exist_ok=True)
secret='qa-common-11-sample'
sha=lambda b:hashlib.sha256(b).hexdigest()
def decrypt(data):
 assert data[:8]==b'KMAPENC1'
 key=hashlib.pbkdf2_hmac('sha256',secret.encode(),data[8:24],600000,32)
 return AESGCM(key).decrypt(data[24:36],data[36:],data[:36])
def wait(p,expr,n=120):
 for _ in range(n*10):
  if p.evaluate('!!('+expr+')'):return
  p.wait_for_timeout(100)
 raise RuntimeError((expr,p.url[-28:],p.locator('body').inner_text()[-230:]))
def watch(p):
 p.on('pageerror',lambda e:events.append(e.name))
 p.on('request',lambda r:events.append(r.url.split(':')[0]) if not r.url.startswith(('file:','blob:','data:')) else None)
 p.on('websocket',lambda w:events.append('socket'))
 p.on('console',lambda m:events.append('console '+m.type) if m.type=='error' else None)
 p.set_default_timeout(20000)
def start(b,folder,secure=True):
 p=b.new_page(viewport={'width':1440,'height':950},offline=True);watch(p)
 p.goto((P(folder)/'index.html').resolve().as_uri())
 if P(folder).resolve()!=P('old').resolve():p.evaluate('start('+str(secure).lower()+')')
 wait(p,'M&&!lock')
 return p
def load(p,path):
 p.evaluate('''()=>{if(!$("fixture")){const f=document.createElement('input');f.type='file';f.id='fixture';f.hidden=true;document.body.append(f)}}''')
 p.set_input_files('#fixture',path)
def snap(p,name):
 p.screenshot(path=pics/(name+'.png'),full_page=True)
events=[]
