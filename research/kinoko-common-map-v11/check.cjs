'use strict';
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const files=['kn.js','registry.js','core.js'];
const api=vm.runInNewContext(files.map(n=>fs.readFileSync(n,'utf8')).join('\n')+'\n;({sources,strictHeader,plan,square,safeName})',{TextEncoder,TextDecoder});
const entries=Object.values(api.sources);assert.equal(entries.length,4);
const m=entries.find(s=>s.length===71167808);
assert.equal(api.plan(m,api.square(138.7274,35.36,32),2,true).count,370);
for(const k of [.5,1,2,4,8,16,32])for(const q of [0,1,2])assert.ok(api.plan(m,api.square(138.7274,35.36,k),q,true).count<=600);
for(const k of [-1,0,.45,32.1])assert.throws(()=>api.plan(m,api.square(138.7274,35.36,k),1,true));
assert.throws(()=>api.plan(m,api.square(130,30,1),0,true));
for(const s of ['{"v":0,"v":0}','{"z":1e999}','{"n":-0}','{"v":[[[[[[[[[]]]]]]]]]}'])assert.throws(()=>api.strictHeader(new TextEncoder().encode(s)));
assert.equal(api.strictHeader(new TextEncoder().encode('{"ok":true}')).ok,true);
assert.ok(api.safeName('試験 01')&&!api.safeName('<test>'));
for(const name of ['manage.js','core.js','render.js','ui.js','kn.js']){
 const s=fs.readFileSync(name,'utf8').replace(/\/\/[^\n]*/g,'');
 assert.doesNotMatch(s,/\b(fetch|XMLHttpRequest|WebSocket|EventSource|sendBeacon|localStorage|indexedDB|sessionStorage|createWritable|showSaveFilePicker|geolocation|serviceWorker)\b/);
}
console.log('fixed sources, bounds, JSON, name, API checks OK')
