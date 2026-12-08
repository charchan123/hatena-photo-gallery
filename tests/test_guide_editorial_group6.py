"""Replay group 6 against immutable inputs and the approved group 5 ledger."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess

import pytest

from detail_ui import build_detail_views
from guide_editorial import EDITORIAL_PATH, revision_sha256
from guide_v7 import render_guide, safety

ROOT = Path(__file__).resolve().parents[1]
BASE = "9fba12dcd2781edcb0c5b9655b6fef9726b69f87"
PUBLISHED = "ec2ea753cb52b4fcb9d3a623993355c125156611"
EDITS = {
    "オオノウタケ": {
        "生態": [
            "未確認",
            "京都府レッドデータブックでは、腐生菌として紹介されています。"
        ],
        "特徴": [
            "子実体は丸く、成熟すると表面が茶褐色になります。内部は胞子を含む粉状になります。",
            "子実体は丸く、成熟すると表面が茶褐色になり、ひび割れのような粗い毛が現れます。内部は胞子を含む粉状になり、胞子が飛散した後には、コマのような形の基部が残ります。"
        ]
    },
    "ベニテングタケ": {
        "特徴": [
            "赤い傘に多数のいぼがあるが脱落することもある。ひだと柄は白く、柄上部につば、その下にささくれ状の組織がある。",
            "赤い傘に多数のいぼがありますが、いぼが取れることもあります。ひだと柄は白く、柄の上部にはつばがあり、その下にはささくれ状の組織があります。\n\n傘の表皮を分析した研究では、複数の色素が見つかっています。"
        ]
    },
    "ウスムラサキシメジ": {
        "特徴": [
            "傘の淡い紫色は成長に伴って薄くなります。青森の標本では、はっきりした刺激臭が報告されています。",
            "傘の淡い紫色は成長に伴って薄くなります。青森県産の標本では、はっきりした刺激臭が報告されているほか、淡紫色の細いひだが密に並び、成熟すると柄の内部が中空になる例も確認されています。"
        ]
    },
    "ドクヤマドリ": {
        "生育環境": [
            "亜高山帯の針葉樹林内に発生。",
            "亜高山帯の針葉樹林内に発生します。北海道では、トドマツ林の地上に点々と生えていた個体の採集記録があります。"
        ]
    },
    "ホテイシメジ": {
        "生育環境": [
            "針葉樹林や広葉樹林の地上に発生します。",
            "針葉樹林や広葉樹林の地上に発生します。中央アルプスでは、カラマツ林の地上で採集された記録があります。また、長野県ではアカマツの落ち葉から分離された菌株も保存されています。"
        ]
    }
}
IDS = ["oonoutake","benitengutake","usumurasakishimeji","dokuyamadori","hoteishimeji"]
ADDED = {
    "オオノウタケ": [],
    "ベニテングタケ": [
        [
            "stintzing-muscaria-pigments-2007",
            "https://pubmed.ncbi.nlm.nih.gov/18274277/"
        ]
    ],
    "ウスムラサキシメジ": [],
    "ドクヤマドリ": [
        [
            "tns-f-64232",
            "https://db.kahaku.go.jp/webmuseum/detail?cls=col_b2_01&pkey=64232"
        ]
    ],
    "ホテイシメジ": [
        [
            "nbrc-hotei-104524",
            "https://www.nite.go.jp/nbrc/catalogue/NBRCCatalogueDetailServlet?CAT=00104524&ID=NBRC&lang=jp"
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


def test_group6_ledger_retains_previous_releases():
    old = json.loads(git_file(BASE, "data/guide-editorial-overrides.json"))
    new = json.loads(git_file("ce2b7a71c9da1e42cb9dcb8450f645a0136220da", "data/guide-editorial-overrides.json"))
    assert old["version"] == new["version"] == 1
    assert set(new["entries"]) == set(old["entries"]) | set(IDS)
    assert {k for k in new["entries"] if old["entries"].get(k) != new["entries"][k]} == set(IDS)
    for name in IDS:
        entry = new["entries"][name]
        approval = entry["approval"]
        assert approval["status"] == "approved"
        assert approval["record"] == "guide-editorial-group6-20261208"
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
    approved = tmp_path / "group6-approved.json"
    approved.write_bytes(git_file("ce2b7a71c9da1e42cb9dcb8450f645a0136220da", "data/guide-editorial-overrides.json"))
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
        if name not in {"ベニテングタケ", "ドクヤマドリ"}:
            assert safety(old) == safety(final)
            assert safety(old, gallery=True) == safety(final, gallery=True)
        else:
            assert old["food_safety_status"] == final["food_safety_status"] == "poisonous_confirmed"
            assert safety(old, gallery=True) != safety(final, gallery=True)
        assert "ヒメコマツと暮らすキノコ" not in new_html
        assert 'class="notes-flat"' not in new_html
