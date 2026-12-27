"""Build only from reviewed synthetic evidence and a fresh, separately signed application."""
import base64, csv, os, subprocess, zipfile, json, hashlib, re, shutil
from html import escape
from pathlib import Path as P
import markdown
from playwright.sync_api import sync_playwright

sha=os.environ["SUBJECT"]
assert re.fullmatch("[a-f0-9]{40}",sha)
lab=P("lab3")
dst=P("build/delivery3")
dst.mkdir()
def digest(b):return hashlib.sha256(b).hexdigest()
def run(*args):return subprocess.check_output(args,text=True).strip()
apk=dst/"kinoko-lab03.apk"
shutil.copyfile("build/"+apk.name,apk)
signer=run(os.environ["BUILD_TOOLS"]+"/apksigner","verify","--print-certs",str(apk))
cert=re.search(r"certificate SHA-256 digest: ([a-f0-9]{64})",signer)[1]
with zipfile.ZipFile(apk) as z:
    dex=digest(z.read("classes.dex"))
    print("classes.dex",dex)
    assert dex=="49a2e8cf6729c4a57ff1e68c21c26d8508014d62792b3b8d145a5b789963813e"
    assert z.testzip() is None
screens=P("build/lab3/screens")
def picture(name,caption):
    data=base64.b64encode((screens/name).read_bytes()).decode()
    return f'<figure><img src="data:image/png;base64,{data}" alt="{caption}"><figcaption>{caption}</figcaption></figure>'
def render(name):
    content=(lab/(name+".md")).read_text()
    source="\n".join(content.splitlines()[1:])
    html=markdown.markdown(source,extensions=["tables","sane_lists"])
    return html.replace("<table>",'<div tabindex="0" class="table"><table>').replace("</table>","</table></div>").replace("<h2>","<h3>").replace("</h2>","</h3>")
def detail(key,label):
    return f'<details><summary>{label}</summary><div class="more">{render(key)}</div></details>'
def table(cols,data):
    out='<div class="table" tabindex="0"><table class="nums"><tr>'+''.join('<th>'+x+'</th>' for x in cols.split())+'</tr>'
    for row in data:
        out+='<tr>'+''.join('<td>'+escape(str(c))+'</td>' for c in row)+'</tr>'
    return out+'</table></div>'
rows=list(csv.DictReader((lab/"windows.csv").open()))
html="""<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="referrer" content="no-referrer"><meta http-equiv="Content-Security-Policy" content="default-src 'none';img-src data:;style-src 'unsafe-inline'">
<title>キノコ探索ナビ｜Android 自動検証 第3次報告</title>
<style>
*{box-sizing:border-box}body{background:#f5f6ef;color:#18312b;font:16px/1.8 system-ui,"Noto Sans JP",sans-serif;overflow-wrap:anywhere;margin:0}main,nav>div,header>div{width:min(92%,1050px);margin:auto;position:relative}header{padding:48px 0 42px;background:#123e35;color:white;position:relative;overflow:hidden}header svg{position:absolute;right:-155px;top:-130px;width:710px;opacity:.35}header p{max-width:720px;color:#deeee6;margin-bottom:0}small{font-weight:650;letter-spacing:.11em}header small{color:#b5eabc}h1{font-size:clamp(23px,6.9vw,46px);line-height:1.37;margin:16px 0}nav{background:white;border-bottom:1px solid #dbe5dd}nav>div{display:flex;gap:4px 21px;flex-wrap:wrap;padding:9px 0}nav a{font-weight:650;text-decoration:none;font-size:14px}a,b{color:#096247}h2{margin-top:46px;line-height:1.5;font-size:clamp(21px,3vw,28px)}h2 i{display:block;font:600 13px/2.3 system-ui;letter-spacing:.11em;color:#567160}h3{font-size:19px;line-height:1.5;margin:26px 0 10px}p{margin:10px 0 16px}li{margin-bottom:10px}ul,ol{padding-left:1.5em}.panel,figure,details{background:white;padding:20px;border:1px solid #dae2d6;border-radius:15px;margin:14px 0}.metrics{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-top:12px}.metrics p,figcaption,.note{font-size:14px;color:#48615a}.metrics p{margin:0}.key{font-size:clamp(30px,4.1vw,43px);color:#14664d;font-weight:750;line-height:1.4;letter-spacing:-.025em}.table{background:white;overflow:auto;border-radius:12px;border:1px solid #dce4d8;margin:14px 0}table{width:100%;border-collapse:collapse;font-size:15px;line-height:1.55;font-variant-numeric:tabular-nums}td,th{text-align:left;border-bottom:1px solid #e8ece6;padding:11px 13px;vertical-align:top;min-width:115px}th{background:#e0eade;color:#254f42;font-size:13px}td:first-child{background:white;font-weight:650}td:last-child{min-width:155px}td:first-child{min-width:105px}.nums td,.nums th{min-width:0;white-space:nowrap}.nums td:first-child,.nums th:first-child{position:sticky;left:0}tr:last-child td{border-bottom:0}details{padding:0;overflow:hidden}summary{color:#144c3c;font-weight:700;cursor:pointer;padding:15px 18px}.more{padding:0 18px 10px;font-size:15px}.call{background:#fff1d6;border-left:4px solid #c37a33;border-radius:0 10px 10px 0;padding:15px 20px}.shots{display:grid;grid-template-columns:1fr 2fr;gap:16px;align-items:start}figure{padding:12px;margin:0}img{display:block;width:100%;height:auto;border-radius:9px}figcaption{margin:8px 0}.bars{display:grid;grid-template-columns:74px 1fr 60px;align-items:center;gap:9px;font-size:14px}.bars div{background:#e8eee7;height:15px;border-radius:4px;overflow:hidden}.bars span{display:block;background:#998862;height:100%}code{font-size:13px}footer{margin:36px 0;border-top:1px solid #ccd8cf;padding:20px 0}
@media(max-width:680px){header{padding:30px 0}header svg{opacity:.16}table{font-size:14px}.metrics,.shots{display:block}.metrics .panel{display:grid;grid-template-columns:1fr 1fr;align-items:center;gap:0 10px}.metrics p{grid-row:1/3;grid-column:2}.key{font-size:28px}.panel{padding:14px}th,td{padding:10px 8px}h2{margin-top:34px}nav>div{display:grid;grid-template-columns:repeat(3,1fr);gap:4px 7px;text-align:center}.more{padding:0 13px 10px}figure{margin:16px 0}.shots>figure img{max-width:310px;margin:auto}}
</style><header><svg viewBox="0 0 650 450" stroke="#83c899" fill="none" aria-hidden="true">"""
for n in range(16):
    html+=f'<path transform="translate({n*7} {n*8})" d="M90 398C14 300 134 261 114 190S226 88 326 122S445 19 545 48S611 144 580 230S497 294 455 386S181 496 90 398Z"/>'
