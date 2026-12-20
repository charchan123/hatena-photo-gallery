"""Identical synthetic route in 4.6.1 and 4.6.2, layout/cluster checks."""
from test_preview46 import *
from test_field46 import pin,snap
from test_binding462 import graph_positions
def run(p,tmp,baseline):
    sizes=[]
    for which,root in [('461',baseline),('462',ROOT)]:
        start(root);c=context(p,tmp/which);t=c.pages[0];t.goto(URL);ready(t)
        t.evaluate('clearInterval(timer);begin();advance(120)');pin(t,'ベニテングタケ','合成')
        t.evaluate('advance(450)');pin(t,'シイタケ','合成')
        t.evaluate('advance(1)');pin(t,'タマゴタケ','合成')
        t.evaluate('advance(550)');pin(t,'ヤマドリタケモドキ','合成')
        t.evaluate('advance(300)');tap(t,'heights');t.wait_for_timeout(200)
        sizes.append(t.evaluate('[Math.round(map.getBoundingClientRect().height),Math.round(profileBox.getBoundingClientRect().height),Math.round(graphPins.getBoundingClientRect().height)]'))
        snap(t,'graph-compare-'+which)
        if which=='462':
            vals=graph_positions(t);assert len(vals)==3 and any(v['count']==2 for v in vals),vals
            cluster=t.locator('#graphPins button').filter(has_text='×2');cluster.click()
            check(t,"$('book').open&&$('entries').children.length===4")
            t.locator('#entries button').nth(2).click();check(t,"pinDetail.open&&pinTitle.textContent==='タマゴタケ'")
            tap(t,'pinDetail [data-close]');tap(t,'book [data-close]');tap(t,'graphClose');check(t,"sheet.dataset.level==='1'")
        assert not errors and not external,(errors,external)
        c.close();stop()
    assert sizes[1][0]>sizes[0][0] and sizes[1][1]<sizes[0][1],sizes
    report(f'identical synthetic route 390×844: [map height, chart+marker area, marker layer] 4.6.1={sizes[0]}, 4.6.2={sizes[1]}; exact plot centres and clustered list detail')
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--baseline',type=pathlib.Path,required=True);args=a.parse_args()
    try:
        with tempfile.TemporaryDirectory() as d,sync_playwright() as p:run(p,pathlib.Path(d),args.baseline.resolve())
    finally:stop()
