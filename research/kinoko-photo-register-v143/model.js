'use strict';
/* Shared data contract: public snapshot never contains private position or edit fields.
 Synthetic tests only; production data and automatic publication remain disabled. */
const FORMAT='kinoko-public-snapshot-1';
const NORM=s=>String(s??'').normalize('NFKC').toLowerCase().replace(/[ァ-ヶ]/g,c=>String.fromCharCode(c.charCodeAt(0)-96));
const SKEY='kinoko.photo.blog.synthetic.v12';
const FIXED_PLACES=['合成・こならの森','合成・みずき沢','合成・苔の丘'];
const STATES=['confirmed_named_mushroom','legacy_review','legacy_undetected','confirmed_mushroom_identity_uncertain','manual_review_name_conflict','confirmed_mushroom_candidate_name'];
const NAME_STATE={confirmed_named_mushroom:'公開上の確定名',legacy_review:'名称要確認',legacy_undetected:'旧未検出',confirmed_mushroom_identity_uncertain:'同定要確認',manual_review_name_conflict:'名称競合',confirmed_mushroom_candidate_name:'候補名'};
const clone=x=>JSON.parse(JSON.stringify(x));
const check=(b,m='形式を確認してください')=>{if(!b)throw new Error(m)};
const strict=(o,keys)=>{check(o&&Object.getPrototypeOf(o)===Object.prototype);check(Object.keys(o).every(k=>keys.includes(k))&&keys.every(k=>Object.hasOwn(o,k)),'許可されていない項目または欠落があります')};
const str=(s,max=300)=>typeof s==='string'&&s.length<=max&&!/[\x00-\x1f]/.test(s);
const nullstr=(s,max)=>s===null||str(s,max);
const validHash=s=>typeof s==='string'&&/^[a-f0-9]{64}$/.test(s);
function calendarDay(s){
 if(typeof s!=='string'||!/^\d{4}-\d\d-\d\d$/.test(s))return false;
 const [y,m,d]=s.split('-').map(Number);
 return y>=1&&m>=1&&m<=12&&d>0&&d<=[31,y%4===0&&(y%100!==0||y%400===0)?29:28,31,30,31,30,31,31,30,31,30,31][m-1]
}
const day=s=>s===null||calendarDay(s);
function stamp(s){
 if(s===null)return true;
 const m=str(s,40)&&/^(\d{4}-\d\d-\d\d)T([01]\d|2[0-3]):[0-5]\d(?::[0-5]\d(?:\.\d{1,9})?)?(Z|[+-](?:(?:0\d|1[0-3]):[0-5]\d|14:00))$/.exec(s);
 return !!m&&calendarDay(m[1])
}
const urlPhoto=s=>typeof s==='string'&&/^https:\/\/cdn-ak\.f\.st-hatena\.com\/images\/fotolife\/e\/exsudoporus_ruber\/\d{8}\/\d{14}\.(?:jpg|jpeg|png)$/i.test(s);
const articleSafe=s=>{try{if(typeof s!=='string'||s.length>500||!s.startsWith('https://exsudoporus-ruber.hatenablog.jp/entry/'))return false;
 const u=new URL(s),path=decodeURIComponent(u.pathname);return u.href===s&&!u.search&&!u.hash&&/^[/]entry[/][a-zA-Z0-9_ぁ-んァ-ヶ一-龯ー-]+(?:[/][a-zA-Z0-9_ぁ-んァ-ヶ一-龯ー-]+)*$/.test(path)&&!/%2f/i.test(s)}catch{return false}};
