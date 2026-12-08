"""Replay group 3 independently of groups 1 and 2 using the pinned public snapshot."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess

import pytest

from detail_ui import build_detail_views
from guide_editorial import EDITORIAL_PATH, revision_sha256
from guide_v7 import render_guide, safety

ROOT = Path(__file__).resolve().parents[1]
BASE = "f24f7ed37079eedeb4ad6949c49b01c563ecb95f"
PUBLISHED = "d1245733cab9daf624d8d0a5c92b1cb006fc2c48"
EDITS = {
    "クチベニタケ": {"資料に記載された発生時期": ("夏～秋", "夏から秋に発生します。ただし、山口県では1月、2月、4月にも採集・確認された記録があり、冬や春にも見られることがあります。")},
    "マクキヌガサタケ": {"生態": ("未確認", "胞子の散布にハエが関わっています。国内の研究では、胞子を含む粘液を食べたハエの腸から、発芽できる胞子が見つかっています。")},
    "ヒラタケ": {"生態": ("腐生菌", "腐生菌。培養したヒラタケを使った実験では、傘の間や下の空気が周囲より1～2℃低くなることが確認されています。キノコの表面から水分が蒸発することで空気の流れが生まれ、その流れを利用して胞子を散布します。")},
    "ホコリタケ": {"特徴": ("暗褐色の針でおおわれる、内部は白色後暗褐色の紛状となる。", "表面は暗褐色の細かい突起に覆われ、内部は初め白色ですが、成熟すると暗褐色の粉状になります。雨粒や木から落ちるしずくが当たると、上部の小さな穴から胞子が煙のように飛び出します。")},
    "アカモミタケ": {"生態": ("外生菌根菌", "外生菌根菌。国内の研究では、モミの細い根を菌糸で包み、菌根を形成していることが確認されています。同じ研究では、よく似たアカハツがクロマツの根から見つかっており、関わりのある樹木にも違いが見られます。")},
}
IDS = {"kutibenitake", "makukinugasatake", "hiratake", "hokoritake", "akamomitake"}
ADDED = {
    "クチベニタケ": [("yamaguchi-fungi", "https://www.city.shimonoseki.lg.jp/uploaded/attachment/16861.pdf")],
    "マクキヌガサタケ": [("tuno-dictyophora-1998", "https://doi.org/10.1046/j.1440-1703.1998.00241.x")],
    "ヒラタケ": [("dressaire-spore-airflows-2016", "https://pmc.ncbi.nlm.nih.gov/articles/PMC4801285/")],
    "ホコリタケ": [("gregory-lycoperdon-1949", "https://doi.org/10.1016/S0007-1536(49)80030-1")],
    "アカモミタケ": [("endo-deliciosi-roots-2020", "https://www.jstage.jst.go.jp/article/mycosci/61/6/61_MYC61293/_pdf")],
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
    display = tmp_path / "group3-base-display.json"
    editorial = tmp_path / "group3-base-editorial.json"
    display.write_bytes(git_file(BASE, "data/taxonomy-display-ja.json"))
    editorial.write_bytes(git_file(BASE, "data/guide-editorial-overrides.json"))
    # Runtime source is separately pinned byte-for-byte by the protected-file
    # checks; only the ledger is permitted to change in this PR.
    return build_detail_views(portal, taxonomy_display_path=display, editorial_path=editorial)


def test_group3_ledger_retains_previous_releases():
    old = json.loads(git_file(BASE, "data/guide-editorial-overrides.json"))
    new = json.loads(git_file("cf9dd4da2e3157dace7aafb6c9a46447f99f9332", "data/guide-editorial-overrides.json"))
    assert old["version"] == new["version"] == 1
    assert {k: new["entries"][k] for k in old["entries"]} == old["entries"]
    assert set(new["entries"]) - set(old["entries"]) == IDS
    for name in IDS:
        entry = new["entries"][name]
        approval = entry["approval"]
        assert approval["status"] == "approved"
        assert approval["record"] == "guide-editorial-group3-20261207"
        assert approval["revision_sha256"] == revision_sha256(
            {k: v for k, v in entry.items() if k != "approval"}
        )


def test_fixed_published_guide_models_and_html(tmp_path, portal):
    before = baseline_views(portal, tmp_path)
    approved = tmp_path / "group3-approved.json"
    approved.write_bytes(git_file("cf9dd4da2e3157dace7aafb6c9a46447f99f9332", "data/guide-editorial-overrides.json"))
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
        assert safety(old) == safety(final)
        assert safety(old, gallery=True) == safety(final, gallery=True)
        assert "ヒメコマツと暮らすキノコ" not in new_html
        assert 'class="notes-flat"' not in new_html
