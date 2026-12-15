
import sqlite3
from datetime import datetime, timedelta, timezone

import pytest
import jwt

from src.services.auth import (
    issue_token,
    user_from_token,
    logout,
)

from src.services.rbac import (
    deactivate_user,
    require_permission,
)


TEST_SECRET = "linelift-test-secret-for-jwt-signing-2026"


@pytest.fixture
def db(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", TEST_SECRET)

    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row

    connection.executescript("""
        CREATE TABLE users (
            id INTEGER PRIMARY KEY,
            username TEXT,
            active INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE revoked_tokens (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            jti TEXT UNIQUE NOT NULL,
            expires_at INTEGER NOT NULL
        );

        CREATE TABLE roles (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE permissions (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE user_roles (
            user_id INTEGER,
            role_id INTEGER,
            PRIMARY KEY (user_id, role_id)
        );

        CREATE TABLE role_permissions (
            role_id INTEGER,
            permission_id INTEGER,
            PRIMARY KEY (role_id, permission_id)
        );

        CREATE TABLE audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            actor_id INTEGER,
            action TEXT NOT NULL,
            target_type TEXT,
            target_id INTEGER,
            details TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        INSERT INTO users (id, username, active)
        VALUES
            (1, 'student', 1),
            (2, 'admin', 1);

        INSERT INTO roles (id, name)
        VALUES
            (1, 'Student'),
            (2, 'Administrator');

        INSERT INTO permissions (id, name)
        VALUES
            (1, 'queue:view'),
            (2, 'user:deactivate');

        INSERT INTO user_roles (user_id, role_id)
        VALUES
            (1, 1),
            (2, 2);

        INSERT INTO role_permissions (role_id, permission_id)
        VALUES
            (1, 1),
            (2, 2);
    """)

    connection.commit()

    yield connection

    connection.close()


def test_active_session_is_valid(db):
    token = issue_token(1)

    assert user_from_token(db, token) == 1


def test_expired_session_is_rejected(db):
    expired_payload = {
        "sub": "1",
        "exp": datetime.now(timezone.utc) - timedelta(minutes=1),
        "jti": "expired-session",
    }

    token = jwt.encode(
        expired_payload,
        TEST_SECRET,
        algorithm="HS256",
    )

    assert user_from_token(db, token) is None


def test_revoked_session_is_rejected(db):
    token = issue_token(1)

    assert logout(db, token) is True
    assert user_from_token(db, token) is None


def test_deactivated_user_session_is_rejected(db):
    token = issue_token(1)

    db.execute(
        "UPDATE users SET active = 0 WHERE id = ?",
        (1,),
    )
    db.commit()

    assert user_from_token(db, token) is None


def test_deleted_user_session_is_rejected(db):
    token = issue_token(1)

    db.execute("DELETE FROM users WHERE id = ?", (1,))
    db.commit()

    assert user_from_token(db, token) is None


def test_invalid_session_token_is_rejected(db):
    assert user_from_token(db, "invalid-token") is None


def test_new_session_works_after_previous_logout(db):
    old_token = issue_token(1)

    assert logout(db, old_token) is True
    assert user_from_token(db, old_token) is None

    new_token = issue_token(1)

    assert user_from_token(db, new_token) == 1


def test_logging_out_one_session_does_not_revoke_another(db):
    first_token = issue_token(1)
    second_token = issue_token(1)

    assert first_token != second_token

    assert user_from_token(db, first_token) == 1
    assert user_from_token(db, second_token) == 1

    assert logout(db, first_token) is True

    assert user_from_token(db, first_token) is None
    assert user_from_token(db, second_token) == 1


def test_deactivating_user_invalidates_all_sessions(db):
    first_token = issue_token(1)
    second_token = issue_token(1)

    assert user_from_token(db, first_token) == 1
    assert user_from_token(db, second_token) == 1

    db.execute(
        "UPDATE users SET active = 0 WHERE id = ?",
        (1,),
    )
    db.commit()

    assert user_from_token(db, first_token) is None
    assert user_from_token(db, second_token) is None


def test_deactivate_user_invalidates_existing_session_and_permissions(db):
    token = issue_token(1)

    # Student initially has an active session and queue permission.
    assert user_from_token(db, token) == 1
    assert require_permission(db, 1, "queue:view") is None

    # Administrator deactivates the student account.
    deactivate_user(
        db,
        actor_id=2,
        target_user_id=1,
    )

    # The existing session must immediately become invalid.
    assert user_from_token(db, token) is None

    # Protected permissions must also be denied.
    with pytest.raises(PermissionError):
        require_permission(db, 1, "queue:view")

    # Confirm the account is actually inactive.
    active = db.execute(
        "SELECT active FROM users WHERE id = ?",
        (1,),
    ).fetchone()["active"]

    assert active == 0

    # Confirm the deactivation was recorded.
    log = db.execute(
        """
        SELECT action, actor_id, target_id
        FROM audit_logs
        WHERE action = 'USER_DEACTIVATED'
        """
    ).fetchone()

    assert log is not None
    assert log["actor_id"] == 2
    assert log["target_id"] == 1
