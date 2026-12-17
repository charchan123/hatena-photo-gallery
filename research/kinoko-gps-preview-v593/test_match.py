"""Synthetic-only visual similarity evaluation."""
import tempfile
from pathlib import Path
from PIL import Image,ImageDraw
from match_images import signature,candidates
# No imported photographs; generated patterns with an intentionally near-identical burst.
with tempfile.TemporaryDirectory() as t:
 p=Path(t);im=Image.new('RGB',(340,240),'#445b3b');d=ImageDraw.Draw(im);d.rectangle((140,100,182,200),fill='#ded1a4');d.ellipse((65,25,265,135),fill='#ad4b31')
 for i in range(9):d.ellipse((85+i*17,50+i%3*13,95+i*17,61+i%3*13),fill='white')
 im.save(p/'original.jpg',quality=95);(p/'copy.jpg').write_bytes((p/'original.jpg').read_bytes())
 im.resize((170,120)).save(p/'resized.jpg',quality=50);im.crop((25,12,315,227)).save(p/'cropped.jpg',quality=75)
 burst=im.copy();ImageDraw.Draw(burst).ellipse((200,85,210,95),fill='white');burst.save(p/'burst.jpg',quality=95)
 blank=Image.new('RGB',(340,240),'blue');ImageDraw.Draw(blank).rectangle((10,20,120,110),fill='yellow');blank.save(p/'different.jpg')
 q=signature(p/'original.jpg');r=candidates(q,{n:signature(p/(n+'.jpg')) for n in ['copy','resized','cropped','burst','different']})
 assert r[0]['id']=='copy' and r[0]['exact']
 assert any(x['id']=='resized' and not x['exact'] for x in r)
 assert any(x['id']=='burst' and not x['exact'] for x in r)
 assert not any(x['id']=='different' for x in r)
 amb=candidates(q,{n:signature(p/(n+'.jpg')) for n in ['resized','burst']});assert all(x['confidence']=='曖昧・複数候補' for x in amb)
 print('Candidates:',r);print('Ambiguous:',amb)
 print('PASS exact, resize/compression, near-burst ambiguity; crop result is a candidate only if threshold passes.')
