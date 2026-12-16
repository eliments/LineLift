
import sqlite3

import pytest

from src.services.rbac import (
    require_auditor_exclusivity,
    require_last_admin_protection,
    require_no_self_escalation,
)


@pytest.fixture
def db():
    connection = sqlite3.connect(":memory:")

    connection.executescript("""
        CREATE TABLE users (
            id INTEGER PRIMARY KEY,
            active INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE roles (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE
        );

        CREATE TABLE user_roles (
            user_id INTEGER,
            role_id INTEGER,
            PRIMARY KEY (user_id, role_id)
        );

        INSERT INTO users VALUES (1, 1);
        INSERT INTO users VALUES (2, 1);
        INSERT INTO users VALUES (3, 1);

        INSERT INTO roles VALUES (1, 'Administrator');
        INSERT INTO roles VALUES (2, 'Auditor');
        INSERT INTO roles VALUES (3, 'Student');

        INSERT INTO user_roles VALUES (1, 1);
        INSERT INTO user_roles VALUES (2, 1);
        INSERT INTO user_roles VALUES (3, 2);
    """)

    yield connection
    connection.close()


def test_self_escalation_is_rejected():
    with pytest.raises(PermissionError):
        require_no_self_escalation(1, 1)


def test_other_user_role_change_is_allowed():
    assert require_no_self_escalation(1, 2) is None


def test_auditor_cannot_receive_another_role(db):
    with pytest.raises(PermissionError):
        require_auditor_exclusivity(db, 3, "Student")


def test_user_cannot_become_auditor_with_existing_role(db):
    with pytest.raises(PermissionError):
        require_auditor_exclusivity(db, 1, "Auditor")


def test_last_active_admin_is_protected(db):
    db.execute(
        "UPDATE users SET active = 0 WHERE id = 2"
    )

    with pytest.raises(PermissionError):
        require_last_admin_protection(db, 1)


def test_admin_is_not_blocked_when_another_admin_exists(db):
    assert require_last_admin_protection(db, 1) is None
