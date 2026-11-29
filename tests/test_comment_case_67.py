"""Test the append migration with synthetic legacy data only."""

import sqlite3

import pytest

from comments.tools.check_case_67 import MIGRATION, anchor, bindings, verify_migration
from comments.tools.seed import COMMENTS, INITIAL_MIGRATIONS, verify_initial_seed
from research_comments import registry_digest
from test_comments_preflight import fresh


def apply(db, filename):
    sql = (COMMENTS / "migrations" / filename).read_text(encoding="utf-8")
    try:
        db.executescript("BEGIN;\n" + sql + "\nCOMMIT;")
    except sqlite3.Error:
        db.rollback()
        raise


def test_all_migrations_from_empty_database_and_exact_reviewed_anchors():
    assert sorted(p.name for p in (COMMENTS / "migrations").glob("*.sql")) == [
        *INITIAL_MIGRATIONS, MIGRATION
    ]
    assert verify_initial_seed()
    new_digest = verify_migration()
    _, registry = bindings()
    db = sqlite3.connect(":memory:")
    db.execute("PRAGMA foreign_keys=ON")
    for filename in (*INITIAL_MIGRATIONS, MIGRATION):
        apply(db, filename)
    assert new_digest == registry_digest(registry)
    assert set(db.execute("SELECT id,label,identity_hash FROM cases")) == {anchor(c) for c in registry["cases"]}
    assert set(db.execute("SELECT alias,case_id FROM aliases")) == {
        (alias, c["id"]) for c in registry["cases"] for alias in c["render_ids"]
    }
    assert db.execute("PRAGMA foreign_key_check").fetchall() == []
    assert db.execute("SELECT value FROM metadata WHERE key='registry_sha256'").fetchone() == (new_digest,)


@pytest.mark.parametrize("damage", [
    "UPDATE metadata SET value='wrong' WHERE key='registry_sha256'",
    "UPDATE metadata SET value='invalid' WHERE key='installation_id'",
    "UPDATE metadata SET value='2' WHERE key='schema_version'",
    "UPDATE cases SET label='unexpected' WHERE rowid=1",
    "INSERT INTO aliases VALUES('extra', (SELECT id FROM cases LIMIT 1))",
    "INSERT INTO cases VALUES('research-1897f747ee31385c','unexpected','other')",
])
def test_abnormal_baseline_stops_atomically(damage):
    db = fresh()
    db.execute(damage)
    db.commit()
    before = list(db.iterdump())
    with pytest.raises(sqlite3.IntegrityError):
        apply(db, MIGRATION)
    assert list(db.iterdump()) == before


def test_replay_and_unexpected_insert_failure_leave_original_state_unchanged():
    db = fresh()
    db.executescript("""CREATE TRIGGER fixture_failure BEFORE INSERT ON aliases
        BEGIN SELECT RAISE(ABORT,'fixture failure'); END;""")
    before = list(db.iterdump())
    with pytest.raises(sqlite3.IntegrityError):
        apply(db, MIGRATION)
    assert list(db.iterdump()) == before
    db.execute("DROP TRIGGER fixture_failure")
    db.commit()
    apply(db, MIGRATION)
    migrated = list(db.iterdump())
    with pytest.raises(sqlite3.IntegrityError):
        apply(db, MIGRATION)
    assert list(db.iterdump()) == migrated