const urlArticle=s=>s===null||articleSafe(s);
const arr=(v,n)=>Array.isArray(v)&&v.length<=n;
const uniq=(a,key)=>new Set(a.map(key)).size===a.length;
function validatePublic(x){
 strict(x,['format','revision','capturedAt','complete','articles','photos','cases','proposals']);
 check(x.format===FORMAT&&/^[0-9a-f]{40}$/.test(x.revision)&&stamp(x.capturedAt)&&x.capturedAt!==null&&x.complete===true,'完全な公開版のみ読み込めます');
 check(arr(x.articles,10000)&&arr(x.photos,25000)&&arr(x.cases,20000)&&arr(x.proposals,20000)&&x.photos.length>0);
 check(uniq(x.articles,a=>a.id)&&uniq(x.photos,p=>p.id)&&uniq(x.photos,p=>p.url)&&uniq(x.photos,p=>p.thumbKey)&&uniq(x.cases,c=>c.id)&&uniq(x.proposals,p=>p.id),'重複ID・URL');
 let aids=new Set(x.articles.map(a=>a.id)),pids=new Set(x.photos.map(p=>p.id)),cids=new Set(x.cases.map(c=>c.id));
 for(let a of x.articles){
  strict(a,['id','sourceId','url','title','published','updated','candidates','revision']);
  check(validHash(a.id)&&validHash(a.revision)&&nullstr(a.sourceId,300)&&urlArticle(a.url)&&nullstr(a.title,300)&&stamp(a.published)&&stamp(a.updated)&&arr(a.candidates,30));
  for(let c of a.candidates){strict(c,['label','kind','basis','scope']);check(str(c.label,60)&&['市町村','山域','公園','広域'].includes(c.kind)&&['article','mention'].includes(c.scope)&&str(c.basis,100))}
 }
 for(let c of x.cases){strict(c,['id','name','state','photoCount']);check(str(c.id,100)&&str(c.name,200)&&str(c.state,50)&&Number.isInteger(c.photoCount)&&c.photoCount>0)}
 for(let p of x.photos){
  strict(p,['id','url','thumbKey','label','nameState','guideId','scientific','date','dateSource','time','camera','articles','research','best']);
  check(/^obs-[0-9a-f]{64}$/.test(p.id)&&urlPhoto(p.url)&&validHash(p.thumbKey)&&str(p.label,200)&&STATES.includes(p.nameState)&&nullstr(p.guideId,100)&&nullstr(p.scientific,200)&&day(p.date)&&((p.date&&p.dateSource==='published_exif_date')||(!p.date&&p.dateSource===null))&&p.time===null&&nullstr(p.camera,100)&&arr(p.articles,100)&&p.articles.length>0&&arr(p.research,100)&&arr(p.best,100));
  check(uniq(p.articles,l=>l.articleId+':'+l.ordinal+':'+l.position),'掲載先重複');
  for(let l of p.articles){strict(l,['articleId','position','ordinal']);check(aids.has(l.articleId)&&(l.position===null||Number.isInteger(l.position)&&l.position>=1)&&(l.ordinal===null||Number.isInteger(l.ordinal)&&l.ordinal>=0))}
  for(let l of p.research){strict(l,['caseId','position']);check(cids.has(l.caseId)&&Number.isInteger(l.position)&&l.position>0)}
  for(let l of p.best){strict(l,['selectionId','page']);check(str(l.selectionId,100)&&['best-shots.html','best-shots-2025.html'].includes(l.page))}
 }
 let used=new Set();
 for(let q of x.proposals){strict(q,['id','basis','photos']);check(str(q.id,150)&&str(q.basis,150)&&arr(q.photos,500)&&q.photos.length>1&&uniq(q.photos,v=>v));for(let id of q.photos){check(pids.has(id)&&!used.has(id),'候補の重複');used.add(id)}}
 return x;
}
function diffSnapshots(old,next,allowURL=false){
 if(old.revision!==next.revision&&old.capturedAt&&next.capturedAt)check(Date.parse(next.capturedAt)>=Date.parse(old.capturedAt),'古い公開版は反映しません');
 const before=new Map(old.photos.map(p=>[p.id,p])),after=new Map(next.photos.map(p=>[p.id,p])),urls=new Map(old.photos.map(p=>[p.url,p.id]));
 const add=[],remove=[],change=[],names=[],unchanged=[];
 for(let p of next.photos){
  const o=before.get(p.id);
  check(!urls.has(p.url)||urls.get(p.url)===p.id,'同じ画像URLに異なるID：要確認');
  if(!o)add.push(p.id);
  else{check(o.url===p.url||allowURL&&o.thumbKey!==p.thumbKey,'既存IDのURL変更：同一写真の再確認が必要');
   if(JSON.stringify(o)!==JSON.stringify(p)){change.push(p.id);if(o.label!==p.label||o.nameState!==p.nameState)names.push(p.id)}
   else unchanged.push(p.id);
  }
 }
 for(let p of old.photos)if(!after.has(p.id))remove.push(p.id);
 const oldA=new Map(old.articles.map(a=>[a.id,a])),newA=new Map(next.articles.map(a=>[a.id,a]));
 const articleChanges=next.articles.filter(a=>!oldA.has(a.id)||JSON.stringify(a)!==JSON.stringify(oldA.get(a.id))).map(a=>a.id);
 const articleRemoved=old.articles.filter(a=>!newA.has(a.id)).map(a=>a.id);
 if(old.revision===next.revision)check(JSON.stringify(old.cases)===JSON.stringify(next.cases)&&JSON.stringify(old.proposals)===JSON.stringify(next.proposals)&&!add.length&&!remove.length&&!change.length&&!articleChanges.length&&!articleRemoved.length,'同じ版IDの内容が異なります');
 return{add,remove,change,names,unchanged,articleChanges,articleRemoved};
}
function applySnapshot(old,next,archive,allowURL=false){
 check(next.complete===true&&uniq(next.photos,p=>p.id)&&uniq(next.articles,a=>a.id));
 const d=diffSnapshots(old,next,allowURL),a=clone(archive), active=new Set(next.photos.map(p=>p.id));
 const known=new Map(Object.values(a).map(p=>[p.url,p.id]));
 for(let p of next.photos){check(!Object.hasOwn(a,p.id)||a[p.id].url===p.url,'掲載終了写真のID競合');check(!known.has(p.url)||known.get(p.url)===p.id,'掲載終了写真のURL競合')}
 for(let p of old.photos)if(d.remove.includes(p.id))a[p.id]=p;
 for(let id of active)delete a[id];
 return{snapshot:next,archive:a,diff:d}; // no modification until explicitly installed
}
function emptyEdits(){return{locations:{},favorites:[0,1],groups:[],excluded:[],links:{},counter:0,supplement:false}}
const SYN_NAMES=['ベニテングタケ','ベニタケ','ヤマドリタケモドキ','アンズタケ','不明'];
const syntheticDataset=(rev=1,supplement=false)=>{
 const n=rev===1?34:35,photos=[];for(let i=0;i<n;i++){
  if(rev===2&&i===2)continue;
  let d=i<23?'2030-06-01':i<33?'2030-06-02':null;
  photos.push({id:'syn-photo-'+i,url:'syn-url-'+i,thumbKey:'',label:rev===2&&i===0?'ベニタケ':SYN_NAMES[Math.floor(i/3)%SYN_NAMES.length],
   nameState:i%9===8?'confirmed_mushroom_candidate_name':'confirmed_named_mushroom',guideId:null,scientific:null,date:d,dateSource:d?'synthetic':null,time:d?String(8+Math.floor(i%23/3)).padStart(2,'0')+':'+String(i%3*20).padStart(2,'0')+':00':null,camera:'合成カメラ',articles:[{articleId:'syn-article-'+(i<23?1:2),position:i+1,ordinal:0}],research:[],best:[],syntheticIndex:i%16});
 }
 if(supplement)photos.push({id:'syn-supplement',url:'syn-original',thumbKey:'',label:'不明',nameState:'legacy_review',guideId:null,scientific:null,date:'2030-06-01',dateSource:'synthetic',time:'13:00:00',camera:'合成カメラ',articles:[],research:[],best:[],syntheticIndex:8});
 const articles=[1,2].map(i=>({id:'syn-article-'+i,sourceId:null,title:'合成・2030年6月'+i+'日 探索日記',published:'2030-06-10T12:00:00+09:00',updated:rev===1?'2030-06-10T12:00:00+09:00':'2030-06-11T12:00:00+09:00',url:null,candidates:[{label:FIXED_PLACES[i-1],kind:'探索範囲候補',basis:'合成記事のタイトル',scope:'article'}],revision:String(rev)}));
 return{format:'synthetic',revision:'synthetic-'+rev,capturedAt:'2030-06-'+(rev===1?'10':'11')+'T12:00:00+09:00',complete:true,photos,articles,cases:[],proposals:[{id:'syn-q1',basis:'合成記事内の連続写真（未確定）',photos:['syn-photo-0','syn-photo-1',...(rev===1?['syn-photo-2']:[])]}]};
};
function validEdits(e){
 strict(e,['locations','favorites','groups','excluded','links','counter','supplement']);
 let ids=/^syn-photo-(?:[0-9]|[12][0-9]|3[0-4])$|^syn-supplement$|^raw-d[0-9]{1,4}$/;
 check(typeof e.supplement==='boolean'&&Number.isInteger(e.counter)&&e.counter>=0&&e.counter<100000);
 check(e.locations&&Object.getPrototypeOf(e.locations)===Object.prototype&&e.links&&Object.getPrototypeOf(e.links)===Object.prototype&&arr(e.favorites,3)&&e.favorites.every(v=>Number.isInteger(v)&&v>=0&&v<3)&&arr(e.groups,5200)&&arr(e.excluded,5200)&&e.excluded.every(id=>ids.test(id)));
 for(let [id,v] of Object.entries(e.locations)){check(ids.test(id));strict(v,['place','basis']);check(([-1,0,1,2].includes(v.place)||str(v.place,6)&&/^m[1-9]\d{0,4}$/.test(v.place))&&['日単位','時間帯','個別','確認済み不明'].includes(v.basis))}
 let used=new Set(),gids=new Set();for(let g of e.groups){strict(g,['id','ids','name','count']);check(typeof g.id==='string'&&/^syn-group-\d+$/.test(g.id)&&!gids.has(g.id)&&arr(g.ids,5200)&&g.ids.length>0&&SYN_NAMES.includes(g.name)&&(g.count===null||Number.isInteger(g.count)&&g.count>0&&g.count<=99999));gids.add(g.id);for(let id of g.ids){check(ids.test(id)&&!used.has(id));used.add(id)}}
 for(let [id,v] of Object.entries(e.links))check((id==='syn-raw-pair'||/^d[0-9]{1,4}$/.test(id))&&ids.test(v));
 return e;
}
if(typeof module!=='undefined')module.exports={validatePublic,diffSnapshots,applySnapshot,syntheticDataset,emptyEdits,validEdits,NORM};

