
import sqlite3

import pytest
from cryptography.fernet import Fernet

from src.data.seed_demo import create_user
from src.services.encryption import decrypt_field


@pytest.fixture
def db(monkeypatch):
    key = Fernet.generate_key().decode("utf-8")
    monkeypatch.setenv("FIELD_KEY", key)

    connection = sqlite3.connect(":memory:")

    connection.executescript("""
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            full_name TEXT NOT NULL,
            pw_hash TEXT NOT NULL,
            office TEXT,
            contact_encrypted TEXT
        );

        CREATE TABLE roles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE user_roles (
            user_id INTEGER,
            role_id INTEGER,
            PRIMARY KEY (user_id, role_id)
        );

        INSERT INTO roles (name) VALUES ('Student');
    """)

    yield connection
    connection.close()


def test_user_contact_is_encrypted_in_database(db):
    contact = "09123456789"

    create_user(
        db=db,
        username="student_test",
        full_name="Test Student",
        role="Student",
        password="TestPassword123!",
        contact=contact,
    )

    stored = db.execute(
        "SELECT contact_encrypted FROM users WHERE username = ?",
        ("student_test",),
    ).fetchone()[0]

    assert stored != contact
    assert decrypt_field(stored) == contact


def test_user_without_contact(db):
    create_user(
        db=db,
        username="student_no_contact",
        full_name="Student Without Contact",
        role="Student",
        password="TestPassword123!",
    )

    stored = db.execute(
        "SELECT contact_encrypted FROM users WHERE username = ?",
        ("student_no_contact",),
    ).fetchone()[0]

    assert stored is None
