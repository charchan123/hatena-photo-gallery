'use strict';
const {photos,articles,guide,request,about}=content;
const $=s=>document.querySelector(s);
const home='キノコと田舎遊び', intro='森を歩き、見つけて、調べて、撮って楽しむ。キノコと自然のフォトブログです。';
const pages='https://charchan123.github.io/hatena-photo-gallery/';
const nav={
 guide:['キノコ図鑑','名前や季節、見た目の特徴からキノコを探せます。','313種'],
 log:['観察記録','キノコ探索の記事を、新しい順に並べています。','84記事'],
 best:['ベストショット','お気に入りのキノコ写真を集めました','17枚'],
 lab:['不明キノコ研究室','正体不明のキノコの写真を見る','67件']
};
const keys=Object.keys(nav), names=Object.keys(guide).sort((a,b)=>a.localeCompare(b,'ja'));
const designs={c:['観察マガジン','トップから図鑑と記事を横断検索。新しい観察記録をすぐ読みたい人や、地域で探したい人向けです。'],b:['写真展','作品を切り替えて、撮影時のコメントとその日の記事をたどれます。写真をじっくり見る人向けです。'],a:['写真と目次','写真と4つの入口を、PCでは左右に、スマホでは上下に並べました。初めての人におすすめです。']};
const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('"','&quot;');
const icon=(d)=>`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true">${d}</svg>`;
const search=icon('<circle cx="10" cy="10" r="7.2"/><path d="m15.5 15.5 6 6"/>'),
lines=icon('<path d="M1 7h22M1 16h22"/>'),arrow=icon('<path d="M1 12h21m-7-7 7 7-7 7"/>'),
expand=icon('<path d="M3 10V3h7m4 0h7v7m0 4v7h-7m-4 0H3v-7"/>');
const mark=`<svg class="mark" viewBox="0 0 50 55" aria-hidden="true"><path fill="currentColor" d="M21 24h8l-1 6 5 6-5-1 3 12q-5 6-13 1l4-13-6 1 6-6z"/><path fill="var(--accent)" d="M2 26C1 17 10 4 23 3c15-1 24 11 25 23-12-3-31-3-46 0"/><g fill="var(--paper)"><circle cx="16" cy="13" r="2.5"/><circle cx="25" cy="8" r="1.6"/><circle cx="34" cy="13" r="2.2"/><circle cx="23" cy="19" r="1.8"/><circle cx="9" cy="21" r="1.4"/><circle cx="40" cy="20" r="1.6"/></g><path d="M3 28Q25 24 47 28Q23 35 3 28" fill="currentColor"/></svg>`;
let theme,route,id;
const link=(to,label,cls='')=>`<a class="${cls}" href="#${theme}/${to}" ${to&&(route===to||route==='beni'&&to==='guide'||route==='story'&&to==='log')?'aria-current="page"':''}>${label}</a>`;
const live=(url,label)=>`<a class="live" target="_blank" rel="noopener noreferrer" href="${esc(url)}">${label} <span>公開版 ↗</span></a>`;
const img=(key,alt='',lazy=false)=>`<img src="photo/${key}.webp" alt="${esc(alt)}" ${lazy?'loading="lazy"':''}>`;
const zoom=(key,alt,cls='')=>`<button type="button" class="zoom ${cls}" data-zoom="${key}" aria-label="${esc(alt)}を拡大">${img(key,alt)}<span>${expand}</span></button>`;
const menuLinks=()=>keys.map(k=>link(k,nav[k][0])).join('');
const toolbar=()=>`<div class="tools">${link('find',search+'<span>検索</span>')}<button data-menu aria-haspopup="dialog" aria-label="メニュー">${lines}<span>メニュー</span></button></div>`;
const brand=()=>link('',mark+`<span>${home}</span>`,'brand');
function header(){
 if(theme==='c'&&!route)return cHeader();
 return `<header class="wrap"><div class="mast">${route?brand():'<h1>'+brand()+'</h1>'}${toolbar()}</div>
 ${route||theme==='b'?`<nav class="mainnav">${menuLinks()}</nav>`:''}</header>`;
}
const aboutLinks=()=>about.map(([t,s,u])=>live(u,t)).join('');
const footer=()=>`<footer><div class="wrap"><div class="bottom"><div>${brand()}<p>${intro}</p></div><nav>${menuLinks()}${link('find','記事検索・カテゴリー・アーカイブ')}</nav></div>
 <h3>このブログについて</h3><div class="inline">${aboutLinks()}</div>
 <h3>お願い</h3><div class="request">${request.map(t=>'<p>'+esc(t)+'</p>').join('')}</div>
 <div class="return"><a href="#">試作一覧に戻る</a><a href="#main">ページ上部へ ↑</a></div></div></footer>`;
