"""Candidate-name policy and the unchanged guarded publication entry point."""

from html import escape
import re

import pytest
import requests

import article_sync as sync
import main
from research_candidates import STATUS, REASON, project
from research_comments import prepare
from research_ui import build_research_cases
from test_article_sync import atom_entry, feed
from test_sync_automatic_updates import configure, publication
import sync_adoptions
import sync_retirement


LABEL = "オオジョウゴタケ？"
ARTICLE = "https://exsudoporus-ruber.hatenablog.jp/entry/2026/10/15/064155"


def image(number=1, alt=None):
    url = f"https://cdn-ak.f.st-hatena.com/images/fixture-{number}.jpg"
    attribute = "" if alt is None else f' alt="{alt}"'
    return f'<p><img src="{url}"{attribute}></p>'


def heading(label):
    return f"<p><strong>{label}</strong></p>"


def evaluate(tmp_path, bodies, *, previous=None, snapshot=None, fetch=lambda src: {}, registry=None):
    metadata = {}
    for aid, body in bodies.items():
        f = tmp_path / f"{aid}.html"
        f.write_text(body, encoding="utf-8")
        metadata[str(f)] = {"article_id": aid, "url": ARTICLE + aid,
                            "categories": ["キノコ探索日記"]}
    files = list(metadata)
    taxonomy = main.load_subject_taxonomy()
    shadows = main.extract_shadow_metadata(files, metadata, taxonomy)
    old = main.fetch_images(files)
    entries, report = main.build_phase3c_hybrid_preview(old, shadows, metadata)
    assert main.validate_phase3c_hybrid_cutover(old, entries, report)["valid"]
    result, view, exif, audit = project(
        entries, shadows, metadata, sync.inventory(files, metadata, shadows),
        previous or {"version": 1, "observations": []}, snapshot or {}, taxonomy,
        excluded_drafts=set(), retirement_manifest=sync_retirement.load_manifest(),
        adoptions=[], comment_registry=registry or {"version": 1, "cases": []},
        verify_name=main.is_subject_label_candidate, page_filename=main.safe_filename, fetch_image=fetch,
    )
    return result, view, exif, audit, metadata, taxonomy


@pytest.mark.parametrize("label,alt,count", [
    (LABEL, None, 3), ("オオジョウゴタケ?", LABEL, 1), ("シイタケ？", "シイタケ?", 1),
])
def test_exact_display_spelling_alt_and_scope(tmp_path, label, alt, count):
    body = heading(label) + "<p>柄を観察した。</p>".join(image(i, alt) for i in range(count))
    body += heading("クリフウセンタケ") + image(5) + heading("風景") + image(6)
    result, view, _, audit, *_ = evaluate(tmp_path, {"a": body})
    accepted = [r for r in result if r["alt"] == label]
    assert len(accepted) == count
    assert all(r["decision"] == "add" for r in audit if r["label"] == label)
    assert {r["classification_reason"] for r in view if r["src"] in {e["src"] for e in accepted}} == {REASON}
    assert all(r["alt"] != "風景" for r in result)


@pytest.mark.parametrize("label,alt,between,reason", [
    ("これは何だろう？", None, "", "candidate_not_a_name"),
    ("食べられるのかな？", None, "", "candidate_not_a_name"),
    ("キノコ？", None, "", "candidate_not_a_name"),
    ("本当にオオジョウゴタケ？", None, "", "candidate_not_a_name"),
    ("ナゾタケ？", None, "", "candidate_name_unverified"),
    ("キノコかどうか不明？", None, "", "candidate_name_ambiguous"),
    ("オオジョウゴタケorヒラタケ？", None, "", "candidate_not_a_name"),
    ("フジアザミ？", None, "", "candidate_non_mushroom"),
    (LABEL, "オオジョウゴタケ", "", "candidate_alt_conflict"),
    (LABEL, "ヒラタケ？", "", "candidate_alt_conflict"),
    (LABEL, None, "<p>候補について述べます。</p>", "candidate_scope_unclear"),
    (LABEL, None, "<h2>帰り道のメモ</h2>", "candidate_scope_unclear"),
])
def test_unsafe_candidates_remain_off_gallery(tmp_path, label, alt, between, reason):
    body = heading(label) + between + image(alt=alt)
    result, _, _, audit, *_ = evaluate(tmp_path, {"a": body})
    assert result == []
    assert [row["decision"] for row in audit] == [reason]


