"""Generate offline field sheets from the two canonical device checklists."""
from pathlib import Path
from html import escape
p=Path(__file__).resolve().parents[1]
out=p/'build'/'sheets'
out.mkdir(parents=True,exist_ok=True)
for key in ['OPPO','AQUOS']:
    lines=(p/(key+'.md')).read_text().splitlines()
    title=escape(lines[0][2:])
    html=['''<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none';style-src 'unsafe-inline';script-src 'unsafe-inline';form-action 'none';base-uri 'none'">
<title>'''+title+'''</title>
<style>
body{max-width:740px;margin:auto;padding:16px 16px 100px;color:#153e35;background:#f4f6ee;font:16px/1.65 system-ui}h1{font-size:22px}h2{margin:32px 0 10px;font-size:19px;border-left:5px solid #c46b29;padding-left:9px}
article{margin:10px 0;padding:15px;background:white;border-radius:14px}b{color:#ab4819}
input,textarea,select,button{font:inherit;padding:9px;border-radius:9px;border:1px solid #9baea3;max-width:100%;box-sizing:border-box}select{display:block;width:100%;margin-top:10px;color:#234737}input,textarea{width:100%;margin-bottom:9px}
aside{position:sticky;top:0;background:#124d3f;color:white;padding:10px;border-radius:10px;font-size:14px;z-index:2}button{background:#124d3f;color:white;cursor:pointer}
[data-s="成功"]{background:#e2f5e1}[data-s="失敗"]{background:#ffe4d5}[data-s="対象外"]{background:#eee}
@media print{aside{position:static}article{break-inside:avoid}button,#report{display:none}}
</style><h1>'''+title+'''</h1><aside></aside><p>各項目の下で判定を選択。外部送信・自動保存はありません。画面を閉じる前に末尾で結果をコピーしてください。</p>''']
    def field(label):
        html.append('<label>'+label+'<input autocomplete="off"></label>')
    for x in ['OS・アプリ別設定（元の値／試験時／試験後）','標準の除外・背景制限・省電力・Doze','開始時刻・電池 %','終了時刻・電池 %','試験時間・発熱・通知音','保存前と復元後（点・距離・発見・区間）']:field(x)
    for x in ['10分 時間・電池前後・熱／診断文','30分 時間・電池前後・熱／診断文','1時間 時間・電池前後・熱／診断文','再起動・認証復元後の診断文','別アプリ前後／診断文','失敗時の比較設定・変更前と復帰確認']:
        html.append('<label>'+x+'<textarea class="result" rows="4" autocomplete="off"></textarea></label>')
    idx=0
    for line in lines[1:]:
        if line.startswith('## '):html.append('<h2>'+escape(line[3:])+'</h2>')
        elif line.startswith('- '):
            idx+=1
            html.append(f'<article><label><b>{idx:02d}</b> '+escape(line[2:])+'''<select><option>未確認</option><option>成功</option><option>失敗</option><option>対象外</option></select></label></article>''')
        elif line:html.append('<p>'+escape(line.replace('**',''))+'</p>')
    html.append('''<textarea id="memo" rows="5" aria-label="自由コメント・改善要望"></textarea>
<button type="button">結果をまとめて選択</button><p>下の欄を長押しして「すべて選択」→「コピー」。上の内容を変更したら再度ボタンを押します。</p>
<textarea id="report" rows="9" readonly aria-label="報告用テキスト"></textarea>
<script>
const items=[...document.querySelectorAll('select')], aside=document.querySelector('aside');
function count(){
 for(const e of items)e.dataset.s=e.value;
 aside.textContent=['成功','失敗','未確認','対象外'].map(k=>k+' '+items.filter(e=>e.value===k).length).join('　')
}
const banner=document.createElement("p");
aside.after(banner);
function gate(){
 const fail=items.slice(6,9).some(s=>s.value==="失敗");
 const pass=items.slice(6,9).every(s=>s.value==="成功");
 const allow30=pass,allow60=pass&&items[9].value==="成功";
 for(const [i,ok] of [[9,allow30],[10,allow60]]) {
   items[i].disabled=!ok;
   if(!ok)items[i].value="未確認"
 }
 banner.textContent=fail?"10分試験で問題あり。診断を残して中断してください。":allow60?"1時間の試験に進めます。":allow30?"30分試験の結果を記録してください。":"10分の3項目が成功すると30分の欄が開きます。";
 count()
}
document.onchange=gate;gate();
document.querySelector('button').onclick=()=>{
 const lines=[document.title,aside.textContent,...Array.from(document.querySelectorAll('input,textarea.result'),e=>e.parentNode.firstChild.data+'　'+e.value),
 ...items.map(e=>e.value+'　'+e.parentNode.querySelector('b').textContent+e.parentNode.childNodes[1].textContent),'自由コメント・改善要望',document.getElementById('memo').value];
 const r=document.getElementById('report');r.value=lines.join('\\n');r.focus();r.select()
};
</script></html>''')
    (out/(key+'-022.html')).write_text('\n'.join(html))
    print(key,idx)
