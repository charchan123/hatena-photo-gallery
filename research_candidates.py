"""Conservative projection of author-supplied tentative mushroom labels."""

from collections import Counter, defaultdict
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from research_ui import _stable_id, is_research_observation


STATUS = "confirmed_mushroom_candidate_name"
REASON = "author_candidate_name"
NAME_REFERENCES = Path(__file__).resolve().parent / "data" / "research-candidate-names.json"
QUESTION = re.compile(r"([^?？]+)[?？]$")
HEADING_TAGS = {"h1", "h2", "h3", "h4", "h5", "h6"}
IMAGE_BLOCK_TAGS = {"p", "figure", "img", "a"}
IMAGE_INLINE_TAGS = {"a", "img", "br", "span", "strong", "em", "b", "i"}


def candidate_base(label):
    match = QUESTION.fullmatch(label or "")
    if match and match[1].strip() == match[1]:
        return match[1]
    return None


def dom_candidates(body, block_tags, classify_block, normalize_text):
    """Find image-only siblings in a single standalone label's section."""
    found = {}
    for index, heading in enumerate(body.find_all(block_tags)):
        label = normalize_text(heading.get_text(" ", strip=True))
        if not label or len(label) > 80 or label[-1] not in "?？" or heading.find("img"):
            continue
        if heading.find_parent(("a", "blockquote", "figure", "li", "table", "aside")):
            continue
        # One isolated label, without a second line or competing inline structure.
        clear = heading.find(("a", "br")) is None
        seen_photo = False
        for block in heading.next_siblings:
            if block.name is None:
                if not str(block).strip():
                    continue
                break
            if block.name in HEADING_TAGS or block.name not in IMAGE_BLOCK_TAGS:
                break
            content = normalize_text(block.get_text(" ", strip=True))
            images = [block] if block.name == "img" else block.find_all("img")
            if images:
                pure_image_block = not content and all(
                    child.name in IMAGE_INLINE_TAGS for child in block.find_all(True)
                )
                for image in images:
                    # A later label always owns its own siblings.
                    found[id(image)] = (label, index, clear and pure_image_block)
                clear = clear and pure_image_block
                seen_photo = True
            elif content:
                kind = classify_block(content)["status"]
                if kind != "ordinary_non_subject_text" or content[-1] not in "。！!":
                    break
                # Prose between photos is allowed. A paragraph before the first
                # photo makes the association unclear.
                clear = clear and seen_photo
    return found


def _valid_article_url(value):
    if not isinstance(value, str):
        return False
    url = urlsplit(value)
    return (url.scheme == "https" and url.netloc == "exsudoporus-ruber.hatenablog.jp"
            and re.fullmatch(r"/entry/\d{4}/\d{2}/\d{2}/\d{6}", url.path)
            and not url.query and not url.fragment)


def _reason(row, label, metadata, names, taxonomy, verify_name):
    from sync_adoptions import public_image_url

    if not row.get("candidate_scope_clear") or not verify_name(label):
        return "candidate_scope_unclear"
    base = candidate_base(label)
    if not base or base in {"キノコ", "きのこ", "不明", "菌類"}:
        return "candidate_not_a_name"
    if any(mark in base for mark in ("不明", "の仲間", "仮称", "広義")):
        return "candidate_name_ambiguous"
    entry = taxonomy["exact_canonical"].get(base) or taxonomy["exact_alias"].get(base)
    if entry and entry["subject_type"] == "non_mushroom":
        return "candidate_non_mushroom"
    if not ((entry and entry["subject_type"] == "mushroom" and entry["sources"])
            or (not entry and base in names)):
        return "candidate_name_unverified"
    if row.get("detected_label") != label or row.get("subject_state_status") != "accepted_subject":
        return "candidate_scope_unclear"
    alt = row.get("legacy_alt")
    # A bare ALT is a competing assertion of identification, even for the same name.
    if alt and candidate_base(alt) != base:
        return "candidate_alt_conflict"
    if row.get("has_explicit_non_mushroom_signal"):
        return "candidate_article_conflict"
    if (not metadata.get("article_id") or not _valid_article_url(metadata.get("url"))
            or not public_image_url(row["src"])):
        return "candidate_source_unsupported"
    return None


