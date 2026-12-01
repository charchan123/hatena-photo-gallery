"""Offline verifier for the single reviewed, append-only comment binding."""

import json
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from comments.tools.seed import COMMENTS, INITIAL_DIGEST, ROOT, initial_registry, sql
from research_comments import fingerprint, registry_digest, validate_bindings

MIGRATION = "0004_add_research_1897f747ee31385c.sql"
PROPOSAL = ROOT / "audit/research-candidate-photos-20261129/comment-binding-proposal.json"


def anchor(case):
    return (case["id"], case["label"], fingerprint(case["article_identity"], case["observation_ids"]))


def bindings():
    previous = initial_registry()
    draft = json.loads(PROPOSAL.read_text(encoding="utf-8"))
    if draft["registry_sha256"] != INITIAL_DIGEST or draft["approval"] != "NOT_REQUESTED":
        raise ValueError("prior binding proposal has changed")
    reviewed = validate_bindings({**previous, "cases": previous["cases"] + [draft["case"]]})
    return previous, reviewed


def migration_sql(previous, reviewed):
    case = reviewed["cases"][-1]
    cases = ",\n    ".join(f"({','.join(map(sql, anchor(row)))})" for row in previous["cases"])
    aliases = ",\n    ".join(
        f"({sql(alias)},{sql(row['id'])})"
        for row in previous["cases"] for alias in row["render_ids"]
    )
    new_case = ",".join(map(sql, anchor(case)))
    new_aliases = "\n".join(
        f"INSERT INTO aliases(alias,case_id) VALUES({sql(alias)},{sql(case['id'])});"
        for alias in case["render_ids"]
    )
    return f"""-- Append one reviewed case. D1 applies the entire migration transactionally.
-- Require the exact previous registry contents and a valid existing installation.
CREATE TABLE _guard_comment_case_67 (ok INTEGER NOT NULL CHECK (ok = 1));
WITH expected_cases(id,label,identity_hash) AS (
    VALUES
    {cases}
), expected_aliases(alias,case_id) AS (
    VALUES
    {aliases}
)
INSERT INTO _guard_comment_case_67(ok)
SELECT CASE WHEN
    (SELECT value FROM metadata WHERE key='registry_sha256') = {sql(INITIAL_DIGEST)}
    AND (SELECT value FROM metadata WHERE key='schema_version') = '1'
    AND EXISTS (SELECT 1 FROM metadata WHERE key='installation_id'
        AND length(value)=32 AND value NOT GLOB '*[^0-9a-f]*')
    AND (SELECT COUNT(*) FROM cases) = (SELECT COUNT(*) FROM expected_cases)
    AND NOT EXISTS (SELECT * FROM expected_cases EXCEPT SELECT id,label,identity_hash FROM cases)
    AND (SELECT COUNT(*) FROM aliases) = (SELECT COUNT(*) FROM expected_aliases)
    AND NOT EXISTS (SELECT * FROM expected_aliases EXCEPT SELECT alias,case_id FROM aliases)
THEN 1 ELSE 0 END;
INSERT INTO cases(id,label,identity_hash) VALUES({new_case});
{new_aliases}
UPDATE metadata SET value={sql(registry_digest(reviewed))}
WHERE key='registry_sha256' AND value={sql(INITIAL_DIGEST)};
INSERT INTO _guard_comment_case_67(ok)
SELECT CASE WHEN (SELECT value FROM metadata WHERE key='registry_sha256')
    = {sql(registry_digest(reviewed))} THEN 1 ELSE 0 END;
DROP TABLE _guard_comment_case_67;
"""


def verify_migration():
    previous, reviewed = bindings()
    actual = validate_bindings(json.loads((COMMENTS / "cases.json").read_text(encoding="utf-8")))
    if reviewed != actual:
        raise ValueError("expected exactly one appended candidate case with the original 66 rows")
    file = COMMENTS / "migrations" / MIGRATION
    if file.read_bytes() != migration_sql(previous, reviewed).encode("utf-8"):
        raise ValueError("reviewed append migration does not match the exact case bindings")
    return registry_digest(reviewed)


if __name__ == "__main__":
    print(verify_migration())
