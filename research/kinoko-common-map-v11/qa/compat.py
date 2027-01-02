from suite import *
with sync_playwright() as w:
 b=w.chromium.launch(executable_path=os.environ['CHROMIUM'])
 p=start(b,app);o=start(b,'old')
 with __import__('tempfile').TemporaryDirectory() as tmp:
  d=P(tmp);file=examples/'fuji-8-0.kmap';load(o,file)
  body=o.evaluate("""async pw=>b64(new Uint8Array(await (await crypt($('fixture').files[0],pw,true)).arrayBuffer()))""",secret)
  v1=d/'old.kmenc';v1.write_bytes(base64.b64decode(body));load(p,v1)
  assert p.evaluate("async pw=>(await openMap($('fixture').files[0],pw)).hash",secret)==sha(file.read_bytes())
  load(o,samples/'test.kmenc')
  assert o.evaluate("async pw=>KN.sha(await (await crypt($('fixture').files[0],pw,false)).arrayBuffer())",secret)==sha(decrypt((samples/'test.kmenc').read_bytes()))
  print('envelopes 1.0 to 1.1 and reverse decrypt, bytes OK')
  # Isolated comparison only, no 1.0 export feature.
  load(p,samples/'public.kmap')
  downgraded=p.evaluate("""async()=>{
   const a=await checkPack($('fixture').files[0]),h=structuredClone(a.h);
   delete h.integrity;delete h.common.origin;h.common.version=1;h.revision='K1-'+h.common.source.slice(0,12);
   h.integrity=await KN.sha(enc.encode(JSON.stringify(h)));
   return b64(new Uint8Array(await binary(h,[a.file.slice(a.s.base)]).arrayBuffer()))
  }""")
  downgraded=base64.b64decode(downgraded);v=d/'comparison.kmap';v.write_bytes(downgraded)
  def split(a):
   n=12+int.from_bytes(a[8:12],'little');h=json.loads(a[12:n]);return (h['tiles'],h['dem16'],h['common']['bounds'],a[n:])
  assert split(downgraded)==split((samples/'public.kmap').read_bytes())
  print('public test-only downgrade matched tiles,DEM,bounds')
  for key,files,reader,expected in [
   ('photo',['photo/kn.js','photo/catalog14.js','photo/map14.js'],'Terrain.unpack',[True,False,False,False]),
   ('230',['map230.js'],'MapStore.parsePack',[True,True,False,True]),
   ('238',['map238.js'],'parsePack',[True,True,False,True]),
   ('old',[],'checkPack',[True,True,False,True])]:
   if key=='old':h=o
   else:
    h=b.new_page(offline=True);watch(h)
    (d/"blank.html").write_text("<!doctype html><title>QA</title>");h.goto((d/"blank.html").as_uri())
    h.set_content('<input type=file id=fixture>')
    h.add_script_tag(content='const check=v=>{if(!v)throw Error("check")};')
    for src in files:h.add_script_tag(path=P('ref')/src)
   worked=[]
   for f in [legacy/'fuji.kmap',file,samples/'public.kmap',v]:
    if key=='old':load(h,f)
    else:h.set_input_files('#fixture',f)
    worked.append(h.evaluate('async()=>{try{await '+reader+'(document.querySelector("input#fixture").files[0]);return true}catch{return false}}'))
   print(key,worked);assert worked==expected
 print('events',events);assert not events;b.close()
