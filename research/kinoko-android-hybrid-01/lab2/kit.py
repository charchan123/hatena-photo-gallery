"""Build only from reviewed synthetic evidence and a fresh, separately signed application."""
import base64, csv, os, subprocess, zipfile, json, hashlib, re, shutil
from html import escape
from pathlib import Path as P
import markdown
from playwright.sync_api import sync_playwright

sha=os.environ["SUBJECT"]
assert re.fullmatch("[a-f0-9]{40}",sha)
lab=P("lab2")
dst=P("build/kit")
dst.mkdir()
def digest(b):return hashlib.sha256(b).hexdigest()
def run(*args):return subprocess.check_output(args,text=True).strip()
apk=dst/"kinoko-lab02.apk"
shutil.copyfile("build/"+apk.name,apk)
signer=run(os.environ["BUILD_TOOLS"]+"/apksigner","verify","--print-certs",str(apk))
cert=re.search(r"certificate SHA-256 digest: ([a-f0-9]{64})",signer)[1]
with zipfile.ZipFile(apk) as z:
    dex=digest(z.read("classes.dex"))
    print("classes.dex",dex)
    assert dex=="fd6804ee50a6711ea4e4c558e28b311bbfab2d340d1a8d9f89c05b0908cd3d04"
    assert z.testzip() is None
