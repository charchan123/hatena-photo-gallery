import {test} from 'node:test';
import assert from 'node:assert/strict';
import {buildDataset, render} from './render.mjs';

const revision = 'a'.repeat(64);
const publicProfile = {name:'試験用の種', revision, facts:[{label:'特徴', value:'公開済みの試験データ'}]};
const internalProfile = {...publicProfile, facts:[{label:'特徴', value:'内部情報テスト'}]};
const notes = [
  {heading:'架空の豆知識1', body:'確認待ちテスト', status:'candidate', approval:'human_review_pending'},
  {heading:'架空の豆知識2', body:'適用保留テスト', status:'scope_hold', approval:'approved', approvedRevision:revision, revision, appliesToRevision:revision},
  {heading:'架空の豆知識3', body:'模擬承認テスト1', status:'candidate', approval:'simulated_approved', fixture:true},
  {heading:'架空の豆知識4', body:'模擬承認テスト2', status:'candidate', approval:'simulated_approved', fixture:true},
  {heading:'架空の豆知識5', body:'模擬承認テスト3', status:'candidate', approval:'simulated_approved', fixture:true},
  {heading:'架空の豆知識6', body:'承認済みテスト', status:'candidate', approval:'approved', approvedRevision:revision, revision, appliesToRevision:revision},
  {heading:'架空の豆知識7', body:'前版の承認テスト', status:'candidate', approval:'approved', approvedRevision:'b'.repeat(64), revision, appliesToRevision:revision},
  {heading:'架空の豆知識8', body:'適用先の旧版テスト', status:'candidate', approval:'approved', approvedRevision:revision, revision, appliesToRevision:'b'.repeat(64)}
];
const entries = [{publicProfile, internalProfile, notes}];
const bodies = mode => buildDataset(entries, mode).entries[0].notes.map(x => x.body);

test('reader output only uses public profile and separately approved matching revision', async () => {
  assert.deepEqual(bodies('reader'), ['承認済みテスト']);
  const html = await render(entries, 'reader');
  for (const s of ['内部情報テスト','確認待ちテスト','適用保留テスト','模擬承認テスト1','前版の承認テスト','適用先の旧版テスト']) assert(!html.includes(s));
  assert(html.includes('公開済みの試験データ'));
});
test('holds never enter markup and mock approval permits three independent entries', async () => {
  assert.deepEqual(bodies('fixture'), ['模擬承認テスト1','模擬承認テスト2','模擬承認テスト3']);
  const html = await render(entries, 'internal');
  assert(!html.includes('適用保留テスト'));
  assert(html.includes('確認待ちテスト'));
});
test('JSON escapes closing script content', async () => {
  const injected = [{...entries[0], publicProfile:{...publicProfile, name:'</script><script>1</script>'}}];
  const html = await render(injected, 'reader');
  assert(!html.includes('</script><script>1</script>'));
  assert(html.includes('\\u003c/script>'));
});
