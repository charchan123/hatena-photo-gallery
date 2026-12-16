import copy
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

from analyze import load_observations
from build_preview import HERE, generate, pack_data
from collect import DATASETS, interpret


class Phase3Protection(unittest.TestCase):
    def setUp(self):
        self.fixture = json.loads((HERE / "fixture.json").read_text(encoding="utf-8"))

    def test_public_files_are_independent_of_personal_data(self):
        edited = copy.deepcopy(self.fixture)
        edited["personal"]["normal"].clear()
        edited["personal"]["external"]["99999"] = ["demo-review"]
        edited["species"][-1].update(months=[1], name="FAKE-PRIVATE-SPECIES")
        with TemporaryDirectory() as folder:
            original, changed = Path(folder)/"a", Path(folder)/"b"
            generate(original,self.fixture)
            generate(changed,edited)
            public = original/"public"
            paths = sorted(path.relative_to(public) for path in public.rglob("*") if path.is_file())
            self.assertTrue(set(map(str,paths)).isdisjoint(
                {"diary.js","diary.html","boundaries.js","prefecture-outlines.js"}))
            self.assertIn("FAKE-PRIVATE-SPECIES",(changed/"personal/demo.js").read_text(encoding="utf-8"))
            for path in paths:
                self.assertEqual((public/path).read_bytes(),(changed/"public"/path).read_bytes())
                if path.suffix in {".js",".html"}:
                    self.assertNotRegex((public/path).read_text(encoding="utf-8"),
                        r"FAKE-PRIVATE|demo-review|NAV_BOUNDARIES|22130|19201|latitude|longitude|accuracyM|diary\.html")

    def test_public_field_level_opt_in(self):
        species = self.fixture["species"][1]
        species["disclosure"] = ["identity"]
        output = pack_data(self.fixture,False)
        record = next(r for r in output["species"] if r["id"] == species["id"])
        self.assertNotIn("habitat",record)
        self.assertNotIn("guide",record)
        self.assertNotIn("photographed",record)
        self.assertEqual(record["months"],[])
        self.assertNotIn(output["species"].index(record),output["normal"]["all"])

    def test_actual_gps_has_no_api_call_in_diary(self):
        source = (HERE/"ui/diary.js").read_text()
        self.assertNotRegex(source,r"navigator\.geolocation|getCurrentPosition\(|watchPosition\(|fetch\(")
        keys = re.findall(r'^const (?:KEY|ACTIVE) = real\?"([\w]+)":"([\w]+)";$',source,re.M)
        self.assertEqual(keys,[("kinoko_real_v5_log","kinoko_diary_v4_log"),
                               ("kinoko_real_v5_running","kinoko_diary_v4_running")])

    def test_group_scope_does_not_join_public_observations(self):
        summary = json.loads((HERE/"results.json").read_text())
        self.assertEqual(summary["external_guide"]["target_species"],105)
        self.assertEqual(summary["external_unlisted"]["target_species"],18)
        for key, count in (("main_38",38),("additional_45",45),("all_83",83)):
            cohort = summary["models"][key]
            self.assertEqual(cohort["events"],count)
            models = cohort["models"]
            for version in ("D","E","F"):
                for metric in ("top_5","top_10","mrr"):
                    self.assertEqual(models[version][metric],models["B"][metric])
        self.assertNotRegex((HERE/"results.json").read_text(),r'"(?:token|stamp|latitude|longitude|observation_id|catalogNumber)"\s*:')

    def test_date_precision_and_province_only(self):
        phase2 = SimpleNamespace(exact_day=lambda row: row["eventDate"] if len(row["eventDate"]) == 10 else None,
            coarse=lambda province: "shizuoka" if province == "静岡県" else None,
            CULTIVATED=re.compile("栽培"))
        sample = {"datasetKey":DATASETS["TNS"],"countryCode":"JP","basisOfRecord":"PRESERVED_SPECIMEN",
                  "occurrenceStatus":"PRESENT","speciesKey":9,"acceptedTaxonKey":9,"taxonRank":"SPECIES",
                  "taxonomicStatus":"ACCEPTED","license":"CC_BY_4_0","eventDate":"2024-02-29",
                  "stateProvince":"静岡県","institutionCode":"T","collectionCode":"F","catalogNumber":"FAKE-PRIVATE-A",
                  "decimalLatitude":0,"decimalLongitude":0,"locality":"FAKE-PRIVATE-PLACE","elevation":999}
        kind, clean = interpret(sample,9,phase2,"synthetic",False)
        self.assertEqual(kind,"day")
        self.assertFalse(clean["wild_explicit"])
        self.assertNotIn("FAKE-PRIVATE",str(clean))
        self.assertNotIn("decimalLatitude",clean)
        self.assertEqual(interpret({**sample,"eventDate":"2024-02-01/2024-02-29"},9,phase2,"synthetic",False)[0],"month")
        self.assertEqual(interpret({**sample,"eventDate":"2024"},9,phase2,"synthetic",False)[0],"date_precision")
        self.assertEqual(interpret({**sample,"stateProvince":None},9,phase2,"synthetic",False)[0],"no_prefecture")
        self.assertEqual(interpret({**sample,"habitat":"栽培"},9,phase2,"synthetic",False)[0],"culture_or_cultivation")
        self.assertEqual(interpret({**sample,"license":"CC_BY_NC_4_0"},9,phase2,"synthetic",False)[0],"license")

    def test_duplicate_conflicts_and_shared_accepted_taxon(self):
        row = {"token":"fixture","stamp":"2020-09-01","province":"shizuoka","agency":"TNS"}
        with TemporaryDirectory() as folder:
            path = Path(folder)/"gbif-v3"
            path.mkdir()

            def cache(id,taxon,rows):
                (path/(id+".json")).write_text(json.dumps({"accepted":taxon,"rows":rows}))

            cache("a",1,[row,{**row,"agency":"KPM"}])
            cache("b",2,[{**row,"token":"independent"}])
            _, rows, copies = load_observations(path.parent,["a","b"])
            self.assertEqual(len(rows["a"]),1)
            self.assertEqual(copies["a"],1)
            cache("b",1,[{**row,"token":"independent"}])
            _, rows, _ = load_observations(path.parent,["a","b"])
            self.assertFalse(rows)


if __name__ == "__main__":
    unittest.main()
