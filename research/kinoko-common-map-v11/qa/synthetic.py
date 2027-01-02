from suite import *
import gzip
with sync_playwright() as w:
 b=w.chromium.launch(executable_path=os.environ['CHROMIUM'])
 p=start(b,app,False)
 # Lab-only fabricated cell. Does not enter the trusted source registry.
 raw=struct.pack('<8281h',*[100+i*2+j for j in range(91) for i in range(91)])
 for a in [[1,'road','A',0,[[13001000,3001000,13004000,3004000]]],[2,'trail','B',0,[[13002000,3004000,13003000,3002000]]]]:
  raw+=json.dumps(a,separators=(',',':')).encode()+b'\n'
 g=gzip.compress(raw,mtime=0)
 val=p.evaluate("""async bytes=>{
  const f=new Blob([new Uint8Array(bytes)]);
  const key='2600_600',m={bounds:[130,30,130.05,30.05],entries:{[key]:[0,f.size,RAW,await KN.sha(await f.arrayBuffer())]},file:f,start:0};
  const r=plan(m,square(130.025,30.025,1),0),d=await localData(m,r,async()=>{});
  must(d.features.length===2&&Math.abs(d.elevation(130.025,30.025)-235)<.001);
  let s=r.levels[0],screen=await drawLevel(d,r,s,'normal',async()=>{}),tiles=[],payload=[],offset=0;
  for(let j=0;j<s.h;j++)for(let i=0;i<s.w;i++){
   const c=canvas(256,256);c.getContext('2d').drawImage(screen,-256*i,-256*j);
   const img=un64(c.toDataURL('image/jpeg').split(',')[1]);
   tiles.push({z:s.z,x:s.x+i,y:s.y+j,offset,length:img.length,mime:'image/jpeg',sha256:await KN.sha(img)});
   offset+=img.length;payload.push(img)
  }
  const fixture=binary({schema:1,kind:'synthetic',style:'topo',title:'Synthetic road test',attribution:'synthetic QA only',revision:'LAB',tiles,dem16:b64(new Uint8Array(d.grid.buffer))},payload);
  return b64(new Uint8Array(await fixture.arrayBuffer()))
 }""".replace('RAW',str(len(raw))),list(g))
 target=samples/'lab-only.kmap';target.write_bytes(base64.b64decode(val));load(p,target)
 assert p.evaluate('''async()=>{try{await checkPack($('fixture').files[0]);return false}catch{return true}}''')
 print('synthetic 91x91 grid, road, trail, 235 m reference and unsupported lab map rejected')
 # Keep a mismatched fixed-size base in memory; public fixed source cannot be replaced.
 assert p.evaluate("""async()=>{let f=M.file,x=new Uint8Array(await f.arrayBuffer());x[x.length-33]^=1;
  const bad=new Blob([x.slice(0,-32),await crypto.subtle.digest('SHA-256',x.slice(0,-32))]);
  try{await setBase(bad);return false}catch{return M.file===f}}""")
 print('self-checksummed alternate source did not replace fixed base')
 p.evaluate("center(138.7274,35.36,'公開試験');$('width').value='8';$('quality').selectedIndex=2;choose();$('build').click()")
 wait(p,'!lock&&active');p.evaluate('zoom(1.6)');snap(p,'10-public-detail')
 assert not events;b.close()
