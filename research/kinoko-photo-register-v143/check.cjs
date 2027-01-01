const fs=require("fs"), assert=require("assert").strict,vm=require("vm"),crypto=require('crypto');
const {applySnapshot,compareHistory,day,stamp}=require('./model.js');
function rng(x){return n=>{x=(Math.imul(1664525,x)+1013904223)>>>0;return Math.floor(x/4294967296*n)}}
const hash=x=>crypto.createHash('sha256').update(JSON.stringify(x)).digest('hex');
for(const [seed,N] of [[143101,7],[143102,47],[143103,173]]){
 const rand=rng(seed),record=i=>({id:'id-'+i,url:'synthetic-'+i,label:String(rand(9))});
 let initial=Array.from({length:N},(_,i)=>record(i)),base={revision:'0',photos:initial,articles:[],complete:true},archive={},active=new Map(initial.map(x=>[x.id,x])),past=new Map(),serial=0;
 for(let i=1;i<=1200;i++){
  const a=Array.from(active.values()),k=rand(a.length),op=rand(6),next=a.slice(),r=record(rand(2*N));let rejected=false;
  if(op===0&&next.length>1)next.splice(k,1);
  else if(op===1&&past.size)next.push(Array.from(past.values())[rand(past.size)]);
  else if(op===2)next.push(a[k]);
  else if(op===3)next[k]={...a[k],url:'other'};
  else if(op===4&&!active.has(r.id))next.push(r);
  else next[k]={...a[k],label:'m'+i};
  const target={...base,revision:String(i),photos:next};
  const want=new Map(next.map(x=>[x.id,x])),bad=want.size!==next.length||next.some(x=>x.url!=='synthetic-'+x.id.slice(3));
  const before=hash([base,archive]);let result;
  try{result=applySnapshot(base,target,archive)}catch{rejected=true}
  assert.equal(before,hash([base,archive]));assert.equal(bad,rejected);
  if(!bad){
   for(const [id,x] of active)if(!want.has(id))past.set(id,x);
   for(const id of want.keys())past.delete(id);
   assert.deepEqual(result.diff.remove,[...active.keys()].filter(k=>!want.has(k)));
   assert.deepEqual(result.diff.add,[...want.keys()].filter(k=>!active.has(k)));
   active=want;archive=result.archive;base=result.snapshot;serial++
  }
  const actual=[base.photos,archive],expect=[[...active.values()],Object.fromEntries(past)];
  if(i===1200)console.log('catalog',seed,i,serial,hash(actual));assert.deepEqual(actual,expect)
 }
}
const Notices=require('./notices.js')
class Store extends Map{
 getItem(k){return this.get(k)??null}
 setItem(k,v){this.set(k,v)}
 removeItem(k){this.delete(k)}
 key(i){return this.names[i]}
 get length(){this.names=[...this.keys()];return this.size}
}
for(const seed of [143201,143202,143203]){
 const rand=rng(seed),db=new Store(),expected=new Map()
 let journal=new Notices(()=>db),opcounts={},area='pair';
 const id=i=>'00000000-0000-4000-a000-'+String(i).padStart(12,'0')
 for(let i=1;i<=400;i++){
  const open=[...expected].filter(([k,r])=>r.open&&r.area===area),n=rand(10)
  let op;
  if(n<4||!open.length){
   const k=id(i),ev=journal.begin(area,k)
   op=n===0?'fail':n===1?'interrupt':'save'
   if(n!==1)journal.end(ev,n!==0)
   if(n<2)expected.set(k,{area,open:true})
  }else if(n===4){op='restart';journal=new Notices(()=>db)}
  else if(n===5){op='switch';area=rand(2)?'pair':id(999)}
  else{
   const [k,r]=open[rand(open.length)],ev=journal.list().rows.find(x=>x.id===k)
   if(n===6){op='ack-loss';assert(journal.resolve(ev));r.open=false}
   else{
    const h=hash([i,seed]),dest=id(1000+i)
    assert(journal.stage(ev,'sent',h));op='export'
    if(n>7){
     op='read';assert(journal.stage(ev,'verified',h));assert(!journal.resolve(ev,{dest,hash:h}))
     if(n===9){
      op='recover';assert(journal.stage(ev,'added',h,dest));assert(journal.stage(ev,'matched',h,dest))
      assert(!journal.resolve(ev,{dest:id(999),hash:h}));assert(!journal.resolve(ev,{dest,hash:hash(null)}))
      assert(journal.resolve(ev,{dest,hash:h}));r.open=false
     }
    }
   }
  }
  opcounts[op]=(opcounts[op]||0)+1
  assert.deepEqual(journal.list().rows.filter(x=>!journal.closed(x)).map(x=>[x.id,x.area]).sort(),[...expected].filter(([k,r])=>r.open).map(([k,r])=>[k,r.area]).sort())
  assert(!journal.fault)
 }
 console.log('journal',seed,400,JSON.stringify(opcounts),db.size,[...db].reduce((a,[k,v])=>a+Buffer.byteLength(k+v),0))
}
function chain(g,line='L'){return {line,id:g,generation:g,ancestors:Array.from({length:Math.min(g-1,512)},(_,i)=>g-1-i),doc:{n:g},maps:[]}}
const a=chain(1025)
for(const [q,word] of [[chain(513),'512世代前'],[chain(512),'範囲外'],[chain(1537),'現在より新しい'],[chain(1538),'範囲外'],[chain(1025),'同一世代'],[{...a,id:-1},'分岐'],[chain(1,'other'),'別の編集系列'],[chain(1025,'other'),'不整合'],[chain(1026,'other'),'不整合'],[{...chain(1024,'other'),id:-1},'不整合'],[{...a,ancestors:a.ancestors.slice().reverse()},'不整合'],[{...a,doc:{}},'不整合'],[{...a,ancestors:[9,9]},'不整合']]){
 const result=compareHistory(a,q);assert(result.includes(word),word+result);console.log(q.generation,result)
}
