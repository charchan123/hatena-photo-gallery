"""Check actual slide timing, mosaic corners, exhibition zoom, and star fallback layout."""
from widths import *
out={}
with sync_playwright() as pw:
 b=browser(pw);p=start(b);p.set_viewport_size(dict(width=1366,height=960))
 p.emulate_media(reduced_motion='no-preference')
 go(p,'ハナイグチ');hero=p.locator('.guide-photo-hero');hero.scroll_into_view_if_needed()
 src=hero.get_attribute('href')
 p.wait_for_function("s=>document.querySelector('.guide-photo-hero').getAttribute('href')!==s",arg=src,timeout=20000)
 p.locator('.guide-play').click();p.mouse.move(0,0);p.evaluate('document.activeElement.blur()')
 src=hero.get_attribute('href');p.wait_for_timeout(8800)
 assert hero.get_attribute('href')==src and p.locator('.guide-play').inner_text().strip()=='再生'
 assert p.evaluate("""()=>{let t=document.querySelector('.guide-thumb-btn.is-active').dataset;return document.querySelector('.guide-photo-card time').textContent===t.label && document.querySelector('.guide-photo-card .capture-region').textContent===t.region}""")
 out['slide']='timed advance, pause, date & region'
 for w in [390,1366]:
  p.set_viewport_size(dict(width=w,height=910))
  go(p,'best-shots-2025')
  p.locator('.k-menu summary').click();e=p.locator('.k-menu nav a').last;e.scroll_into_view_if_needed()
  assert e.evaluate('a=>{let r=a.getBoundingClientRect();return a.contains(document.elementFromPoint(r.left+8,r.top+r.height/2))}')
  p.keyboard.press('Escape');p.locator('.annual-best .best-shot-photo').click()
  p.wait_for_selector('dialog img');p.keyboard.press('Escape')
  p.eval_on_selector_all('.best-shot-photo img','imgs=>Promise.all(imgs.map(i=>{i.loading="eager";return i.decode()}))')
  out['art'+str(w)]=p.eval_on_selector_all('.best-shot-photo img','imgs=>imgs.map(i=>[i.naturalWidth,i.naturalHeight,i.width,i.height,getComputedStyle(i).objectFit])')
  assert all(abs(a/b1-c/d)<.03 or fit=='contain' for a,b1,c,d,fit in out['art'+str(w)])
  go(p,'ハナイグチ.html#gallery-view');p.wait_for_selector('.gallery .mosaic-corner-br');p.wait_for_timeout(400)
  out['corners'+str(w)]=p.evaluate("""()=>{let g=document.querySelector('.detail-mosaic'),s=getComputedStyle(g);return [s.overflow,s.borderRadius,s.gap,getComputedStyle(g.querySelector('.detail-mosaic-column')).gap,[...g.querySelectorAll('a.gallery-item')].every(e=>{const s=getComputedStyle(e);return [['tl','TopLeft'],['tr','TopRight'],['bl','BottomLeft'],['br','BottomRight']].every(([k,name])=>e.classList.contains('mosaic-corner-'+k)||s['border'+name+'Radius']==='0px')})]}""")
  a=out['corners'+str(w)];assert a[0]=='hidden' and a[1]=='9px' and a[2]==a[3] and a[4],a
  go(p,'new-top')
  assert p.locator('.record-stars-native').count()==3
  if w==1366:
   y=p.eval_on_selector_all('.record-preview-row','aa=>aa.slice(1).map(e=>Math.abs(e.querySelector(".record-preview-thumb").getBoundingClientRect().bottom-e.querySelector(".record-stars").getBoundingClientRect().bottom))')
   assert max(y)<2,y
   out['fallbackDelta']=y
  p.locator('.k-doors').scroll_into_view_if_needed();shot(p,'entrances',w)
  go(p,'ベニテングタケ');p.locator('#guide-view .guide-safety').scroll_into_view_if_needed();shot(p,'warning',w)
  go(p,'research');p.locator('.k-more').first.click();p.wait_for_selector('.comment-form')
  p.locator('.comment-form').first.scroll_into_view_if_needed();shot(p,'comment',w)
  p.locator('.k-expanded .research-photo').first.click();p.wait_for_selector('dialog img')
 b.close()
assert not errors and not external,(errors,external)
P('motion.json').write_text(json.dumps(out,ensure_ascii=False,indent=1));print(out)
