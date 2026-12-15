
import sqlite3
import pytest
from datetime import datetime, timedelta, timezone

from src.services.auth import (
    authenticate_user,
    hash_password,
)


@pytest.fixture
def db():
    """Create a temporary in-memory database for testing."""

    connection = sqlite3.connect(":memory:")

    connection.execute("""
        CREATE TABLE users (
            id INTEGER PRIMARY KEY,
            username TEXT NOT NULL UNIQUE COLLATE NOCASE,
            full_name TEXT NOT NULL,
            pw_hash TEXT NOT NULL,
            active INTEGER NOT NULL DEFAULT 1,
            failed_attempts INTEGER NOT NULL DEFAULT 0,
            locked_until TEXT,
            office TEXT,
            contact_encrypted TEXT
        )
    """)

    connection.execute(
        """
        INSERT INTO users (
            username, full_name, pw_hash, active, office
        )
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            "demo_student",
            "Alex Morgan",
            hash_password("RiverStone!2026"),
            1,
            None,
        )
    )

    connection.commit()

    yield connection

    connection.close()


def test_successful_login(db):
    success, user, message = authenticate_user(
        db,
        "demo_student",
        "RiverStone!2026"
    )

    assert success is True
    assert user["username"] == "demo_student"
    assert message == "Login successful."


def test_wrong_password_is_rejected(db):
    success, user, message = authenticate_user(
        db,
        "demo_student",
        "WrongPassword123!"
    )

    assert success is False
    assert user is None

    attempts = db.execute(
        "SELECT failed_attempts FROM users WHERE username = ?",
        ("demo_student",)
    ).fetchone()[0]

    assert attempts == 1


def test_unknown_username_is_rejected(db):
    success, user, message = authenticate_user(
        db,
        "unknown_user",
        "RiverStone!2026"
    )

    assert success is False
    assert user is None


def test_account_locks_after_five_failed_attempts(db):
    for _ in range(5):
        success, user, message = authenticate_user(
            db,
            "demo_student",
            "WrongPassword123!"
        )

    assert success is False

    failed_attempts, locked_until = db.execute(
        """
        SELECT failed_attempts, locked_until
        FROM users
        WHERE username = ?
        """,
        ("demo_student",)
    ).fetchone()

    assert failed_attempts == 5
    assert locked_until is not None


def test_locked_account_rejects_correct_password(db):
    for _ in range(5):
        authenticate_user(
            db,
            "demo_student",
            "WrongPassword123!"
        )

    success, user, message = authenticate_user(
        db,
        "demo_student",
        "RiverStone!2026"
    )

    assert success is False
    assert user is None


def test_successful_login_resets_failed_attempts(db):
    # First, generate two failed attempts.
    for _ in range(2):
        authenticate_user(
            db,
            "demo_student",
            "WrongPassword123!"
        )

    # Then log in with the correct password.
    success, user, message = authenticate_user(
        db,
        "demo_student",
        "RiverStone!2026"
    )

    assert success is True

    attempts, locked_until = db.execute(
        """
        SELECT failed_attempts, locked_until
        FROM users
        WHERE username = ?
        """,
        ("demo_student",)
    ).fetchone()

    assert attempts == 0
    assert locked_until is None


def test_inactive_account_cannot_login(db):
    db.execute(
        "UPDATE users SET active = 0 WHERE username = ?",
        ("demo_student",)
    )
    db.commit()

    success, user, message = authenticate_user(
        db,
        "demo_student",
        "RiverStone!2026"
    )

    assert success is False
    assert user is None


def test_lockout_duration_is_15_minutes(db):
    before_attempts = datetime.now(timezone.utc)

    for _ in range(5):
        authenticate_user(
            db,
            "demo_student",
            "WrongPassword123!"
        )

    after_attempts = datetime.now(timezone.utc)

    locked_until = db.execute(
        "SELECT locked_until FROM users WHERE username = ?",
        ("demo_student",)
    ).fetchone()[0]

    lock_time = datetime.fromisoformat(locked_until)

    assert before_attempts + timedelta(minutes=15) <= lock_time
    assert lock_time <= after_attempts + timedelta(minutes=15)
