"""Validate the audit package against the unchanged published and review snapshots."""
import csv
import hashlib
import json
from pathlib import Path
from subprocess import check_output
import unicodedata
from urllib.parse import urlsplit


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SUMMARY = json.loads((HERE / "summary.json").read_text(encoding="utf-8"))
PROVENANCE = "audit/guide-review-125-20261126/"
COUNTS = {"priority65": 65, "other24": 24, "partial2": 2}
PENDING = dict.fromkeys(("photo_name", "manuscript", "food", "features_search", "publication"),
                        "human_review_pending")


def git(*args):
    return check_output(["git", "-C", str(ROOT), *args])


def sha(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode()).hexdigest()


def name_key(value):
    return " ".join(unicodedata.normalize("NFKC", value).split())


portal = json.loads(git("show", f"{SUMMARY['pages']}:portal-data.json"))
assert [portal["summary"][key] for key in (
    "observation_count", "subject_count", "master_linked_subject_count",
    "knowledge_record_count", "source_count")] == [935, 313, 105, 161, 453]
assert len(json.loads(git("show", f"{SUMMARY['main']}:data/best-shots.json"))["entries"]) == 17
assert len(json.loads(git("show", f"{SUMMARY['pages']}:research-comment-cases.json"))["active_ids"]) == 66
assert len(json.loads(git("show", f"{SUMMARY['main']}:data/taxonomy-display-ja.json"))["sources"]) == 102
current = {r["gallery_name"]: r for r in portal["subjects"]}
published_photos = {r["observation_id"]: r for r in portal["observations"]}
catalog = json.loads(git("show", f"{SUMMARY['pr186']}:admin/guide-review/catalog.json"))
assert catalog["basis"] == f"PR #185 · {SUMMARY['pr185']}"
review = list(csv.DictReader(git("show", f"{SUMMARY['pr185']}:{PROVENANCE}review-125.csv")
                           .decode().splitlines()))
by_name = {r["name"]: r for r in catalog["items"]}
expected = {r["掲載名"] for r in review if r["確認区分"] == "B"
            and r["前回状態"] == "現行v1検証済み・未決"} | {"センニンタケ"}
assert expected == {r["name"] for r in catalog["items"] if r["priority_candidate"]}
other = {r["掲載名"] for r in review if r["解説原稿の再審査候補"] == "あり"} - expected
assert len(expected) == 65 and len(other) == 24

master_records = [m for group in ("mushroom_master", "guide_expansion")
                  for m in portal["reference_data"][group]["entries"]]
reserved_ids = {m["mushroom_id"] for m in master_records}
reserved_names = {name_key(alias) for m in master_records
                  for alias in [m["canonical_name_ja"], *m.get("aliases_ja", [])]}
with (HERE / "source-index.csv").open(encoding="utf-8", newline="") as handle:
    sources = {s["出典ID"]: s for s in csv.DictReader(handle)}
with (HERE / "field-matrix-91.csv").open(encoding="utf-8", newline="") as handle:
    matrix = {r["掲載名"]: r for r in csv.DictReader(handle)}
with (HERE / "revision-comparison.csv").open(encoding="utf-8", newline="") as handle:
    revisions = {r["掲載名"]: r for r in csv.DictReader(handle)}
with (HERE / "remaining-34-review.csv").open(encoding="utf-8", newline="") as handle:
    checked = list(csv.DictReader(handle))
new_names = {r["掲載名"] for r in checked if r["今回の状況"] == "種別資料から候補作成"}
assert len(checked) == 34 and len(new_names) == 6
assert len(sources) == SUMMARY["source_ids"] and len(matrix) == 91 and len(revisions) == 97
old_head = "029a7e268f7c612b33d296caa75ecdedd8857088"
previous = {}
for group in COUNTS:
    for line in git("show", f"{old_head}:audit/guide-manuscripts-20261128/{group}.jsonl").splitlines():
        row = json.loads(line)
        previous[row["gallery_name"]] = row
COUNTS["new-from-34"] = len(new_names)
for row in sources.values():
    address = urlsplit(row["URL"])
    assert address.scheme in {"http", "https"} and address.hostname
    assert not address.username and not address.password
