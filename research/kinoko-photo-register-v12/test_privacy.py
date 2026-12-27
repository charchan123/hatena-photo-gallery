# Tiny synthetic JPEG with EXIF GPS and APP1 XMP and APP13 IPTC payload.
from PIL import Image, ImageOps
import io,struct,hashlib
src=Image.new('RGB',(24,18),(90,120,60));ex=Image.Exif();ex[274]=6
ex[34853]={1:'N',2:(0.,0.,1.),3:'E',4:(0.,0.,1.)}
b=io.BytesIO();src.save(b,'JPEG',exif=ex);raw=b.getvalue()
def append(marker,data):return b'\xff'+bytes([marker])+struct.pack('>H',len(data)+2)+data
raw=raw[:2]+append(225,b'http://ns.adobe.com/xap/1.0/\0<synthetic gps/>')+append(237,b'Photoshop 3.0\0synthetic GPS IPTC')+raw[2:]
old=hashlib.sha256(raw).hexdigest()
with Image.open(io.BytesIO(raw)) as im:
 assert im.getexif().get_ifd(34853)
 im=ImageOps.exif_transpose(im).convert('RGB')
 clean=Image.new('RGB',im.size);clean.paste(im)
 out=io.BytesIO();clean.save(out,'JPEG',quality=95)
result=out.getvalue()
with Image.open(io.BytesIO(result)) as im:
 assert im.size==(18,24) and not im.getexif() and not im.info.get('xmp') and not im.info.get('iptc')
 assert b'http://ns.adobe.com/xap' not in result and b'Photoshop 3.0' not in result
 assert hashlib.sha256(raw).hexdigest()==old
# Verify JPEG marker structure until SOS, forbid metadata APP1..APP15, COM. JFIF APP0 allowed.
i=2
while result[i:i+2]!=b'\xff\xda':
 assert result[i]==255
 marker=result[i+1];assert marker!=254 and not 225<=marker<=239
 i+=2+int.from_bytes(result[i+2:i+4],'big')
print('PASS synthetic EXIF GPS, XMP, IPTC removed by fresh-pixel encoding; orientation corrected; source unchanged; metadata markers absent')
