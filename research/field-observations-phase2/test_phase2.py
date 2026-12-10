from datetime import date
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from compare import assemble_external, circular, external_scores, season_words, track_metrics
from external import ALLOWED_CACHE_FIELDS, DATASETS, coarse, exact_day, interpret, save


class StudyTests(unittest.TestCase):
    def setUp(self):
        self.row={"datasetKey":DATASETS["TNS"],"countryCode":"JP","basisOfRecord":"PRESERVED_SPECIMEN",
                  "occurrenceStatus":"DETECTED","speciesKey":52,"acceptedTaxonKey":52,"taxonRank":"SPECIES",
                  "taxonomicStatus":"ACCEPTED","license":"http://creativecommons.org/licenses/by/4.0/legalcode",
                  "year":2025,"month":9,"day":20,"eventDate":"2025-09-20","stateProvince":"静岡県",
                  "institutionCode":"EXAMPLE","collectionCode":"F","catalogNumber":"private",
                  "decimalLatitude":12.0,"decimalLongitude":13.0,"locality":"never retained",
                  "habitat":"倒木"}

    def test_allowlist_extract(self):
        status,row=interpret(self.row,52)
        self.assertEqual(status,"usable")
        self.assertEqual(set(row),ALLOWED_CACHE_FIELDS)
        self.assertEqual(row["province"],"shizuoka")
        self.assertEqual(row["substrate"],["wood"])
        self.assertFalse(row["wild"])
        self.assertNotIn("private",json.dumps(row))

    def test_cultivation_taxonomy_range_and_prefecture_rejected(self):
        for extra,reason in [({"occurrenceRemarks":"culture collection"},"cultivation_or_culture"),
                             ({"eventDate":"2025-09-20/2025-09-21"},"no_exact_day"),
                             ({"acceptedTaxonKey":53},"taxon_scope"),
                             ({"stateProvince":"浜松市"},"no_prefecture"),
                             ({"license":"CC BY-NC 4.0"},"license")]:
            self.assertEqual(interpret({**self.row,**extra},52),(reason,None))
        self.assertEqual(coarse("Yamanashi Prefecture"),"yamanashi")
        self.assertIsNone(exact_day({**self.row,"eventDate":"2025-09"}))

    def test_voucher_duplicates_and_ambiguous_species(self):
        _,row=interpret(self.row,52)
        with TemporaryDirectory() as tmp:
            cache=Path(tmp); (cache/"gbif-v2").mkdir()
            data={"accepted":52,"match":"exact_name","flags":{},"total":2,"returned":2,
                  "query_at_utc":"2000-01-01","rows":[row,row]}
            save(cache/"gbif-v2/a.json",data)
            records,summary=assemble_external(cache,{"a"})
            self.assertEqual(len(records["a"]),1)
            self.assertEqual(summary["counts"]["duplicate_or_mirrored_vouchers"],1)
            save(cache/"gbif-v2/b.json",data)
            self.assertEqual(assemble_external(cache,{"a","b"})[0],{})

    def test_only_positive_reference_data(self):
        d=date(2026,1,1)
        self.assertEqual(circular(d,date(2025,12,31)),1)
        self.assertEqual(season_words("秋〜春"),{9,10,11,12,1,2,3,4,5})
        self.assertEqual(season_words("富士山の一観察"),set())
        out=external_scores(d,"unknown",{"a":[(date(2025,1,1),"japan_other")]})
        self.assertGreater(out["a"],0)
        self.assertLessEqual(out["a"],.25)
        self.assertEqual(track_metrics([("x",{}),("y",{"a":2,"y":1})]),
            {"covered":1,"top_5":1,"top_10":1,"mrr":.25,"coverage":.5,
             "median_candidates":1.0,"no_candidate_events":1})

    def test_public_results_contract(self):
        obj=json.loads((Path(__file__).parent/"results.json").read_text())
        fixed=obj["models"]["phase1_fixed"]
        self.assertEqual((fixed["days"],fixed["events"]),(8,38))
        self.assertEqual((fixed["models"]["A"]["covered"],fixed["models"]["A"]["top_5"]),(16,7))
        self.assertEqual(fixed["models"]["C"]["median_candidates"],fixed["models"]["E"]["median_candidates"])
        for name in ("observation_id","article_id","token","catalogNumber","decimalLatitude","decimalLongitude","eventDate"):
            self.assertNotIn(f'"{name}"',json.dumps(obj))


if __name__=="__main__":
    unittest.main()
