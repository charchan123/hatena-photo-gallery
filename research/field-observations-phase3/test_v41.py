import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build_preview import HERE, generate, pack_data, settings


class PublicationPolicy(unittest.TestCase):
    def setUp(self):
        self.fixture=json.loads((HERE/"fixture.json").read_text(encoding="utf-8"))

    def test_nested_restriction_and_opt_in(self):
        out=pack_data(self.fixture,False,{"municipality":True,"species":{
            "shiitake":{"region":False},"demo-new":{"season":False}}})
        ids={row["id"]:i for i,row in enumerate(out["species"])}
        self.assertIn(ids["shiitake"],out["normal"]["all"])
        self.assertNotIn(ids["shiitake"],out["normal"]["22130"])
        self.assertNotIn(ids["demo-new"],out["external"]["19201"])
        self.assertNotIn("22",out["normal"])
        self.assertNotIn("demo-review",ids)
        self.assertEqual(out["species"][ids["demo-new"]]["months"],[])

    def test_public_map_allowlist_and_closed_channels(self):
        policy=dict(prefecture=True,municipality=True,municipal_map=True,diary=True,
                    capture_metadata=True,representative_photos=True,effort_statistics=True)
        edited=copy.deepcopy(self.fixture)
        edited["personal"]["normal"]["99999"]=["demo-review"]
        with TemporaryDirectory() as folder:
            a,b=(Path(folder)/name for name in ("a","b"))
            generate(a,self.fixture,policy)
            generate(b,edited,policy)
            public=a/"public"
            names={path.name for path in public.rglob("*")}
            self.assertNotIn("publication.html",names)
            self.assertNotIn("diary-observations.js",names)
            self.assertIn("boundaries.js",names)
            self.assertNotIn("diary.html",names)
            self.assertNotIn("representative-photos",names)
            self.assertIn("tab-map",(public/"index.html").read_text())
            boundaries=(public/"boundaries.js").read_text()
            self.assertIn("22130",boundaries)
            self.assertNotIn("22213",boundaries)
            for f in public.rglob("*"):
                if f.is_file():
                    self.assertEqual(f.read_bytes(),(b/"public"/f.relative_to(public)).read_bytes())
                    if f.suffix in (".html",".js"):
                        self.assertNotRegex(f.read_text(),r"99999|FAKE-PRIVATE|demo-review|kinoko_diary|accuracyM|latitude|longitude")

    def test_reject_unknown_settings(self):
        for policy in ({"gps":True},{"prefecture":"yes"},{"species":{"shiitake":{"location":True}}}):
            with self.assertRaises(ValueError):
                settings(policy)
