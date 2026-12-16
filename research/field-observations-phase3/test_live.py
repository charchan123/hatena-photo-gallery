"""CI-safe tests. Never stage the real cache, portal, bundles, logs or diary data."""
import json
from datetime import date
from pathlib import Path
import tempfile
import unittest

from build_live import private, ROOT, encode
from build_preview import generate, HERE
from live_model import aggregate, inventory, ranks, season_words, week, seasonal_stage, annual_profile


def photo(i, title="2025年10月9日静岡県浜松市", **values):
    return dict(observation_id=str(i),src="https://example.invalid/"+str(i),gallery_name="例",
                mushroom_master_id="one",article=dict(title=title,published_at="2026-01-01"),
                capture=dict(date="2025-10-09",date_source="exif"),
                classification=dict(status="confirmed_named_mushroom",subject_type="mushroom",
                                    subject_state_status="accepted_subject",taxonomy_match_type="canonical_exact",
                                    taxonomy_canonical_name="例")) | values


class Live(unittest.TestCase):
    day=date(2026,1,1)

    def test_guard(self):
        with self.assertRaises(ValueError):
            private(ROOT/"test-output")

    def test_exclusions(self):
        photos=[photo(1),photo(2),photo(3,deleted=True),photo(4,retired=True),photo(5,multi_subject=True),
                photo(6,mushroom_master_id="bad"),photo(7,capture={"date":"2025-10-09","date_source":"published"}),
                photo(8,"2025年10月8日静岡県"),photo(9,gallery_name="例？"),photo(10),photo(10),
                photo(11,capture={"date":"2026-01-01","date_source":"exif"}),photo(12,classification={})]
        events,taken,q=inventory({"observations":photos},{"one":"例"},self.day)
        self.assertEqual((len(events),taken,q["accepted"],q["title_mismatch"],q["capture_pending"]),(1,{"one"},2,1,2))
        self.assertEqual(sum(q.values()),len(photos))

    def test_multi_region(self):
        for title,expected in (("静岡県掛川市","shizuoka_pref"),("山梨県","conflict"),("地域不明","conflict")):
            events,_,_=inventory({"observations":[photo(1),photo(2,"2025年10月9日"+title)]},{"one":"例"},self.day)
            self.assertEqual(events, [("one",date(2025,10,9),expected,None)])

    def test_fixed_bins(self):
        self.assertEqual(week(date(2025,12,31),self.day),-1)
        self.assertEqual(week(date(2025,12,25),self.day),-1)
        self.assertEqual(week(date(2025,12,24),self.day),-2)
        self.assertFalse(season_words("北海道で9月の記録"))
        self.assertIn(1,season_words("秋から冬"))

    def test_lanes(self):
        day=date(2024,2,29)
        rows=[("a",day,"shizuoka_pref","22130"),("b",day,"shizuoka_pref","22213")]
        vouchers={k:[(day,"shizuoka")] for k in ("a","e","f")}
        base=ranks(day,"22213",rows,{}, {},{})
        bins,forecast=aggregate(date(2025,2,28),rows,vouchers,{"e":[2],"c":[2]},{"f"},True)
        now=forecast["22213"][0]
        self.assertEqual(base["normal"],["b","a"])
        self.assertEqual(now["normal"],base["normal"])
        self.assertEqual(now["reference"],[["e","both"],["c","literature"],["f","research"]])
        self.assertEqual(bins["22213"]["2024-02"],{"b":1})
        public_bins,portable=aggregate(self.day,rows,vouchers,{},set(),False)
        self.assertEqual(set(portable),{"all"})
        self.assertFalse(public_bins["all"])

    def test_season_levels_keep_sparse_records_and_year_wrap(self):
        self.assertEqual(seasonal_stage([1]),"season")
        self.assertEqual(seasonal_stage([28,42]),"highlight")
        self.assertEqual(seasonal_stage([56]),"season")
        self.assertEqual(seasonal_stage([57]),"all")
        rows=[("winter",date(2024,12,28),"unknown",None)]
        profile=annual_profile(2026,rows)
        self.assertEqual(len(profile),53)
        self.assertEqual(profile[0]["stages"]["winter"],"season")
        self.assertEqual(profile[26]["stages"]["winter"],"all")

    def test_public_invariant(self):
        with tempfile.TemporaryDirectory() as out:
            a,b=Path(out)/"a",Path(out)/"b"
            generate(a)
            fixture=json.loads((HERE/"fixture.json").read_bytes())
            fixture["personal"]["normal"]["99999"]=["never-leak"]
            generate(b,fixture)
            def tree(folder):
                return {p.relative_to(folder):p.read_bytes() for p in folder.rglob("*") if p.is_file()}
            self.assertEqual(tree(a/"public"),tree(b/"public"))
            self.assertFalse((a/"public/live.js").exists())
            self.assertNotIn("never-leak",encode(json.loads((b/"public/demo.js").read_text().split(" = ")[1].strip()[:-1])))


if __name__=="__main__":
    unittest.main()