const toc=()=>`<nav class="toc" aria-label="目的別に見る">${keys.map((k,i)=>{
 const [name,desc,count]=nav[k];
 return link(k,`<i>0${i+1}</i><div><strong>${name}</strong> <small>${count}</small><p>${desc}</p></div>${arrow}`);
}).join('')}</nav>`;
const heading=(k,title=nav[k][0],text='すべて見る')=>`<div class="heading"><h2>${title}</h2>${link(k,text+arrow)}</div>`;
const story=i=>{let a=articles[i];return link('story/'+i,`${img('r'+i)}<div><small>${a.date}</small><h3>${esc(a.title)}</h3><p>${esc(a.excerpt)}</p></div>`,'story')};
const latest=()=>`<section>${heading('log','新着の観察記録','観察記録をもっと見る')}<div class="stories">${[0,1,2].map(story).join('')}</div></section>`;
const plate=k=>`<figure>${zoom(k,photos[k].name)}<figcaption>${photos[k].name}</figcaption></figure>`;
const picks=()=>`<section>${heading('best')}<div class="strip">${['white','amber','morel','violet'].map(plate).join('')}</div></section>`;
function designA(){return `<div class="cover"><figure>${zoom('cover','ベニテングタケ','hero')}<figcaption>${link('beni','ベニテングタケ <em>Amanita muscaria</em>')}<small>2025年10月5日　富士山(山梨県)</small></figcaption></figure>
 <div class="index"><p class="intro">${intro.replace('。キ','。<br>キ')}</p>${toc()}</div></div>${latest()}${picks()}`;}
const goGuide=n=>n==='ベニテングタケ'?link('beni',n+arrow):live(pages+encodeURIComponent(guide[n]),esc(n));
const querybox=(ph,val='')=>`<label class="query">${search}<input type="search" aria-label="${ph}" placeholder="${ph}" value="${esc(val)}"></label>`;
const title=(t,p)=>`<div class="title"><h1>${t}</h1><p>${p}</p></div>`;
const previewNote='<small>試作内の検索です。「公開版 ↗」は別タブで開きます。</small>';
function guidePage(){return title('キノコ図鑑','ブログに登場したキノコを、名前や五十音順から探せます。')+
 `<div class="layout"><section><h2>名前から探す</h2>${querybox('キノコ名で検索（例：ベニタケ）')}
 <div class="inline">${['ベニテングタケ','タマゴタケ','ヒラタケ'].map(n=>`<button data-fill="${n}">${n}</button>`).join('')}</div><h3>五十音から探す</h3>
 <div class="kana">${[...'あかさたなはまやらわ'].map((n,i)=>`<button data-row="${i}" aria-pressed="false">${n}行</button>`).join('')}</div>
 ${previewNote}<div id="results"></div></section><aside><h2>ほかの探し方</h2>
 ${live(pages+'season.html','季節から探す')}<p>このブログで撮影したキノコを、季節ごとにまとめています。</p>
 ${live(pages+'features.html','特徴から探す')}<p>傘やヒダなど、見た目の特徴から絞り込めます。</p>
 ${live(pages+'index.html','図鑑を見る')}</aside></div>`;}
