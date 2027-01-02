from suite import *
with sync_playwright() as w:
 b=w.chromium.launch(executable_path=os.environ['CHROMIUM'])
 p=start(b,app,False)
 for folder,number in [(legacy,6),(examples,11)]:
  count=0
  for f in sorted(folder.glob('*.kmap')):
   load(p,f)
   a=p.evaluate('''async()=>{const a=await checkPack($("fixture").files[0]);const img=await mosaic(a,a.s.max);must(img.out.width>0);img.out.width=0;return a.hash}''')
   assert a==sha(f.read_bytes());count+=1
  assert count==number;print('legacy',count)
 f=examples/'fuji-8-0.kmap'
 old=start(b,'old')
 # Known review cases as bounded test fixtures. Only the documented fields change.
 for page in [old,p]:
  load(page,f)
  r=page.evaluate('''async()=>{
   let g=await checkPack($('fixture').files[0]),a=[];
   for(let field of ['label','height']){
    const h=structuredClone(g.h);if(field==='label')h.testLabel='fixture';else{const d=un64(h.dem16);new DataView(d.buffer).setInt16(0,32767,true);h.dem16=b64(d)}
    delete h.integrity;h.integrity=await KN.sha(enc.encode(JSON.stringify(h)));
    try{await checkPack(binary(h,[g.file.slice(g.s.base)]));a.push('accepted')}catch{a.push('rejected')}
   }return a
  }''')
  print('M04',page==old,r);assert r==(['accepted'] if page==old else ['rejected'])*2
 load(p,samples/'public.kmap')
 tests=p.evaluate('''async()=>{
  const g=await checkPack($("fixture").files[0]),results={};
  const cases={
   schema:h=>h.schema=2,unknown:h=>h.extra=true,version:h=>h.common.version=9,kind:h=>h.kind='synthetic',count:h=>h.common.counts.road=-1,
   license:h=>h.common.license='none',title:h=>h.title='<test>',untrusted:h=>h.common.origin.method='official',base:h=>h.common.origin.base='0'.repeat(64),
   edition:h=>h.common.edition='200000',source:h=>h.common.source='1'.repeat(64),region:h=>h.common.bounds[0]=121,
   levels:h=>h.common.levels=[11],crs:h=>h.common.crs='other',interval:h=>h.common.interval=2,range:h=>h.common.bounds.reverse(),
   dem:h=>h.dem16='',missing:h=>delete h.common.origin,ref:h=>h.tiles[0].x+=1,size:h=>h.tiles[0].length+=1,mime:h=>h.tiles[0].mime='image/png',
   offset:h=>h.tiles[0].offset=1,extra:h=>h.tiles[0].test=true,duplicate:h=>h.tiles.push(h.tiles[0]),digest:h=>h.tiles[0].sha256='0'.repeat(64),
   time:h=>h.common.generated='2026-02-30',deep:h=>h.extra=[[[[[[[[[]]]]]]]]],type:h=>h.common.quality='1',text:h=>h.title='a'.repeat(61)
  };
  for(const [k,fn] of Object.entries(cases)){
   const h=structuredClone(g.h);fn(h);delete h.integrity;h.integrity=await KN.sha(enc.encode(JSON.stringify(h)));
   try{await checkPack(binary(h,[g.file.slice(g.s.base)]));results[k]=false}catch{results[k]=true}
  }
  for(const s of ['{"a":1,"a":1}','{"z":1e333}','{"n":-0}','{"n":01}']){
   try{strictHeader(enc.encode(s));results[s]=false}catch{results[s]=true}
  }
  try{strictHeader(new Uint8Array([123,255,125]));results.utf=false}catch{results.utf=true}
  for(const size of [0,12,128*1024*1024,Number.MAX_SAFE_INTEGER]){
   try{await checkPack({size});results[size]=false}catch(e){results[size]=!!e.safe}
  }
  const tiny=new Blob([new Uint8Array(19000)]),zip=await new Response(tiny.stream().pipeThrough(new CompressionStream("gzip"))).blob();
  for(const len of [16562,19000,19500]){
   let ok=true;try{await block({file:zip,start:0,entries:{a:[0,zip.size,len,await KN.sha(await zip.arrayBuffer())]}},'a')}catch{ok=false}
   results["length"+len]=ok===(len===19000)
  }
  return results
 }''')
 print('validation checks',len(tests),[k for k,v in tests.items() if not v]);assert all(tests.values())
 rnd=random.Random(11003)
 cases=[(rnd.uniform(137,140),rnd.uniform(34,37),rnd.choice([0.48,0.5,1,4,8,16,32,32.1]),rnd.randrange(3)) for _ in range(500)]
 p.set_input_files('#source',bases/'chubu.kbase');wait(p,'!lock&&M.names.length===9143')
 ok=p.evaluate('a=>a.map(([x,y,w,q])=>{try{plan(M,square(x,y,w),q);return true}catch{return false}})',cases)
 import math
 for (x,y,k,q),v in zip(cases,ok):
  dy=k/222.64;dx=dy/math.cos(math.radians(y));assert v==(.5<=k<=32 and 137.4+dx<=x<=139.3-dx and 34.5+dy<=y<=36-dy)
 print('seed 11003 extents',sum(ok),len(ok)-sum(ok))
 r=p.evaluate('''async indices=>{
  const file=$('fixture').files[0],ok=[];
  for(let i of indices){const b=new Uint8Array(await file.arrayBuffer());b[i]^=1;
   try{await checkPack(new Blob([b]));ok.push(i)}catch{}}
  return ok
 }''',rnd.sample(range((samples/'public.kmap').stat().st_size),48))
 print('48 single bit integrity checks, accepted',len(r));assert not r
 print('events',events);assert not events;b.close()
