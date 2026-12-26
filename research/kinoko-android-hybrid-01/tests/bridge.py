import json,os,subprocess,sys,hashlib,io,struct
from pathlib import Path
from PIL import Image,ImageDraw
from playwright.sync_api import sync_playwright
rows=[json.loads(v) for v in Path(os.environ['SYNTHETIC_FIXTURE']).read_text().splitlines()]
assert len(rows)==8 and all(d['real']==False for d in rows)
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.environ['CHROMIUM'],args=['--no-sandbox'])
    p=b.new_page(offline=True)
    p.on('console',lambda m: print(m.text))
    assert p.evaluate(Path('tests/pwa463.js').read_text(),rows)==8
    print("PASS #230 replay and map selection, 8 synthetic traces, segment distances, clock correction, no ambiguous photo link")
    b.close()
header=dict(schema=1,kind='local',style='topo',title='人工格子',attribution='合成格子・実地形なし',revision='1',tiles=[])
body=b''
for z in (13,14):
    im=Image.new('RGB',(256,256),'#edf4ea')
    g=ImageDraw.Draw(im)
    for k in range(0,256,16):
        g.line((k,0,k,255),fill='#b7cdbc');g.line((0,k,255,k),fill='#b7cdbc')
    out=io.BytesIO();im.save(out,format='PNG')
    blob=out.getvalue()
    for x in [-1,0]:
        for y in [-1,0]:
            header['tiles'].append(dict(z=z,x=(1<<(z-1))+x,y=(1<<(z-1))+y,offset=len(body),length=len(blob),mime='image/png',sha256=hashlib.sha256(blob).hexdigest()))
            body+=blob
raw=json.dumps(header).encode()
f=Path('build/lab3/grid.kmap')
f.write_bytes(b'KNMAP42\n'+struct.pack('<I',len(raw))+raw+body)
subprocess.run([sys.executable,'tests/panel.py',str(f)],check=True)
