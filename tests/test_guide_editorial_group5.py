"""Replay group 5 against immutable inputs and the approved group 4 ledger."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess

import pytest

from detail_ui import build_detail_views
from guide_editorial import EDITORIAL_PATH, revision_sha256
from guide_v7 import render_guide, safety

ROOT = Path(__file__).resolve().parents[1]
BASE = "dcd8bf2ecfd115005c1bc4358298c873e9c30b27"
PUBLISHED = "2cf2d8889a8f160bd62a022e2556938be1379ac2"
EDITS = {
    "ホテイシメジ": {
        "資料に記載された発生時期": [
            "秋",
            "秋に発生します。ただし、中央アルプスでは7月下旬にも採集された記録があり、夏にも見られることがあります。"
        ]
    },
    "カニノツメ": {
        "資料に記載された発生時期": [
            "秋",
            "秋に発生します。ただし、山口県では12月にも採集・確認された記録があり、冬にも見られることがあります。"
        ]
    },
    "ヒロメノトガリアミガサタケ": {
        "特徴": [
            "細長く尖った傘を持ち、主要な網目が比較的少なく、黄色系の傘を示すアミガサタケ属の種。",
            "細長く尖った黄色系の傘を持ち、主な網目が比較的少ないキノコです。柄の根元は、傷がついたり成長したりすると橙赤色を帯びることがあります。"
        ]
    },
    "クチベニタケ": {
        "生育環境": [
            "林内切通し、裸地、路傍",
            "林内の切り通しや裸地、道端などに発生します。中央アルプスでは、ミズナラ林やミズナラとカラマツが混じる林の地上で採集された記録もあります。"
        ]
    },
    "マクキヌガサタケ": {
        "特徴": [
            "白い中空の柄が伸び、傘の裏から網目のある幕が柄の途中まで垂れます。",
            "幼いときは白っぽい卵形で、成長すると外皮が裂けて白い中空の柄が伸びます。傘の裏から網目のある幕が柄の途中まで垂れ、幕の縁はぎざぎざしています。"
        ]
    }
}
IDS = ["hoteishimeji","kaninotume","hiromenotogariamigasatake","kutibenitake","makukinugasatake"]
ADDED = {
    "ホテイシメジ": [
        [
            "shinshu-nishikoma-fungi-2025",
            "https://soar-ir.repo.nii.ac.jp/record/2002781/files/AFC23-4.pdf"
        ]
    ],
    "カニノツメ": [
        [
            "yamaguchi-fungi",
            "https://www.city.shimonoseki.lg.jp/uploaded/attachment/16861.pdf"
        ]
    ],
    "ヒロメノトガリアミガサタケ": [],
    "クチベニタケ": [],
    "マクキヌガサタケ": []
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


def test_group5_ledger_retains_previous_releases():
    old = json.loads(git_file(BASE, "data/guide-editorial-overrides.json"))
    new = json.loads(git_file("9fba12dcd2781edcb0c5b9655b6fef9726b69f87", "data/guide-editorial-overrides.json"))
    assert old["version"] == new["version"] == 1
    assert set(new["entries"]) == set(old["entries"]) | set(IDS)
    assert {k for k in new["entries"] if old["entries"].get(k) != new["entries"][k]} == set(IDS)
    for name in IDS:
        entry = new["entries"][name]
        approval = entry["approval"]
        assert approval["status"] == "approved"
        assert approval["record"] == "guide-editorial-group5-20261208"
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
    approved = tmp_path / "group5-approved.json"
    approved.write_bytes(git_file("9fba12dcd2781edcb0c5b9655b6fef9726b69f87", "data/guide-editorial-overrides.json"))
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
        assert safety(old) == safety(final)
        assert safety(old, gallery=True) == safety(final, gallery=True)
        assert "ヒメコマツと暮らすキノコ" not in new_html
        assert 'class="notes-flat"' not in new_html
