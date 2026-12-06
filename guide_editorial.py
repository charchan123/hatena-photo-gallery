"""Apply reviewed prose to the public guide without editing the master."""

import hashlib
import json
import logging
from pathlib import Path
from urllib.parse import urlsplit


EDITORIAL_PATH = Path(__file__).resolve().parent / "data" / "guide-editorial-overrides.json"
EDITABLE_LABELS = {"特徴", "生態", "生育環境", "資料に記載された発生時期"}
CLASSIFICATION_LABELS = {"学名", "学名の資料比較", "科名", "属名"}
LOG = logging.getLogger(__name__)


def revision_sha256(value):
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def identity_sha256(master, knowledge):
    identity = {key: master.get(key) for key in (
        "mushroom_id", "canonical_name_ja", "scientific_name", "taxonomy",
    )}
    identity["display"] = [row for row in knowledge["rows"] if row["label"] in CLASSIFICATION_LABELS]
    return revision_sha256(identity)


def load_editorial_entries(path):
    if path is None or not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if data["version"] == 1 and isinstance(data["entries"], dict):
            return data["entries"]
    except (OSError, ValueError, TypeError, KeyError):
        pass
    LOG.warning("Guide editorial entries require review: %s", path)
    return {}


def _safe_source(source):
    if not isinstance(source, dict) or not all(
        isinstance(source.get(key), str) and source[key].strip()
        for key in ("source_id", "organization", "title", "url")
    ):
        return False
    url = source["url"]
    if any(char.isspace() or ord(char) < 32 or char in '\\"<>\'' for char in url):
        return False
    try:
        parsed = urlsplit(url)
        return parsed.scheme == "https" and bool(parsed.hostname) and parsed.username is None
    except ValueError:
        return False


def _reviewed_update(master, knowledge, entry):
    approval = entry.get("approval", {})
    payload = {key: value for key, value in entry.items() if key != "approval"}
    if (approval.get("status") != "approved" or not approval.get("record")
            or approval.get("revision_sha256") != revision_sha256(payload)
            or entry.get("scientific_name") != (master.get("scientific_name") or {}).get("value")
            or entry.get("expected_identity_sha256") != identity_sha256(master, knowledge)):
        return None

    fields = entry["fields"]
    if not isinstance(fields, dict) or not fields or set(fields) - EDITABLE_LABELS:
        return None
    originals = {row["label"]: row for row in knowledge["rows"]}
    existing = {source["source_id"]: source for source in knowledge["sources"]}
    urls = {source["url"] for source in knowledge["sources"]}
    additions = {}
    for source in entry["additional_sources"]:
        if not _safe_source(source) or source["source_id"] in existing or source["source_id"] in additions:
            return None
        if source["url"] in urls:
            return None
        additions[source["source_id"]] = source
        urls.add(source["url"])

    accepted, used = {}, set()
    for label, field in fields.items():
        original = originals.get(label)
        if (original is None or field["expected"] != original
                or not isinstance(field["value"], str) or not field["value"].strip()
                or not isinstance(field["sources"], list) or not field["sources"]):
            return None
        for ref in field["sources"]:
            source = additions.get(ref) or existing.get(ref)
            if not _safe_source(source):
                return None
            used.add(ref)
        accepted[label] = {**original, "value": field["value"]}
    if set(additions) - used:
        return None
    return {
        "rows": [accepted.get(row["label"], row) for row in knowledge["rows"]],
        "sources": knowledge["sources"] + list(additions.values()),
    }


def apply_editorial_entry(master, knowledge, entry):
    if entry is None:
        return knowledge
    try:
        updated = _reviewed_update(master, knowledge, entry)
        if updated is not None:
            return updated
    except (AttributeError, KeyError, TypeError):
        pass
    LOG.warning("Guide editorial entry requires review: %s", master["mushroom_id"])
    return knowledge