def test_no_candidate_from_prose_and_unknown_and_definite_keep_existing_path(tmp_path):
    body = (heading("オオジョウゴタケ？と思ったが違うかもしれない。") + image()
            + heading("不明") + image(2, "不明")
            + heading("シイタケ") + image(3))
    result, _, _, audit, *_ = evaluate(tmp_path, {"a": body})
    assert {r["alt"] for r in result} == {"不明", "シイタケ"}
    assert audit == []


def test_one_failed_or_missing_image_holds_group_and_does_not_seed_exif(tmp_path):
    body = heading(LABEL) + image(1) + image(2) + image(3)
    entries, _, exif, audit, *_ = evaluate(
        tmp_path, {"a": body}, fetch=lambda src: None if "-2.jpg" in src else {})
    assert entries == [] and exif == {}
    assert {row["decision"] for row in audit} == {"candidate_image_fetch_failed"}
    entries, _, exif, audit, *_ = evaluate(tmp_path, {"a": body + "<p><img></p>"})
    assert entries == [] and exif == {}
    assert {row["decision"] for row in audit} == {"candidate_scope_unclear"}


def test_unrelated_prose_and_explicit_doubt_about_fungal_identity_stop_candidate_scope(tmp_path):
    entries, _, _, audit, *_ = evaluate(tmp_path, {
        "a": heading(LABEL) + image(1) + "<p>帰り道で風景を撮った。</p>" + image(2),
    })
    assert len(entries) == 1
    assert [row["decision"] for row in audit] == ["add", "candidate_scope_unclear"]

    entries, _, _, audit, *_ = evaluate(tmp_path, {
        "a": heading(LABEL) + image(1) + "<p>キノコかどうか不明。</p>",
    })
    assert entries == []
    assert [row["decision"] for row in audit] == ["candidate_scope_unclear"]


def test_duplicate_url_and_repeated_heading_are_held(tmp_path):
    entries, _, _, audit, *_ = evaluate(tmp_path, {
        "a": heading(LABEL) + image(), "b": heading(LABEL) + image()})
    assert entries == []
    assert {row["decision"] for row in audit} == {"candidate_duplicate_url"}
    entries, _, _, audit, *_ = evaluate(tmp_path, {
        "a": heading(LABEL) + image() + heading("風景") + heading(LABEL) + image(2)})
    assert entries == []
    assert {row["decision"] for row in audit} == {"candidate_scope_unclear"}



def test_url_already_published_in_another_article_is_held_without_removing_old_photo(tmp_path):
    result, view, _, audit, *_ = evaluate(tmp_path, {
        "a": heading("シイタケ") + image(1, "シイタケ"),
        "b": heading("シイタケ？") + image(1, "シイタケ？"),
    }, previous={"version": 1, "observations": [{
        "observation_id": "existing", "article": {"article_id": "a"},
        "gallery_name": "シイタケ", "src": "https://cdn-ak.f.st-hatena.com/images/fixture-1.jpg",
    }]})
    assert [entry["alt"] for entry in result] == ["シイタケ"]
    assert [row["decision"] for row in audit] == ["candidate_duplicate_url"]
    assert next(row for row in view if row["article_id"] == "b")["candidate_review_reason"] == "candidate_duplicate_url"


