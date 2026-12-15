import jwt
import sqlite3
from datetime import datetime, timedelta, timezone
from src.services.auth import TOKEN_EXPIRY_MINUTES

import pytest

from src.services.auth import (
    issue_token,
    user_from_token,
    logout,
)

# Test-only secret: longer than 32 bytes
TEST_JWT_SECRET = "linelift-test-secret-for-jwt-signing-2026"


@pytest.fixture
def db():
    connection = sqlite3.connect(":memory:")

    connection.execute("""
        CREATE TABLE users (
            id INTEGER PRIMARY KEY,
            active INTEGER NOT NULL DEFAULT 1
        )
    """)

    connection.execute("""
        CREATE TABLE revoked_tokens (
            jti TEXT UNIQUE NOT NULL,
            expires_at INTEGER NOT NULL
        )
    """)

    connection.execute(
        "INSERT INTO users (id, active) VALUES (?, ?)",
        (1, 1)
    )

    connection.commit()

    yield connection

    connection.close()


@pytest.fixture(autouse=True)
def jwt_secret(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", TEST_JWT_SECRET)


def test_valid_token_returns_user_id(db):
    token = issue_token(1)

    assert user_from_token(db, token) == 1


def test_expired_token_is_rejected(db):
    payload = {
        "sub": "1",
        "exp": datetime.now(timezone.utc) - timedelta(minutes=1),
        "jti": "expired-token"
    }

    token = jwt.encode(
        payload,
        TEST_JWT_SECRET,
        algorithm="HS256"
    )

    assert user_from_token(db, token) is None


def test_tampered_token_is_rejected(db):
    token = issue_token(1)

    tampered_token = token[:-1] + (
        "a" if token[-1] != "a" else "b"
    )

    assert user_from_token(db, tampered_token) is None


def test_none_algorithm_token_is_rejected(db):
    payload = {
        "sub": "1",
        "exp": datetime.now(timezone.utc) + timedelta(minutes=15),
        "jti": "none-algorithm-token"
    }

    token = jwt.encode(
        payload,
        key="",
        algorithm="none"
    )

    assert user_from_token(db, token) is None


def test_revoked_token_is_rejected(db):
    token = issue_token(1)

    assert logout(db, token) is True
    assert user_from_token(db, token) is None


def test_deactivated_user_token_is_rejected(db):
    token = issue_token(1)

    db.execute(
        "UPDATE users SET active = 0 WHERE id = ?",
        (1,)
    )
    db.commit()

    assert user_from_token(db, token) is None


def test_logout_rejects_invalid_token(db):
    assert logout(db, "not-a-valid-token") is False

def test_token_expiry_is_15_minutes(db):
    token = issue_token(1)

    payload = jwt.decode(
        token,
        TEST_JWT_SECRET,
        algorithms=["HS256"]
    )

    issued_expiry = datetime.fromtimestamp(
        payload["exp"],
        timezone.utc
    )

    expected_expiry = (
        datetime.now(timezone.utc)
        + timedelta(minutes=TOKEN_EXPIRY_MINUTES)
    )

    assert TOKEN_EXPIRY_MINUTES == 15
    assert abs((issued_expiry - expected_expiry).total_seconds()) < 2

@pytest.mark.parametrize("user_id", [0, -1, "1", None, 1.5, True])
def test_issue_token_rejects_invalid_user_id(user_id):
    with pytest.raises(ValueError):
        issue_token(user_id)

@pytest.mark.parametrize(
    "token",
    [None, "", 123, 1.5, True, False, []]
)
def test_user_from_token_rejects_invalid_input(db, token):
    assert user_from_token(db, token) is None

@pytest.mark.parametrize(
    "token",
    [None, "", 123, 1.5, True, False, []]
)
def test_logout_rejects_invalid_input(db, token):
    assert logout(db, token) is False

def test_logout_rejects_already_revoked_token(db):
    token = issue_token(1)

    assert logout(db, token) is True
    assert logout(db, token) is False