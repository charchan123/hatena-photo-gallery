"""Replay group 9 against the immutable group 8 publication."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess

import pytest

from detail_ui import build_detail_views
from guide_editorial import EDITORIAL_PATH, revision_sha256
from guide_v7 import render_guide, safety

ROOT = Path(__file__).resolve().parents[1]
BASE = "37339d6f56caeff0904e73ed54152662ed25ac45"
RELEASE = "0a66dd0f099b6aa262c9f4ea73e9b5eb7b83e8db"
PUBLISHED = "6e7e302f69479ac6b9cf88f60e96fc06a2ead51e"
EDITS = {
    "ハツタケ": {
        "生育環境": [
            "マツ林",
            "マツ林に発生します。京都府の2002年版レッドデータブックでは、庭園のアカマツやクロマツ林でも発生するとされています。"
        ]
    },
    "ハタケシメジ": {
        "生態": [
            "腐生菌",
            "腐生菌。森林総合研究所の資料では、地中の腐植や木材などを分解して生活するとされています。"
        ]
    },
    "キララタケ": {
        "資料に記載された発生時期": [
            "夏～秋",
            "夏から秋に発生します。ただし、長野県では5月にもキララタケと暫定的に同定された標本が3件採集されています。"
        ]
    },
    "ショウゲンジ": {
        "生育環境": [
            "針・広葉樹林",
            "針葉樹林や広葉樹林に発生します。京都府の資料では、主にアカマツ林に見られ、腐植の少ない里山にも発生するとされています。"
        ]
    },
    "ウラベニガサ": {
        "特徴": [
            "傘は微細な鱗片で覆われ、ヒダは離生・密で白色から肉色となる。柄は中実。",
            "傘は細かな鱗片で覆われ、ひだは柄から離れて密に並び、白色から肉色になります。柄は中が詰まっています。神奈川県の標本では、傘の中央部に細かな鱗片があり、その周辺には放射状の繊維模様が見られました。"
        ]
    }
}
IDS = ["hatutake","hatakesimeji","kiraratake","syougenji","urabenigasa"]
ADDED = {
    "ハツタケ": [
        [
            "kyoto-rdb2002-hatsudake",
            "https://www.pref.kyoto.jp/kankyo/rdb2002/bio/db/fun0047.html"
        ]
    ],
    "ハタケシメジ": [],
    "キララタケ": [
        [
            "yatsugatake-micaceus-2024",
            "https://www.city.chino.lg.jp/uploaded/attachment/39035.pdf#page=7"
        ]
    ],
    "ショウゲンジ": [
        [
            "kyoto-rdb-caperatus",
            "https://www.pref.kyoto.jp/kankyo/rdb/bio/db/fun0044.html"
        ]
    ],
    "ウラベニガサ": [
        [
            "kpm-iryuda-pluteus-028",
            "https://nh.kanagawa-museum.jp/assets/icp/contents/1673154636136/simple/MycotaIryuda01_All_20110330web.pdf#page=37"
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


def test_group9_ledger_retains_previous_releases():
    old = json.loads(git_file(BASE, "data/guide-editorial-overrides.json"))
    new = json.loads(git_file(RELEASE, "data/guide-editorial-overrides.json"))
    assert old["version"] == new["version"] == 1
    assert set(new["entries"]) == set(old["entries"]) | set(IDS)
    assert {k for k in new["entries"] if old["entries"].get(k) != new["entries"][k]} == set(IDS)
    for name in IDS:
        entry = new["entries"][name]
        approval = entry["approval"]
        assert approval["status"] == "approved"
        assert approval["record"] == "guide-editorial-group9-20261208"
        assert approval["revision_sha256"] == revision_sha256(
            {k: v for k, v in entry.items() if k != "approval"}
        )
        if name in old["entries"]:
            former = old["entries"][name]
            assert entry["scientific_name"] == former["scientific_name"]
            assert entry["expected_identity_sha256"] == former["expected_identity_sha256"]
            assert all(entry["fields"][k] == v for k, v in former["fields"].items())
            assert set(entry["fields"]) > set(former["fields"])
            assert entry["additional_sources"][:len(former["additional_sources"])] == former["additional_sources"]
    assert "dokutsurutake" not in new["entries"]


def test_fixed_published_guide_models_and_html(tmp_path, portal):
    before = baseline_views(portal, tmp_path)
    released = tmp_path / "group9-released-editorial.json"
    released.write_bytes(git_file(RELEASE, "data/guide-editorial-overrides.json"))
    after = build_detail_views(portal, editorial_path=released)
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
