"""Replay group 4 against the exact group 3 publication."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess

import pytest

from detail_ui import build_detail_views
from guide_editorial import EDITORIAL_PATH, revision_sha256
from guide_v7 import render_guide, safety

ROOT = Path(__file__).resolve().parents[1]
BASE = "cf9dd4da2e3157dace7aafb6c9a46447f99f9332"
PUBLISHED = "2cf2d8889a8f160bd62a022e2556938be1379ac2"
EDITS = {
    "ハチノスタケ": {
        "特徴": [
            "傘は半円形から腎臓形で、小さな鱗片が密生します。傘の裏にはハチの巣のような管孔があり、柄は短いです。",
            "傘は半円形から腎臓形で、小さな鱗片が密生しますが、古くなると鱗片が取れることがあります。傘の裏にはハチの巣のような管孔があり、柄は短いです。"
        ]
    },
    "ホテイシメジ": {
        "生態": [
            "未確認",
            "スウェーデンの森林調査では、地上性の腐生菌として扱われています。キノコに含まれる炭素や窒素を分析し、栄養の取り方を調べる研究も行われています。"
        ]
    },
    "ハツタケ": {
        "生態": [
            "外生菌根菌",
            "外生菌根菌。国内の研究では、クロマツの根に菌根を形成していることが確認されています。根先からは菌糸が束になって伸びており、地上に見えるキノコだけでなく、地下でも樹木と関わりながら暮らしています。"
        ]
    },
    "シイタケ": {
        "生態": [
            "腐生菌",
            "腐生菌。栽培したシイタケを使った実験では、傘の下のすき間が狭くても、胞子が傘の真下だけでなく、その外側まで広がることが確認されています。キノコ自身が生み出す空気の流れが、胞子の散布に役立っています。"
        ]
    }
}
IDS = ["hatinosutake","hoteishimeji","hatutake","shiitake"]
ADDED = {
    "ハチノスタケ": [
        [
            "sotome-neofavolus-2013",
            "https://doi.org/10.1007/s13225-012-0213-6"
        ]
    ],
    "ホテイシメジ": [
        [
            "taylor-fungal-isotopes-2003",
            "https://doi.org/10.1046/j.1469-8137.2003.00838.x"
        ]
    ],
    "ハツタケ": [
        [
            "endo-deliciosi-roots-2020",
            "https://www.jstage.jst.go.jp/article/mycosci/61/6/61_MYC61293/_pdf"
        ]
    ],
    "シイタケ": [
        [
            "dressaire-spore-airflows-2016",
            "https://pmc.ncbi.nlm.nih.gov/articles/PMC4801285/"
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


def test_group4_ledger_retains_previous_releases():
    old = json.loads(git_file(BASE, "data/guide-editorial-overrides.json"))
    new = json.loads(git_file("dcd8bf2ecfd115005c1bc4358298c873e9c30b27", "data/guide-editorial-overrides.json"))
    assert old["version"] == new["version"] == 1
    assert set(new["entries"]) == set(old["entries"]) | set(IDS)
    assert {k for k in new["entries"] if old["entries"].get(k) != new["entries"][k]} == set(IDS)
    for name in IDS:
        entry = new["entries"][name]
        approval = entry["approval"]
        assert approval["status"] == "approved"
        assert approval["record"] == "guide-editorial-group4-20261208"
        assert approval["revision_sha256"] == revision_sha256(
            {k: v for k, v in entry.items() if k != "approval"}
        )
    for name, label in (("hatinosutake", "特徴"), ("hoteishimeji", "生態")):
        former = deepcopy(old["entries"][name])
        revised = deepcopy(new["entries"][name])
        assert revised["additional_sources"][:-1] == former["additional_sources"]
        revised["additional_sources"] = revised["additional_sources"][:-1]
        if label in former["fields"]:
            assert revised["fields"][label]["expected"] == former["fields"][label]["expected"]
            revised["fields"][label] = former["fields"][label]
        else:
            revised["fields"].pop(label)
        revised["approval"] = former["approval"]
        assert revised == former
    assert "dokutsurutake" not in new["entries"]


def test_fixed_published_guide_models_and_html(tmp_path, portal):
    before = baseline_views(portal, tmp_path)
    approved = tmp_path / "group4-approved.json"
    approved.write_bytes(git_file("dcd8bf2ecfd115005c1bc4358298c873e9c30b27", "data/guide-editorial-overrides.json"))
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
