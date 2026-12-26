"""Recreate the self-contained reading copy. Requires pandoc. Never bundle private data."""
from pathlib import Path
from html import escape
import re, subprocess,sys
lab=Path(__file__).parent
sections=[("RESULTS","結論と試験結果"),("OBSERVATION","OPPOの記録"),("REPLAY","周回と比較実験"),("POWER-LAB","電源・測位の根拠"),("LOGGERS","ロガー実装"),("USAGE","試験版の使い方"),("RUNBOOK","再試験・安全設計"),("HOSTS","PC・AQUOS"),("PROGRESS","再開台帳")]
template="""<!DOCTYPE html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none';style-src 'unsafe-inline';base-uri 'none';form-action 'none'">
<title>探索ナビ ｜ Android 自動検証 01</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f3f5ef;color:#1c302c;font:16px/1.85 system-ui,"Yu Gothic",sans-serif;overflow-wrap:anywhere}main{max-width:980px;margin:auto;padding:0 22px 44px}header{background:#103d37;color:#fff;padding:46px max(22px,calc(50% - 468px)) 34px}header small{font:600 13px monospace;letter-spacing:2px;color:#bbdfc4}header h1{font-size:clamp(27px,4.1vw,40px);line-height:1.34;margin:18px 0}header p{color:#daf1df;max-width:46em;margin:0}nav{display:grid;grid-template-columns:repeat(auto-fit,minmax(185px,1fr));gap:6px;padding:18px 0 10px}nav a{padding:8px 12px;border:1px solid #c9d8ce;border-radius:6px;background:white;text-decoration:none;font-size:14px}a{color:#00675b;text-underline-offset:3px}section{background:white;border:1px solid #dfe7dc;border-radius:12px;padding:clamp(15px,3vw,34px);margin-top:18px;scroll-margin:10px}h2{font-size:clamp(21px,3vw,28px);line-height:1.5;margin:6px 0 18px}h3{font-size:19px;margin:30px 0 8px}section>small{color:#996131;font:bold 13px monospace}li+li{margin-top:12px}li{padding-left:3px}ul,ol{padding-inline-start:21px}.tbl{overflow:auto}table{border-collapse:collapse;min-width:100%;font-size:14px;line-height:1.65}th,td{min-width:92px;text-align:left;padding:10px;vertical-align:top;border:1px solid #d6e3db}thead{background:#174b42;color:white}tbody tr:nth-child(even){background:#f2f7f4}pre{background:#eff4f1;padding:15px;overflow:auto;line-height:1.55;font-size:13px}strong{color:#0a5749}section>a:last-child{display:inline-block;font-size:14px;margin-top:12px}summary{cursor:pointer}code{color:#16473b}details{margin:15px 0}p{margin:14px 0} @media(max-width:500px){main{padding:0 10px 32px}nav{grid-template-columns:1fr 1fr}nav a{padding:8px 5px;font-size:13px}body{font-size:15px}table{min-width:580px}} @media print{nav,section>a:last-child{display:none}section{break-before:page;padding:0;border:none}body{background:#fff;font-size:10pt}.tbl,pre{overflow:visible}pre{white-space:pre-wrap}td,th{min-width:0;font-size:9pt}tr{break-inside:avoid}}
</style>
<header id="start"><small>KINOKO　/　ANDROID LAB　 01</small><h1>消灯中の記録は<br>どこで途切れたか</h1><p>キノコ探索ナビ　自動検証とバックグラウンド測位<br>2026年12月26日　技術試作・未公開</p></header><main>"""
template+='<nav>'+''.join(f'<a href="#s{i}">{i:02}　{label}</a>' for i,(_,label) in enumerate(sections,1))+'</nav>'
for i,(key,label) in enumerate(sections,1):
    content=(lab/(key+'.md')).read_text(encoding='utf-8')
    fragment=subprocess.check_output(['pandoc','--from=gfm','--to=html5','--shift-heading-level-by=1','--wrap=none','--no-highlight'],input=content.encode()).decode()
    fragment=re.sub('<table[^>]*>','<div class="tbl"><table>',fragment).replace('</table>','</table></div>')
    fragment=re.sub(r'<colgroup>.*?</colgroup>','',fragment,flags=re.S)
    template+=f'<section id="s{i}"><small>LAB / {i:02}</small>'+fragment
    if key=="RESULTS":
        for txt in sorted(lab.glob('*.txt')):
            template+='<details><summary>'+escape(txt.name)+'</summary><pre>'+escape(txt.read_text(encoding='utf-8'))+'</pre></details>'
    template+='<a href="#start">目次へ戻る ↑</a></section>'
Path(sys.argv[1]).write_text(template+'</main></html>',encoding='utf-8')
