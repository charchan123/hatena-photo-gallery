"""Exercise the comparison and update protections without any private data."""
from datetime import date, datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from update_live import changes, update


def book(species, normal):
    return {"pages":"public-snapshot","species":species,"asOf":"2026-12-13",
            "forecast":{"all":[{"normal":normal,"reference":[],"stages":{k:"season" for k in normal}}]}}


class UpdateTests(unittest.TestCase):
    def test_diff_with_change_and_identity_warning(self):
        a={"id":"a","name":"A","scientific":"A. one","guide":True,"season":"winter"}
        b={"id":"b","name":"B","scientific":"B. one","guide":True}
        day=date(2026,12,10)
        old=book([a],["a"])
        new=book([dict(a,season="summer",scientific="A. two"),b],["b","a"])
        diff=changes(old,new,{"a":"digest1"},{"a":"digest2","b":"digest3"},
                     ({"p":{}},{"p"},{("a",day)},b""),
                     ({"p":{"retired":True},"q":{}},{"q"},{("b",day)},b""))
        self.assertEqual(diff["photos"],dict(new=1,removed=0,no_longer_accepted=1,newly_accepted=1,retired_or_deleted=1))
        self.assertEqual(diff["events"],dict(new=1,removed=1))
        self.assertEqual(diff["guides"]["changed_fields"]["season"],["a"])
        self.assertEqual(diff["guides"]["added"],["b"])
        self.assertEqual(diff["needs_review"]["identity_changed"],["a"])
        self.assertEqual(diff["ranks"]["normal_changed"],1)
        self.assertEqual(diff["representative"],dict(added=["b"],removed=[],changed=["a"]))

    def test_failure_keeps_existing_site(self):
        with TemporaryDirectory() as root:
            base=Path(root)
            previous=base/"previous"
            previous.mkdir()
            original=previous/"demo.js"
            original.write_text('globalThis.NAV_DATA = {"source":"real","detail":false};\n')
            with patch("update_live.snapshot",side_effect=ValueError("invalid source")):
                with self.assertRaisesRegex(ValueError,"invalid source"):
                    update(previous,base/"new",base/"delta.json",base,datetime.now(timezone.utc),"0"*40)
            self.assertIn('"source":"real"',original.read_text())
            self.assertFalse((base/"new").exists())
