"""Synthetic fixtures: geography, photo deduplication, time boundaries and missing data."""
import argparse
import json
from copy import deepcopy
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from analysis import Event, analyze_conditions, compare, headline, inventory, phase
from weather import FIELDS, checked_daily, outside_repo
from weather_report import jma_number


class AnalysisTests(unittest.TestCase):
    def test_title_geography(self):
        day = date(2025,9,3)
        self.assertEqual(headline("2025年9月3日 静岡県浜松市(前編)"),(day,("shizuoka_pref","hamamatsu")))
        self.assertEqual(headline("2025年9月3日 富士山（山梨県）"),(day,("fuji_yamanashi",None)))
        self.assertEqual(headline("2025年9月3日 静岡県"),(day,("shizuoka_pref",None)))
        self.assertEqual(headline("2025年9月3日 浜松市・掛川市"),(day,("unknown",None)))
        self.assertEqual(headline("2025年9月3日 浜松市へ行った"),(day,("unknown",None)))
        self.assertIsNone(headline("2025年9月3日〜5日 浜松市")[0])

    def test_deduplication_and_disagreement(self):
        row = {"observation_id":"a", "gallery_name":"合成種", "mushroom_master_id":"test",
               "classification":{"status":"confirmed_named_mushroom","subject_type":"mushroom",
                                 "subject_state_status":"accepted_subject","taxonomy_match_type":"canonical_exact",
                                 "taxonomy_canonical_name":"合成種"},
               "article":{"title":"2025年9月3日 浜松市","article_id":"post-1"},
               "capture":{"date":"2025-09-03","date_source":"exif"}}
        second, third, fourth, fifth = (deepcopy(row) for _ in range(4))
        second["observation_id"] = "b"
        second["article"]["article_id"] = "post-2"
        third["observation_id"] = "c"
        third["capture"]["date"] = "2000-01-01"
        fourth["observation_id"] = "d"
        fourth["classification"]["status"] = "legacy_review"
        fifth.update(observation_id="e",retired=True)
        portal = {"observations":[row,second,third,fourth,fifth],
                  "subjects":[{"gallery_name":"合成種","mushroom_master_id":"test"}],
                  "summary":{"article_count":2},
                  "reference_data":{"mushroom_master":{"entries":[{"mushroom_id":"test"}]},
                                    "guide_expansion":{"entries":[]},"sources":{"sources":[]}}}
        events, report = inventory(portal,date(2025,12,1))
        self.assertEqual(events,[Event("test",date(2025,9,3),"shizuoka_pref","hamamatsu")])
        self.assertEqual(report["species_day_article_dated"],3)
        self.assertEqual(report["species_day_dated"],2)
        self.assertEqual(report["date_quality"]["date_mismatch"],1)
        second["article"]["title"] = "2025年9月3日 掛川市"
        events, _ = inventory(portal,date(2025,12,1))
        self.assertIsNone(events[0].point)

    def test_lags_exclude_observation_day_and_honor_missing(self):
        day = date(2025,1,1)
        met = {day-timedelta(days=i):(10,15,5,3 if i!=2 else 7) for i in range(1,31)}
        met[day]=(900,900,900,900)
        result = analyze_conditions(day,met)
        self.assertEqual(result["rain_3"],13)
        self.assertEqual(result["mean_30"],10)
        self.assertEqual(result["days_since_5mm"],2)
        self.assertEqual(result["wet_streak"],30)
        met[day-timedelta(days=3)] = (10,15,5,None)
        self.assertEqual(analyze_conditions(day,met)["rain_1"],3)
        self.assertNotIn("rain_3",analyze_conditions(day,met))

    def test_forward_year_split_unseen_species(self):
        def events(year, ids):
            return [Event(str(i),date(year,6,1),"shizuoka_pref","hamamatsu") for i in ids]
        rows = events(2025,range(10)) + events(2026,[0,10]) + events(2027,range(10,30))
        features = {row:{"mean_7":20,"rain_14":50} for row in rows}
        result = compare(rows,features,2026)
        self.assertEqual(result["training_events"],10)
        self.assertEqual(result["evaluated_events"],2)
        self.assertEqual(result["weather"]["known"],1)
        self.assertEqual(result["weather"]["top_5_fraction"],0.5)
        self.assertEqual(result["weather"],result["season"])
        self.assertEqual(phase(date(2024,3,1)),phase(date(2025,3,1)))

    def test_weather_quality_and_zero(self):
        fields = {key:[1,2] for key in FIELDS}
        doc = {"utc_offset_seconds":32400,"daily":{"time":["2025-01-01","2025-01-02"],**fields},
               "daily_units":{key:"mm" if key=="precipitation_sum" else "°C" for key in FIELDS}}
        self.assertEqual(len(checked_daily(doc)),2)
        doc["daily"]["time"][1]="2025-01-03"
        with self.assertRaises(ValueError):
            checked_daily(doc)
        self.assertEqual(jma_number("--",rainfall=True),0)
        self.assertIsNone(jma_number("--"))
        self.assertIsNone(jma_number("3.4]",rainfall=True))

    def test_public_artifacts_have_no_join_keys(self):
        base = Path(__file__).parent
        report = json.loads((base/"results.json").read_text())
        self.assertEqual(report["verified_events"],173)
        self.assertNotIn("capture_years",report["observations"])
        for key in ("species_conditions","species_city_month","observation_id","article_id","elevation","longitude"):
            self.assertNotIn(f'"{key}"',json.dumps(report))
        with TemporaryDirectory() as tmp:
            self.assertEqual(outside_repo(tmp),Path(tmp))
        with self.assertRaises(argparse.ArgumentTypeError):
            outside_repo(str(base/"raw-cache"))


if __name__ == "__main__":
    unittest.main()
