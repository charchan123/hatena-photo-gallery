const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const fixed=vm.runInNewContext(fs.readFileSync(__dirname+'/fixed142.js','utf8')+';Fixed142');
const rows=JSON.parse(fs.readFileSync(__dirname+'/public-snapshot.json')).photos;
assert(fixed.matches(fixed.revision,rows));assert(!fixed.matches('another',rows));
assert(rows.every(p=>fixed.has('demo-'+p.id)));assert(!fixed.has('demo-obs-'+'a'.repeat(64)));
console.log('938 fixed references OK')
