import sqlite3

from src.services.auth import issue_token, logout, user_from_token


def test_logged_out_token_is_rejected(monkeypatch):
    monkeypatch.setenv(
        "JWT_SECRET",
        "linelift-test-secret-for-jwt-signing-2026"
    )

    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row

    db.execute("""
        CREATE TABLE users (
            id INTEGER PRIMARY KEY,
            active INTEGER NOT NULL
        )
    """)

    db.execute("""
        CREATE TABLE revoked_tokens (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            jti TEXT UNIQUE NOT NULL,
            expires_at TEXT NOT NULL
        )
    """)

    db.execute(
        "INSERT INTO users (id, active) VALUES (?, ?)",
        (1, 1)
    )

    token = issue_token(1)

    assert user_from_token(db, token) == 1

    logout(db, token)

    assert user_from_token(db, token) is None

    db.close()