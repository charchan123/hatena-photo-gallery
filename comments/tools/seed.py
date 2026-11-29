"""Verify the initial 66-case seed byte-for-byte, with no writes."""

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from research_comments import fingerprint, registry_digest, validate_bindings

COMMENTS = ROOT / "comments"
INITIAL_MIGRATIONS = ("0001_comments.sql", "0002_guards.sql", "0003_reviewed_cases.sql")
INITIAL_DIGEST = "240e897c1edfddcef4d658f774885373be254c704c7f03b7535ac4f606bb10c5"


def sql(value):
    return "'" + value.replace("'", "''") + "'"


def initial_registry():
    registry = validate_bindings(json.loads((COMMENTS / "staging/cases.json").read_text(encoding="utf-8")))
    if registry_digest(registry) != INITIAL_DIGEST:
        raise ValueError("initial comment registry has changed")
    return registry


def verify_initial_seed():
    registry = initial_registry()
    lines = [
        "-- Reviewed initial 66-case registry. No existing case IDs are renumbered.",
        "INSERT INTO metadata(key,value) VALUES('installation_id',lower(hex(randomblob(16))));",
        "INSERT INTO metadata(key,value) VALUES('schema_version','1');",
        "INSERT INTO metadata(key,value) VALUES('registry_sha256'," + sql(INITIAL_DIGEST) + ");",
    ]
    for case in registry["cases"]:
        anchor = fingerprint(case["article_identity"], case["observation_ids"])
        values = ",".join(map(sql, (case["id"], case["label"], anchor)))
        lines.append(f"INSERT INTO cases(id,label,identity_hash) VALUES({values});")
        for alias in case["render_ids"]:
            lines.append(f"INSERT INTO aliases(alias,case_id) VALUES({sql(alias)},{sql(case['id'])});")
    expected = ("\n".join(lines) + "\n").encode("utf-8")
    if (COMMENTS / "migrations" / INITIAL_MIGRATIONS[-1]).read_bytes() != expected:
        raise ValueError("initial comment migration has changed")
    return INITIAL_DIGEST


if __name__ == "__main__":
    print(verify_initial_seed())