function decodeQuery(v){try{return decodeURIComponent(v||'')}catch{return ''}}
function findPage(){
 const months=[...new Set(articles.map(a=>a.month))];
 return title(route==='find'?'検索':'観察記録',route==='find'?'キノコの名前や地域から、図鑑と観察記録を探せます。':'キノコ探索のブログ記事を、公開日の新しい順にまとめています。')+
 `<div class="filters">${querybox('キノコ名・地域',decodeQuery(id))}<select aria-label="カテゴリー" id="cat"><option value="">カテゴリー</option>${[...new Set(articles.flatMap(a=>a.tags))].sort((a,b)=>a.localeCompare(b,'ja')).map(t=>`<option>${esc(t)}</option>`).join('')}</select>
 <select id="month" aria-label="月別アーカイブ"><option value="">月別アーカイブ</option>${months.sort().reverse().map(m=>`<option>${m}</option>`).join('')}</select></div>
 <p>観察記録の絞り込みは記事カテゴリーと公開月（日本時間）が対象です。</p>${previewNote}<div id="results"></div>`;
}
const norm=s=>s.normalize('NFKC').toLowerCase().replace(/[ぁ-ゖ]/g,c=>String.fromCharCode(c.charCodeAt(0)+96)).replace(/\s/g,'');
let row=-1;
function results(){
 const q=norm($('.query input').value),cat=$('#cat')?.value,m=$('#month')?.value;
 const ranges=['アイウエオ','カキクケコガギグゲゴ','サシスセソザジズゼゾ','タチツテトダヂヅデド','ナニヌネノ','ハヒフヘホバビブベボパピプペポ','マミムメモ','ヤユヨ','ラリルレロ','ワヲン'];
 const ns=names.filter(n=>norm(n).includes(q)&&(row<0||ranges[row].includes(norm(n)[0])));
 const rows=articles.map((a,i)=>({...a,i})).filter(a=>(!cat||a.tags.includes(cat))&&(!m||a.month===m)&&norm([a.title,...a.tags].join(' ')).includes(q));
 const gn=route==='guide'||(route==='find'&&q&&!cat&&!m),rn=route!=='guide';
 $('#results').innerHTML=`<p role="status">${gn?'キノコ図鑑　'+ns.length+'種　':''}${rn?'観察記録　'+rows.length+'記事':''}</p>`+
 (gn?`<div class="list">${ns.map(goGuide).join('')||'該当するキノコが見つかりませんでした。'}</div>`:'')+
 (rn?`<h2>観察記録</h2><div class="list records">${rows.map(a=>a.i<3?link('story/'+a.i,esc(a.title)+arrow):live(a.url,esc(a.title))).join('')||'該当する記事がありません。'}</div>`:'');
}
function storyPage(){
 const a=articles[id];
 return `<article class="article">${link('log','← 観察記録')}${title(esc(a.title),a.date)}
 ${zoom('r'+id,a.title)}<p>${esc(a.excerpt)}</p>${live(a.url,'記事の続きを読む')}<h3>この記事のカテゴリー</h3>
 <div class="inline">${a.tags.map(t=>link('find/'+encodeURIComponent(t),esc(t))).join('')}</div></article>`;
}
function bestPage(){return title('ベストショット','これまで撮影したキノコの中から、特に気に入っている写真を選びました。')+
 `<div class="inline">${live(pages+'best-shots.html','2026年のベストショット')}${live(pages+'best-shots-2025.html','2025年のベストショット')}</div>
 <h2>2025年 年間ベストショット</h2><div class="pair">${zoom('cover','ベニテングタケ')}<div>${caption('cover')}</div></div>
 <h2>キノコの写真展</h2><div class="strip">${Object.keys(photos).slice(1).map(plate).join('')}</div>`;}
function caption(k){
 const p=photos[k];
 return `<h2>${p.name}</h2><small>${p.caption}</small><p>${esc(p.note)}</p>${k==='cover'?link('beni','図鑑を見る'+arrow,'inlink'):''}${live(p.url,'この日の観察記録を見る')}`;
}
function labPage(){return title('不明キノコ研究室','名前の分からないキノコを、写真や特徴を手がかりに調べています。')+
 `<p>「？」が付いている名前は、まだ種類が確定していない候補名です。</p><h2>オオジョウゴタケ？</h2><p>候補名あり　撮影日　2026年10月3日</p>
 <div class="group">${[0,1,2].map(i=>zoom('q'+i,'オオジョウゴタケ？の観察写真 '+(i+1))).join('')}</div>
 <div class="inline">${link('story/1','2026年10月3日　富士山(山梨県)'+arrow)}${live(pages+'research.html','キノコの調査記録')}</div>`;}
function detail(){return title('ベニテングタケ','撮影したキノコの写真と、資料をもとに調べた情報をまとめています。')+
 `<div class="pair">${zoom('cover','ベニテングタケ')}<div><h2>基本情報</h2><p><em>Amanita muscaria</em>　テングタケ科　テングタケ属</p>
 <h3>特徴</h3><p>赤い傘に多数のいぼがありますが、いぼが取れることもあります。ひだと柄は白く、柄の上部にはつばがあり、その下にはささくれ状の組織があります。</p>
 <h3>食毒情報・注意事項</h3><p>公的・専門資料には毒性の記載があります</p><p>このページの情報を、キノコを採ったり、調理したり、食べたりする判断には使わないでください。毒性についての記載がなくても、安全とは限りません。</p>
 ${live(pages+encodeURIComponent(guide['ベニテングタケ']),'図鑑情報・出典')}</div></div>
 <h2>観察写真</h2><div class="group">${['b3','cover','b7'].map(k=>zoom(k,'ベニテングタケ')).join('')}</div>${link('best','2025年 年間ベストショット'+arrow,'inlink')}`;}