screens=P("build/lab2/screens")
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
def label(r):return ("11" if r["api"]=="30" else "16")+" · "+r["minutes"]+"分"
passing={int(r["minutes"]) for r in rows if r["api"]=="30" and r["windowVerdict"]=="pass"} & {int(r["minutes"]) for r in rows if r["api"]=="36" and r["windowVerdict"]=="pass"}
assert {5,10,30}<=passing
duration=str(max(passing))+" 分" if max(passing)<60 else str(max(passing)//60)+" 時間"
html="""<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="referrer" content="no-referrer"><meta http-equiv="Content-Security-Policy" content="default-src 'none';img-src data:;style-src 'unsafe-inline'">
<title>キノコ探索ナビ｜Android 自動検証 第2次報告</title>
<style>
*{box-sizing:border-box}body{background:#f5f6ef;color:#18312b;font:16px/1.8 system-ui,"Noto Sans JP",sans-serif;overflow-wrap:anywhere;margin:0}main,nav>div,header>div{width:min(92%,1050px);margin:auto;position:relative}header{padding:48px 0 42px;background:#123e35;color:white;position:relative;overflow:hidden}header svg{position:absolute;right:-155px;top:-130px;width:710px;opacity:.35}header p{max-width:720px;color:#deeee6;margin-bottom:0}small{font-weight:650;letter-spacing:.11em}header small{color:#b5eabc}h1{font-size:clamp(23px,6.9vw,46px);line-height:1.37;margin:16px 0}nav{background:white;border-bottom:1px solid #dbe5dd}nav>div{display:flex;gap:4px 21px;flex-wrap:wrap;padding:9px 0}nav a{font-weight:650;text-decoration:none;font-size:14px}a,b{color:#096247}h2{margin-top:46px;line-height:1.5;font-size:clamp(21px,3vw,28px)}h2 i{display:block;font:600 13px/2.3 system-ui;letter-spacing:.11em;color:#567160}h3{font-size:19px;line-height:1.5;margin:26px 0 10px}p{margin:10px 0 16px}li{margin-bottom:10px}ul,ol{padding-left:1.5em}.panel,figure,details{background:white;padding:20px;border:1px solid #dae2d6;border-radius:15px;margin:14px 0}.metrics{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-top:12px}.metrics p,figcaption,.note{font-size:14px;color:#48615a}.metrics p{margin:0}.key{font-size:clamp(30px,4.1vw,43px);color:#14664d;font-weight:750;line-height:1.4;letter-spacing:-.025em}.table{background:white;overflow:auto;border-radius:12px;border:1px solid #dce4d8;margin:14px 0}table{width:100%;border-collapse:collapse;font-size:15px;line-height:1.55;font-variant-numeric:tabular-nums}td,th{text-align:left;border-bottom:1px solid #e8ece6;padding:11px 13px;vertical-align:top;min-width:115px}th{background:#e0eade;color:#254f42;font-size:13px}td:first-child{background:white;font-weight:650}td:last-child{min-width:155px}td:first-child{min-width:105px}.nums td,.nums th{min-width:0;white-space:nowrap}.nums td:first-child,.nums th:first-child{position:sticky;left:0}tr:last-child td{border-bottom:0}details{padding:0;overflow:hidden}summary{color:#144c3c;font-weight:700;cursor:pointer;padding:15px 18px}.more{padding:0 18px 10px;font-size:15px}.call{background:#fff1d6;border-left:4px solid #c37a33;border-radius:0 10px 10px 0;padding:15px 20px}.shots{display:grid;grid-template-columns:1fr 2fr;gap:16px;align-items:start}figure{padding:12px;margin:0}img{display:block;width:100%;height:auto;border-radius:9px}figcaption{margin:8px 0}.bars{display:grid;grid-template-columns:74px 1fr 60px;align-items:center;gap:9px;font-size:14px}.bars div{background:#e8eee7;height:15px;border-radius:4px;overflow:hidden}.bars span{display:block;background:#998862;height:100%}code{font-size:13px}footer{margin:36px 0;border-top:1px solid #ccd8cf;padding:20px 0}
@media(max-width:680px){header{padding:30px 0}header svg{opacity:.16}table{font-size:14px}.metrics,.shots{display:block}.metrics .panel{display:grid;grid-template-columns:1fr 1fr;align-items:center;gap:0 10px}.metrics p{grid-row:1/3;grid-column:2}.key{font-size:28px}.panel{padding:14px}th,td{padding:10px 8px}h2{margin-top:34px}nav>div{display:grid;grid-template-columns:repeat(3,1fr);gap:4px 7px;text-align:center}.more{padding:0 13px 10px}figure{margin:16px 0}.shots>figure img{max-width:310px;margin:auto}}
</style><header><svg viewBox="0 0 650 450" stroke="#83c899" fill="none" aria-hidden="true">"""
for n in range(16):
    html+=f'<path transform="translate({n*7} {n*8})" d="M90 398C14 300 134 261 114 190S226 88 326 122S445 19 545 48S611 144 580 230S497 294 455 386S181 496 90 398Z"/>'
html+=f"""</svg><div><small>KINOKO　 /　 ANDROID LAB 02　　2026.12.26</small><h1>キノコ探索ナビ<br>消灯中の記録と復元結果</h1><p>Android 11・16の仮想端末で、遅れて届く測位、連続消灯、探索中の突然停止を調べました。すべて架空の入力です。</p></div></header>
<nav><div><a href="#fix">遅延測位</a><a href="#time">実時間試験</a><a href="#restore">途中復元</a><a href="#power">電源制御</a><a href="#use">使い方</a><a href="#proof">実行記録</a></div></nav><main>
<div class="metrics"><div class="panel"><small>標準位置API</small><div class="key">360 / 360</div><p>30分の試験で両OSとも約595秒の遅着にも対応。</p></div><div class="panel"><small>連続消灯</small><div class="key">{duration}</div><p>両OSとも3,600点を記録し、欠測0。</p></div><div class="panel"><small>強制停止時の損失</small><div class="key">2 点</div><p>修正版で約10秒分。発見は2件とも復元。</p></div></div>
<h2 id="fix"><i>01　／　ANDROID LAB</i>遅い測位を履歴に残し、現在地は新しい点だけにする</h2><p>これまでのアプリでは、届くまでに20秒を超えた点が経路からも消えていました。今回のアプリは測位時刻の順に並べ、遅着で空白が埋まれば距離と区間を計算し直します。発見ピンは元の測位点に残ります。</p>
<div class="panel"><b>180秒分をまとめて渡した比較　／　JVM</b><div class="bars">Lab 1<div><span style="width:13.89%"></span></div><b>5/36点</b>前回案<div><span style="width:69.44%"></span></div><b>25/36点</b>Lab 2<div><span style="width:100%;background:#207c60"></span></div><b>36/36点</b></div><p class="note">前回案は120秒まで受け入れる試算。今回は一時停止・終了までの同じ購読区間で履歴を受け付けます。</p></div>"""
html+=table("人工入力 Lab1 Lab2 確認内容",[
    ["通常12点",12,12,"距離66mで一致"],["60秒分",5,12,"欠測なし"],["180秒分",5,36,"距離210m"],["600秒分","—",120,"距離714m"],["古い3点のみ",0,3,"現在地非表示、発見不可"]])
html+='<h3>標準位置情報APIを通した試験</h3><p>消灯中に、5秒刻みの測位時刻を付けた60点をAndroidのテストプロバイダーへ個別送信しました。両OSで受信60点、採用60点、1区間、354m。最大遅延はAndroid 11で297.334秒、16で297.335秒でした。古い間は現在地を出さず、最後に新しい測位へ復帰しました。</p>'
html+=render("MIXED")
html+='<p class="call">受け取れた点だけを使います。衛星が測位できなかった区間や、プロセス停止で届かなかった点は補えません。OS自発の一括配送、物理GNSS、ColorOSでの連続動作は未確認です。</p>'
html+=detail("DESIGN","アプリの処理と、既存ロガー4本の調査")
html+='<h2 id="time"><i>02　／　ANDROID LAB</i>消灯したままの実時間試験</h2><p>連続消灯を観測した瞬間を含み、終了予定時刻を含まない窓で数えました。5秒に1点が目標です。標準の電池最適化除外あり、強制Dozeを解除した条件です。</p>'
html+=render('ENDURANCE')
html+=table('Android・時間 窓内／予定 率 欠測ms 区間 発見 判定',[
    [label(r),r["window"]+" / "+r["target"],r["percentage"]+"%",r["missing"],r["segments"],r["restoredMarks"],"合格" if r["windowVerdict"]=="pass" else "要確認"] for r in rows])
html+='<p class="note">表は横にスクロールできます。全体の秒数と点数には消灯待ちを含みます。3時間の途中経過は上の表に分けました。開始・終了・照合時刻はZIP内の lab2/windows.csv にUTCで記録しました。</p>'
html+=table('OS・時間 全体秒 全点 距離m 最大間隔ms 保存成功／失敗 保持／解放 復元／Web 終了超過ms',[
    [label(r),r["seconds"],r["points"],r["metres"],r["maxGap"],r["saved"]+" / "+r["failures"],r["requests"]+" / "+r["releases"],r["restoredPoints"]+" / "+r["web"],r["overMs"]] for r in rows])
html+=table('OS・時間 FGS標本 更新遅延最大ms 有効／無効通知 CPUms PSS(KiB) Doze観測',[
    [label(r),r['fgsObserved']+" / "+r['samples'],r['lateMs'],r['enable']+" / "+r['disable'] if r['api']=="36" else "非対応",r['cpuMs'],r['pssKiB'],"あり" if r["idle"]=="True" else "なし"] for r in rows])
html+='<p class="note">FGSは終了間際を除いた定期標本です。CPUは累積使用時間、PSSは終了時のメモリ標本です。物理端末の電力や熱を示す指標には使えません。</p><h3>別枠の加速試験</h3><p>JVMで処理待ちを変えた5時間相当の試験は3600/3600点。待機を含む全体では3601点、17周、19,109mでした。休止を模擬した場合は復帰時の1点だけを採用し、前の点と直線で結びません。</p>'
html+='<h2 id="restore"><i>03　／　ANDROID LAB</i>中断の仕方によって、失う範囲が変わる</h2><p>6点・発見2件の時点で停止しました。初回は最新の保存ファイルを壊すと前世代に発見が1件しか残りませんでした。自動検証でも発見直後に保存するよう修正し、両OSで前世代の2件を確認しました。</p>'
html+=table("中断方法 Android11 Android16 復元点数",[["強制停止","10.452秒減","10.008秒減","4/6"],["プロセス終了","10.521秒減","10.021秒減","4/6"],["サービス停止","損失なし","損失なし","6/6"],["再起動","10.125秒減","10.462秒減","4/6"]])
html+='<p>合成データの保存間隔は約15秒です。休止や処理待ちが長いと消失時間も増えます。実GPSはメモリ内だけで、終了後の復元はできません。</p>'
html+=detail("RECOVERY","強制停止、鍵消失、保存中の異常終了の測定条件")
html+='<h2 id="power"><i>04　／　ANDROID LAB</i>OPPOで失った85点をどう考えるか</h2><p>以前の731秒の試験では予定146点に対し、生成61点、受信61点、Web表示との差は0点でした。経過時計とCPU稼働時計の差は約422秒。合成処理が止まった可能性は高いものの、どの制御が原因かは特定できていません。</p>'
html+=render("COMPARISON")+detail("POWER","Android 16の制御条件と原因候補の評価")
html+='<h2 id="use"><i>05　／　ANDROID LAB</i>試験版の画面と使い方</h2><div class="shots">'+picture("08-phone.png","スマートフォン幅　390 × 720")+'<div>'+picture("09-desktop.png","PC幅　1280 × 768")
html+='<p>同じ場所の発見が重なると、地図と標高グラフに件数を表示します。「メニュー」の「発見一覧」で1件ずつ確認できます。</p><p class="note">人工データを使ったWebView部分の表示例です。実機のスクリーンショットやPC版アプリの画面とは異なります。</p></div></div>'
html+='<div class="call">今回は端末の操作不要です。試験版は旧版と別のアプリで、データを引き継ぎません。旧版の削除や上書きは不要です。</div>'
html+=detail("USAGE","自動検証の開始、復元、判定の読み方")
html+=f'<h3>この配布物の署名</h3><p>独立した使い捨て署名です。同じ鍵での更新はできません。</p><p>配布APK SHA-256<br><code>{digest(apk.read_bytes())}</code><br>証明書 SHA-256<br><code>{cert}</code></p>'
html+=detail("SECURITY","保護範囲、初回ビルドとの照合")
html+='<h2 id="proof"><i>06　／　ANDROID LAB</i>実行記録と次の確認</h2>'+render("RESULTS")
html+=detail("RUNS","13件の実行一覧と試験対象のコミット")
html+=detail("RUNBOOK","試験の再実行と中断後の回収方法")
html+=f'<footer><a href="https://github.com/charchan123/hatena-photo-gallery/pull/237">Draft PR #237</a>　・　未マージ　・　2026年12月26日<br><code>納品HEAD　{sha}</code><p class="note">この報告書はオフラインで読めます。リンクを開くと外部サイトに移動します。</p></footer></main></html>'
report=dst/"kinoko-lab02-report.html"
report.write_text(html)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ["CHROMIUM"],args=["--disable-dev-shm-usage"])
    page=b.new_page()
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
parts={n:P(n).read_bytes() for n in files if n.startswith(("app/","lab/","lab2/","tests/")) or n in ["build_apk.py","settings.gradle.kts","SECURITY.md","RECOVERY.md","SIGNING.md",".gitignore"]}
parts["README.md"]=("# Android Lab 2\n\n"+sha+"\n\n最初に lab2/RESULTS.md と lab2/RUNBOOK.md を参照。lab/ と上位資料は過去版を含みます。workflow は参照用のコピーです。試験用秘密鍵とSDKは含みません。\n").encode()
for f in P("../../.github/workflows").glob("kinoko-lab02*.yml"):
    parts["workflow/"+f.name]=f.read_bytes()
