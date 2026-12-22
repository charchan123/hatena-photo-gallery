"""Standalone browser verification. Safe to import in the repository test suite."""

def main():
    import os
    from pathlib import Path
    from playwright.sync_api import sync_playwright
    import sys
    base=Path(sys.argv[1]).resolve()
    logs=[]
    screens=base/'screens'
    screens.mkdir(exist_ok=True)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('CHROME'),args=['--no-sandbox'])
        for w,h in [(390,844),(1280,920),(320,720),(768,1024),(844,390)]:
            a=browser.new_context(viewport=dict(width=w,height=h),offline=True,locale='ja-JP')
            page=a.new_page()
            page.on('pageerror',lambda e:logs.append(str(e)))
            page.on('request',lambda r:logs.append(r.url) if not r.url.startswith('file://') else None)
            page.goto((base/'index.html').as_uri())
            page.set_default_timeout(3000)
            assert page.locator('#plot svg').count()==1,logs
            def check(tag):
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(w,tag)
                if w in [390,1280] and '--verify' not in sys.argv:
                    page.screenshot(path=screens/f'{w}-{tag}.png',full_page=True)
            check('weather')
            page.locator('#range').press('Home')
            assert page.locator('#detail').text_content().startswith('08/20')
            page.locator('#source').select_option('ERA')
            assert 'ERA5' in page.locator('#view').text_content()
            page.locator('#station').select_option('三島')
            assert page.locator('#source').input_value()=='JMA'
            page.locator('#station').select_option('掛川')
            assert '気温データなし' in page.locator('#view').text_content()
            page.locator('#chips button').first.click()
            page.locator('#kind').select_option('アカヤマドリ')
            check('species')
            assert page.locator('[data-d]').count()==8
            page.locator('[data-d]').first.click()
            assert page.locator('#day').input_value()=='2025-06-29'
            page.locator('#tabs button').nth(2).click()
            page.locator('#site').select_option('河口湖')
            assert page.locator('.maps rect').count()==584
            check('land')
            page.locator('#tabs button').nth(3).click()
            check('results')
            if w==390:
                page.evaluate("""() => {tab=0;for(let n of list){st=n;for(let d of keys(P.days[n])){day=d;for(let s of keys(P.days[n][d].data)){src=s;render();if($('plot').innerHTML.match(/NaN|Infinity/))throw Error(d)}}}
                tab=1;for(let v of P.stats){kind=v.key;render();if(document.documentElement.scrollWidth>innerWidth)throw Error(kind)}}""")
            print(w,'OK')
            a.close()
        browser.close()
    assert not logs,logs
    print('No JS errors or non-file requests')

if __name__ == "__main__":
    main()
