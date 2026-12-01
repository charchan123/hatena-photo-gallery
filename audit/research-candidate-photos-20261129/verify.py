"""Read-only evidence from two real guarded generations of public Atom content."""

from collections import Counter
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from admin.sync import isolated_generator
from article_sync import SyncRun, read_json, write_json
from detail_ui import build_detail_views
from research_comments import prepare, validate_bindings
from research_ui import build_research_cases

TARGET = "https://exsudoporus-ruber.hatenablog.jp/entry/2026/10/15/064155"
LABEL = "オオジョウゴタケ？"
PHOTOS = ("20261015063946.jpg", "20261015064015.jpg", "20261015064116.jpg")
BASELINE_FILES = ("portal-data.json", "phase3c-production-status.json", "article-sync-snapshot.json")


def commit_baseline(directory):
    def git(*args):
        subprocess.run(["git", "-C", str(directory), *args], check=True, stdout=subprocess.DEVNULL)

    git("init", "-q")
    git("add", *BASELINE_FILES)
    git("-c", "user.name=Research preview", "-c", "user.email=preview@example.invalid",
        "commit", "-qm", "Isolated candidate research snapshot")


def photo_index(portal):
    return {r["observation_id"]: r for r in portal["observations"]}


def case_index(portal):
    return {c["case_id"]: c for c in build_research_cases(portal)}


def key(row):
    return (row["gallery_name"], row["src"], row["capture"], row["mushroom_master_id"],
            row["article"]["article_id"], row["article"]["url"], row["article"]["published"])


def case_key(case):
    return (case["gallery_name"], case["article"]["article_id"],
            case["article"]["url"], case["status"],
            {(p["observation_id"], p["src"], p["capture_date"]) for p in case["photos"]})


def counts(portal, cases, status):
    return {"photos": len(portal["observations"]), "subjects": len(portal["subjects"]),
            "guide": sum(r["knowledge_available"] for r in portal["subjects"]),
            "best_shots": status["best_shot_references_preserved"],
            "research": len(cases), "retired": status["retirement"]["retired_total"]}


def verify(previous, evidence):
    evidence.mkdir(parents=True, exist_ok=True)
    registry = read_json(ROOT / "comments/cases.json")
    with isolated_generator() as (main, temp):
        first = SyncRun(previous, temp / "report-1.json", safe_deletions=True, deletion_preview=True)
        main.build_gallery(sync_run=first)
        assert first.status["result"] == "SUCCESS" and not first.status["deletions"]["history_persisted"]
        stage = Path(main.OUTPUT_DIR)
        first_portal = read_json(stage / "portal-data.json")
        first_cases = case_index(first_portal)
        first_snapshot = read_json(stage / "article-sync-snapshot.json")
        before, after = photo_index(first.previous), photo_index(first_portal)
        old_cases = case_index(first.previous)
        assert all(oid in after and key(row) == key(after[oid]) for oid, row in before.items())
        assert all(cid in first_cases and case_key(row) == case_key(first_cases[cid])
                   for cid, row in old_cases.items())
        case = next(c for c in first_cases.values()
                    if c["gallery_name"] == LABEL and c["article"]["url"] == TARGET)
        assert case["status"] == "候補名あり"
        assert tuple(p["src"].rsplit("/", 1)[1] for p in case["photos"]) == PHOTOS
        assert case["capture_dates"] == ["2026-10-03"]
        for photo in case["photos"]:
            row = after[photo["observation_id"]]
            assert row["mushroom_master_id"] is None
            assert row["classification"]["taxonomy_canonical_name"] is None
        view = build_detail_views(first_portal)[LABEL]
        assert view["knowledge"] is None and view["food_safety_status"] is None
        assert first_portal["reference_data"] == first.previous["reference_data"]
        prior_bindings = prepare(list(old_cases.values()), registry)
        bindings = prepare(list(first_cases.values()), registry)
        assert prior_bindings["bindings"] == bindings["bindings"]
        assert prior_bindings["active_ids"] == bindings["active_ids"]
        assert prior_bindings["registry_sha256"] == bindings["registry_sha256"]
        assert case["case_id"] in bindings["pending"]

        stage_baseline = temp / "second-baseline"
        stage_baseline.mkdir()
        for name in BASELINE_FILES:
            shutil.copy2(stage / name, stage_baseline / name)
        commit_baseline(stage_baseline)
        second = SyncRun(stage_baseline, temp / "report-2.json", safe_deletions=True, deletion_preview=True)
        main.build_gallery(sync_run=second)
        assert second.status["result"] == "SUCCESS" and not second.status["deletions"]["history_persisted"]
        assert second.status["automatic_added_photo_count"] == 0
        second_portal = read_json(stage / "portal-data.json")
        assert {oid: key(row) for oid, row in after.items()} == {
            oid: key(row) for oid, row in photo_index(second_portal).items()}
        assert {cid: case_key(c) for cid, c in first_cases.items()} == {
            cid: case_key(c) for cid, c in case_index(second_portal).items()}
        second_snapshot = read_json(stage / "article-sync-snapshot.json")
        for field in ("automatic_additions", "name_migrations", "manual_adoptions", "retirement", "deletions"):
            assert first_snapshot["payload"].get(field) == second_snapshot["payload"].get(field)
            if field != "automatic_additions":
                assert first.previous_snapshot.get(field) == first_snapshot["payload"].get(field)
        assert read_json(stage / "research-comment-cases.json") == read_json(
            previous / "research-comment-cases.json")

        # Only the existing UI deliverables needed for local browser checks.
        site = evidence.parent / "site"
        site.mkdir(exist_ok=True)
        for name in ("research.html", "research-comments-config.json", "research-comment-cases.json",
                     f"{LABEL}.html"):
            shutil.copy2(stage / name, site / name)
        shutil.copytree(stage / "assets", site / "assets", dirs_exist_ok=True)
        shutil.copytree(ROOT / "lightgallery", site / "lightgallery", dirs_exist_ok=True)

        proposal = {"id": case["case_id"], "label": LABEL,
                    "article_identity": ["article_id", case["article"]["article_id"]],
                    "observation_ids": [p["observation_id"] for p in case["photos"]],
                    "render_ids": [case["case_id"]]}
        validate_bindings({**registry, "cases": registry["cases"] + [proposal]})
        write_json(evidence / "comment-binding-proposal.json",
                   {"approval": "NOT_REQUESTED", "case": proposal, "registry_sha256": bindings["registry_sha256"]})
        write_json(evidence / "candidates.json", first.candidate_audit)
        report = {"baseline": subprocess.check_output(
                      ["git", "-C", str(previous), "rev-parse", "HEAD"], text=True).strip(),
                  "before": counts(first.previous, old_cases, first.status),
                  "after": counts(first_portal, first_cases, first.status),
                  "case_id": case["case_id"], "case_dates": case["capture_dates"],
                  "candidate_decisions": dict(Counter(row["decision"] for row in first.candidate_audit)),
                  "existing_photo_ids_verified": len(before), "existing_cases_verified": len(old_cases),
                  "comment_bindings_verified": len(prior_bindings["bindings"]),
                  "added_observations": [after[oid] for oid in sorted(after.keys() - before.keys())],
                  "first_harvest": first.status["fetch_audit"], "second_harvest": second.status["fetch_audit"],
                  "second_additions": second.status["automatic_added_photo_count"]}
        write_json(evidence / "comparison.json", report)
        print(json.dumps({k: v for k, v in report.items() if k != "added_observations"}, ensure_ascii=False))


if __name__ == "__main__":
    verify(*(Path(arg).resolve() for arg in sys.argv[1:]))