runs=sorted([json.loads(p.read_text()) for p in lab.glob("run-*.json")],key=lambda r:r["job"])
ok=[r for r in rows if r["windowVerdict"]=="pass" and r["api"]=="37"]
longest=max(ok,key=lambda r:int(r['minutes']))
milestones=[e for r in runs for e in r['events'] if e['kind']=='intermediate' and e['ok']]
m=int(longest["minutes"])
duration=f"{m//60}時間" if m%60==0 else f"{m}分"
if (lab/"kit-request").read_text().startswith("kit final"):
    assert len(rows)==len(ok)==8 and m==300 and len(milestones)==1
    assert longest["job"]=="160730918861" and longest["window"]=="3600"
    assert longest["restoredPoints"]==longest["web"]=="3601"
    assert all(r["jobConclusion"]=="success" for r in rows)
    assert all(r["status"]=="pass" for r in runs if r["job"] in (160730918861,160689134711,160711406439))
plans={r['job']:r.get('plan','boot') for r in runs}
def name(r):
    return r['minutes']+'分'+({'api':'・通信','regular':'・普段','reconnect':'・再接続'}.get(plans[int(r['job'])],'・消灯'))
def metric(label,n,caption):
    return f'<div class="panel"><small>{label}</small><div class="key">{n}</div><p>{caption}</p></div>'
