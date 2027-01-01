'use strict';
// Only fixture references, never arbitrary filenames, coordinates or paths.
const Private=(()=>{
 let doc,lookup;
 const init=()=>({format:'kinoko-private-demo-14',geo:Geo.init(),revision:'synthetic-1',edits:emptyEdits(),originals:null,shared:[],history:[],trail:null});
 function rebuild(data){
  const s=data.originals||Fixture.init();
  lookup=Fixture.groups(s);
 }
 function validate(x){
  if(x?.format==='kinoko-private-demo-13'){
   strict(x,Object.keys(init()).filter(k=>k!=='geo'));
   x={...x,format:'kinoko-private-demo-14',geo:Geo.init()}
  }
  strict(x,Object.keys(init()));check(x.format==='kinoko-private-demo-14'&&['synthetic-1','synthetic-2'].includes(x.revision));
  if(x.originals!==null)Fixture.validate(x.originals);
  check(arr(x.shared,5144)&&uniq(x.shared,a=>a)&&x.shared.every(i=>typeof i==='string'&&/^d\d{1,4}$/.test(i)));
  const gs=Fixture.groups(x.originals||Fixture.init());
  check(x.shared.every(i=>gs.has(i)));validEdits(x.edits);Geo.validate(x.geo,x.edits);
  let allowed=new Set([...syntheticDataset(1,x.edits.supplement).photos.map(p=>p.id),'syn-photo-34',...x.shared.map(i=>'raw-'+i)]);
  const e=x.edits;
  for(let id of [...e.groups.flatMap(g=>g.ids),...Object.keys(e.locations),...e.excluded,...Object.values(e.links)])check(allowed.has(id));
  check(e.groups.every(g=>+g.id.slice(10)<=e.counter)&&uniq(e.excluded,i=>i)&&uniq(e.favorites,i=>i));
  check(uniq(Object.values(e.links),i=>i)&&Object.entries(e.links).every(([id,p])=>(id==='syn-raw-pair'||x.shared.includes(id))&&/^syn-photo-\d+$/.test(p)));
  check(arr(x.history,100)&&x.history.every(v=>{strict(v,['when','area']);check(stamp(v.when)&&v.when,'date:history');return ['blog','originals','bridge','migration'].includes(v.area)}));
  if(x.trail!==null)check(JSON.stringify(x.trail)===JSON.stringify(fixtureTrail()));
  return x
 }
 function fixtureTrail(){return {synthetic:true,photo:'syn-photo-0',session:'demo-session',segment:'s1',route:'fixture-path',source:'synthetic-interpolation',offsetMs:500,accuracy:5,manualProtected:true,decision:'review',pointRefs:['sample-1','sample-2']}}
 function touch(area){
  check(Vault.editable,'編集停止中');
  doc.history.push({when:new Date().toISOString(),area});doc.history=doc.history.slice(-100);Vault.save(doc)
 }
 function extra(g){
  const p=g.p;
  return {id:'raw-'+g.id,url:null,thumbKey:'',label:'合成元写真 '+p.file,nameState:'legacy_review',guideId:null,scientific:null,date:g.day.slice(0,10),dateSource:'synthetic',time:g.time,camera:p.camera,articles:[],research:[],best:[],syntheticIndex:p.pic}
 }
 function enrich(s){
  for(let i of doc.shared)if(!doc.edits.links[i])s.photos.push(extra(lookup.get(i)));
  return s
 }
 function sourceInfo(photo){
  let i=photo.id.startsWith('raw-')?photo.id.slice(4):Object.keys(doc.edits.links).find(k=>doc.edits.links[k]===photo.id);
  if(!i)return '';
  if(i==='syn-raw-pair'||i==='syn-original')return '合成の元写真組 ・ RAW＋JPEG ｜ 撮影日時は合成Exif';
  let g=lookup.get(i);return g?g.items.map(p=>p.file).join(' ＋ ')+' ｜ 合成Exif '+g.p.date+' ｜ 補正後 '+g.day:''
 }
 function attach(i,to){
  check(Vault.editable,'編集停止中');
  const e=doc.edits,from='raw-'+i;
  check(doc.shared.includes(i)&&!e.links[i]&&!Object.values(e.links).includes(to)&&/^syn-photo-\d+$/.test(to));
  check(!e.excluded.includes(from)&&!e.excluded.includes(to));
  let a=e.locations[from],b=e.locations[to];
  check(!(a&&b&&a.place!==b.place),'場所が異なります。先に確認してください');
  let g=e.groups.find(g=>g.ids.includes(from)),h=e.groups.find(g=>g.ids.includes(to));
  check(!g||!h||g===h,'異なるグループを統合できません');
  if(g)g.ids=[...new Set(g.ids.map(p=>p===from?to:p))];
  if(a&&!b)e.locations[to]=a;
  delete e.locations[from];e.links[i]=to
 }
 function install(cfg){
  Vault.install({scope:'photos',label:'写真の整理・元写真（共通）',validate,initial:init,
   apply(x){doc=x;rebuild(x);cfg.apply(x)},
   migrate(x){
    const next=init();next.edits.favorites=[];
    if(x.format==='kinoko-v12-synthetic-state-1'){
     strict(x,['format','revision','edits']);next.revision=x.revision;next.edits=x.edits
    }else{strict(x,['format','state']);check(x.format==='kinoko-demo-edits-1');next.originals=Fixture.validate(x.state)}
    next.history.push({area:'migration',when:new Date().toISOString()});next.history=next.history.slice(-100);return next
   },summary:Geo.summary})
 }
 return {install,validate,init,fixtureTrail,touch,enrich,sourceInfo,attach,get data(){return doc},get groups(){return lookup}}
})();
