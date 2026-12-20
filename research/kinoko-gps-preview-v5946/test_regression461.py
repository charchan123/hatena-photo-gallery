"""Reuse the 4.6 field and GPS tests without requiring a 4.5.1 baseline."""
from test_field46 import *

def run(p,tmp):
 start();c=context(p,tmp/'new');t=c.pages[0];t.goto(URL);ready(t);terrain(t);stop();c.set_offline(True)
 snap(t,'01-ready')
 t.click('#toggle');t.click('#sim');a=t.evaluate('elapsed');t.wait_for_timeout(300);check(t,"phase==='running'&&elapsed>"+str(a));tap(t,'drawer [data-close]');reset(t)
 route_demo(t);field(t);live_test(t)
 assert not errors and not external,(errors,external)
 c.close()
if __name__=='__main__':
 try:
  with tempfile.TemporaryDirectory() as d,sync_playwright() as p:run(p,pathlib.Path(d))
 finally:stop()