html+=f"""</svg><div><small>KINOKO　/　ANDROID LAB 03　　2026.12.27</small>
<h1>キノコ探索ナビ<br>撮影中も記録を続けるために</h1>
<p>Pixel 8a・Android 17 と LUMIX G9 PRO II の併用に向けた第3次検証。実際に時間をかけて測った結果と、物理端末に残る確認事項を分けました。</p></div></header>
<nav><div><a href="#time">実時間</a><a href="#radio">通信と撮影</a><a href="#restore">途中復元</a><a href="#screen">地図と履歴</a><a href="#use">使い方</a><a href="#proof">試験台帳</a></div></nav>
<main><div class="metrics">"""
html+=metric("Android 17 仮想端末",duration,"正常終了と認証復元を確認した最長の合成試験")
html+=metric("窓内記録率",longest["percentage"]+"%",f'{longest["window"]} / {longest["target"]} 点。実衛星の受信率は未測定')
html+=metric("人工的な遅延測位","60 / 60","うち57点は受信時に20秒超。OSの自然なバッチ配送は未確認")
html+='</div><div class="call"><strong>実地運用の判定は保留です。</strong> Pixel 8a、実際のSIMやカメラ、衛星測位は使っていません。配布した試験版は実測を保存できません。今回は端末操作は不要です。</div>'
html+='<h2 id="time"><i>01　記録の連続性</i>消灯中に何点残り、何点戻ったか</h2>'
html+=render('RESULTS')
html+='<p class="note">横長の表は左右に動かせます。窓内は計測開始から終了直前までの点数。全点には消灯前や境界の点も含みます。経過はアプリの秒単位の記録です。</p>'
html+=table('試験 経過秒 窓内/予定 率 欠測ms 最大間隔ms 区間 発見 距離m 判定',[[name(r),r['seconds'],r['window']+'/'+r['target'],r['percentage']+'%',r['missing'],r['maxGap'],r['segments'],r['marks'],r['metres'],'合格' if r['windowVerdict']=='pass' else '保留'] for r in rows])
html+=table('試験 保存/失敗 保持/解放 FGS観測 終了超過ms 全点 復元 WebView',[[name(r),r['saved']+'/'+r['failures'],r['requests']+'/'+r['releases'],r['fgsObserved']+'/'+r['samples'],r['overMs'],r['points'],r['restoredPoints'],r['web']] for r in rows])
if milestones:
    for e in milestones:
        ms,n,segments,pins,gap,writes,bad,fgs,mx=e['values']
        html+=f'<div class="panel"><b>5時間試験の途中、3時間時点</b><p>{ms/1000:,.3f}秒で{n:,} / 2,160点、区間{segments}、発見{pins}件、欠測{gap}ms、最大間隔{mx}ms。保存{writes}回、失敗{bad}回、FGS稼働確認。ここでは終了・復元・WakeLock解放を行っていません。独立した3時間終了試験は未実施です。</p></div>'
html+='<h2 id="radio"><i>02　位置情報と無線</i>通信が途切れたとき、撮影と併用するための確認事項</h2>'+render('RADIO')+detail('CAMERA','LUMIXの対応機種・接続方式・写真の時刻照合')+detail('PLATFORM','Android 17の仕様、Pixelの電源管理と既存ロガー')
html+='<h2 id="restore"><i>03　異常終了</i>強制停止で失われたのは直前の2点</h2>'+render('STORAGE')
html+='<h2 id="screen"><i>04　オフライン表示</i>経路と発見、標高を同じ履歴から描く</h2><div class="shots">'+picture("08-phone.png","スマートフォン幅の合成画面")+picture("09-desktop.png","PC幅の表示検査。端末の保護画面を撮影していません。")+'</div>'+detail("BRIDGE","PWAとの距離差、地図の保持と履歴再生")
html+='<h2 id="use"><i>05　今後の使い方</i>Pixel 8aで撮影と記録を確認する</h2>'+render('USAGE')
html+='<h2 id="proof"><i>06　根拠と再現性</i>検証対象とファイルの照合</h2>'+detail("RUNS","GitHub Actions と失敗の記録")+detail("SECURITY","APKの権限・セキュリティ検査・再現手順")
html+=f'<div class="panel">Draft PR <a href="https://github.com/charchan123/hatena-photo-gallery/pull/238">#238</a>　ソース基準<br><code>{sha}</code><p>配布APK SHA-256<br><code>{digest(apk.read_bytes())}</code></p>署名証明書 SHA-256<br><code>{cert}</code><p>classes.dex SHA-256<br><code>{dex}</code></p></div><footer>この報告書は単体で閲覧できます。出典リンクを開くときだけ外部接続が必要です。<a href="#time">結果へ戻る</a></footer></main>'
report=dst/"kinoko-lab03-report.html"
report.write_text(html)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ["CHROMIUM"],args=["--disable-dev-shm-usage"])
    page=b.new_page(offline=True)
    bad=[]
    page.on("pageerror",lambda e:bad.append(str(e)))
    page.route("https://**",lambda r:(bad.append(r.request.url),r.abort())[1])
    page.goto(report.resolve().as_uri())
    for width in [320,390,768,1280]:
        page.set_viewport_size(dict(width=width,height=844))
        page.evaluate("document.querySelectorAll('details').forEach(d=>d.open=true)")
        assert page.evaluate("document.body.scrollWidth<=innerWidth && Array.from(document.images).every(i=>i.complete && i.naturalWidth>0)")
        assert page.evaluate("Array.from(document.querySelectorAll('nav a')).every(a=>document.querySelector(a.hash))")
        assert not bad
        print("PASS report layout",width,"offline")
    b.close()
def allowed(name,data):
    assert not name.startswith("/") and ".." not in P(name).parts
    assert not name.endswith((".pem",".p12",".jks",".keystore",".kmap",".idsig"))
    if not name.endswith((".png",".apk",".zip")):
        assert not re.search(rb"-----BEGIN [A-Z ]*PRIVATE KEY-----|gh[pousr]_[a-zA-Z0-9]{30,}|/workspace\x2fscratch/",data),name
