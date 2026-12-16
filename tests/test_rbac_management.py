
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
            active INTEGER NOT NULL DEFAULT 1,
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
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        INSERT INTO users VALUES (1, 1, NULL);
        INSERT INTO users VALUES (2, 1, 'Registrar');
        INSERT INTO users VALUES (3, 1, NULL);

        INSERT INTO roles VALUES (1, 'Administrator');
        INSERT INTO roles VALUES (2, 'Student');
        INSERT INTO roles VALUES (3, 'Staff');
        INSERT INTO roles VALUES (4, 'Auditor');

        INSERT INTO permissions VALUES (1, 'user:assign_role');
        INSERT INTO permissions VALUES (2, 'user:deactivate');

        INSERT INTO user_roles VALUES (1, 1);
        INSERT INTO user_roles VALUES (2, 2);

        INSERT INTO role_permissions VALUES (1, 1);
        INSERT INTO role_permissions VALUES (1, 2);
    """)

    yield connection
    connection.close()


def test_assign_role_successfully(db):
    assign_role(db, 1, 2, "Staff")

    result = db.execute("""
        SELECT r.name
        FROM roles r
        JOIN user_roles ur ON ur.role_id = r.id
        WHERE ur.user_id = 2
    """).fetchall()

    assert {row[0] for row in result} == {"Student", "Staff"}


def test_assign_role_rejects_self_escalation(db):
    with pytest.raises(PermissionError):
        assign_role(db, 1, 1, "Staff")


def test_assign_role_rejects_auditor_combination(db):
    assign_role(db, 1, 3, "Auditor")

    with pytest.raises(PermissionError):
        assign_role(db, 1, 3, "Student")


def test_remove_role_successfully(db):
    assign_role(db, 1, 2, "Staff")
    remove_role(db, 1, 2, "Staff")

    assert "Staff" not in {
        row[0] for row in db.execute("""
            SELECT r.name
            FROM roles r
            JOIN user_roles ur ON ur.role_id = r.id
            WHERE ur.user_id = 2
        """).fetchall()
    }

def test_remove_role_rejects_self_removal(db):
    from src.services.rbac import remove_role

    with pytest.raises(PermissionError):
        remove_role(
            db,
            actor_id=1,
            target_user_id=1,
            role_name="Administrator",
        )

def test_deactivate_user_successfully(db):
    deactivate_user(db, 1, 2)

    active = db.execute(
        "SELECT active FROM users WHERE id = 2"
    ).fetchone()[0]

    assert active == 0


def test_last_admin_cannot_be_deactivated(db):
    with pytest.raises(PermissionError):
        deactivate_user(db, 1, 1)


def test_last_admin_role_cannot_be_removed(db):
    with pytest.raises(PermissionError):
        remove_role(db, 1, 1, "Administrator")


def test_user_without_permission_is_rejected(db):
    with pytest.raises(PermissionError):
        assign_role(db, 2, 3, "Staff")

def test_user_cannot_deactivate_themselves(db):
    with pytest.raises(PermissionError):
        deactivate_user(db, 1, 1)
