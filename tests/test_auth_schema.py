import sqlite3
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = PROJECT_ROOT / "src" / "data" / "schema_auth.sql"


def create_database():
    connection = sqlite3.connect(":memory:")

    schema = SCHEMA_PATH.read_text(encoding="utf-8")
    connection.executescript(schema)

    return connection


def test_audit_logs_table_exists():
    db = create_database()

    result = db.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
        AND name = 'audit_logs'
    """).fetchone()

    assert result is not None

    db.close()


def test_audit_log_triggers_exist():
    db = create_database()

    triggers = db.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type = 'trigger'
    """).fetchall()

    trigger_names = {row[0] for row in triggers}

    assert "prevent_audit_log_update" in trigger_names
    assert "prevent_audit_log_delete" in trigger_names

    db.close()


def test_audit_log_update_is_blocked():
    db = create_database()

    db.execute("""
        INSERT INTO audit_logs (action)
        VALUES ('USER_CREATED')
    """)

    try:
        db.execute("""
            UPDATE audit_logs
            SET action = 'MODIFIED'
            WHERE id = 1
        """)
        assert False, "Audit log update should have been blocked."

    except sqlite3.IntegrityError:
        pass

    db.close()


def test_audit_log_delete_is_blocked():
    db = create_database()

    db.execute("""
        INSERT INTO audit_logs (action)
        VALUES ('USER_CREATED')
    """)

    try:
        db.execute("""
            DELETE FROM audit_logs
            WHERE id = 1
        """)
        assert False, "Audit log deletion should have been blocked."

    except sqlite3.IntegrityError:
        pass

    db.close()