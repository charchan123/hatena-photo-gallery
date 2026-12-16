import json
from pathlib import Path
import unittest
import tempfile
from copy import deepcopy

from build_lab54 import synthetic
from lab54.release import prepare, Staging, require_safe
from prepare_local_media import Media
from live_model import SEASON_RULE


class LabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=synthetic(1),synthetic(2)
        cls.event=dict(result="success",published="fixture-2")

    def test_release(self):
        summary=prepare(self.event,*self.data,"fixture-2")
        self.assertEqual(summary['filter'],SEASON_RULE)
        self.assertEqual(summary['after']-summary['before'],1)
        self.assertGreater(summary['season'],0)
        stage=Staging(summary)
        for action in ('approve','publish','simulate'):
            with self.assertRaises(ValueError):
                stage.preview(action)
        self.assertEqual(stage.preview('prepare')['revision'],1)
        self.assertEqual(stage.preview('simulate')['revision'],2)
        self.assertEqual(stage.preview('rollback')['revision'],1)

    def test_incomplete(self):
        for event in (dict(result="failure"),dict(self.event,published="stale")):
            with self.assertRaises(ValueError):
                prepare(event,*self.data,"fixture-2")
        for change in (lambda d:d['species'].pop(),lambda d:d['species'][0].update(scientific="changed"),
                       lambda d:d.update(source="real"),lambda d:d['daily']['all'].pop('02-29')):
            bad=deepcopy(self.data[1])
            change(bad)
            with self.assertRaises(ValueError):
                prepare(self.event,self.data[0],bad,"fixture-2")

    def test_retirement_and_counts(self):
        diff=dict(needs_review={},photos=dict(removed=0,no_longer_accepted=0,retired_or_deleted=0),
                  representative=dict(removed=[]),events=dict(removed=0),ranks=dict(compared=366))
        for sizes in [[(100,121)],[(100,79)],[(0,0)]]:
            with self.assertRaises(ValueError):
                require_safe(diff,sizes)
        for k in diff["photos"]:
            bad=deepcopy(diff)
            bad['photos'][k]=1
            with self.assertRaises(ValueError):
                require_safe(bad,[(100,100)])

    def test_reuse_review_only_with_unique_id(self):
        with tempfile.TemporaryDirectory() as folder:
            cache=Path(folder)
            key='obs-'+'a'*64
            pair='<figure><img src="review-1.jpg" loading="lazy" alt="確認候補"></figure><p>照合ID '+key+'</p>'
            (cache/'review-1.jpg').write_bytes(b'sample')
            for n,expected in [(1,b'sample'),(2,None)]:
                (cache/'index.html').write_text(pair*n,encoding='utf8')
                self.assertEqual(Media(cache,False).get(dict(observation_id=key,src='')),expected)

    def test_independent_builds(self):
        from build_lab54 import build
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as temp:
            a,b=Path(temp)/"a",Path(temp)/"b"
            build(a)
            def private_change(rev):
                return dict(synthetic(rev),test_only="PRIVATE-CANARY")
            with patch("build_lab54.synthetic",private_change):
                build(b)
            self.assertNotEqual((a/"synthetic1.json").read_bytes(),(b/"synthetic1.json").read_bytes())
            for edition in ("public","personal"):
                def files(root):
                    return {f.relative_to(root):f.read_bytes() for f in (root/edition).rglob("*") if f.is_file()}
                self.assertEqual(files(a),files(b))
                for path,data in files(b).items():
                    self.assertNotIn(b"PRIVATE-CANARY",data)
                    if edition=="public":
                        for token in (b"/api/",b"lab54",b"kinoko_real",b"mockEndpoints",b"sw.js"):
                            self.assertNotIn(token,data)
