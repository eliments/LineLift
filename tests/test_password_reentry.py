
import sqlite3

import pytest

from src.services.auth import hash_password, verify_user_password


@pytest.fixture
def db():
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row

    connection.execute(
        """
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            full_name TEXT NOT NULL,
            pw_hash TEXT NOT NULL,
            active INTEGER NOT NULL DEFAULT 1
        )
        """
    )

    yield connection
    connection.close()


def test_correct_password_is_accepted(db):
    password = "SecurePassword123!"
    password_hash = hash_password(password)

    db.execute(
        """
        INSERT INTO users (username, full_name, pw_hash)
        VALUES (?, ?, ?)
        """,
        ("password_test", "Password Test", password_hash),
    )

    user_id = db.execute(
        "SELECT id FROM users WHERE username = ?",
        ("password_test",),
    ).fetchone()["id"]

    assert verify_user_password(db, user_id, password) is True


def test_incorrect_password_is_rejected(db):
    password_hash = hash_password("SecurePassword123!")

    db.execute(
        """
        INSERT INTO users (username, full_name, pw_hash)
        VALUES (?, ?, ?)
        """,
        ("password_test2", "Password Test 2", password_hash),
    )

    user_id = db.execute(
        "SELECT id FROM users WHERE username = ?",
        ("password_test2",),
    ).fetchone()["id"]

    assert verify_user_password(
        db,
        user_id,
        "WrongPassword123!",
    ) is False


def test_inactive_user_is_rejected(db):
    password = "SecurePassword123!"
    password_hash = hash_password(password)

    db.execute(
        """
        INSERT INTO users (username, full_name, pw_hash, active)
        VALUES (?, ?, ?, 0)
        """,
        ("inactive_test", "Inactive Test", password_hash),
    )

    user_id = db.execute(
        "SELECT id FROM users WHERE username = ?",
        ("inactive_test",),
    ).fetchone()["id"]

    assert verify_user_password(db, user_id, password) is False
