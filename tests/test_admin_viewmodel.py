
import sqlite3

import pytest

from src.services.auth import hash_password
from src.viewmodels.admin_viewmodel import AdminViewModel


@pytest.fixture
def admin_db(tmp_path, monkeypatch):
    """Create an isolated database for AdminViewModel tests."""

    db_path = tmp_path / "test_admin.db"

    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    connection.executescript("""
        CREATE TABLE users (
            id INTEGER PRIMARY KEY,
            username TEXT NOT NULL UNIQUE,
            full_name TEXT NOT NULL,
            pw_hash TEXT NOT NULL,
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

        INSERT INTO roles VALUES (1, 'Administrator');
        INSERT INTO roles VALUES (2, 'Student');
        INSERT INTO roles VALUES (3, 'Staff');

        INSERT INTO permissions VALUES (1, 'user:assign_role');
        INSERT INTO permissions VALUES (2, 'user:deactivate');

        INSERT INTO user_roles VALUES (1, 1);
        INSERT INTO user_roles VALUES (2, 2);

        INSERT INTO role_permissions VALUES (1, 1);
        INSERT INTO role_permissions VALUES (1, 2);
    """)

    connection.execute("""
        INSERT INTO users
        (id, username, full_name, pw_hash, active)
        VALUES (?, ?, ?, ?, ?)
    """, (
        1, "admin", "Admin User",
        hash_password("AdminPassword123!"), 1
    ))

    connection.execute("""
        INSERT INTO users
        (id, username, full_name, pw_hash, active)
        VALUES (?, ?, ?, ?, ?)
    """, (
        2, "student", "Student User",
        hash_password("StudentPassword123!"), 1
    ))

    connection.commit()
    connection.close()

    def connect_test_db():
        db = sqlite3.connect(db_path)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        return db

    monkeypatch.setattr(
        "src.viewmodels.admin_viewmodel.get_database_connection",
        connect_test_db,
    )

    return db_path


def test_assign_role_with_correct_password(admin_db):
    viewmodel = AdminViewModel()

    success, message = viewmodel.assign_user_role(
        1, 2, "Staff", "AdminPassword123!"
    )

    assert success is True
    assert message == "Role assigned successfully."

    connection = sqlite3.connect(admin_db)

    roles = connection.execute("""
        SELECT r.name
        FROM roles r
        JOIN user_roles ur ON ur.role_id = r.id
        WHERE ur.user_id = 2
    """).fetchall()

    connection.close()

    assert {row[0] for row in roles} == {"Student", "Staff"}


def test_assign_role_rejects_incorrect_password(admin_db):
    viewmodel = AdminViewModel()

    success, message = viewmodel.assign_user_role(
        1, 2, "Staff", "WrongPassword123!"
    )

    assert success is False
    assert message == "Password confirmation failed."

    connection = sqlite3.connect(admin_db)

    roles = connection.execute("""
        SELECT r.name
        FROM roles r
        JOIN user_roles ur ON ur.role_id = r.id
        WHERE ur.user_id = 2
    """).fetchall()

    connection.close()

    assert {row[0] for row in roles} == {"Student"}


def test_assign_role_closes_database_connection(admin_db):
    connections = []

    def tracked_connection():
        db = sqlite3.connect(admin_db)
        db.row_factory = sqlite3.Row
        connections.append(db)
        return db

    from src.viewmodels import admin_viewmodel

    original = admin_viewmodel.get_database_connection

    try:
        admin_viewmodel.get_database_connection = tracked_connection

        viewmodel = AdminViewModel()

        viewmodel.assign_user_role(
            1, 2, "Staff", "AdminPassword123!"
        )

    finally:
        admin_viewmodel.get_database_connection = original

    assert len(connections) == 1

    with pytest.raises(sqlite3.ProgrammingError):
        connections[0].execute("SELECT 1")


def test_remove_role_with_correct_password(admin_db):
    viewmodel = AdminViewModel()

    success, message = viewmodel.remove_user_role(
        1, 2, "Student", "AdminPassword123!"
    )

    assert success is True
    assert message == "Role removed successfully."

    connection = sqlite3.connect(admin_db)

    roles = connection.execute("""
        SELECT r.name
        FROM roles r
        JOIN user_roles ur ON ur.role_id = r.id
        WHERE ur.user_id = 2
    """).fetchall()

    connection.close()

    assert roles == []


def test_remove_role_rejects_incorrect_password(admin_db):
    viewmodel = AdminViewModel()

    success, message = viewmodel.remove_user_role(
        1, 2, "Student", "WrongPassword123!"
    )

    assert success is False
    assert message == "Password confirmation failed."

    connection = sqlite3.connect(admin_db)

    roles = connection.execute("""
        SELECT r.name
        FROM roles r
        JOIN user_roles ur ON ur.role_id = r.id
        WHERE ur.user_id = 2
    """).fetchall()

    connection.close()

    assert {row[0] for row in roles} == {"Student"}


def test_deactivate_account_with_correct_password(admin_db):
    viewmodel = AdminViewModel()

    success, message = viewmodel.deactivate_account(
        1, 2, "AdminPassword123!"
    )

    assert success is True
    assert message == "Account deactivated successfully."

    connection = sqlite3.connect(admin_db)

    active = connection.execute(
        "SELECT active FROM users WHERE id = 2"
    ).fetchone()[0]

    connection.close()

    assert active == 0


def test_deactivate_account_rejects_incorrect_password(admin_db):
    viewmodel = AdminViewModel()

    success, message = viewmodel.deactivate_account(
        1, 2, "WrongPassword123!"
    )

    assert success is False
    assert message == "Password confirmation failed."

    connection = sqlite3.connect(admin_db)

    active = connection.execute(
        "SELECT active FROM users WHERE id = 2"
    ).fetchone()[0]

    connection.close()

    assert active == 1
