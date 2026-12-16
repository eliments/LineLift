
import sqlite3

import pytest

from src.services.auth import hash_password
from src.viewmodels.login_viewmodel import LoginViewModel


@pytest.fixture
def login_db(tmp_path, monkeypatch):
    """Use a temporary database for LoginViewModel tests."""

    db_path = tmp_path / "test_login.db"

    connection = sqlite3.connect(db_path)
    connection.execute("PRAGMA foreign_keys = ON")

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

    connection.execute("""
        CREATE TABLE revoked_tokens (
            jti TEXT UNIQUE NOT NULL,
            expires_at INTEGER NOT NULL
        )
    """)

    connection.execute("""
        CREATE TABLE audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            actor_id INTEGER,
            action TEXT NOT NULL,
            target_type TEXT,
            target_id INTEGER,
            details TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (actor_id) REFERENCES users(id)
        )
    """)

    connection.execute("""
        INSERT INTO users (
            id, username, full_name, pw_hash, active
        )
        VALUES (?, ?, ?, ?, ?)
    """, (
        1,
        "demo_student",
        "Alex Morgan",
        hash_password("RiverStone!2026"),
        1,
    ))

    connection.commit()
    connection.close()

    monkeypatch.setattr(
        "src.data.database.DATABASE_PATH",
        str(db_path),
    )

    # The ViewModel imports the connection function directly.
    monkeypatch.setattr(
        "src.viewmodels.login_viewmodel.get_database_connection",
        lambda: sqlite3.connect(db_path),
    )

    return db_path


def test_successful_login_records_audit_event(login_db, monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "test-secret-key-with-at-least-32-bytes")

    viewmodel = LoginViewModel()

    success, user, token, message = viewmodel.login(
        "demo_student",
        "RiverStone!2026",
    )

    assert success is True
    assert user["username"] == "demo_student"
    assert token
    assert message == "Welcome, Alex Morgan!"

    connection = sqlite3.connect(login_db)

    audit = connection.execute("""
        SELECT actor_id, action, target_type, target_id
        FROM audit_logs
    """).fetchone()

    connection.close()

    assert audit == (1, "LOGIN_SUCCESS", "user", 1)


def test_failed_login_records_audit_event(login_db, monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "test-secret-key-with-at-least-32-bytes")

    viewmodel = LoginViewModel()

    success, user, token, message = viewmodel.login(
        "demo_student",
        "WrongPassword123!",
    )

    assert success is False
    assert user is None
    assert token is None
    assert message

    connection = sqlite3.connect(login_db)

    audit = connection.execute("""
        SELECT actor_id, action, target_type, target_id
        FROM audit_logs
    """).fetchone()

    connection.close()

    assert audit == (None, "LOGIN_FAILED", "authentication", None)


def test_login_closes_database_connection(login_db, monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "test-secret-key-with-at-least-32-bytes")

    connections = []

    def tracked_connection():
        connection = sqlite3.connect(login_db)
        connections.append(connection)
        return connection

    monkeypatch.setattr(
        "src.viewmodels.login_viewmodel.get_database_connection",
        tracked_connection,
    )

    viewmodel = LoginViewModel()

    viewmodel.login("demo_student", "RiverStone!2026")

    assert len(connections) == 1

    # A closed SQLite connection raises ProgrammingError.
    with pytest.raises(sqlite3.ProgrammingError):
        connections[0].execute("SELECT 1")


def test_login_closes_connection_when_token_generation_fails(
    login_db,
    monkeypatch,
):
    connections = []

    def tracked_connection():
        connection = sqlite3.connect(login_db)
        connections.append(connection)
        return connection

    monkeypatch.setattr(
        "src.viewmodels.login_viewmodel.get_database_connection",
        tracked_connection,
    )

    monkeypatch.setattr(
        "src.viewmodels.login_viewmodel.issue_token",
        lambda user_id: (_ for _ in ()).throw(RuntimeError("Token error")),
    )

    viewmodel = LoginViewModel()

    with pytest.raises(RuntimeError, match="Token error"):
        viewmodel.login("demo_student", "RiverStone!2026")

    assert len(connections) == 1

    with pytest.raises(sqlite3.ProgrammingError):
        connections[0].execute("SELECT 1")

def test_invalid_session_validation_rolls_back_login(
    login_db,
    monkeypatch,
):
    monkeypatch.setenv(
        "JWT_SECRET",
        "test-secret-key-with-at-least-32-bytes",
    )

    monkeypatch.setattr(
        "src.viewmodels.login_viewmodel.user_from_token",
        lambda db, token: None,
    )

    viewmodel = LoginViewModel()

    success, user, token, message = viewmodel.login(
        "demo_student",
        "RiverStone!2026",
    )

    assert success is False
    assert user is None
    assert token is None
    assert message == "Session validation failed."

    connection = sqlite3.connect(login_db)

    audit_count = connection.execute(
        "SELECT COUNT(*) FROM audit_logs"
    ).fetchone()[0]

    connection.close()

    assert audit_count == 0