assert "workflow/kinoko-lab02.yml" in parts and "workflow/kinoko-lab02-kit.yml" in parts
for n,v in parts.items():allowed(n,v)
parts["CONTENTS.sha256"]="".join(digest(v)+"  "+n+"\n" for n,v in sorted(parts.items())).encode()
src=dst/"kinoko-lab02-source.zip"
with zipfile.ZipFile(src,"w",compression=zipfile.ZIP_DEFLATED) as z:
    for n,v in parts.items():z.writestr(n,v)
with zipfile.ZipFile(src) as z:
    assert not z.testzip() and all(z.read(n)==v for n,v in parts.items())
for f in lab.iterdir():
    if f.suffix in (".md",".json",".txt",".csv"):
        (dst/"lab2").mkdir(exist_ok=True)
        shutil.copyfile(f,dst/"lab2"/f.name)
for f in screens.glob("*.png"):
    (dst/"screens").mkdir(exist_ok=True)
    shutil.copyfile(f,dst/"screens"/f.name)
assert len(list((dst/"screens").glob("*.png")))>=7
(dst/"README.txt").write_text("最初に kinoko-lab02-report.html を開いてください。今回は端末操作不要です。\n試験版の実測は終了で消えます。別署名の旧アプリは削除しないでください。\n納品HEAD "+sha+"\n証明書 SHA-256 "+cert+"\nclasses.dex SHA-256 "+dex+"\n")
entries={f.relative_to(dst).as_posix():f.read_bytes() for f in dst.rglob("*") if f.is_file()}
for k,v in entries.items():allowed(k,v)
manifest=dst/"SHA256SUMS-lab02.txt"
manifest.write_text("".join(digest(v)+"  "+k+"\n" for k,v in sorted(entries.items())))
subprocess.run(["sha256sum","-c",manifest.name],cwd=dst,check=True)
for f in [report,apk,src,manifest]:print("SHA256",digest(f.read_bytes()),f.name)
print("CERT",cert)
