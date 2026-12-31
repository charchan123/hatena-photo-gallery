'use strict';
const assert=require('node:assert/strict'),{compareHistory:f}=require('./model');
const rec=n=>({line:'a',generation:n,id:n,ancestors:Array.from({length:Math.min(n-1,512)},(_,i)=>n-i-1),doc:{}});
const a=rec(1025),test=(t,str)=>assert(f(a,t).includes(str),f(a,t));
for(const n of [1,2,510,511,512,513,1024]){
 test(rec(1025-n),n<=512?'古い':'不明');test(rec(1025+n),n<=512?'新しい':'不明')
}
test(rec(1025),'同一');test({...a,doc:{x:1}},'不整合');test({...a,id:-1},'分岐');
test({...a,id:-1,line:'b'},'別の');test({...rec(1024),ancestors:[]},'不明');
for(const pos of [0,1,120,510]){
 let q=rec(1024);q.ancestors[pos]=-5;test(q,'不整合')
}
let q=rec(1027);q.ancestors.reverse();test(q,'不整合');
test({...a,id:-1,ancestors:[]},'不明');console.log('history OK')
