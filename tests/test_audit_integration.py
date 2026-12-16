import sqlite3

import pytest

from src.services.rbac import (
    assign_role,
    deactivate_user,
    remove_role,
)


@pytest.fixture
def db():
    connection = sqlite3.connect(":memory:")

    connection.executescript("""
        CREATE TABLE users (
            id INTEGER PRIMARY KEY,
            username TEXT,
            active INTEGER DEFAULT 1,
            office TEXT
        );

        CREATE TABLE roles (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE
        );

        CREATE TABLE permissions (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE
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

        INSERT INTO users VALUES (1, 'admin', 1, NULL);
        INSERT INTO users VALUES (2, 'student', 1, NULL);
        INSERT INTO users VALUES (3, 'staff', 1, 'Registrar');

        INSERT INTO roles VALUES (1, 'Administrator');
        INSERT INTO roles VALUES (2, 'Student');
        INSERT INTO roles VALUES (3, 'Staff');

        INSERT INTO permissions VALUES (1, 'user:assign_role');
        INSERT INTO permissions VALUES (2, 'user:deactivate');

        INSERT INTO user_roles VALUES (1, 1);
        INSERT INTO role_permissions VALUES (1, 1);
        INSERT INTO role_permissions VALUES (1, 2);
    """)

    yield connection
    connection.close()


def test_role_assignment_creates_audit_log(db):
    assign_role(db, 1, 2, "Student")

    result = db.execute(
        "SELECT action FROM audit_logs"
    ).fetchone()

    assert result[0] == "ROLE_ASSIGNED"


def test_role_removal_creates_audit_log(db):
    assign_role(db, 1, 2, "Student")
    db.execute("DELETE FROM audit_logs")

    remove_role(db, 1, 2, "Student")

    result = db.execute(
        "SELECT action FROM audit_logs"
    ).fetchone()

    assert result[0] == "ROLE_REMOVED"


def test_user_deactivation_creates_audit_log(db):
    deactivate_user(db, 1, 2)

    result = db.execute(
        "SELECT action FROM audit_logs"
    ).fetchone()

    assert result[0] == "USER_DEACTIVATED"


def test_failed_assignment_does_not_create_audit_log(db):
    with pytest.raises(ValueError):
        assign_role(db, 1, 2, "UnknownRole")

    result = db.execute(
        "SELECT COUNT(*) FROM audit_logs"
    ).fetchone()

    assert result[0] == 0