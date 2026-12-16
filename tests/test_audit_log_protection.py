import sqlite3

import pytest


@pytest.fixture
def db():
    connection = sqlite3.connect(":memory:")

    connection.executescript("""
        CREATE TABLE audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            actor_id INTEGER,
            action TEXT NOT NULL,
            target_type TEXT,
            target_id INTEGER,
            details TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TRIGGER prevent_audit_log_update
        BEFORE UPDATE ON audit_logs
        BEGIN
            SELECT RAISE(ABORT, 'Audit logs cannot be modified.');
        END;

        CREATE TRIGGER prevent_audit_log_delete
        BEFORE DELETE ON audit_logs
        BEGIN
            SELECT RAISE(ABORT, 'Audit logs cannot be deleted.');
        END;

        INSERT INTO audit_logs (actor_id, action)
        VALUES (1, 'USER_CREATED');
    """)

    yield connection
    connection.close()


def test_audit_log_can_be_inserted(db):
    db.execute("""
        INSERT INTO audit_logs (actor_id, action)
        VALUES (1, 'ROLE_ASSIGNED')
    """)

    result = db.execute(
        "SELECT COUNT(*) FROM audit_logs"
    ).fetchone()

    assert result[0] == 2


def test_audit_log_cannot_be_updated(db):
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("""
            UPDATE audit_logs
            SET action = 'MODIFIED'
            WHERE id = 1
        """)


def test_audit_log_cannot_be_deleted(db):
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("""
            DELETE FROM audit_logs
            WHERE id = 1
        """)


def test_original_audit_log_remains_unchanged(db):
    result = db.execute(
        "SELECT action FROM audit_logs WHERE id = 1"
    ).fetchone()

    assert result[0] == "USER_CREATED"