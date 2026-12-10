from datetime import date
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from audit_observations import article_context, audit


def observation(observation_id, day, area, status="confirmed_named_mushroom", name="種名"):
    return {
        "observation_id": observation_id,
        "gallery_name": name,
        "mushroom_master_id": "demo",
        "classification": {"status": status, "subject_state_status": "accepted_subject",
                           "taxonomy_match_type": "canonical_exact"},
        "capture": {"date": day},
        "article": {"title": area, "excerpt": "PRIVATE_PLACE", "url": "PRIVATE_ARTICLE"},
        "src": "https://invalid.example/PRIVATE_PHOTO",
    }


class AuditTests(unittest.TestCase):
    def test_isolation_and_duplicate_photos(self):
        rows = [
            observation("SECRET_ID_1", "2025-07-02", "2025年7月1日　静岡県"),
            observation("SECRET_ID_2", "2025-07-02", "2025年7月1日　山梨県"),
            observation("SECRET_ID_3", None, "2025年7月1日　山梨県"),
            observation("SECRET_ID_4", "2025-07-03", "日付なし", "legacy_review"),
            observation("SECRET_ID_5", "2025-07-04", "日付なし", name="種名？"),
        ]
        report = audit({"observations": rows}, date(2026, 12, 6))
        self.assertEqual(report["species_day_observations"], 1)
        self.assertEqual(report["region"], {"地域未確認": "<10"})
        self.assertEqual(report["different_article_dates"], 2)
        self.assertEqual(report["headline_date_only"], 1)
        self.assertEqual(report["missing_capture_date"], 1)
        report_text = json.dumps(report, ensure_ascii=False)
        for value in ("SECRET_ID", "PRIVATE_", "2025-07-02", "観測地点"):
            self.assertNotIn(value, report_text)

    def test_reject_uncertain_article_scope_and_keep_only_prefecture(self):
        self.assertEqual(article_context("2025年7月5日　富士山（山梨県）"), (date(2025, 7, 5), "山梨県"))
        self.assertEqual(article_context("2025年7月5日　静岡県・山梨県"), (date(2025, 7, 5), None))
        self.assertEqual(article_context("2025年7月5日〜6日　静岡県"), (None, None))
        self.assertEqual(article_context("2025年7月5日　静岡県の話"), (date(2025, 7, 5), None))

    def test_environment_example_is_empty_and_ui_has_no_real_data_inputs(self):
        example = json.loads((ROOT / "environment.sample.json").read_text(encoding="utf-8"))
        environment = example["environment"]
        self.assertEqual(environment.pop("publication_status"), "withheld")
        self.assertTrue(all(value is None for value in environment.values()))
        for name in ("index.html", "app.js", "model.js", "demo-data.js", "style.css"):
            contents = (ROOT / name).read_text(encoding="utf-8")
            for forbidden in ("portal-data", "analysis.json", "environment.sample", "observation_id",
                              "cdn-ak.f.st-hatena.com", "latitude", "longitude", "elevation_band"):
                self.assertNotIn(forbidden, contents)


if __name__ == "__main__":
    unittest.main()
