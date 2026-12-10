import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from audit_titles import classify, public_summary

CATALOG = {"浜松市": {"静岡県"}, "甲府市": {"山梨県"}}


class PrivacyTests(unittest.TestCase):
    def test_title_categories(self):
        pattern = "2025年7月5日　"
        for tail, category in {
            "静岡県浜松市": "mapped_municipality", "静岡県": "prefecture_only",
            "富士山（山梨県）": "mountain", "静岡県西部": "wider",
            "浜松市・甲府市": "multiple", "静岡県甲府市": "unknown",
            "ここから浜松市へ行った": "unknown", "北海道苫小牧市": "municipality_outside_unverified",
        }.items():
            self.assertEqual(classify(pattern+tail,CATALOG),category)
        self.assertEqual(classify("浜松市", CATALOG), "unknown")

    def test_report_cannot_emit_small_event_cells(self):
        record = {"article":{"article_id":"PRIVATE","title":"2025年7月5日　富士山（山梨県）","excerpt":"PRIVATE_SITE"},
                  "observation_id":"PRIVATE_ID","src":"https://example.org/PRIVATE_IMAGE"}
        report = public_summary({"observations":[record,record]}, [])
        self.assertEqual(report["linked_articles"], 1)
        self.assertEqual(report["article_title_category_bands"]["mountain"], "<10")
        encoded = json.dumps(report, ensure_ascii=False)
        for forbidden in ("PRIVATE","2025","富士山","山梨県"):
            self.assertNotIn(forbidden,encoded)

    def test_no_event_data_or_environment_values_delivered_by_app(self):
        for filename in ("index.html","demo.js","app.js","model.js","boundaries.js","prefecture-outlines.js","style.css","representative-photos.js"):
            content = (ROOT/filename).read_text(encoding="utf-8")
            for forbidden in ("portal-data", "title-analysis", "observation_id", "cdn-ak.f.st-hatena.com",
                              "latitude", "longitude", "elevation_band", "precipitation_mm", "article_id"):
                self.assertNotIn(forbidden,content)
        self.assertIn("Object.freeze({})", (ROOT/"representative-photos.js").read_text(encoding="utf-8"))
        e = json.loads((ROOT/"environment.sample.json").read_text(encoding="utf-8"))["environment"]
        self.assertEqual(e.pop("publication_status"),"withheld")
        self.assertTrue(all(value is None for value in e.values()))