const exhibit=['cover','white','amber','morel','orange'];
function bStage(k){
 const p=photos[k],idx=exhibit.indexOf(k);
 return `<div class="b-photo">${zoom(k,p.name)}<div class="controls">
 <button data-pick="${exhibit[(idx+4)%5]}" aria-label="前の作品">${arrow}</button>
 <span>0${idx+1}　/　05</span><button data-pick="${exhibit[(idx+1)%5]}" aria-label="次の作品">${arrow}</button></div></div>
 <div class="b-info"><div aria-live="polite"><div class="label">${link('best',k==='cover'?'2025年 年間ベストショット':'2025年のベストショット')}</div>
 <h2>${p.name}</h2><small>${p.caption}</small><p>${esc(p.note)}</p></div>
 <div class="b-actions">${k==='cover'?link('beni','図鑑を見る'+arrow):goGuide(p.name)}${live(p.url,'この日の観察記録を見る')}</div></div>`;
}
function designB(){return `
 <section class="exhibit"><div class="stage">${bStage('cover')}</div>
 <div class="film">${exhibit.map(k=>`<button aria-label="${photos[k].name}を展示" aria-pressed="${k==='cover'}" data-pick="${k}">${img(k,photos[k].name)}</button>`).join('')}${link('best','ベストショット'+arrow)}</div></section>
 <p class="b-intro">${intro}</p>
 <div class="b-lower">${latest()}<section>${heading('lab','不明キノコ研究室','調査記録へ')}${link('lab',img('q1','オオジョウゴタケ？')+'<h3>オオジョウゴタケ？</h3><p>正体不明のキノコの写真を見る</p>')}</section></div>
 ${heading('guide','キノコ図鑑','図鑑を見る')}<p>${nav.guide[1]}</p>
 `;}
function pick(b){
 const k=b.dataset.pick,controls=[...document.querySelectorAll('.controls button')],n=controls.indexOf(b);
 $('.stage').innerHTML=bStage(k);
 document.querySelectorAll('.film button').forEach(el=>el.setAttribute('aria-pressed',String(el.dataset.pick===k)));
 if(n>=0)document.querySelectorAll('.controls button')[n].focus({preventScroll:true});
}

function cHeader(){return `<header class="wrap">
 <div class="mast"><h1>${brand()}</h1><p>${intro.replace('。キ','。<br>キ')}</p>
 <form role="search">${querybox('キノコ名・地域')}<button>検索</button></form>
 <button data-menu aria-label="メニュー" aria-haspopup="dialog">${lines}</button></div>
 <nav class="mainnav">${keys.map(k=>link(k,nav[k][0]+arrow)).join('')}</nav></header>`;}
function designC(){return `
 <div class="mag">
  <figure>${zoom('cover','ベニテングタケ','hero')}
  <figcaption><div>${link('best','2025年 年間ベストショット','kicker')}${link('beni','ベニテングタケ'+arrow,'species')}</div>
  <small>2025年10月5日　富士山(山梨県)</small></figcaption></figure>
  <section>${heading('log','観察記録','すべて見る')}<p>${nav.log[1]}</p>
  ${[0,1,2].map(story).join('')}${link('find','記事検索・カテゴリー・アーカイブ'+arrow,'inlink')}</section>
 </div>
 <section class="c-guide">${heading('guide','キノコを探す','図鑑を見る')}<p>${nav.guide[1]}</p>
 <div class="options"><div>${link('guide','名前から探す'+arrow)}<p>名前を検索したり、五十音順の一覧から探せます。</p></div>
 <div>${live(pages+'season.html','季節から探す')}<p>このブログで撮影したキノコを、季節ごとにまとめています。</p></div>
 <div>${live(pages+'features.html','特徴から探す')}<p>傘やヒダなど、見た目の特徴から絞り込めます。</p></div></div></section>
 <section class="c-panels"><div>${heading('best')}<p>${nav.best[1]}</p><div class="c-plates">${plate('morel')}${plate('violet')}</div></div>
 <div>${heading('lab','不明キノコ研究室','調査記録へ')}<p>${nav.lab[1]}</p>${link('lab',img('q0','オオジョウゴタケ？')+'<h3>オオジョウゴタケ？</h3>')}</div></section>`;}
