"""Independently replay the 105 published guides from pinned Git revisions."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import types

import pytest

from detail_ui import build_detail_views
from guide_editorial import EDITORIAL_PATH, apply_editorial_entry, revision_sha256
from guide_v7 import render_guide


ROOT = Path(__file__).resolve().parents[1]
BASE = "f5fee20a836691195b1016810938ccfd405f02cf"
PUBLISHED = "76d9f1308bf1f2ab2ba84d1c5dfd26ce7d5a723b"
EDITS = {
    "タマチョレイタケ": {"生育環境": ("林内", "林内に発生します。腐朽した木に生えていた記録もあります。")},
    "ハチノスタケ": {
        "特徴": ("傘は半円形～腎臓形、小鱗片密生。傘の下面は管孔、ハチの巣状。柄は短い。",
                 "傘は半円形から腎臓形で、小さな鱗片が密生します。傘の裏にはハチの巣のような管孔があり、柄は短いです。"),
        "生育環境": ("広葉樹倒木、枯枝", "広葉樹の倒木や枯れ枝に発生します。"),
    },
    "キンチャワンタケ": {"生育環境": ("林内の地上に発生します。",
                                 "林内の地上に発生します。北海道では、トドマツ林の地上に点々と生えていた記録があります。")},
}
ADDED = {
    "タマチョレイタケ": ("tottori-tu13749", "https://fungusdb.muses.tottori-u.ac.jp/catalog/info?id=13749"),
    "ハチノスタケ": ("tottori-tu32015", "https://fungusdb.muses.tottori-u.ac.jp/catalog/info?id=32015"),
    "キンチャワンタケ": ("tns-f-66773", "https://db.kahaku.go.jp/webmuseum/detail?cls=col_b2_01&pkey=66773"),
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
    original = types.ModuleType("baseline_detail_ui")
    original.__file__ = str(ROOT / "detail_ui.py")
    exec(compile(git_file(BASE, "detail_ui.py"), original.__file__, "exec"), original.__dict__)
    display = tmp_path / "taxonomy-display-ja.json"
    display.write_bytes(git_file(BASE, "data/taxonomy-display-ja.json"))

    return original.build_detail_views(portal, taxonomy_display_path=display)


def test_fixed_published_guide_models_and_html(tmp_path, portal):
    before = baseline_views(portal, tmp_path)
    # Replay the exact first approved release, independently of future edits.
    approved = tmp_path / "group1-approved.json"
    approved.write_bytes(git_file("6de379d539bac2cd34e645b61454515a14f55edf", "data/guide-editorial-overrides.json"))
    after = build_detail_views(portal, editorial_path=approved)
    assert before.keys() == after.keys()
    assert sum(view["knowledge"] is not None for view in before.values()) == 105
    assert {name for name in before if before[name] != after[name]} == EDITS.keys()
    for name, old in before.items():
        if old["knowledge"] is None:
            continue
        final = after[name]
        old_html = render_guide(old, old["photos"])
        new_html = render_guide(final, final["photos"])
        if name not in EDITS:
            assert new_html == old_html
            continue
        expected = deepcopy(old)
        sources = final["knowledge"]["sources"]
        retained = old["knowledge"]["sources"]
        assert sources[:-1] == retained
        added = sources[-1]
        assert (added["source_id"], added["url"]) == ADDED[name]
        assert f'href="{added["url"].replace("&", "&amp;")}"' in new_html
        expected["knowledge"]["sources"].append(added)
        for row in expected["knowledge"]["rows"]:
            if row["label"] in EDITS[name]:
                former, approved = EDITS[name][row["label"]]
                assert row["value"] == former
                assert approved in new_html
                row["value"] = approved
        assert expected == final
        assert 'class="notes-flat"' not in new_html


@pytest.mark.parametrize("problem", (
    "classification", "old_text", "forbidden_field", "missing_source",
    "invalid_url", "duplicate_source", "pending", "revised_after_approval",
))
def test_requires_review_on_stale_or_invalid_input(problem, portal):
    name, mushroom_id = "ハチノスタケ", "hatinosutake"
    reference = portal["reference_data"]
    master = deepcopy(next(m for m in reference["mushroom_master"]["entries"] if m["mushroom_id"] == mushroom_id))
    original = build_detail_views(portal, editorial_path=None)[name]["knowledge"]
    entry = json.loads(EDITORIAL_PATH.read_text(encoding="utf-8"))["entries"][mushroom_id]
    if problem == "classification":
        master["taxonomy"]["genus"]["value"] = "Neofavolus"
    elif problem == "old_text":
        next(r for r in original["rows"] if r["label"] == "特徴")["value"] = "改訂された特徴"
    elif problem == "forbidden_field":
        entry["fields"]["食毒情報"] = entry["fields"].pop("特徴")
    elif problem == "missing_source":
        entry["fields"]["特徴"]["sources"] = ["no-such-source"]
    elif problem == "invalid_url":
        entry["additional_sources"][0]["url"] = "javascript:alert(1)"
    elif problem == "duplicate_source":
        entry["additional_sources"][0]["source_id"] = "research-ishikawa-hatinosutake"
    elif problem == "pending":
        entry["approval"]["status"] = "pending"
    elif problem == "revised_after_approval":
        entry["fields"]["特徴"]["value"] += "改変"
    if problem != "revised_after_approval":
        entry["approval"]["revision_sha256"] = revision_sha256(
            {key: value for key, value in entry.items() if key != "approval"}
        )
    assert apply_editorial_entry(master, original, entry) is original


def test_reader_note_remains_outside_public_approval(portal):
    from guide_v7 import approved_notes

    note_path = ROOT / "audit/guide-editorial-group1-20261206/reader-note.json"
    note = json.loads(note_path.read_text(encoding="utf-8"))
    revision = note["applies_to_revision_sha256"]
    digest = note.pop("revision_sha256")
    assert digest == revision_sha256(note)
    note["revision_sha256"] = digest
    mock_ledger = {note["note_id"]: (note["mushroom_master_id"], revision, digest)}
    assert approved_notes(note["mushroom_master_id"], revision, (note,), mock_ledger) == []
    for view in build_detail_views(portal).values():
        if view["knowledge"]:
            assert note["reader_heading"] not in render_guide(view, [])
