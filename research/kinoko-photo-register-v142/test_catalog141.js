'use strict';
const assert=require('node:assert/strict'),m=require('./model.js');
const a=m.syntheticDataset(),b=m.syntheticDataset(2);
const copy=x=>structuredClone(x);
const state=copy(a);
const first=m.applySnapshot(a,b,{});
assert(!('edits' in first));assert.deepEqual(a,state);
assert(first.archive['syn-photo-2']);assert(first.diff.names.length);
const repeat=m.applySnapshot(b,b,first.archive);
assert.deepEqual(repeat.archive,first.archive);assert.equal(repeat.diff.add.length,0);
for(const change of [c=>c.complete=false,c=>c.photos.push(c.photos[0]),c=>c.articles.push(c.articles[0]),c=>c.photos[0].url='changed']){
 const n=copy(b);change(n);assert.throws(()=>m.applySnapshot(a,n,{}))
}
assert.throws(()=>m.applySnapshot(b,a,{}));
const c=copy(a);c.capturedAt='2030-06-13T00:00:00Z';c.revision='new';
c.articles[0].title='changed';c.articles.push({...c.articles[1],id:'syn-article-3'});
c.photos[0].articles.push({articleId:'syn-article-3',position:1,ordinal:0});
const re=m.applySnapshot(b,c,first.archive);assert(!re.archive['syn-photo-2']);
assert(re.diff.articleChanges.includes('syn-article-3'));assert(re.diff.articleChanges.includes(c.articles[0].id));
const d=copy(c);d.articles.pop();d.photos[0].articles.pop();d.revision='final';
assert.deepEqual(m.applySnapshot(c,d,re.archive).diff.articleRemoved,['syn-article-3']);
console.log('PASS catalog isolation, publication lifecycle, identity and completeness');

