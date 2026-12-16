
import sqlite3

import pytest

from src.services.rbac import (
    get_user_permissions,
    get_user_roles,
    has_permission,
    has_role,
    require_permission,
)


@pytest.fixture
def db():
    connection = sqlite3.connect(":memory:")

    connection.executescript("""
        CREATE TABLE users (
            id INTEGER PRIMARY KEY,
            username TEXT,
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
            user_id INTEGER NOT NULL,
            role_id INTEGER NOT NULL,
            PRIMARY KEY (user_id, role_id)
        );

        CREATE TABLE role_permissions (
            role_id INTEGER NOT NULL,
            permission_id INTEGER NOT NULL,
            PRIMARY KEY (role_id, permission_id)
        );

        INSERT INTO users (id, username, active)
        VALUES
            (1, 'student', 1),
            (2, 'inactive_student', 0);

        INSERT INTO roles (id, name)
        VALUES
            (1, 'Student'),
            (2, 'Staff');

        INSERT INTO permissions (id, name)
        VALUES
            (1, 'queue:view'),
            (2, 'ticket:create'),
            (3, 'queue:call');

        INSERT INTO user_roles (user_id, role_id)
        VALUES
            (1, 1),
            (2, 1);

        INSERT INTO role_permissions (role_id, permission_id)
        VALUES
            (1, 1),
            (1, 2),
            (2, 3);
    """)

    yield connection
    connection.close()


def test_get_user_roles(db):
    assert get_user_roles(db, 1) == {"Student"}


def test_get_user_permissions(db):
    assert get_user_permissions(db, 1) == {
        "queue:view",
        "ticket:create",
    }


def test_has_role(db):
    assert has_role(db, 1, "Student")
    assert not has_role(db, 1, "Administrator")


def test_has_permission(db):
    assert has_permission(db, 1, "ticket:create")
    assert not has_permission(db, 1, "queue:call")


def test_require_permission_allows_access(db):
    assert require_permission(db, 1, "ticket:create") is None


def test_require_permission_denies_access(db):
    with pytest.raises(PermissionError):
        require_permission(db, 1, "queue:call")


def test_require_permission_denies_inactive_user(db):
    with pytest.raises(PermissionError):
        require_permission(db, 2, "ticket:create")


def test_require_permission_denies_nonexistent_user(db):
    with pytest.raises(PermissionError):
        require_permission(db, 999, "ticket:create")