def test_prior_case_comment_alias_and_deleted_source_cannot_gain_a_photo(tmp_path):
    old = {"version": 1, "observations": [
        {"observation_id": "old", "article": {"article_id": "a"},
         "gallery_name": "オオジョウゴタケ?", "src": "https://example.test/image.jpg"}]}
    body = heading(LABEL) + image(2)
    result, _, _, audit, *_ = evaluate(tmp_path, {"a": body}, previous=old)
    assert result == []
    assert audit[0]["decision"] == "candidate_existing_case_or_photo"
    # An archived comment alias alone also blocks a case with the same render ID.
    alias = build_research_cases({"version": 1, "observations": [
        {**old["observations"][0], "gallery_name": LABEL}]})[0]["case_id"]
    registry = {"version": 1, "cases": [{"id": alias, "label": LABEL, "render_ids": [alias],
                "article_identity": ["article_id", "a"], "observation_ids": ["old"]}]}
    result, _, _, audit, *_ = evaluate(tmp_path, {"a": body}, registry=registry)
    assert result == [] and audit[0]["decision"] == "candidate_existing_case_or_photo"
    deleted = {"deletions": [{"url_hash": sync.digest(audit[0]["src"]), "kind": "photo_deleted"}]}
    result, _, _, audit, *_ = evaluate(tmp_path, {"a": body}, snapshot=deleted)
    assert result == [] and audit[0]["decision"] == "candidate_retired_or_deleted"


def candidate_entry(aid, body, draft="no"):
    entry = atom_entry(aid, draft=draft)
    entry = entry.replace(f"https://blog.example/entry/{aid}", f"{ARTICLE}{aid}")
    return re.sub(r'(<content type="text/html">).*?(</content>)',
                  lambda m: m[1] + escape(body) + m[2], entry)


def test_guarded_real_generator_twice_same_name_different_articles_and_source_failure(tmp_path, monkeypatch):
    photos = heading(LABEL) + image(1) + "<p>近くの個体も撮影した。</p>" + image(2) + image(3)
    a, b = candidate_entry("B", photos), candidate_entry("C", heading(LABEL) + image(4))
    original = atom_entry()
    complete = feed(b + a + original)
    second = feed(original + a + b)
    draft = feed(original + candidate_entry("B", photos, draft="yes") + b)
    responses = [complete, second, requests.ConnectionError(), draft]
    _, _, baseline = configure(monkeypatch, tmp_path, responses)
    fetched = []
    monkeypatch.setattr(sync_adoptions, "fetch_public_image", lambda src: fetched.append(src) or b"verified")
    first, next_day, report = (tmp_path / p for p in ("first", "next", "report.json"))

    assert sync.run(baseline, first, report) == 0, sync.read_json(report)
    assert len(fetched) == 4
    assert sync.read_json(report)["automatic_added_photo_count"] == 4
    assert sync.run(first, next_day, report) == 0, sync.read_json(report)
    assert len(fetched) == 4
    assert sync.read_json(report)["automatic_added_photo_count"] == 0

    previous, current = [publication(path)["portal-data.json"] for path in (first, next_day)]
    index = lambda p: {r["observation_id"]: (r["gallery_name"], r["src"]) for r in p["observations"]}
    assert index(previous) == index(current)
    assert index(current)["obs-published-A"][0] == "シイタケ"
    cases = build_research_cases(current)
    assert {c["case_id"]: set(p["src"] for p in c["photos"]) for c in cases} == {
        c["case_id"]: set(p["src"] for p in c["photos"]) for c in build_research_cases(previous)}
    assert sorted(case["photo_count"] for case in cases) == [1, 3]
    assert {c["status"] for c in cases} == {"候補名あり"}
    state = prepare(cases)
    assert set(state["pending"]) == {c["case_id"] for c in cases}
    assert state["bindings"] == {}
    for row in [r for r in current["observations"] if r["gallery_name"] == LABEL]:
        assert row["classification"]["status"] == STATUS
        assert row["classification"]["taxonomy_canonical_name"] is None
        assert row["mushroom_master_id"] is None
    detail = (next_day / f"{LABEL}.html").read_text(encoding="utf-8")
    assert "候補名あり" in detail and 'class="knowledge-panel"' not in detail

    for expected in ("API_TRANSPORT_ERROR", "ABNORMAL_ARTICLE_DECREASE"):
        assert sync.run(next_day, next_day, report) == 1
        assert sync.read_json(report)["error_code"] == expected
        assert publication(next_day)["portal-data.json"] == current
