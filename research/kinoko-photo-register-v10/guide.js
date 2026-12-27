'use strict';
let storageBlocked=false;
const SAMPLE_CSV=`SourceFile,DateTimeOriginal,OffsetTimeOriginal,Model
sample/P1010001.JPG,2026:08:01 09:10:03,+09:00,DC-G9M2
sample/P1010001.RW2,2026:08:01 09:10:03,+09:00,DC-G9M2
sample/P1010002.JPG,2026:08:01 09:10:04,+09:00,DC-G9M2
sample/P1010003.JPG,2026:08:01 09:10:05,+09:00,DC-G9M2
sample/P1010004.JPG,2026:08:01 15:10:05,+09:00,DC-G9M2
sample/P1010005.JPG,2011:01:01 15:10:05,,EOS Kiss X5
`;
function validateDemo(value){
 // Only the existing generated fixture IDs and a closed edit schema are accepted.
 const ok=(v)=>{if(!v)throw Error('invalid synthetic edit data')},obj=x=>x&&typeof x==='object'&&!Array.isArray(x),str=(x,n)=>typeof x==='string'&&x.length<=n,keys=(x,allowed)=>obj(x)&&Object.keys(x).every(k=>allowed.includes(k)),day=x=>str(x,30)&&/^(?:日時不明|\d{4}-\d\d-\d\d(?: · \d+)?)$/.test(x),int=(x,l,h)=>Number.isInteger(x)&&x>=l&&x<=h;
 ok(keys(value,Object.keys(init()))&&Object.keys(init()).filter(k=>k!=='placeSources').every(k=>own(value,k)));const s={...init(),...value};ok(Array.isArray(s.places)&&s.places.length<=10000&&s.places.every(p=>keys(p,['name','x','y','r','fav'])&&str(p.name,36)&&int(p.x,0,768)&&int(p.y,0,512)&&int(p.r,22,160)&&typeof p.fav==='boolean'));
 const loc=x=>x===null||int(x,-1,s.places.length-1),dateMap=(x,fn)=>obj(x)&&Object.entries(x).every(([k,v])=>day(k)&&fn(v));
 ok(dateMap(s.days,v=>keys(v,['place'])&&loc(v.place)));
 const fixture=demo(),validUnpair=new Set(organize(fixture,init()).groups.filter(g=>g.items.length===2).map(g=>g.key));ok(obj(s.unpair)&&Object.entries(s.unpair).every(([k,v])=>validUnpair.has(k)&&v===true));
 const valid=new Set(organize(fixture,s).groups.map(g=>g.id)),map=(x,fn)=>obj(x)&&Object.entries(x).every(([k,v])=>valid.has(k)&&fn(v));
 ok(map(s.placesByGroup,loc)&&map(s.placeSources,v=>str(v,40))&&map(s.moves,day)&&map(s.corrected,day)&&map(s.exclude,v=>v===true));
 ok(Array.isArray(s.obs)&&s.obs.length<=valid.size);let ids=new Set(),members=new Set();
 for(let o of s.obs){ok(keys(o,['id','ids','name','count','note','species'])&&int(o.id,1,10000000)&&!ids.has(o.id)&&Array.isArray(o.ids)&&o.ids.length&&str(o.name,80)&&str(o.note,600)&&(o.count===null||int(o.count,1,99999))&&(o.species===null||str(o.species,100)));ids.add(o.id);for(let id of o.ids){ok(valid.has(id)&&!members.has(id)&&!s.exclude[id]);members.add(id)}}
 ok(map(s.links,l=>keys(l,['id','name','url','article','title','species','caseId','grade'])&&/^fixture-(?:[0-9]|1[0-5])$/.test(l.id)&&str(l.name,80)&&!l.url&&!l.article&&Object.values(l).every(v=>v===null||str(v,300))));
 ok(map(s.deny,v=>Array.isArray(v)&&v.every(id=>/^fixture-(?:[0-9]|1[0-5])$/.test(id))));
 ok(int(s.counter,0,10000000)&&[...ids].every(id=>id<=s.counter)&&(s.selected===''||day(s.selected)));return s
}
function migrateOld(){
 if(!isDemo)return;try{let raw=localStorage.getItem(OLDKEY);if(!raw)return flash('この保存領域にVer.1.0の合成編集がありません。旧版を維持してください。');let s=validateDemo(JSON.parse(raw));if(!confirm('Ver.1.0の合成編集で現在の1.1の編集を置き換えます。旧版の保存領域は変更しません。合成情報だけであることを確認してください。'))return;localStorage.setItem(KEY,JSON.stringify(s));storageBlocked=false;closeDialog();startDemo()}catch{flash('引き継ぎできませんでした。以前のデータは変更していません。')}
}
function exportDemo(){if(!isDemo)return;try{let data=validateDemo(state),a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify({format:'kinoko-demo-edits-1',state:data})],{type:'application/json'}));a.download='kinoko-demo-edits.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);flash('合成編集のバックアップを保存しました')}catch{flash('合成データの検査に失敗しました')}}
async function importBackup(f){if(!isDemo||!f||f.size>8*1024*1024)return;try{let envelope=JSON.parse(await f.text());if(envelope.format!=='kinoko-demo-edits-1')throw Error();let s=validateDemo(envelope.state);if(!confirm('合成編集で現在の1.1を置き換えます。現在の編集を残す場合は先にバックアップしてください。実情報がないことを確認してください。'))return;localStorage.setItem(KEY,JSON.stringify(s));storageBlocked=false;closeDialog();startDemo()}catch{flash('形式・データが不正です。既存編集は変更していません')}}
function guide(){
 const sections=[
 ['はじめに','この試験版の目的','過去写真の撮影日・探索範囲・同じキノコの発見記録を整理するツールです。合成5,144枚で操作を試せます。ZIPをすべて展開して index.html または start.cmd を開きます。実写真・実在の場所・GPS・個人情報は使わないでください。'],
 ['画面構成','左・中央・右の3列','左で撮影日を検索・選択 → 中央で写真の絞り込みとチェック → 右で選んだ写真の詳細・個別操作。上部の発見記録・場所一覧・要確認へ切り替えられます。'],
 ['場所登録','場所の一括登録と変更','探索日で「日単位の場所を登録」を押し、登録済みの場所または架空地図の円を選びます。「この範囲で登録」で確定。「個別設定した場所も上書き」を選ばない限り既存の個別設定は保持します。「場所不明で登録」は確認済み扱いです。'],
 ['時間帯','時間帯で一覧を絞る','「午前」「午後」「時間帯を指定」でサムネイルを絞ります。「この時間帯で絞り込む」を押した後「全選択（全ページ）」または「表示ページを選択」→「選択写真の場所を変更」。絞り込み変更時は選択解除されます。「絞り込み解除」で全時間・全種類を表示。'],
 ['未登録','場所未登録を確認','「場所未登録」で未確認だけを表示。日別の登録済み・不明確認・未登録組数を確認できます。右の「個別の場所を変更」で1組のみ変更。場所一覧の「撮影記録を見る」は発見記録がなくても利用できます。円の中心は発見地点ではありません。'],
 ['発見','同じキノコをまとめる','チェックを入れて「発見記録を作成」。写真プレビューで対象を確認し、不要な組のチェックを外す。「この内容で登録」。個体数が分からなければ空欄。連写は候補です。場所登録とは独立し、1件が1個体を意味するわけではありません。'],
 ['追加・編集','既存の記録へ追加する','発見未登録の写真を選び「既存の発見記録に追加」。追加先の名前を検索して選択し「この発見記録に追加」。右の「発見記録を編集」からチェックを外して「変更を保存」。全体を解除する場合は「発見記録自体を解除」。元写真は残ります。'],
 ['掲載','掲載写真との紐づけ','右の「掲載写真を比較」で画像・候補根拠・記事を確認。「同じ写真として紐づける」で名称候補を利用できます。「別の写真なので候補から外す」「除外した候補を再表示する」「紐づけを解除する」も可能。日付のみでは確定できず、既存名も上書きしません。'],
 ['日付','日付補正と移動','「探索日全体の日付を修正」は全組。「日付移動」は選択組のみ。「同じ日に別の探索記録を作成」で分割。「この日付が正しいことを確認しました」で注意を解除。右側の「この日付が正しいことを確認しました」は1組の確認のみ。元日時・Exifは変更しません。'],
 ['除外','除外・復帰','発見記録から写真を外した後、選択して「整理対象から除外」。除外フィルターでチェックし「除外した写真を戻す」。元写真の削除は行いません。'],
 ['検索','キノコ名と場所名で探す','発見記録・場所一覧・追加先検索で「べに」または「ベニ」と入力。部分一致で絞ります。IME変換完了後に更新。辞書にない読みは補いません。'],
 ['組数','RAW・JPEGと撮影組数','同じ機種・ファイル名の幹・撮影日時のRAWとJPEGを1組候補として表示。元写真枚数はファイルの数。「ファイル明細」→「ペアを分ける」で別組にできます。発見件数や個体数とは別です。'],
 ['CSV','調査結果の一時閲覧','「写真を読み込む」→「同梱 sample.csv を試す」。ExifToolや過去の写真調査ツールの写真別明細を読む練習です。6枚・5組、日時注意、日付のみの掲載候補を確認。画像のない明細に写真は生成しません。再読込すると合成に戻り、編集は残りません。SQLite / JSON / CSV の詳細はREADME参照。'],
 ['保存','旧版・更新・自動保存','合成編集だけを別キーに自動保存。同じフォルダー・ブラウザーで再起動。旧版を残したまま1.1を別フォルダーに展開。「写真を読み込む」→「Ver.1.0の合成編集を引き継ぐ（同じ保存領域）」で旧版が見える場合のみコピーできます。file://はブラウザー差があり別フォルダーでは見えない場合があります。旧版を削除しないでください。1.1間は「合成編集バックアップを保存」「合成編集バックアップを読み込む」が利用できます。実データは未対応。'],
 ['FAQ','よくある質問','Q：場所を登録したら発見件数は増える？ A：増えません。Q：未登録と不明の違いは？ A：不明は確認済み。Q：元写真は消える？ A：変更・削除しません。Q：別PCに引き継げる？ A：合成編集のバックアップのみ。Q：実際の地図や写真は？ A：今後の承認と暗号化基盤が必要です。']
 ];
 $('left').innerHTML='<h2>使い方ガイド</h2>'+button('元の画面に戻る','guideBack','','primary full')+'<div class="stack">'+sections.map(([k],i)=>button(k,'guideSection',i)).join('')+'</div>';
 $('mid').innerHTML='<div class="guide"><h1>使い方ガイド</h1><p class="muted">Ver.1.1　合成データ専用・オフライン</p>'+sections.map(([k,h,t],i)=>'<article class="box" id="guide-'+i+'"><h2>'+esc(h)+'</h2><p>'+esc(t)+'</p>'+([1,3,4,5,6,7].includes(i)?guideExample(i):'')+'</article>').join('')+'</div>';
}
function guideExample(i){
 const sketch=(title,content)=>'<div class="guideExample"><strong>'+title+'</strong>'+content+'</div>';
 if(i===1)return sketch('画面の例','<div class="guideFlow"><div>撮影日<br>2026/10/18</div><div>絞り込み → 写真チェック<br>'+img(dayGroups()[0])+'</div><div>写真の詳細<br>個別の場所を変更</div></div>');
 if(i===3)return sketch('例：午後を登録','<div class="guideFlow"><div>午後</div><div>全選択（全ページ）</div><div>選択写真の場所を変更</div></div>');
 if(i===4)return sketch('場所確認の例','<div class="guideFlow"><div>場所未登録<br>○ 未確認</div><div>場所不明（確認済み）</div><div>こならの森<br>日単位</div></div>');
 if(i===5||i===6)return sketch('発見記録の例','<div class="guideFlow"><div>'+img(dayGroups()[0])+'✓ 1組</div><div>'+img(dayGroups()[1])+'✓ 1組</div><div>発見 #1<br>2組・個体数不明</div></div>');
 return sketch('画像照合の例','<div class="guideFlow"><div>'+img(dayGroups()[0])+'元写真</div><div>'+img(dayGroups()[0])+'合成掲載見本</div><div>完全一致<br>同じ写真として紐づける</div></div>')
}