seen = set()
seen_ids = set()
seen_master_ids = set()
for group, size in COUNTS.items():
    path = HERE / (group + ".jsonl")
    data = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines()]
    group_name = {r["gallery_name"] for r in data}
    assert len(data) == len(group_name) == size
    assert not seen.intersection(group_name)
    seen.update(group_name)
    assert group_name == {"priority65": expected, "other24": other,
                          "partial2": {"キノボリイグチ", "ウツロベニハナイグチ"}, "new-from-34": new_names}[group]
    for r in data:
        name = r["gallery_name"]
        assert r["scope"] == group
        old = previous.get(name)
        if old:
            for key in ("candidate_id", "proposed_master_id", "catalog_item_sha256", "approval_requirements"):
                assert r[key] == old[key]
            assert set(old["source_ids"]) <= set(r["source_ids"])
        assert revisions[name]["改訂前SHA"] == (old["revision_sha256"] if old else "")
        assert not current[name]["mushroom_master_id"] and not current[name]["knowledge_available"]
        assert r["catalog_key_sha256"] == hashlib.sha256(name.encode()).hexdigest()
        assert r["catalog_item_sha256"] == sha(by_name[name])
        assert current[name]["photo_count"] == len(by_name[name]["photos"])
        for p in by_name[name]["photos"]:
            current_photo = published_photos[p["id"]]
            assert (current_photo["gallery_name"], current_photo["src"], current_photo["article"]["article_id"]) == (
                name, p["src"], p["article_id"])
        assert r["approval_requirements"] == PENDING
        assert r["candidate_id"] not in seen_ids and not r["identity_collisions"]
        seen_ids.add(r["candidate_id"])
        if (proposed := r["proposed_master_id"]) is not None:
            assert proposed not in reserved_ids | seen_master_ids
            seen_master_ids.add(proposed)
        assert name_key(name) not in reserved_names
        fields = r["fields"]
        assert fields["food"]["value"] == "未確認" and not fields["food"]["source_ids"]
        for key, data in fields.items():
            if key not in {"food", "caution"}:
                assert not any(s in data["value"] for s in ("食べ", "中毒", "有毒", "無毒", "毒性", "食用"))
                assert data["source_ids"] and set(data["source_ids"]) <= set(r["source_ids"])
                assert data.get("source_location")
        assert set(r["source_ids"]) <= sources.keys()
        revision = r.pop("revision_sha256")
        assert revision == revisions[name]["改訂後SHA"] == sha(r)
        if name in matrix:
            assert matrix[name]["改訂SHA-256"] == revision
assert seen - new_names == matrix.keys()
with (HERE / "food-evidence.csv").open(encoding="utf-8", newline="") as handle:
    food = list(csv.DictReader(handle))
assert {r["掲載名"] for r in food} == seen
assert all(r["承認状態"] == "未承認" for r in food)
assert all(r["URL"] == sources[r["出典ID"]]["URL"] for r in food if r["出典ID"])
assert len({r["URL"] for r in food if r["URL"]}) == SUMMARY["food_review"]["sources_with_claim"]
with (HERE / "remaining-34.csv").open(encoding="utf-8", newline="") as handle:
    backlog = list(csv.DictReader(handle))
backlog_names = {r["掲載名"] for r in backlog}
assert len(backlog_names) == len(backlog) == 34
assert backlog_names == {r["掲載名"] for r in checked}
assert backlog_names - new_names == {r["掲載名"] for r in review} - seen
assert len(backlog_names - new_names) == SUMMARY["remaining_without_package"] == 28
assert len(by_name["センニンタケ"]["legacy_scope"]) == 3
# Evidence uses the historical snapshots above. Scope checks use the main
# snapshot integrated for the December follow-up.
AUDIT_DIFF_BASE = "4a2988ca1a6a7581a8651a065f45c3d443be59dd"
assert all(f.startswith("audit/guide-manuscripts-20261128/") for f in
           git("diff", "--name-only", AUDIT_DIFF_BASE).decode().splitlines())
print("PASS: 65 exact priority matches, other 24, 2 partial records, 97 revisions, 28 outstanding items and five pending decisions")