// A shared ID fixes a generation number. Earlier overlapping slots must all agree.
function compareHistory(a,b){
 if(!a||!b)return '比較不能・最新分を読めません。欠落の可能性があります';
 const bad='履歴不整合',unknown='履歴範囲外・順序不明（新旧不明）';
 const ids=t=>[t.id,...t.ancestors];
 const A=ids(a),B=ids(b),index=new Map(A.map((id,i)=>[id,i]));
 if(index.size!==A.length||new Set(B).size!==B.length)return bad;
 if(a.line!==b.line)return B.some(id=>index.has(id))||index.has(b.line)||B.includes(a.line)?bad:'別の編集系列・新旧不明';
 let common=false,linked=false;
 for(let j=0;j<B.length;j++){
  const i=index.get(B[j]);
  if(i===undefined){if(common&&a.generation-(b.generation-j)<A.length)return bad;continue}
  if(a.generation-i!==b.generation-j)return bad;
  common=true;if(!i||!j)linked=true;
 }
 if(a.id===b.id){
  if(JSON.stringify(a.doc)!==JSON.stringify(b.doc)||JSON.stringify(a.maps)!==JSON.stringify(b.maps))return bad;
  return A.length===B.length?'同一世代・内容一致':unknown
 }
 if(!linked)return common?'分岐した編集履歴':unknown;
 if([a,b].some(t=>t.ancestors.length<Math.min(t.generation-1,512)))return unknown;
 return a.generation>b.generation?'古い世代（'+(a.generation-b.generation)+'世代前）':'現在より新しい世代'
}
if(typeof module!=='undefined')module.exports.compareHistory=compareHistory;

if(typeof module!=='undefined')Object.assign(module.exports,{day,stamp});
