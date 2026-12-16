
import sqlite3

import pytest

from src.services.rbac import get_audit_logs


@pytest.fixture
def db():
    connection = sqlite3.connect(":memory:")

    connection.executescript("""
        CREATE TABLE users (
            id INTEGER PRIMARY KEY,
            username TEXT NOT NULL,
            active INTEGER NOT NULL DEFAULT 1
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
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        INSERT INTO users (id, username) VALUES
            (1, 'admin'),
            (2, 'student');

        INSERT INTO roles VALUES (1, 'Administrator');

        INSERT INTO permissions VALUES (1, 'auditlog:read');

        INSERT INTO user_roles VALUES (1, 1);
        INSERT INTO role_permissions VALUES (1, 1);

        INSERT INTO audit_logs
            (actor_id, action, target_type, target_id, details)
        VALUES
            (1, 'USER_CREATED', 'user', 2, 'New user created.');
    """)

    yield connection
    connection.close()


def test_authorized_user_can_view_audit_logs(db):
    logs = get_audit_logs(db, actor_id=1)

    assert len(logs) == 1
    assert logs[0]["action"] == "USER_CREATED"


def test_unauthorized_user_cannot_view_audit_logs(db):
    with pytest.raises(PermissionError):
        get_audit_logs(db, actor_id=2)


def test_audit_logs_are_newest_first(db):
    db.execute("""
        INSERT INTO audit_logs (actor_id, action)
        VALUES (1, 'USER_UPDATED')
    """)

    logs = get_audit_logs(db, actor_id=1)

    assert logs[0]["action"] == "USER_UPDATED"
    assert logs[1]["action"] == "USER_CREATED"


def test_invalid_limit_is_rejected(db):
    with pytest.raises(ValueError):
        get_audit_logs(db, actor_id=1, limit=0)

    with pytest.raises(ValueError):
        get_audit_logs(db, actor_id=1, limit=501)
