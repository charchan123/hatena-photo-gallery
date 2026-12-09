"""Replay group 7 against the immutable group 6 publication."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess

import pytest

from detail_ui import build_detail_views
from guide_editorial import EDITORIAL_PATH, revision_sha256
from guide_v7 import render_guide, safety

ROOT = Path(__file__).resolve().parents[1]
BASE = "ce2b7a71c9da1e42cb9dcb8450f645a0136220da"
PUBLISHED = "996a04dd5ce61877d6c2e95eaa01d4046addfd28"
EDITS = {
    "ハチノスタケ": {
        "生育環境": [
            "広葉樹の倒木や枯れ枝に発生します。",
            "広葉樹の倒木や枯れ枝に発生します。埼玉県では、タブノキに生えていた個体の採集記録もあります。"
        ]
    },
    "ドクヤマドリ": {
        "特徴": [
            "黄褐色でまんじゅう形の大きな傘。下面は淡黄色～黄褐色の管孔。傷で青く変わった後に褐色になり、柄も黄褐色。",
            "黄褐色でまんじゅう形の大きな傘を持ち、傘の直径は8～20cmほどになります。傘の裏には淡黄色から黄褐色の管孔があり、傷がつくと青く変わり、その後褐色になります。柄も黄褐色です。"
        ]
    },
    "マツタケ": {
        "生態": [
            "菌根菌",
            "菌根菌。アカマツなどの根に菌根を形成し、土の中で菌糸や根、土が一体となった「シロ」と呼ばれる塊をつくります。シロは成長につれて輪のような形に広がることがあります。"
        ]
    },
    "キツネタケ": {
        "生育環境": [
            "林地",
            "林内などに発生します。中央アルプスでは、広葉樹が生える河原や、小石の多い河原の地上で採集された記録もあります。"
        ]
    },
    "ハタケシメジ": {
        "生育環境": [
            "林地、庭園",
            "林内や庭園に発生します。中央アルプスでは、ミズナラ林の地上に群生していた個体が採集されています。"
        ]
    }
}
IDS = ["hatinosutake","dokuyamadori","matutake","kitunetake","hatakesimeji"]
ADDED = {
    "ハチノスタケ": [],
    "ドクヤマドリ": [],
    "マツタケ": [
        [
            "env-matsutake-rdb5",
            "https://ikilog.biodic.go.jp/rl_rdb/a/144.html"
        ]
    ],
    "キツネタケ": [
        [
            "shinshu-nishikoma-fungi-2025",
            "https://soar-ir.repo.nii.ac.jp/record/2002781/files/AFC23-4.pdf"
        ]
    ],
    "ハタケシメジ": [
        [
            "shinshu-nishikoma-fungi-2025",
            "https://soar-ir.repo.nii.ac.jp/record/2002781/files/AFC23-4.pdf"
        ]
    ]
}

def git_file(commit, path):
    return subprocess.check_output(["git", "show", f"{commit}:{path}"], cwd=ROOT)


@pytest.fixture(scope="module")
def portal():
    try:
        return json.loads(git_file(PUBLISHED, "portal-data.json"))
    except subprocess.CalledProcessError:
        pytest.fail("Fetch gh-pages to replay the pinned publication")


def baseline_views(portal, tmp_path):
    display = tmp_path / "group3-base-display.json"
    editorial = tmp_path / "group3-base-editorial.json"
    display.write_bytes(git_file(BASE, "data/taxonomy-display-ja.json"))
    editorial.write_bytes(git_file(BASE, "data/guide-editorial-overrides.json"))
    # Runtime source is separately pinned byte-for-byte by the protected-file
    # checks; only the ledger is permitted to change in this PR.
    return build_detail_views(portal, taxonomy_display_path=display, editorial_path=editorial)


def test_group7_ledger_retains_previous_releases():
    old = json.loads(git_file(BASE, "data/guide-editorial-overrides.json"))
    new = json.loads(git_file("bc04cbf911474967f218209055889df256186a60", "data/guide-editorial-overrides.json"))
    assert old["version"] == new["version"] == 1
    assert set(new["entries"]) == set(old["entries"]) | set(IDS)
    assert {k for k in new["entries"] if old["entries"].get(k) != new["entries"][k]} == set(IDS)
    for name in IDS:
        entry = new["entries"][name]
        approval = entry["approval"]
        assert approval["status"] == "approved"
        assert approval["record"] == "guide-editorial-group7-20261208"
        assert approval["revision_sha256"] == revision_sha256(
            {k: v for k, v in entry.items() if k != "approval"}
        )
        if name in old["entries"]:
            former = old["entries"][name]
            assert entry["scientific_name"] == former["scientific_name"]
            assert entry["expected_identity_sha256"] == former["expected_identity_sha256"]
            for k, v in former["fields"].items():
                if name == "hatinosutake" and k == "生育環境":
                    field = entry["fields"][k]
                    assert field["expected"] == v["expected"]
                    assert field["value"].startswith(v["value"])
                    assert field["sources"][:len(v["sources"])] == v["sources"]
                else:
                    assert entry["fields"][k] == v
            assert set(entry["fields"]) >= set(former["fields"])
            assert entry["additional_sources"][:len(former["additional_sources"])] == former["additional_sources"]
    assert "dokutsurutake" not in new["entries"]


def test_fixed_published_guide_models_and_html(tmp_path, portal):
    before = baseline_views(portal, tmp_path)
    approved = tmp_path / "group7-approved.json"
    approved.write_bytes(git_file("bc04cbf911474967f218209055889df256186a60", "data/guide-editorial-overrides.json"))
    after = build_detail_views(portal, editorial_path=approved)
    assert before.keys() == after.keys()
    assert sum(view["knowledge"] is not None for view in before.values()) == 105
    assert {name for name in before if before[name] != after[name]} == EDITS.keys()
    for name, old in before.items():
        final = after[name]
        if old["knowledge"] is None:
            assert old == final
            continue
        old_html = render_guide(old, old["photos"])
        new_html = render_guide(final, final["photos"])
        if name not in EDITS:
            assert old == final
            assert new_html == old_html
            continue
        expected = deepcopy(old)
        retained = old["knowledge"]["sources"]
        sources = final["knowledge"]["sources"]
        assert sources[:len(retained)] == retained
        added = sources[len(retained):]
        assert [(s["source_id"], s["url"]) for s in added] == [tuple(item) for item in ADDED[name]]
        for source in added:
            assert f'href="{source["url"].replace("&", "&amp;")}"' in new_html
        expected["knowledge"]["sources"].extend(added)
        changed_labels = set()
        for row in expected["knowledge"]["rows"]:
            if row["label"] in EDITS[name]:
                former, approved = EDITS[name][row["label"]]
                assert row["value"] == former
                assert approved in new_html
                row["value"] = approved
                changed_labels.add(row["label"])
        assert changed_labels == set(EDITS[name])
        assert expected == final
        source_only = deepcopy(old)
        source_only["knowledge"]["sources"] = sources
        assert safety(source_only) == safety(final)
        assert safety(source_only, gallery=True) == safety(final, gallery=True)
        assert safety(old) == safety(final)
        assert safety(old, gallery=True) == safety(final, gallery=True)
        assert "ヒメコマツと暮らすキノコ" not in new_html
        assert 'class="notes-flat"' not in new_html