def project(entries, shadows, metadata, inventory, previous, snapshot, taxonomy, *,
            excluded_drafts, retirement_manifest, adoptions, comment_registry,
            verify_name, fetch_image):
    """Evaluate whole photo groups and return validated additions plus a private audit."""
    from article_sync import digest
    from research_comments import validate_bindings

    names = json.loads(NAME_REFERENCES.read_text(encoding="utf-8"))
    prior = defaultdict(list)
    for row in previous["observations"]:
        prior[row["src"]].append(row)
    existing_cases = {
        (row["article"]["article_id"], candidate_base(row["gallery_name"]))
        for row in previous["observations"] if is_research_observation(row)
    }
    comment_ids = {alias for row in validate_bindings(comment_registry)["cases"]
                   for alias in row["render_ids"]}
    retired_sources = {row["image_url_sha256"] for row in retirement_manifest["observations"]}
    deleted = snapshot.get("deletions", [])
    blocked_sources = retired_sources | {row["url_hash"] for row in deleted}
    reserved_sources = {row["url_hash"] for row in adoptions}
    blocked_articles = {retirement_manifest["target_article_sha256"], *excluded_drafts}
    blocked_articles.update(row["article_hash"] for row in deleted if row["kind"] == "article_deleted")
    url_counts = Counter(im["url_hash"] for article in inventory.values() for im in article["images"])

    groups = defaultdict(list)
    for row in shadows:
        label = row.get("candidate_label")
        if not label:
            # Detect legacy inheritance outside the permitted DOM range, or ALT-only
            # tentative labels, so a new occurrence cannot enter through fallback.
            for possible in (row.get("detected_label"), row.get("legacy_alt")):
                if possible and possible.endswith(("?", "？")):
                    label = possible
                    break
        if label:
            groups[(row.get("article_id"), row.get("candidate_block"), label)].append(row)

    counts = Counter((aid, candidate_base(label)) for aid, _, label in groups)
    held, selected, audit, exif = set(), {}, [], {}
    for (aid, block, label), rows in groups.items():
        case_key = (aid, candidate_base(label))
        case_id = _stable_id((label, "article_id", aid))
        info = metadata.get(rows[0]["article_path"], {})
        existing = []
        new = []
        for row in rows:
            src = row["src"]
            old = prior[src]
            if old:
                existing.append(row)
                if (len(old) == 1 and old[0]["article"]["article_id"] == aid
                        and old[0]["classification"]["status"] == STATUS):
                    # Re-render only the exact prior name. Source edits, duplicate
                    # occurrences and removals still go through ordinary sync guards.
                    if (old[0]["gallery_name"] == label and block is not None
                            and url_counts[digest(src)] == 1
                            and not _reason(row, label, info, names, taxonomy, verify_name)):
                        selected[src] = (row, label)
                continue
            new.append(row)
        reason = None
        if new:
            if existing or case_key in existing_cases or case_id in comment_ids:
                reason = "candidate_existing_case_or_photo"
            elif counts[case_key] != 1 or block is None:
                reason = "candidate_scope_unclear"
            elif digest(aid or "") in blocked_articles or any(
                    digest(row["src"]) in blocked_sources for row in new):
                reason = "candidate_retired_or_deleted"
            elif any(digest(row["src"]) in reserved_sources for row in new):
                reason = "candidate_manual_adoption_reserved"
            elif any(url_counts[digest(row["src"])] != 1 for row in new):
                reason = "candidate_duplicate_url"
            else:
                reason = next((problem for row in new if (problem := _reason(
                    row, label, info, names, taxonomy, verify_name))), None)
            if reason is None:
                fetched = {row["src"]: fetch_image(row["src"]) for row in new}
                if any(value is None for value in fetched.values()):
                    reason = "candidate_image_fetch_failed"
                else:
                    exif.update(fetched)
                    selected.update((row["src"], (row, label)) for row in new)
            if reason:
                held.update(row["src"] for row in new if digest(row["src"]) not in reserved_sources)
        for row in rows:
            audit.append({"article_id": aid, "article_url": info.get("url"), "label": label,
                          "src": row["src"], "image_position": row.get("candidate_image_position"),
                          "decision": "existing" if row in existing else reason or "add"})

    # Reuse the raw result for every unaffected photo. The ordinary reconciliation
    # still checks all IDs, retirement/deletion, and manual adoption receipts.
    updated = [entry for entry in entries
               if entry["src"] not in held and entry["src"] not in selected]
    updated.extend({"src": src, "alt": label} for src, (_, label) in selected.items())
    view = []
    for row in shadows:
        match = selected.get(row["src"])
        if match and match[0] is row:
            view.append({**row, "gallery_name": match[1], "subject_type": "mushroom",
                         "classification_reason": REASON, "classification_confidence": "high",
                         "taxonomy_canonical_name": None, "taxonomy_match_type": "none"})
        else:
            view.append(row)
    return updated, view, exif, audit
