'use strict';
// This journal contains no document fields. A pending slot can only be
// retired automatically by the session that just committed that edit.
class Notices {
 prefix='kinoko143-notice/';
 local=new Map();
 fault=false;
 constructor(storage=()=>localStorage){this.storage=storage}
 valid(s){return typeof s==='string'&&/^[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}$/.test(s)}
 check(x,k){
  if(!x||k!==this.prefix+x.area+'/'+x.id||!this.valid(x.id)||!(x.area==='pair'||this.valid(x.area))||
   !Number.isSafeInteger(x.at)||x.at<=0||x.at>8640000000000000||
   !['pending','failed','sent','verified','added','matched','recovered','loss'].includes(x.state)||
   !Array.isArray(x.files)||!x.files.every(h=>typeof h==='string'&&/^[a-f0-9]{64}$/.test(h))||
   !(x.dest===null||this.valid(x.dest))||Object.keys(x).join()!=='area,id,at,state,files,dest'||
   (['sent','verified','added','matched','recovered'].includes(x.state)&&!x.files.length)||
   (['added','matched','recovered'].includes(x.state)&&!x.dest))throw Error('notice')
  return x
 }
 key(x){return this.prefix+x.area+'/'+x.id}
 write(x,remove=false){
  const k=this.key(x);
  try{
   this.check(x,k);
   const db=this.storage(),raw=remove?null:JSON.stringify(x);
   if(remove)db.removeItem(k);else db.setItem(k,raw);
   if(db.getItem(k)!==raw)throw Error();
   this.local.delete(k);return true
  }catch{this.fault=true;if(!remove&&!this.closed(x))this.local.set(k,x);return false}
 }
 closed(x){return ['recovered','loss'].includes(x.state)}
 list(){
  let rows=new Map(),legacy=0;
  try{
   const db=this.storage();
   for(let i=0;i<db.length;i++){
    const k=db.key(i);
    if(k==='kinoko141-interrupted'||k.startsWith('kinoko142-interrupted/'))legacy++;
    if(k.startsWith(this.prefix)){
     try{const raw=db.getItem(k),x=this.check(JSON.parse(raw),k);
      if(JSON.stringify(x)!==raw)throw Error();
      rows.set(k,x)
     }catch{this.fault=true}
    }
   }
  }catch{this.fault=true}
  return {rows:[...new Map([...rows,...this.local]).values()],legacy}
 }
 begin(area,id){
  const x={area,id,at:Date.now(),state:'pending',files:[],dest:null};
  this.write(x);return x
 }
 end(x,success){
  if(!x||x.state!=='pending')return;
  if(!success)x.state='failed';
  this.write(x,success)
 }
 stage(x,state,hash,dest=null){
  if(!x||this.closed(x))return false;
  if(state==='sent'){if(!x.files.includes(hash))x.files.push(hash)}
  else if(!x.files.includes(hash))return false;
  if(state==='matched'&&!(x.state==='added'&&x.dest===dest))return false;
  if(state==='added'||state==='matched')x.dest=dest;
  if(state!=='sent'||x.state!=='verified')x.state=state;
  return this.write(x)
 }
 find(hash,area){return this.list().rows.find(x=>!this.closed(x)&&x.area===area&&x.files.includes(hash))}
 resolve(x,proof){
  const y=this.list().rows.find(y=>y.area===x.area&&y.id===x.id);
  if(!y||this.fault||this.closed(y)||JSON.stringify(x)!==JSON.stringify(y))return false;
  if(proof&&(!y.files.includes(proof.hash)||y.dest!==proof.dest||y.state!=='matched'))return false;
  return this.write({...y,state:proof?'recovered':'loss'})
 }
}
if(typeof module!=='undefined')module.exports=Notices;
