"""Replay group 11 against the immutable group 10 publication."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess

import pytest

from detail_ui import build_detail_views
from guide_editorial import EDITORIAL_PATH, revision_sha256
from guide_v7 import render_guide, safety

ROOT = Path(__file__).resolve().parents[1]
BASE = "b75b87c6aa5cf4335cd1b486927ac3682cbc982b"
PUBLISHED = "0fb58bdecc3d7df25f39746dbe043410f921f7c8"
EDITS = {
    "アカモミタケ": {
        "特徴": [
            "傘は漏斗状、不規則な環紋有。傘の下面はヒダ、直生～やや垂生、密。柄は中空、浅い窪み有。",
            "傘は漏斗形になり、不規則な環紋があります。ひだは密に並び、柄に沿ってやや下がることがあります。柄の中は空洞で、表面に浅いくぼみがあります。京都府の資料では、ひだに傷をつけると橙色から赤色の乳液が出て、その色は変わらないとされています。"
        ]
    },
    "キクラゲ": {
        "生育環境": [
            "広葉樹の倒木・枯枝",
            "広葉樹の倒木や枯れ枝に発生します。国内の分類研究では、ハウチワカエデの枯れ木やブナの倒木から、掲載学名のキクラゲが確認されています。"
        ]
    },
    "オオシロカラカサタケ": {
        "生育環境": [
            "有機質の多い林地、草地",
            "有機質の多い林内や草地に発生します。大阪市立自然史博物館の資料では、近畿地方では1980年代以降に急速に広がり、夏には芝生や空き地の草むらでも見られるとされています。"
        ]
    },
    "ウスヒラタケ": {
        "生育環境": [
            "広葉樹枯木、落枝",
            "広葉樹の枯れ木や落ち枝、倒木などに発生します。まとまって生えることも、単独で生えることもあります。"
        ]
    },
    "アオロウジ": {
        "特徴": [
            "傘は円形から不正形で波打ち、下面は管孔。柄は中実でやや側生する。",
            "傘は円形に近い不規則な形で、波打つことがあります。傘の裏には管孔があり、柄は中が詰まっていて、傘の中心からずれた位置につきます。三重県の資料では、傘は青緑色や空色で、成長すると色があせて灰褐色になるとされています。"
        ]
    }
}
IDS = ["akamomitake","kikurage","ooshirokarakasatake","usuhiratake","aorouji"]
ADDED = {
    "アカモミタケ": [],
    "キクラゲ": [
        [
            "shirozu-auricularia-2018",
            "https://agriknowledge.affrc.go.jp/RN/2030922601.pdf#page=7"
        ]
    ],
    "オオシロカラカサタケ": [
        [
            "omnh-chlorophyllum-10560",
            "https://dom.ocm.osaka/database/omnh/10560"
        ]
    ],
    "ウスヒラタケ": [
        [
            "mie-inoue-pulmonarius-2024",
            "https://www.pref.mie.lg.jp/common/content/001127756.pdf"
        ]
    ],
    "アオロウジ": [
        [
            "mie-rdb-caeruleoporus-2025",
            "https://www.pref.mie.lg.jp/common/content/001247290.pdf#page=11"
        ],
        [
            "shizuoka-rdb-caeruleoporus-2020",
            "https://www.pref.shizuoka.jp/_res/projects/default_project/_page_/001/017/686/2-2_fungi02_rdbshiz2020pla.pdf#page=23"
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


def test_group11_ledger_retains_previous_releases():
    old = json.loads(git_file(BASE, "data/guide-editorial-overrides.json"))
    new = json.loads(EDITORIAL_PATH.read_text(encoding="utf-8"))
    assert old["version"] == new["version"] == 1
    assert set(new["entries"]) == set(old["entries"]) | set(IDS)
    assert {k for k in new["entries"] if old["entries"].get(k) != new["entries"][k]} == set(IDS)
    for name in IDS:
        entry = new["entries"][name]
        approval = entry["approval"]
        assert approval["status"] == "approved"
        assert approval["record"] == "guide-editorial-group11-20261209"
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
    after = build_detail_views(portal)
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
