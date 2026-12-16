import sqlite3

import pytest

from src.services.rbac import record_audit_log


@pytest.fixture
def db():
    connection = sqlite3.connect(":memory:")

    connection.execute("""
        CREATE TABLE users (
            id INTEGER PRIMARY KEY,
            username TEXT NOT NULL
        )
    """)

    connection.execute("""
        CREATE TABLE audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            actor_id INTEGER,
            action TEXT NOT NULL,
            target_type TEXT,
            target_id INTEGER,
            details TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (actor_id) REFERENCES users(id)
        )
    """)

    connection.execute(
        "INSERT INTO users (id, username) VALUES (1, 'admin')"
    )

    yield connection
    connection.close()


def test_record_audit_log(db):
    record_audit_log(
        db,
        actor_id=1,
        action="USER_DEACTIVATED",
        target_type="user",
        target_id=2,
        details="Account deactivated by administrator."
    )

    result = db.execute("""
        SELECT actor_id, action, target_type, target_id, details
        FROM audit_logs
    """).fetchone()

    assert result == (
        1,
        "USER_DEACTIVATED",
        "user",
        2,
        "Account deactivated by administrator."
    )


def test_audit_log_has_timestamp(db):
    record_audit_log(
        db,
        actor_id=1,
        action="USER_CREATED"
    )

    result = db.execute(
        "SELECT created_at FROM audit_logs"
    ).fetchone()

    assert result is not None
    assert result[0] is not None


def test_audit_log_allows_system_event(db):
    record_audit_log(
        db,
        actor_id=None,
        action="SYSTEM_EVENT"
    )

    result = db.execute(
        "SELECT actor_id, action FROM audit_logs"
    ).fetchone()

    assert result == (None, "SYSTEM_EVENT")