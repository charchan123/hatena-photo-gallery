"""Fail-closed publication wrapper; no knowledge edits or remote writes.

Public inventory contains hashes/enums only. Exact URL identity is conservative:
article-local remove/add pairs are possible replacements, never automatic aliases.
"""
from collections import Counter, defaultdict
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import contextlib
import io
import sys

if __name__ == "__main__":
    sys.modules["article_sync"] = sys.modules[__name__]

from bs4 import BeautifulSoup
from research_candidates import STATUS as CANDIDATE_STATUS, REASON as CANDIDATE_REASON, candidate_base, tentative_label

SAFE_NEW = {"confirmed_named_mushroom", "confirmed_mushroom_identity_uncertain", CANDIDATE_STATUS}
HASH = re.compile(r"^[0-9a-f]{64}$")
STATES = {"candidate_named_mushroom", "non_mushroom", "unidentified_mushroom", "named_mushroom", "conflict", "unclassified", "ambiguous"}
REVIEW_STATES = {"unidentified_mushroom", "conflict", "unclassified", "ambiguous"}
CANDIDATE_REVIEW_REASONS = {
    "candidate_scope_unclear", "candidate_not_a_name", "candidate_name_ambiguous",
    "candidate_non_mushroom", "candidate_name_unverified", "candidate_alt_conflict",
    "candidate_article_conflict", "candidate_source_unsupported", "candidate_duplicate_url",
    "candidate_existing_case_or_photo", "candidate_retired_or_deleted", "candidate_image_fetch_failed",
    "candidate_page_name_collision",
}
REASONS = {CANDIDATE_REASON, *CANDIDATE_REVIEW_REASONS, "no_detected_label", "taxonomy_unavailable", "taxonomy_unmatched", "taxonomy_mushroom",
           "taxonomy_non_mushroom", "taxonomy_review", "shadow_metadata_missing", "unspecified"}


class SyncError(ValueError):
    """Only allowlisted codes, not API responses or arbitrary exception strings."""


