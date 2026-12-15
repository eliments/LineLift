
"""Things only the SQLite database has to prove."""
import sqlite3
from datetime import datetime, timedelta

from conftest import TZ
from linelift.errors import DuplicateUser
from linelift.sqlite_repo import SQLiteRepository
from linelift.repository import queue_key
import pytest


def test_data_survives_a_restart(tmp_path):
    path = str(tmp_path / "ll.db")
    now = datetime(2026, 11, 26, 10, 0, tzinfo=TZ)
    first = SQLiteRepository(path)

    first.create_user({
        "username": "u1",
        "name": "U One",
        "role": "student",
        "office": None,
        "password_hash": "h",
    })

    ticket = first.issue_ticket(
        "REG", "2026-11-26", "U One", "u1", "Request TOR", False, now
    )
    first.add_closure("2026-12-25", "Christmas")
    first.update_office("REG", capacity=7)
    first.revoke_token("abc", 4102444800)
    first.close()

    again = SQLiteRepository(path)

    assert again.get_user("u1")["name"] == "U One"
    assert again.get_ticket(ticket["id"])["created_at"] == now
    assert again.get_office("REG")["capacity"] == 7
    assert again.get_office("REG")["services"][0] == "Request TOR"
    assert again.list_closures() == [
        {"date": "2026-12-25", "name": "Christmas"}
    ]
    assert again.is_token_revoked("abc")
    assert not again.is_token_revoked("zzz")

    with pytest.raises(DuplicateUser):
        again.create_user({
            "username": "u1",
            "name": "X",
            "role": "student",
            "office": None,
            "password_hash": "h",
        })

    assert again.issue_ticket(
        "REG", "2026-11-26", "V", "u2", "Request TOR", False, now
    )["number"] == 2

    again.close()


def test_checked_in_appointment_is_called_before_earlier_numbers():
    repo = SQLiteRepository()
    now = datetime(2026, 11, 26, 10, 0, tzinfo=TZ)
    start = datetime(2026, 11, 26, 10, 30, tzinfo=TZ)
    day = "2026-11-26"

    plain = repo.issue_ticket(
        "REG", day, "Plain", "s1", "Request TOR", False, now
    )
    appt = repo.book_appointment(
        "REG", start, start + timedelta(minutes=30),
        "Booked", "s2", "Request TOR", 5, now
    )

    _, booked_ticket = repo.check_in(appt["id"], now)

    assert booked_ticket["number"] == 2
    assert booked_ticket["slot_start"] == start
    assert queue_key(booked_ticket) < queue_key(plain)
    assert repo.call_next("REG", day, now)["id"] == booked_ticket["id"]
    assert repo.count_issued("REG", day) == 1

    repo.close()


def test_old_database_migrates_to_support_auditor(tmp_path):
    path = str(tmp_path / "old_linelift.db")

    # Simulate the users table from an older LineLift database.
    old_db = sqlite3.connect(path)

    old_db.execute("""
        CREATE TABLE users (
            username TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            role TEXT NOT NULL CHECK (
                role IN ('student', 'staff', 'admin')
            ),
            office TEXT,
            password_hash TEXT NOT NULL
        )
    """)

    old_db.executemany(
        """
        INSERT INTO users
        (username, name, role, office, password_hash)
        VALUES (?, ?, ?, ?, ?)
        """,
        [
            ("student1", "Student One", "student", None, "student-hash"),
            ("staff1", "Staff One", "staff", "REG", "staff-hash"),
            ("admin1", "Admin One", "admin", None, "admin-hash"),
        ],
    )

    old_db.commit()
    old_db.close()

    # Opening the old database should automatically run the migration.
    repo = SQLiteRepository(path)

    try:
        # Existing accounts and password hashes must survive.
        assert repo.get_user("student1")["password_hash"] == "student-hash"
        assert repo.get_user("staff1")["password_hash"] == "staff-hash"
        assert repo.get_user("admin1")["password_hash"] == "admin-hash"

        assert repo.get_user("student1")["role"] == "student"
        assert repo.get_user("staff1")["role"] == "staff"
        assert repo.get_user("admin1")["role"] == "admin"

        # The upgraded database must accept an Auditor account.
        repo.create_user({
            "username": "auditor1",
            "name": "Auditor One",
            "role": "auditor",
            "office": None,
            "password_hash": "auditor-hash",
        })

        assert repo.get_user("auditor1")["role"] == "auditor"

    finally:
        repo.close()

    # Reopening must not break the migrated database.
    reopened = SQLiteRepository(path)

    try:
        assert reopened.get_user("student1")["password_hash"] == "student-hash"
        assert reopened.get_user("auditor1")["role"] == "auditor"
    finally:
        reopened.close()
