
"""Tests for SQLite database backup and restore utilities."""

import sqlite3

import pytest

from linelift.backup import (
    create_backup,
    restore_backup,
    verify_database,
)


def create_sample_database(path):
    """Create a small database containing sample LineLift records."""
    with sqlite3.connect(path) as connection:
        connection.execute("""
            CREATE TABLE students (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL
            )
        """)
        connection.executemany(
            "INSERT INTO students (name) VALUES (?)",
            [("Student One",), ("Student Two",)],
        )


def test_create_backup(tmp_path):
    source = tmp_path / "original.db"
    backup = tmp_path / "backup.db"

    create_sample_database(source)

    result = create_backup(source, backup)

    assert result == backup
    assert backup.exists()
    assert verify_database(backup)

    with sqlite3.connect(backup) as connection:
        records = connection.execute(
            "SELECT name FROM students ORDER BY id"
        ).fetchall()

    assert records == [("Student One",), ("Student Two",)]


def test_restore_backup(tmp_path):
    source = tmp_path / "original.db"
    backup = tmp_path / "backup.db"
    restored = tmp_path / "restored.db"

    create_sample_database(source)
    create_backup(source, backup)

    result = restore_backup(backup, restored)

    assert result == restored
    assert restored.exists()
    assert verify_database(restored)

    with sqlite3.connect(restored) as connection:
        records = connection.execute(
            "SELECT name FROM students ORDER BY id"
        ).fetchall()

    assert records == [("Student One",), ("Student Two",)]


def test_create_backup_does_not_overwrite_existing_file(tmp_path):
    source = tmp_path / "original.db"
    backup = tmp_path / "backup.db"

    create_sample_database(source)
    backup.write_text("Existing backup")

    with pytest.raises(FileExistsError):
        create_backup(source, backup)

    assert backup.read_text() == "Existing backup"


def test_restore_does_not_overwrite_existing_file(tmp_path):
    backup = tmp_path / "backup.db"
    destination = tmp_path / "restored.db"

    create_sample_database(backup)
    destination.write_text("Existing data")

    with pytest.raises(FileExistsError):
        restore_backup(backup, destination)

    assert destination.read_text() == "Existing data"


def test_backup_rejects_same_source_and_destination(tmp_path):
    source = tmp_path / "original.db"
    create_sample_database(source)

    with pytest.raises(ValueError):
        create_backup(source, source)


def test_restore_rejects_same_backup_and_destination(tmp_path):
    backup = tmp_path / "backup.db"
    create_sample_database(backup)

    with pytest.raises(ValueError):
        restore_backup(backup, backup)


def test_verify_database_rejects_missing_file(tmp_path):
    missing = tmp_path / "missing.db"

    with pytest.raises(FileNotFoundError):
        verify_database(missing)


def test_verify_database_rejects_invalid_database(tmp_path):
    invalid = tmp_path / "invalid.db"
    invalid.write_text("This is not a valid SQLite database")

    with pytest.raises(sqlite3.DatabaseError):
        verify_database(invalid)