def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def payload_hash(value):
    return digest(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")))


def read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise SyncError("BASELINE_UNAVAILABLE_OR_CORRUPT") from None


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def observation_groups(portal):
    if not isinstance(portal, dict) or portal.get("version") != 1:
        raise SyncError("PORTAL_SCHEMA_INVALID")
    rows = portal.get("observations")
    if not isinstance(rows, list) or not rows:
        raise SyncError("PORTAL_EMPTY")
    groups, ids = defaultdict(list), set()
    for row in rows:
        if not isinstance(row, dict):
            raise SyncError("PORTAL_SCHEMA_INVALID")
        article = row.get("article") or {}
        aid, src, oid = article.get("article_id"), row.get("src"), row.get("observation_id")
        if not all(isinstance(x, str) and x for x in (aid, src, oid)) or oid in ids:
            raise SyncError("ID_COMPATIBILITY_ERROR")
        ids.add(oid)
        groups[(aid, src)].append(row)
    if portal.get("summary", {}).get("observation_count") != len(rows):
        raise SyncError("PORTAL_COUNT_INVALID")
    return groups


def reconcile_ids(current, previous):
    """Preserve every old ID by Atom id + exact URL, not article_N or DOM order.

    Duplicate occurrences require identical multiplicity and ordered name labels;
    changed multiplicity/labels cannot safely identify the previous occurrence.
    Missing old photos and existing name changes require human review.
    """
    old, new = observation_groups(previous), observation_groups(current)
    result = deepcopy(current)
    target = observation_groups(result)
    if len(current["observations"]) < len(previous["observations"]) * .9:
        raise SyncError("ABNORMAL_PHOTO_DECREASE")
    if old.keys() - new.keys():
        raise SyncError("REMOVED_OR_REPLACED_PUBLISHED_PHOTO")
    for key, rows in target.items():
        prior = old.get(key, [])
        if prior and len(prior) != len(rows):
            raise SyncError("DUPLICATE_OCCURRENCE_AMBIGUOUS")
        for ordinal, row in enumerate(rows):
            if prior:
                if row["gallery_name"] != prior[ordinal]["gallery_name"]:
                    raise SyncError("PUBLISHED_NAME_CHANGE_REQUIRES_REVIEW")
                row["observation_id"] = prior[ordinal]["observation_id"]
            else:
                classification = row.get("classification", {})
                if (classification.get("status") not in SAFE_NEW
                        or classification.get("subject_state_status") != "accepted_subject"
                        or classification.get("classification_confidence") != "high"):
                    raise SyncError("NEW_PHOTO_CLASSIFICATION_REQUIRES_REVIEW")
                if classification["status"] == CANDIDATE_STATUS and (
                        classification.get("classification_reason") != CANDIDATE_REASON
                        or not candidate_base(row["gallery_name"])
                        or row["gallery_name"] != classification.get("detected_label")
                        or row.get("mushroom_master_id") is not None):
                    raise SyncError("NEW_PHOTO_CLASSIFICATION_REQUIRES_REVIEW")
                row["observation_id"] = "obs-" + digest(
                    "hatena-photo-v2\0" + key[0] + "\0" + key[1] + "\0" + str(ordinal))
    observation_groups(result)
    return result


def inventory(article_files, metadata, shadows):
    """All published Atom articles and DOM image occurrences, not only mushrooms."""
    by_path = defaultdict(list)
    for row in shadows:
        by_path[os.path.normpath(row["article_path"])].append(row)
    articles = {}
    for path in article_files:
        meta = metadata.get(os.path.normpath(str(path)), {})
        aid = meta.get("article_id")
        if not isinstance(aid, str) or not aid:
            raise SyncError("ATOM_ID_MISSING")
        key = digest(aid)
        if key in articles:
            raise SyncError("ATOM_ID_DUPLICATE")
        candidates = defaultdict(list)
        for shadow in by_path[os.path.normpath(str(path))]:
            candidates[shadow["src"]].append(shadow)
        images = []
        occurrences = Counter()
        soup = BeautifulSoup(Path(path).read_text(encoding="utf-8"), "html.parser")
        for node in soup.find_all("img"):
            src = node.get("src")
            if not src:
                continue
            ordinal = occurrences[src]
            occurrences[src] += 1
            queue = candidates.get(src, [])
            shadow = queue[ordinal] if ordinal < len(queue) else {}
            subject = shadow.get("subject_type")
            if shadow.get("subject_state_status") == "reset_by_rejected_boundary":
                state = "conflict"
            elif subject == "non_mushroom":
                state = "non_mushroom"
            elif shadow.get("candidate_review_reason") in CANDIDATE_REVIEW_REASONS:
                state = ("non_mushroom" if shadow["candidate_review_reason"] == "candidate_non_mushroom"
                         else "ambiguous")
            elif shadow.get("classification_reason") == CANDIDATE_REASON:
                state = "candidate_named_mushroom"
            elif subject == "mushroom" and shadow.get("gallery_name") == "不明":
                state = "unidentified_mushroom"
            elif subject == "mushroom" and shadow.get("gallery_name"):
                state = "named_mushroom"
            elif shadow.get("detected_label") is None:
                state = "unclassified"
            else:
                state = "ambiguous"
            reason = shadow.get("candidate_review_reason") or shadow.get("classification_reason", "shadow_metadata_missing")
            images.append({"url_hash": digest(src), "ordinal": ordinal, "state": state,
                           "reason": reason if reason in REASONS else "unspecified",
                           "name_hash": digest(shadow.get("gallery_name") or ""),
                           "label_hash": digest(shadow.get("detected_label") or "")})
        articles[key] = {"updated_hash": digest(meta.get("updated") or ""), "images": images}
        if meta.get("url"):
            articles[key]["article_url_hash"] = digest(meta["url"])
    if not articles or not any(row["images"] for row in articles.values()):
        raise SyncError("EMPTY_HARVEST")
    return articles


def automatic_addition_records(portal, old_ids):
    """Hash-only evidence receipts, not an approval list or a classification rule."""
    records, counts = [], Counter()
    for row in portal["observations"]:
        key = (digest(row["article"]["article_id"]), digest(row["src"]))
        ordinal = counts[key]; counts[key] += 1
        if row["observation_id"] in old_ids: continue
        c = row["classification"]
        # reconcile_ids already enforces these conditions; receipts cannot alter them.
        if (c.get("status") not in SAFE_NEW or c.get("classification_confidence") != "high"
                or c.get("subject_state_status") != "accepted_subject"):
            raise SyncError("NEW_PHOTO_CLASSIFICATION_REQUIRES_REVIEW")
        records.append({"observation_id":row["observation_id"], "article_hash":key[0],
            "url_hash":key[1], "ordinal":ordinal, "classification_status":c["status"],
            "reason":c.get("classification_reason") if c.get("classification_reason") in REASONS else "unspecified"})
    return records


def validate_automatic_additions(records, portal):
    """Backward-compatible optional snapshot receipts, tied to current identities."""
    try:
        assert isinstance(records, list)
        current = {r["observation_id"]:r for r in portal["observations"]}
        ordinals = {}; counts = Counter()
        for row in portal["observations"]:
            key = (row["article"]["article_id"], row["src"])
            ordinals[row["observation_id"]] = counts[key]; counts[key] += 1
        seen = set()
        for r in records:
            assert set(r) == {"observation_id","article_hash","url_hash","ordinal","classification_status","reason","added_at"}
            oid = r["observation_id"]
            assert oid in current and oid not in seen
            seen.add(oid); row = current[oid]
            assert r["article_hash"] == digest(row["article"]["article_id"])
            assert r["url_hash"] == digest(row["src"])
            assert type(r["ordinal"]) is int and r["ordinal"] == ordinals[oid]
            assert r["classification_status"] in SAFE_NEW and r["reason"] in REASONS
            assert datetime.fromisoformat(r["added_at"]).tzinfo is not None
    except (AssertionError, KeyError, TypeError, ValueError):
        raise SyncError("AUTOMATIC_ADDITION_RECEIPT_INVALID") from None
    return records


def seal_snapshot(articles, portal, timestamp, retirement=None, *, automatic_additions=None, name_migrations=None, manual_adoptions=None, deletions=None, deletion_history_head=None):
    payload = {"version": 1, "last_success_at": timestamp, "articles": articles,
               "portal_sha256": payload_hash(portal)}
    if retirement is not None:
        payload["retirement"] = retirement
    if automatic_additions is not None:
        payload["automatic_additions"] = automatic_additions
    if name_migrations:
        payload["name_migrations"] = name_migrations
    if manual_adoptions:
        payload["manual_adoptions"] = manual_adoptions
    if deletions is not None:
        payload["deletions"] = deletions
        payload["deletion_history_head"] = deletion_history_head
    return {"payload": payload, "sha256": payload_hash(payload)}


def validate_snapshot(snapshot, portal):
    try:
        payload = snapshot["payload"]
        assert snapshot["sha256"] == payload_hash(payload)
        assert type(payload["version"]) is int and payload["version"] == 1
        assert payload["portal_sha256"] == payload_hash(portal)
        assert datetime.fromisoformat(payload["last_success_at"]).tzinfo is not None
        validate_automatic_additions(payload.get("automatic_additions", []), portal)
        from sync_exceptions import validate_ledger as validate_name_ledger
        validate_name_ledger(payload.get("name_migrations", []), portal)
        from sync_adoptions import validate_ledger as validate_adoption_ledger
        validate_adoption_ledger(payload.get("manual_adoptions", []), portal)
        articles = payload["articles"]
        if "deletions" in payload:
            from deletion_guard import validate_ledger as validate_deletions
            validate_deletions(payload["deletions"], portal, articles)
            assert HASH.fullmatch(payload["deletion_history_head"])
        if "retirement" in payload:
            from sync_retirement import validate_ledger
            validate_ledger(payload["retirement"], portal)
        assert isinstance(articles, dict) and articles
        for aid, row in articles.items():
            assert HASH.fullmatch(aid) and HASH.fullmatch(row["updated_hash"])
            assert isinstance(row["images"], list)
            if "article_url_hash" in row: assert HASH.fullmatch(row["article_url_hash"])
            counts = Counter()
            for image in row["images"]:
                url = image["url_hash"]
                assert HASH.fullmatch(url) and HASH.fullmatch(image["name_hash"])
                assert HASH.fullmatch(image["label_hash"]) and image["reason"] in REASONS
                assert image["ordinal"] == counts[url]
                assert image["state"] in STATES
                counts[url] += 1
        for (aid, src), rows in observation_groups(portal).items():
            images = articles[digest(aid)]["images"]
            assert sum(image["url_hash"] == digest(src) for image in images) >= len(rows)
        return payload
    except (AssertionError, KeyError, TypeError, ValueError):
        raise SyncError("SNAPSHOT_CORRUPT") from None


def compare_inventory(previous, current):
    if previous is None:
        return {"comparison": "UNKNOWN", "new_articles": None, "deleted_articles": None,
                "new_images": None, "deleted_images": None, "updated_articles": None,
                "classification_changes": None, "possible_url_changes": None, "url_changes": None}
    old_ids, new_ids = set(previous), set(current)
    new_images = deleted_images = changed = updated = replacements = 0
    pending = []
    for aid in sorted(old_ids | new_ids):
        before, after = previous.get(aid, {}), current.get(aid, {})
        old = {(x["url_hash"], x["ordinal"]): x for x in before.get("images", [])}
        new = {(x["url_hash"], x["ordinal"]): x for x in after.get("images", [])}
        added, removed = new.keys() - old.keys(), old.keys() - new.keys()
        new_images += len(added)
        deleted_images += len(removed)
        if aid in old_ids & new_ids:
            updated += before["updated_hash"] != after["updated_hash"]
            changed += sum(old[k] != new[k] for k in old.keys() & new.keys())
            if added and removed:
                replacements += min(len(added), len(removed))
                pending.append({"article_hash": aid, "reason": "POSSIBLE_URL_REPLACEMENT",
                                "removed": [list(k) for k in sorted(removed)],
                                "added": [list(k) for k in sorted(added)]})
    return {"comparison": "KNOWN", "new_articles": len(new_ids - old_ids),
            "deleted_articles": len(old_ids - new_ids), "new_images": new_images,
            "deleted_images": deleted_images, "updated_articles": updated,
            "classification_changes": changed, "url_changes": None if replacements else 0,
            "possible_url_changes": replacements, "pending_changes": pending,
            "deleted_article_hashes": sorted(old_ids - new_ids)}


def validate_references(portal, previous, data_directory):
    from best_shot_ui import validate_best_shot_config
    from research_identifications import validate_registry
    from research_ui import build_research_cases
    old = {row["observation_id"]: row for row in previous["observations"]}
    current = {row["observation_id"]: row for row in portal["observations"]}
    try:
        config = read_json(Path(data_directory) / "best-shots.json")
        validate_best_shot_config(config, portal)
        validate_registry(read_json(Path(data_directory) / "research-identifications.json"),
                          portal, read_json(Path(data_directory) / "mushroom-master.json"))
        for row in config["entries"]:
            oid = row["observation_id"]
            assert oid in old and oid in current
            assert (old[oid]["src"], old[oid]["article"]["article_id"]) == (
                current[oid]["src"], current[oid]["article"]["article_id"])
        old_cases = build_research_cases(previous)
        new_cases = {case["case_id"]: case for case in build_research_cases(portal)}
        for case in old_cases:
            assert case["case_id"] in new_cases
            assert {photo["observation_id"] for photo in case["photos"]} <= {
                photo["observation_id"] for photo in new_cases[case["case_id"]]["photos"]}
    except (ValueError, KeyError, AssertionError):
        raise SyncError("PROTECTED_REFERENCE_ERROR") from None
    return {"best_shot_references_preserved": len(config["entries"]),
            "research_cases_preserved": len(old_cases)}


class SyncRun:
    def __init__(self, previous_directory, report_path, *, safe_deletions=False, deletion_preview=False, deletion_observe_only=False):
        self.previous_directory = Path(previous_directory)
        self.report_path = Path(report_path)
        self.status = {"version": 1, "result": "BLOCKED", **compare_inventory(None, {}),
                       "last_success_at": None, "classification_review_count": None,
                       "fetch_error": None, "id_compatibility_error": None}
        self.status["fetch_audit"] = {}
        self.excluded_draft_hashes = set()
        self.previous = read_json(self.previous_directory / "portal-data.json")
        observation_groups(self.previous)
        phase = read_json(self.previous_directory / "phase3c-production-status.json")
        if (phase.get("cutover_active") is not True or phase.get("validation", {}).get("valid") is not True
                or phase.get("production_image_count") != len(self.previous["observations"])):
            raise SyncError("PREVIOUS_PUBLICATION_NOT_HEALTHY")
        snapshot = self.previous_directory / "article-sync-snapshot.json"
        self.previous_snapshot = validate_snapshot(read_json(snapshot), self.previous) if snapshot.exists() else None
        if self.previous_snapshot:
            self.status["last_success_at"] = self.previous_snapshot["last_success_at"]
        from sync_retirement import Retirement
        self.retirement = Retirement(self.previous, self.previous_snapshot, self.previous_directory)
        self.effective_previous = self.previous
        self.article_files = None
        from sync_exceptions import NameMigrations
        self.name_migrations = NameMigrations(self.previous, self.previous_snapshot)
        from sync_adoptions import Adoptions
        self.adoptions = Adoptions(self.previous, self.previous_snapshot)
        self.deletion_observe_only = deletion_observe_only
        self.deletions = None
        if self.previous_snapshot and "deletions" in self.previous_snapshot and not safe_deletions:
            raise SyncError("DELETION_HISTORY_GUARD_REQUIRED")
        if safe_deletions:
            import subprocess
            from deletion_guard import DeletionGuard
            if self.previous_snapshot is None: raise SyncError("DELETION_SEALED_BASELINE_REQUIRED")
            try:
                commit = subprocess.check_output(["git", "-C", str(self.previous_directory), "rev-parse", "HEAD"], stderr=subprocess.DEVNULL, text=True).strip()
                # The checked out files must be exactly those in that commit.
                for filename in ("portal-data.json", "article-sync-snapshot.json", "phase3c-production-status.json"):
                    recorded = subprocess.check_output(["git", "-C", str(self.previous_directory), "show", "HEAD:"+filename], stderr=subprocess.DEVNULL)
                    if recorded != (self.previous_directory/filename).read_bytes(): raise ValueError()
            except Exception: raise SyncError("DELETION_BASELINE_COMMIT_INVALID") from None
            run_id = os.environ.get("GITHUB_RUN_ID")
            if not deletion_preview and (not run_id or not run_id.isdigit()): raise SyncError("DELETION_TRUSTED_RUN_REQUIRED")
            attempt = os.environ.get("GITHUB_RUN_ATTEMPT", "1")
            if not attempt.isdigit() or int(attempt)<1: raise SyncError("DELETION_TRUSTED_RUN_REQUIRED")
            evidence_run = "preview" if deletion_preview else "actions:"+run_id+":attempt:"+attempt
            self.deletions = DeletionGuard(self.previous, read_json(snapshot), commit, Path(__file__).parent, evidence_run, preview=deletion_preview)

    def capture(self, article_files, metadata):
        if not article_files:
            raise SyncError("EMPTY_HARVEST")
        self.article_files, self.metadata = article_files, metadata

    def project_research_candidates(self, entries, shadows, taxonomy):
        import main
        from research_candidates import project
        from sync_adoptions import fetch_public_image

        if not any(tentative_label(row) for row in shadows):
            return entries, shadows, {}, {}
        if self.article_files is None:
            raise SyncError("HARVEST_NOT_COMPLETED")
        from sync_deletions import healthy_fetch

        articles = inventory(self.article_files, self.metadata, shadows)
        healthy_fetch(self.status["fetch_audit"], articles, self.excluded_draft_hashes)

        def fetch_image(src):
            try:
                return main.extract_exif_from_bytes(fetch_public_image(src)) or {}
            except SyncError:
                return None

        self.raw_research_shadows = shadows
        projected, view, exif, audit = project(
            entries, shadows, self.metadata, articles,
            self.previous, self.previous_snapshot or {}, taxonomy,
            excluded_drafts=self.excluded_draft_hashes, retirement_manifest=self.retirement.manifest,
            adoptions=self.adoptions.manifests,
            comment_registry=read_json(Path(__file__).parent / "comments/cases.json"),
            verify_name=main.is_subject_label_candidate, page_filename=main.safe_filename, fetch_image=fetch_image,
        )
        self.candidate_audit = audit
        self.status["research_candidate_counts"] = dict(Counter(row["decision"] for row in audit))
        return projected, view, exif, {
            "pre_candidate_projection_image_count": len(entries),
            "research_candidate_projection_delta": len(projected) - len(entries),
        }

    def project_names(self, portal, entries, shadows):
        raw_shadows = getattr(self, "raw_research_shadows", shadows)
        raw_articles = inventory(self.article_files, self.metadata, raw_shadows)
        return self.name_migrations.project(portal, entries, raw_articles)

    def project_adoptions(self, portal, entries, shadows):
        if not self.adoptions.manifests: return entries, shadows
        import main
        phase = read_json(main.PHASE3C_PRODUCTION_STATUS_FILE)
        if phase.get("cutover_active") is not True or phase.get("validation", {}).get("valid") is not True:
            raise SyncError("ADOPTION_RAW_PHASE3C_INVALID")
        raw_shadows = getattr(self, "raw_research_shadows", shadows)
        raw_articles = inventory(self.article_files, self.metadata, raw_shadows)
        from sync_adoptions import source_occurrences
        sources = source_occurrences(self.article_files, self.metadata, raw_shadows, raw_articles)
        projected, view_shadows = self.adoptions.project(portal, entries, shadows, sources)
        if phase["production_image_count"] != len(entries):
            raise SyncError("ADOPTION_RAW_PHASE3C_INVALID")
        phase.update(raw_phase3c_image_count=len(entries), manual_adoption_count=len(self.adoptions.targets),
                     production_image_count=len(projected), net_image_delta_vs_legacy=len(projected)-phase["legacy_image_count"])
        write_json(main.PHASE3C_PRODUCTION_STATUS_FILE, phase)
        return projected, view_shadows

    def annotate_adoptions(self, portal):
        return self.adoptions.annotate(portal) if self.adoptions.manifests else portal

    def reconcile(self, portal, shadows):
        if self.article_files is None:
            raise SyncError("HARVEST_NOT_COMPLETED")
        self.articles = inventory(self.article_files, self.metadata, shadows)
        self.status["published_article_count"] = len(self.articles)
        self.status["detected_image_count"] = sum(len(row["images"]) for row in self.articles.values())
        old_groups, new_groups = observation_groups(self.previous), observation_groups(portal)
        self.status.update(previous_photo_count=len(self.previous["observations"]),
                           candidate_gallery_photo_count=len(portal["observations"]),
                           missing_published_photo_keys=len(old_groups.keys() - new_groups.keys()),
                           missing_published_article_ids=len({aid for aid, _ in old_groups} - {aid for aid, _ in new_groups}))
        missing_keys = old_groups.keys() - new_groups.keys()
        missing_draft_keys = {key for key in missing_keys if digest(key[0]) in self.excluded_draft_hashes}
        self.status["missing_photos_in_excluded_drafts"] = sum(len(old_groups[key]) for key in missing_draft_keys)
        self.status["missing_articles_in_excluded_drafts"] = len({aid for aid, _ in missing_draft_keys})
        self.status["missing_articles_from_api_harvest"] = len({digest(aid) for aid, _ in missing_keys}
            - set(self.articles) - self.excluded_draft_hashes)
        before = self.previous_snapshot["articles"] if self.previous_snapshot else None
        differences = compare_inventory(before, self.articles)
        self.status.update({k: v for k, v in differences.items()
                            if k not in {"pending_changes", "deleted_article_hashes"}})
        self.status["deleted_article_hashes"] = differences.get("deleted_article_hashes", [])
        self.status["pending_changes"] = differences.get("pending_changes", [])
        pending_images = [{"article_hash": aid, "url_hash": image["url_hash"],
                           "ordinal": image["ordinal"], "state": image["state"], "reason": image["reason"]}
                          for aid, article in self.articles.items() for image in article["images"]
                          if image["state"] in REVIEW_STATES]
        # Production conflicts can retain a legacy label even when the DOM
        # detector supplies a named mushroom. Keep that independent review signal.
        pending_keys = {(x["article_hash"], x["url_hash"], x["ordinal"]) for x in pending_images}
        for (aid, src), rows in observation_groups(portal).items():
            for ordinal, row in enumerate(rows):
                key = (digest(aid), digest(src), ordinal)
                state = row.get("classification", {}).get("status")
                if state not in SAFE_NEW and key not in pending_keys:
                    pending_images.append({"article_hash": key[0], "url_hash": key[1],
                                           "ordinal": ordinal, "reason": state})
                    pending_keys.add(key)
        self.status["classification_review_count"] = len(pending_images)
        self.status["classification_state_counts"] = dict(Counter(
            image["state"] for article in self.articles.values() for image in article["images"]))
        self.status["pending_classification"] = pending_images
        if self.deletions:
            try:
                self.deletions.prepare(self.articles, self.status["fetch_audit"], self.excluded_draft_hashes)
                if self.deletion_observe_only:
                    raise SyncError("DELETION_OBSERVATION_ONLY")
            finally:
                self.status["deletions"] = self.deletions.summary()
        if before:
            if len(self.articles) < len(before) * .9:
                raise SyncError("ABNORMAL_ARTICLE_DECREASE")
            if (differences["deleted_articles"] or differences["deleted_images"]) and not self.deletions:
                raise SyncError("DELETION_OR_URL_CHANGE_REQUIRES_REVIEW")
        self.effective_previous = self.retirement.prepare(portal, self.articles, self.excluded_draft_hashes,
            Path(__file__).parent / "data")
        if self.name_migrations.manifests:
            # Only an independently validated unique target changes the comparison
            # name; all original ID/URL/multiplicity/new-photo guards still run.
            self.effective_previous = self.name_migrations.effective_previous
        if self.deletions and self.deletions.targets:
            from sync_deletions import without_targets
            # Compose with validated name migrations instead of resurrecting
            # removed rows when effective_previous is projected.
            self.effective_previous = without_targets(self.effective_previous, self.deletions.targets)
        # Manual occurrences have already passed their independent exact-target
        # proof. Run the ORIGINAL automatic gate on all other occurrences.
        normal = self.adoptions.without_manual(portal) if self.adoptions.manifests else portal
        normal_previous = self.adoptions.without_manual(self.effective_previous) if self.adoptions.manifests else self.effective_previous
        normal_result = reconcile_ids(normal, normal_previous)
        if not self.adoptions.manifests:
            result = normal_result
        else:
            result = deepcopy(portal)
        if self.adoptions.manifests:
            normal_ids = {r["production_index"]:r["observation_id"] for r in normal_result["observations"]}
            for row in result["observations"]:
                if row["production_index"] in normal_ids: row["observation_id"] = normal_ids[row["production_index"]]
        observation_groups(result)
        self.status["retirement"] = self.retirement.status()
        # Read-only receipt: record automatic additions AFTER unchanged Phase 1
        # classification/identity gates. This never grants publication permission.
        old_ids = {r["observation_id"] for r in self.effective_previous["observations"]}
        self.automatic_additions = automatic_addition_records(normal_result, old_ids)
        return result

    def finalize(self, output, flags, data_directory):
        output = Path(output)
        portal = read_json(output / "portal-data.json")
        phase = read_json(output / "phase3c-production-status.json")
        status = read_json(output / "portal-data-status.json")
        if (phase.get("cutover_active") is not True or phase.get("validation", {}).get("valid") is not True
                or status.get("build_ok") is not True or not all(flags)
                or phase.get("production_image_count") != len(portal["observations"])):
            raise SyncError("OUTPUT_INTEGRITY_ERROR")
        if "pre_candidate_projection_image_count" in phase:
            before_manual = phase.get("raw_phase3c_image_count", phase["production_image_count"])
            if (phase["hybrid_candidate_image_count"] != phase["pre_candidate_projection_image_count"]
                    or phase["pre_candidate_projection_image_count"] + phase["research_candidate_projection_delta"]
                    != before_manual):
                raise SyncError("CANDIDATE_OUTPUT_COUNT_INVALID")
        if self.adoptions.manifests:
            if (phase.get("raw_phase3c_image_count", -1) + len(self.adoptions.targets) != len(portal["observations"])
                    or phase.get("manual_adoption_count") != len(self.adoptions.targets)):
                raise SyncError("ADOPTION_OUTPUT_COUNT_INVALID")
        reference_previous = self.previous
        if self.deletions and self.deletions.targets:
            # prepare already proved all non-archive references remain protected;
            # the unchanged validator now checks every remaining research photo.
            reference_previous = self.effective_previous
        self.status.update(validate_references(portal, reference_previous, data_directory))
        old = {row["observation_id"]: row for row in self.effective_previous["observations"]}
        current = {row["observation_id"]: row for row in portal["observations"]}
        preserved = sum(oid in current and (row["src"], row["article"]["article_id"]) == (
            current[oid]["src"], current[oid]["article"]["article_id"]) for oid, row in old.items())
        if preserved != len(old):
            raise SyncError("ID_COMPATIBILITY_ERROR")
        self.status.update(previous_photo_count=len(self.previous["observations"]), preserved_photo_ids=preserved,
                           gallery_photo_count=len(current))
        for filename in ("index.html", "new-top.html", "records.html", "season.html", "features.html",
                         "research.html", "best-shots.html", "favorite.html"):
            file = output / filename
            if not file.is_file() or file.stat().st_size == 0:
                raise SyncError("OUTPUT_PAGE_MISSING")
        now = datetime.now(timezone.utc).isoformat()
        try:
            self.status["retired_output_inspection"] = self.retirement.inspect_output(output, portal, self.articles)
        except SyncError:
            self.status["retired_output_inspection"] = getattr(self.retirement, "inspection_failure", {"result": "BLOCKED"})
            raise
        additions = [{**row, "added_at": now} for row in self.automatic_additions]
        previous_receipts = self.previous_snapshot.get("automatic_additions", []) if self.previous_snapshot else []
        deletion_receipts = None
        if self.deletions:
            deletion_receipts = self.deletions.finish(portal, self.articles, output, now)
            self.status["deletions"] = self.deletions.summary()
            retired_ids = {r["observation_id"] for r in deletion_receipts}
            previous_receipts = [r for r in previous_receipts if r["observation_id"] not in retired_ids]
        history = previous_receipts + additions
        validate_automatic_additions(history, portal)
        self.status["automatic_added_photo_count"] = len(additions)
        self.status["automatic_added_at"] = now if additions else None
        snapshot = seal_snapshot(self.articles, portal, now, self.retirement.ledger,
                                 automatic_additions=history,
                                 name_migrations=self.name_migrations.finish(portal, now),
                                 manual_adoptions=self.adoptions.finish(portal, now),
                                 deletions=deletion_receipts,
                                 deletion_history_head=(self.deletions.summary()["history_head"] if self.deletions else None))
        validate_snapshot(snapshot, portal)
        if self.deletions:
            # A durable result receipt is saved AFTER every output validator and
            # BEFORE any candidate replaces output or reaches the deployment step.
            self.deletions.outcome("CANDIDATE_VALIDATED", portal=portal, articles=self.articles)
            snapshot["payload"]["deletion_history_head"] = self.deletions.summary()["history_head"]
            snapshot["sha256"] = payload_hash(snapshot["payload"])
            validate_snapshot(snapshot, portal)
            self.status["deletions"] = self.deletions.summary()
        self.status["name_migration_count"] = len(self.name_migrations.ledger)
        self.status["name_migrations_applied_this_run"] = len(self.name_migrations.events)
        self.status["manual_adoption_count"] = len(self.adoptions.ledger)
        self.status["manual_adoptions_applied_this_run"] = len(self.adoptions.events)
        self.status["generated_html_pages"] = sum(1 for _ in output.rglob("*.html"))
        self.status.update(result="SUCCESS", last_success_at=now,
                           bootstrap=self.previous_snapshot is None)
        write_json(output / "article-sync-snapshot.json", snapshot)
        # Public status is counts/error codes only; Phase 2 details remain in report.
        public = {k: v for k, v in self.status.items() if k not in {"pending_changes", "pending_classification", "deleted_article_hashes"}}
        write_json(output / "article-sync-status.json", public)
        write_json(self.report_path, self.status)


def run(previous, output="output", report="cache/article-sync-report.json", *, safe_deletions=False, deletion_preview=False, deletion_observe_only=False):
    """Generate into an isolated candidate; failed builds never replace output."""
    import main
    sync = None
    try:
        if deletion_observe_only and (not safe_deletions or deletion_preview):raise SyncError('DELETION_MODE_INVALID')
        sync = (SyncRun(previous, report, safe_deletions=True, deletion_preview=deletion_preview, deletion_observe_only=deletion_observe_only) if safe_deletions else SyncRun(previous, report))
        output_path = Path(output).resolve()
        original_path = sync.previous_directory.resolve()
        if sync.retirement.initial and (output_path == original_path or output_path in original_path.parents):
            raise SyncError("RETIREMENT_ORIGINAL_OVERWRITE_FORBIDDEN")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="hatena-sync-", dir=output_path.parent) as temporary:
            stage = Path(temporary) / "site"
            originals = {key: value for key, value in vars(main).items()
                         if isinstance(value, str) and (value == main.OUTPUT_DIR
                         or value.startswith(main.OUTPUT_DIR + os.sep))}
            try:
                for key, value in originals.items():
                    setattr(main, key, str(stage) + value[len(main.OUTPUT_DIR):]) if key != "OUTPUT_DIR" else None
                main.OUTPUT_DIR = str(stage)
                # Legacy audits can print article titles/URLs. Keep daily action logs
                # free of source content and third-party error bodies.
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    main.build_gallery(sync_run=sync)
            finally:
                for key, value in originals.items():
                    setattr(main, key, value)
            if deletion_preview:
                sync.status.update(result="PREVIEW", publication="NOT_ATTEMPTED")
                write_json(report, sync.status)
                print("Read-only deletion candidate validated: PREVIEW")
                return 0
            # This wrapper never writes gh-pages. The existing deployment step runs
            # only after exit 0, with the approved fresh candidate directory.
            if output_path.exists():
                backup = Path(temporary) / "old-site"
                output_path.rename(backup)
                try:
                    stage.rename(output_path)
                except OSError:
                    backup.rename(output_path)
                    raise
            else:
                stage.rename(output_path)
        print("Article sync candidate validated: SUCCESS")
        return 0
    except Exception as error:
        code = str(error) if isinstance(error, SyncError) else "FETCH_OR_GENERATION_ERROR"
        if sync and getattr(sync, "deletions", None):
            try:
                if code=="DELETION_OBSERVATION_ONLY":
                    sync.deletions.outcome("OBSERVATION_ONLY", articles=sync.articles)
                else:
                    sync.deletions.failure(code)
            except Exception:
                code = "DELETION_HISTORY_PERSISTENCE_FAILED"
            sync.status["deletions"] = sync.deletions.summary()
        state = deepcopy(sync.status) if sync else {
            "version": 1, **compare_inventory(None, {}), "last_success_at": None,
            "classification_review_count": None}
        state.update(result="BLOCKED", error_code=code, attempted_at=datetime.now(timezone.utc).isoformat())
        state["fetch_error"] = code if code.startswith(("API_", "ATOM_", "FETCH_")) else None
        state["baseline_error"] = code if code.startswith(("BASELINE_", "SNAPSHOT_", "PREVIOUS_", "PORTAL_")) else None
        state["id_compatibility_error"] = code if code in {
            "ID_COMPATIBILITY_ERROR", "PROTECTED_REFERENCE_ERROR", "DUPLICATE_OCCURRENCE_AMBIGUOUS",
            "REMOVED_OR_REPLACED_PUBLISHED_PHOTO", "PUBLISHED_NAME_CHANGE_REQUIRES_REVIEW"} else None
        write_json(report, state)
        print("Article sync blocked: " + code)
        return 1


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--previous", required=True)
    parser.add_argument("--output", default="output")
    parser.add_argument("--report", default="cache/article-sync-report.json")
    parser.add_argument("--safe-deletions", action="store_true", help="Require durable independent evidence and protected-reference checks")
    parser.add_argument("--deletion-observe-only", action="store_true", help="Persist real observations but forbid candidate generation and publication")
    parser.add_argument("--deletion-preview", action="store_true", help="Validate in temporary output; never replace output or write audit refs")
    args = parser.parse_args()
    if args.deletion_observe_only and (not args.safe_deletions or args.deletion_preview): parser.error("--deletion-observe-only requires --safe-deletions and cannot be a preview")
    if args.deletion_preview and not args.safe_deletions: parser.error("--deletion-preview requires --safe-deletions")
    raise SystemExit(run(args.previous, args.output, args.report, safe_deletions=args.safe_deletions, deletion_preview=args.deletion_preview, deletion_observe_only=args.deletion_observe_only))
