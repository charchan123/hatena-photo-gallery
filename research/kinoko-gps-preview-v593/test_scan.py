"""Synthetic only. No user files or real coordinates. Mock ExifTool protocol plus full scanner pipeline."""
import tempfile, pathlib, json, threading, hashlib, os, sys, sqlite3, unittest
from photo_scan import *
def meta(**kw):
    m={'File:FileType':'JPEG','IFD0:Model':'SYNTH-CAMERA','ExifIFD:DateTimeOriginal':'2025:10:12 09:00:00','ExifIFD:OffsetTimeOriginal':'+09:00','GPS:GPSLatitude':1.25,'GPS:GPSLatitudeRef':'S','GPS:GPSLongitude':2.5,'GPS:GPSLongitudeRef':'W','GPS:GPSAltitude':0,'GPS:GPSAltitudeRef':0}
    m.update(kw);return m
class Scan(unittest.TestCase):
    def test_parse(self):
        m=parse_meta(meta());self.assertEqual((m['lat'],m['lon'],m['alt']),(-1.25,-2.5,0));self.assertEqual(m['offset'],'+09:00')
        m=parse_meta(meta(**{'GPS:GPSLatitudeRef':'?','GPS:GPSAltitudeRef':1,'GPS:GPSAltitude':42,'ExifIFD:DateTimeOriginal':'0000:00:00 00:00:00','ExifIFD:OffsetTimeOriginal':'+99:00'}))
        self.assertIsNone(m['lat']);self.assertIsNone(m['lon']);self.assertEqual(m['alt'],-42);self.assertIsNone(m['date']);self.assertIsNone(m['offset'])
        self.assertFalse(parse_meta({'File:FileType':'JPEG'})['exif'])
        self.assertTrue(parse_meta({})['error'])
    def test_scan(self):
        with tempfile.TemporaryDirectory() as t:
            p=P(t);root=p/'photos';root.mkdir();out=p/'out';(root/'sub').mkdir()
            for n,b in [('a.jpg',b'jpeg1'),('a.RW2',b'raw1'),('sub/dup.jpg',b'jpeg1'),('sub/無位置.jpg',b'jpeg2'),('time.jpg',b'jpeg3'),('bad.jpg',b'bad'),('video.mp4',b'video')]:
                (root/n).write_bytes(b)
            original={x.relative_to(root):(x.read_bytes(),x.stat().st_mtime_ns) for x in root.rglob('*') if x.is_file()}
            seen=[]
            def reader(exe,paths,stop):
                seen.extend(paths);result=[]
                for f in paths:
                    m=meta()
                    if f.suffix=='.RW2':m['File:FileType']='RW2'
                    if f.name=='無位置.jpg':m={k:v for k,v in m.items() if not k.startswith('GPS:')}
                    if f.name=='time.jpg':m={'File:FileType':'JPEG'}
                    if f.name=='bad.jpg':m={'File:Error':'secret ignored'}
                    result.append(parse_meta(m))
                return result
            r=run(root,out,'fake',reader=reader,private=True,progress=lambda _:None)
            self.assertEqual((r['total_photos'],r['jpeg'],r['raw'],r['gps'],r['altitude'],r['capture_time'],r['analysis_errors'],r['exact_duplicate_extra_files'],r['raw_jpeg_candidate_groups']),(6,5,1,3,3,4,1,1,1))
            self.assertEqual(len(json.loads((out/'PRIVATE-review.json').read_text())['photos']),4)
            share=(out/'summary-shareable.json').read_text()+(out/'summary-shareable.html').read_text()
            for secret in ['GPSLatitude','-1.25','-2.5','無位置','private.sqlite3','jpeg1',str(root)]:self.assertNotIn(secret,share)
            seen.clear();run(root,out,'fake',reader=reader,progress=lambda _:None)
            self.assertEqual(len(seen),1) # failures retried; completed files resumed
            for x,(b,m) in original.items():self.assertEqual(((root/x).read_bytes(),(root/x).stat().st_mtime_ns),(b,m))
            with self.assertRaises(SafeError):run(root,root/'out','fake',reader=reader)
            # changing filename content invalidates previous result; missing file removed after full scan.
            (root/'a.jpg').write_bytes(b'changed');(root/'sub/dup.jpg').unlink()
            seen.clear();r=run(root,out,'fake',reader=reader,progress=lambda _:None)
            self.assertEqual(r['total_photos'],5);self.assertEqual(r['exact_duplicate_extra_files'],0);self.assertEqual(len(seen),2)
    def test_cancel_large(self):
        with tempfile.TemporaryDirectory() as t:
            p=P(t);root=p/'photos';root.mkdir();out=p/'out';stop=threading.Event()
            for i in range(1200):(root/f'{i:04}.jpg').write_bytes(str(i).encode())
            def reader(exe,paths,stop):
                return [parse_meta(meta()) for _ in paths]
            def progress(s):
                if s.startswith('処理 24 '):stop.set()
            with self.assertRaises(Cancelled):run(root,out,'fake',stop,progress,reader=reader)
            self.assertEqual(json.loads((out/'summary-shareable.json').read_text())['parsed'],24)
            r=run(root,out,'fake',reader=reader,progress=lambda _:None)
            self.assertEqual((r['parsed'],r['unprocessed']),(1200,0))
    def test_synthetic_jpeg_exif(self):
        # Actual JPEG with invented Exif GPS, not an actual photo. Validate metadata conversion.
        try:
            from PIL import Image, TiffImagePlugin, ExifTags
        except ImportError:self.skipTest("Pillow unavailable")
        with tempfile.TemporaryDirectory() as t:
            p=P(t)/'synthetic.jpg';im=Image.new('RGB',(16,16),'green');e=Image.Exif()
            e[272]='SYNTH-CAMERA'
            e[34665]={36867:'2025:10:12 09:00:00',36881:'+09:00'}
            R=TiffImagePlugin.IFDRational
            e[34853]={1:'S',2:(R(1),R(15),R(0)),3:'W',4:(R(2),R(30),R(0)),5:0,6:R(0)}
            im.save(p,exif=e)
            with Image.open(p) as photo:
                x=photo.getexif();g=x.get_ifd(34853);times=x.get_ifd(34665)
                degrees=lambda v:float(v[0])+float(v[1])/60+float(v[2])/3600
                m=parse_meta({'File:FileType':'JPEG','IFD0:Model':x[272],
                    'GPS:GPSLatitude':degrees(g[2]),'GPS:GPSLatitudeRef':g[1],
                    'GPS:GPSLongitude':degrees(g[4]),'GPS:GPSLongitudeRef':g[3],
                    'GPS:GPSAltitude':float(g[6]),'GPS:GPSAltitudeRef':g[5][0] if isinstance(g[5],bytes) else g[5],
                    'ExifIFD:DateTimeOriginal':times[36867],'ExifIFD:OffsetTimeOriginal':times[36881]})
            self.assertEqual((m['lat'],m['lon'],m['alt'],m['offset']),(-1.25,-2.5,0,'+09:00'))
    @unittest.skipIf(os.name=='nt','POSIX executable protocol test')
    def test_exif_subprocess(self):
        with tempfile.TemporaryDirectory() as t:
            p=P(t);exe=p/'mock';exe.write_text('#!'+sys.executable+'\nimport sys,json\nprint(json.dumps([{"SourceFile":x,"File:FileType":"JPEG"} for x in sys.stdin.read().splitlines()]))\n');exe.chmod(0o700)
            f=p/'合 成.jpg';f.write_bytes(b'')
            self.assertEqual(exif_batch(exe,[f],threading.Event())[0]['format'],'JPEG')
if __name__=='__main__':unittest.main(verbosity=2)