files=run("git","ls-files").splitlines()
parts={n:P(n).read_bytes() for n in files if n.startswith(("app/","lab/","lab3/","tests/")) or n in ["build_apk.py","settings.gradle.kts",".gitignore"]}
parts["README.md"]=("# Android Lab 3\n\n"+sha+"\n\n最初に lab3/RESULTS.md と lab3/SECURITY.md を参照。lab/ と上位資料は過去版を含みます。workflow は参照用のコピーです。試験用秘密鍵とSDKは含みません。\n").encode()
for f in P("../../.github/workflows").glob("kinoko-lab03*.yml"):
    parts["workflow/"+f.name]=f.read_bytes()
assert "workflow/kinoko-lab03.yml" in parts
for n,v in parts.items():allowed(n,v)
parts["CONTENTS.sha256"]="".join(digest(v)+"  "+n+"\n" for n,v in sorted(parts.items())).encode()
src=dst/"kinoko-lab03-source.zip"
with zipfile.ZipFile(src,"w",compression=zipfile.ZIP_DEFLATED) as z:
    for n,v in parts.items():z.writestr(n,v)
with zipfile.ZipFile(src) as z:
    assert not z.testzip() and all(z.read(n)==v for n,v in parts.items())
for f in lab.iterdir():
    if f.suffix in (".md",".json",".txt",".csv"):
        (dst/"lab3").mkdir(exist_ok=True)
        shutil.copyfile(f,dst/"lab3"/f.name)
for f in screens.glob("*.png"):
    (dst/"screens").mkdir(exist_ok=True)
    shutil.copyfile(f,dst/"screens"/f.name)
assert len(list((dst/"screens").glob("*.png")))>=7
(dst/"README.txt").write_text("最初に kinoko-lab03-report.html を開いてください。今回は端末操作不要です。\n試験版の実測は終了で消えます。別署名の旧アプリは削除しないでください。\n生成元コミット "+sha+"\n証明書 SHA-256 "+cert+"\nclasses.dex SHA-256 "+dex+"\n")
entries={f.relative_to(dst).as_posix():f.read_bytes() for f in dst.rglob("*") if f.is_file()}
for k,v in entries.items():allowed(k,v)
manifest=dst/"SHA256SUMS-lab03.txt"
manifest.write_text("".join(digest(v)+"  "+k+"\n" for k,v in sorted(entries.items())))
subprocess.run(["sha256sum","-c",manifest.name],cwd=dst,check=True)
for f in [report,apk,src,manifest]:print("SHA256",digest(f.read_bytes()),f.name)
# Inner manifest covers everything except itself. Outer manifest covers four downloads.
bundle=dst/'kinoko-lab03.zip'
with zipfile.ZipFile(bundle,'w',compression=zipfile.ZIP_DEFLATED) as z:
    for name in sorted([*entries,manifest.name]):z.write(dst/name,name)
manifest.write_text(''.join(digest(f.read_bytes())+"  "+f.name+"\n" for f in [report,bundle,apk,src]))
subprocess.run(['sha256sum','-c',manifest.name],cwd=dst,check=True)
import tempfile
def unpack(f,to,checksum):
    with zipfile.ZipFile(f) as z:
        assert len(z.namelist())==len(set(z.namelist())) and z.testzip() is None
        for n in z.namelist():allowed(n,z.read(n))
        z.extractall(to)
        expected={l[66:]:l[:64] for l in (to/checksum).read_text().splitlines()}
        assert set(expected)==set(z.namelist())-{checksum}
        assert all(digest((to/n).read_bytes())==v for n,v in expected.items())
        print('PASS extract CRC and hashes',f.name,len(expected))
with tempfile.TemporaryDirectory() as temp:
    dest=P(temp)
    unpack(bundle,dest,manifest.name)
    unpack(dest/src.name,dest/'source','CONTENTS.sha256')
    for f in (apk,src,report):assert (dest/f.name).read_bytes()==f.read_bytes()
    subprocess.run(['python3','tests/audit.py',dest/apk.name,os.environ["BUILD_TOOLS"]],check=True)
    subprocess.run([os.environ['BUILD_TOOLS']+'/apksigner','verify','--min-sdk-version','30','--max-sdk-version','37',dest/apk.name],check=True)
    assert all(f.read_bytes()==(dest/'source'/f).read_bytes() for f in P('app/src/main').rglob('*') if f.is_file())
    assert not any(n.endswith('.apk') for n in parts)
    print('PASS extracted delivery APK signature through API 37, application assets and source')
