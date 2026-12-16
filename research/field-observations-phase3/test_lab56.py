"""Isolation checks. No private files or network needed."""
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import json
import unittest
from unittest.mock import patch
import build_lab54
from build_lab56 import build


def hashes(p):
    return {f.relative_to(p).as_posix():hashlib.sha256(f.read_bytes()).hexdigest()
            for f in p.rglob('*') if f.is_file()}


class Separation56(unittest.TestCase):
    def test_allowlists(self):
        with TemporaryDirectory() as tmp:
            a,b=Path(tmp)/'first',Path(tmp)/'second'
            build(a)
            actual=build_lab54.synthetic
            def changed(version):
                return dict(actual(version),privateMarker='CANARY_FICTITIOUS')
            with patch.object(build_lab54,'synthetic',changed):
                build(b)
            self.assertNotEqual(hashes(a),hashes(b))
            for folder in ['public','personal']:
                self.assertEqual(hashes(a/folder),hashes(b/folder))
            sw=(a/'personal/sw.js').read_text(encoding='utf8')
            assets=json.loads(sw.split('const files=')[1].split(';')[0])
            self.assertEqual(assets,{'/'+k:v for k,v in hashes(a/'personal').items() if k!='sw.js'})
            for k in assets:
                self.assertFalse(k.startswith('/api/') or k.endswith(('.map','.json','.k55')))
            for f in (a/'personal').glob('*.js'):
                s=f.read_text(encoding='utf8')
                for token in ['sessionStorage','navigator.geolocation','innerHTML','document.write','console.log','eval(']:
                    self.assertNotIn(token,s,f.name)
                for line in s.splitlines():
                    if 'localStorage' in line:
                        self.assertTrue('k56-logout' in line or 'flag(' in line)
            self.assertFalse(any(x.name in ('serve.py','boot.js','replica.js') for x in a.rglob('*')))
            with self.assertRaises(FileExistsError):
                build(a)
            self.assertEqual(len(hashes(a/'private')),6)
            for key in hashes(a/'private'):
                x=json.loads((a/'private'/key).read_bytes())
                self.assertEqual(key,f"{x['account']}-{x['revision']}.json")
                self.assertEqual(x['source'],'lab54')
            for item in hashes(a):
                self.assertNotIn(Path(item).suffix, ['.sqlite','.pem','.key','.log','.k55'])
