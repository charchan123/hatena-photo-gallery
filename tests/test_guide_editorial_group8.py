"""Replay group 8 against the immutable group 7 publication."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess

import pytest

from detail_ui import build_detail_views
from guide_editorial import EDITORIAL_PATH, revision_sha256
from guide_v7 import render_guide, safety

ROOT = Path(__file__).resolve().parents[1]
BASE = "bc04cbf911474967f218209055889df256186a60"
PUBLISHED = "44a30fc6027d5d09da7974188924d894b81a8b46"
EDITS = {
    "ドクヤマドリ": {
        "生態": [
            "未確認",
            "厚生労働科学研究の報告書では、外生菌根菌として扱われています。"
        ]
    },
    "キツネタケ": {
        "生態": [
            "菌根菌",
            "菌根菌。大阪市立自然史博物館の図鑑では、マツやナラ、カシなどと共生することが紹介されています。マツの盆栽から発生することもあるそうです。"
        ]
    },
    "ハタケシメジ": {
        "資料に記載された発生時期": [
            "秋",
            "秋に発生します。ただし、岐阜県森林研究所の資料では、梅雨の6月頃にも発生することがあるとされています。"
        ]
    },
    "アミガサタケ": {
        "生態": [
            "未確認",
            "国内の研究では、広い意味でのアミガサタケを対象に、植物の細い根に菌糸が付着していたことや、分離した菌に木材成分のリグニンを分解する能力があることが報告されています。掲載種の栄養の取り方は未確認です。"
        ]
    },
    "キララタケ": {
        "生態": [
            "未確認",
            "北米の研究では、キララタケの掲載学名で同定された菌が、カバノキの木材を腐朽させることが報告されています。"
        ]
    }
}
IDS = ["dokuyamadori","kitunetake","hatakesimeji","amigasatake","kiraratake"]
ADDED = {
    "ドクヤマドリ": [
        [
            "mhlw-research-venenatus",
            "https://mhlw-grants.niph.go.jp/system/files/report_pdf/202323005A-buntan6.pdf"
        ]
    ],
    "キツネタケ": [
        [
            "omnh-laccaria-laccata",
            "https://www2.omnh.jp/CGI/Guide/Guide.exe?A_G91=%2A&Q=N%3A10184&S=2"
        ]
    ],
    "ハタケシメジ": [
        [
            "ffpri-hatake-manual",
            "https://www.ffpri.go.jp/pubs/various/documents/tokuyou-manual.pdf"
        ]
    ],
    "アミガサタケ": [
        [
            "msj-morel-broad-62",
            "https://www.jstage.jst.go.jp/article/msj7abst/62/0/62_90/_pdf"
        ]
    ],
    "キララタケ": [
        [
            "madhosingh-1962-micaceus",
            "https://phytopath.ca/wp-content/uploads/cpds-archive/vol42/CPDS_Vol_42_No_3_1962.pdf#page=59"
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


def test_group8_ledger_retains_previous_releases():
    old = json.loads(git_file(BASE, "data/guide-editorial-overrides.json"))
    new = json.loads(git_file("37339d6f56caeff0904e73ed54152662ed25ac45", "data/guide-editorial-overrides.json"))
    assert old["version"] == new["version"] == 1
    assert set(new["entries"]) == set(old["entries"]) | set(IDS)
    assert {k for k in new["entries"] if old["entries"].get(k) != new["entries"][k]} == set(IDS)
    for name in IDS:
        entry = new["entries"][name]
        approval = entry["approval"]
        assert approval["status"] == "approved"
        assert approval["record"] == "guide-editorial-group8-20261208"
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
    approved = tmp_path / "group8-approved.json"
    approved.write_bytes(git_file("37339d6f56caeff0904e73ed54152662ed25ac45", "data/guide-editorial-overrides.json"))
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
        if name == "ドクヤマドリ":
            assert old["food_safety_status"] == final["food_safety_status"] == "poisonous_confirmed"
            assert safety(old, gallery=True) != safety(final, gallery=True)
        else:
            assert safety(old) == safety(final)
            assert safety(old, gallery=True) == safety(final, gallery=True)
        assert "ヒメコマツと暮らすキノコ" not in new_html
        assert 'class="notes-flat"' not in new_html
