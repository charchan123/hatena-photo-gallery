"""Replay group 10 against the immutable group 9 publication."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess

import pytest

from detail_ui import build_detail_views
from guide_editorial import EDITORIAL_PATH, revision_sha256
from guide_v7 import render_guide, safety

ROOT = Path(__file__).resolve().parents[1]
BASE = "0a66dd0f099b6aa262c9f4ea73e9b5eb7b83e8db"
RELEASE = "b75b87c6aa5cf4335cd1b486927ac3682cbc982b"
PUBLISHED = "78fb81656ad8da9f3ab09944afc21391e8402f87"
EDITS = {
    "タマチョレイタケ": {
        "特徴": [
            "傘中央はやや窪み鱗片を密布する。下面は垂生する管孔で、柄は中実。地中に菌核を作る。",
            "傘の中央は少しくぼみ、表面には鱗片が密に並びます。傘の裏には柄に沿って下がる管孔があり、柄は中が詰まっています。地上に生えるものでは、地下に直径10～20cmほどの球状の菌核をつくることがあります。"
        ]
    },
    "ウラベニガサ": {
        "生育環境": [
            "広葉樹の朽木",
            "広葉樹の朽ち木に発生します。神奈川県の調査では、広葉樹林の倒木に、間隔をあけて生えたり、まとまって生えたりすることが報告されています。"
        ]
    },
    "キイロイグチ": {
        "生育環境": [
            "針葉樹林や広葉樹林に発生します。",
            "針葉樹林や広葉樹林に発生します。北海道では、トドマツの下の地上で採集された標本もあります。"
        ]
    },
    "ノウタケ": {
        "特徴": [
            "頭部に微細な粒が密布し不規則なしわができ、内部は白色から黄褐色へ変化する。",
            "頭部には細かな粒が密に並び、不規則なしわができます。内部は初め白く、しだいに黄褐色になります。成熟すると外皮が破れて剥がれ、中の胞子が風で散っていきます。"
        ]
    },
    "ニガクリタケ": {
        "生態": [
            "腐生菌",
            "腐生菌。ニガクリタケによって腐朽が進んだ木材を調べた研究では、多くの細菌が共存していることが確認されています。"
        ]
    }
}
IDS = ["tamachoreitake","urabenigasa","kiiroiguti","noutake","nigakuritake"]
ADDED = {
    "タマチョレイタケ": [
        [
            "ehime-rdb-tuberaster",
            "https://www.pref.ehime.jp/reddatabook2014/detail/13_07_012980_3.html"
        ]
    ],
    "ウラベニガサ": [],
    "キイロイグチ": [
        [
            "tns-f-65272",
            "https://db.kahaku.go.jp/webmuseum/detail?cls=col_b2_01&pkey=65272"
        ]
    ],
    "ノウタケ": [],
    "ニガクリタケ": []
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


def test_group10_ledger_retains_previous_releases():
    old = json.loads(git_file(BASE, "data/guide-editorial-overrides.json"))
    new = json.loads(git_file(RELEASE, "data/guide-editorial-overrides.json"))
    assert old["version"] == new["version"] == 1
    assert set(new["entries"]) == set(old["entries"]) | set(IDS)
    assert {k for k in new["entries"] if old["entries"].get(k) != new["entries"][k]} == set(IDS)
    for name in IDS:
        entry = new["entries"][name]
        approval = entry["approval"]
        assert approval["status"] == "approved"
        assert approval["record"] == "guide-editorial-group10-20261209"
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
    released = tmp_path / "group10-released-editorial.json"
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
