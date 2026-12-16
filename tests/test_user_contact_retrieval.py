
import sqlite3

import pytest
from cryptography.fernet import Fernet

from src.services.encryption import (
    encrypt_field,
    get_user_contact,
)


@pytest.fixture
def db(monkeypatch):
    key = Fernet.generate_key().decode("utf-8")
    monkeypatch.setenv("FIELD_KEY", key)

    connection = sqlite3.connect(":memory:")

    connection.executescript("""
        CREATE TABLE users (
            id INTEGER PRIMARY KEY,
            contact_encrypted TEXT,
            active INTEGER NOT NULL DEFAULT 1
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
            role_id INTEGER
        );

        CREATE TABLE role_permissions (
            role_id INTEGER,
            permission_id INTEGER
        );

        INSERT INTO users (id, contact_encrypted) VALUES
            (1, NULL),
            (2, NULL);

        INSERT INTO roles VALUES (1, 'Administrator');

        INSERT INTO permissions VALUES
            (1, 'user:contact:view');

        INSERT INTO user_roles VALUES (1, 1);
        INSERT INTO role_permissions VALUES (1, 1);
    """)

    connection.execute(
        "UPDATE users SET contact_encrypted = ? WHERE id = ?",
        (encrypt_field("09123456789"), 2),
    )

    yield connection
    connection.close()


def test_authorized_user_can_retrieve_contact(db):
    contact = get_user_contact(db, 1, 2)

    assert contact == "09123456789"


def test_user_without_permission_cannot_retrieve_contact(db):
    with pytest.raises(PermissionError):
        get_user_contact(db, 2, 2)


def test_retrieve_user_without_contact(db):
    contact = get_user_contact(db, 1, 1)

    assert contact is None


def test_retrieve_nonexistent_user(db):
    with pytest.raises(ValueError, match="User not found"):
        get_user_contact(db, 1, 999)
