"""Replay group 2 independently of group 1 using the pinned public snapshot."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess

import pytest

from detail_ui import build_detail_views
from guide_editorial import EDITORIAL_PATH, revision_sha256
from guide_v7 import render_guide

ROOT = Path(__file__).resolve().parents[1]
BASE = "6de379d539bac2cd34e645b61454515a14f55edf"
PUBLISHED = "e3e26429c2a31301dbab721b5a655a2a54fa83c5"
EDITS = {
    "ウスタケ": {
        "特徴": ("傘は中央は基部まで窪む。傘の下面はヒダ、垂生、しわ状。柄は赤褐色～黄褐色。",
                 "幼いときは角笛のような形をしており、成長すると上部がラッパ状に広がります。内側は黄色から黄褐色で鱗片があり、外側には黄白色の脈のようなしわがあります。"),
        "生育環境": ("針葉樹林", "針葉樹林に発生します。モミ林の地上で見つかった記録があります。"),
        "生態": ("未確認", "外生菌根菌として報告されています。"),
    },
    "ホテイシメジ": {"特徴": ("傘は杯状、放射状繊維紋有。傘の下面はヒダ、垂生、やや疎。柄は中実。",
                              "傘の縁は初め内側に巻き、開くと中央が少しくぼみます。傘には放射状の繊維模様があり、白色から淡いクリーム色のひだが柄に沿って下がります。柄は下部が太く、中は詰まっています。")},
    "カエンタケ": {"生育環境": ("ブナ、コナラなどの広葉樹林の地上。",
                               "ブナやコナラなどの広葉樹林の地上に発生します。ナラ枯れの被害が広がった林で、枯れた木の周囲から見つかった例も報告されています。")},
    "ウスムラサキシメジ": {"生育環境": ("腐植のある林内の地上に発生します。",
                                     "腐植のある林内の地上に発生します。青森県では、渓流沿いの雑木林に多数発生していた例が報告されています。")},
    "カニノツメ": {
        "特徴": ("2本の腕が頂部で結合する、暗緑色の粘液は糞臭を放つ。",
                 "2本の腕が伸び、先端でつながった独特の形をしています。暗緑色の粘液には、糞のようなにおいがあります。"),
        "生育環境": ("林地、庭園", "林内や庭園に発生します。常緑広葉樹林で採集された記録もあります。"),
    },
}
IDS = {"usutake", "hoteishimeji", "kaentake", "usumurasakishimeji", "kaninotume"}
ADDED = {
    "ウスタケ": [("kyoto-rdb-usutake-2015", "https://www.pref.kyoto.jp/kankyo/rdb/bio/db/fun0048.html")],
    "ホテイシメジ": [("mhlw-research-clavipes", "https://mhlw-grants.niph.go.jp/system/files/report_pdf/202323005A-buntan6.pdf")],
    "カエンタケ": [("kanagawa-kaentake-25232", "https://nh.kanagawa-museum.jp/new-arrival/curator-topics/news20161103.html")],
    "ウスムラサキシメジ": [],
    "カニノツメ": [("kahaku-linderia-49339", "https://www.kahaku.go.jp/research/db/botany/kinoco/search/detail.php?grid=j08&id=1305&p=1")],
}


def git_file(commit, path):
    return subprocess.check_output(["git", "show", f"{commit}:{path}"], cwd=ROOT)


@pytest.fixture(scope="module")
def portal():
    try:
        return json.loads(git_file(PUBLISHED, "portal-data.json"))
    except subprocess.CalledProcessError:
        pytest.skip("Fetch gh-pages to replay the pinned publication")


def baseline_views(portal, tmp_path):
    display = tmp_path / "group2-base-display.json"
    editorial = tmp_path / "group2-base-editorial.json"
    display.write_bytes(git_file(BASE, "data/taxonomy-display-ja.json"))
    editorial.write_bytes(git_file(BASE, "data/guide-editorial-overrides.json"))
    # Runtime source is separately pinned byte-for-byte by the protected-file
    # checks; only the ledger is permitted to change in this PR.
    return build_detail_views(portal, taxonomy_display_path=display, editorial_path=editorial)


def test_group2_ledger_retains_first_release():
    old = json.loads(git_file(BASE, "data/guide-editorial-overrides.json"))
    new = json.loads(git_file("f24f7ed37079eedeb4ad6949c49b01c563ecb95f", "data/guide-editorial-overrides.json"))
    assert old["version"] == new["version"] == 1
    assert {k: new["entries"][k] for k in old["entries"]} == old["entries"]
    assert set(new["entries"]) - set(old["entries"]) == IDS
    for name in IDS:
        entry = new["entries"][name]
        approval = entry["approval"]
        assert approval["status"] == "approved"
        assert approval["record"] == "guide-editorial-group2-20261206"
        assert approval["revision_sha256"] == revision_sha256(
            {k: v for k, v in entry.items() if k != "approval"}
        )


def test_fixed_published_guide_models_and_html(tmp_path, portal):
    before = baseline_views(portal, tmp_path)
    approved = tmp_path / "group2-approved.json"
    approved.write_bytes(git_file("f24f7ed37079eedeb4ad6949c49b01c563ecb95f", "data/guide-editorial-overrides.json"))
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
        assert [(s["source_id"], s["url"]) for s in added] == ADDED[name]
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
        assert "ヒメコマツと暮らすキノコ" not in new_html
        assert 'class="notes-flat"' not in new_html