document.addEventListener('submit',e=>{
 e.preventDefault();location.hash=theme+'/find/'+encodeURIComponent(e.target.querySelector('input').value.trim());
});

function compare(){return `<main id="main" class="wrap compare" tabindex="-1"><div class="mast">${mark}<h1>${home}</h1></div><h2>トップページの比較</h2><p>画像を押すと試作が開きます。右上のメニューから別の案に切り替えられます。「公開版 ↗」だけがインターネットに接続します。</p>
 ${Object.entries(designs).sort().map(([k,[name,desc]])=>`<a href="#${k}/"><img alt="" src="photo/${k}.webp"><div><h2><b>${k.toUpperCase()}</b>${name}</h2><p>${desc}</p></div>${arrow}</a>`).join('')}</main>`;}
const closeBtn='<button class="close" data-close aria-label="閉じる">×</button>';
function menu(){
 $('#menu').innerHTML=closeBtn+`<nav>${link('','トップへ')}${menuLinks()}${link('find','検索・カテゴリー・アーカイブ')}</nav><h3>デザイン試作</h3><div class="inline">${Object.keys(designs).sort().map(k=>`<a href="#${k}/">${k.toUpperCase()}案</a>`).join('')}<a href="#">比較に戻る</a></div>`;
 $('#menu').showModal();
}
function openImage(k){
 const d=$('#light'), button=document.querySelector('[data-zoom="'+k+'"]'),name=button.querySelector('img').alt;
 d.innerHTML=closeBtn+img(k,name)+`<div>${photos[k]?caption(k):esc(name)}</div>`;d.showModal();
}
const routes={guide:guidePage,find:findPage,log:findPage,best:bestPage,lab:labPage,beni:detail,story:storyPage};
const homes={a:designA,b:designB,c:designC};
function render(){
 document.querySelectorAll('dialog[open]').forEach(d=>d.close());
 if(location.hash==='#main'&&theme){history.replaceState(null,'','#'+theme+'/'+route+(id?'/'+id:''));$('#main').focus();window.scrollTo(0,0);return}
 [theme,route='',id]=location.hash.slice(1).split('/');
 if(!Object.hasOwn(designs,theme)){theme='';route=''}
 if(!Object.hasOwn(routes,route)||route==='story'&&!/^[012]$/.test(id))route='';
 row=-1;
 document.body.className=theme+(route?' sub':'');
 document.title=(theme?theme.toUpperCase()+'案　'+(nav[route]?.[0]||({story:articles[id]?.title,beni:'ベニテングタケ',find:'検索'})[route]||''):'デザイン比較')+'｜'+home;
 document.querySelectorAll('dialog').forEach(d=>d.replaceChildren());
 $('#app').innerHTML=theme?header()+`<main tabindex="-1" id="main" class="wrap">${route?routes[route]():homes[theme]()}</main>`+footer():compare();
 if($('#results'))results();
 $('#main').focus({preventScroll:true});window.scrollTo(0,0);
}
document.addEventListener('click',e=>{
 const el=e.target.closest('button,a,dialog');if(!el)return;
 if(el.matches('[data-close]')||el.tagName==='DIALOG'&&e.target===el){el.closest('dialog').close();return}
 if(el.matches('a')&&el.getAttribute('href')==='#main'){e.preventDefault();$('#main').focus({preventScroll:true});window.scrollTo(0,0);return}
 if(el.matches('a')){document.querySelectorAll('dialog[open]').forEach(d=>d.close());if(el.hash&&el.hash===location.hash)render()}
 if(el.hasAttribute('data-menu'))menu();
 if(el.dataset.pick)pick(el);
 if(el.dataset.zoom)openImage(el.dataset.zoom);
 if(el.dataset.fill||el.dataset.row){
   row=el.dataset.row?Number(el.dataset.row):-1;$('.query input').value=el.dataset.fill||'';syncKana();results();
 }
});
function syncKana(){document.querySelectorAll('[data-row]').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.row===row)))}
document.addEventListener('input',e=>{if($('#results')){row=-1;syncKana();results()}});
window.addEventListener('hashchange',render);
render();
