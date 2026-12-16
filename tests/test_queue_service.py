
import sqlite3
from datetime import date

import pytest
from cryptography.fernet import Fernet

from src.services.booking_security import hash_booking_code
from src.services.encryption import decrypt_field
from src.services.queue_service import issue_walkin_ticket


@pytest.fixture
def db(monkeypatch):
    # Use a temporary encryption key for testing.
    test_key = Fernet.generate_key().decode("utf-8")
    monkeypatch.setenv("FIELD_KEY", test_key)

    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    connection.executescript("""
        CREATE TABLE services (
            id INTEGER PRIMARY KEY,
            service_name TEXT NOT NULL,
            active INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE office_capacity (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            service_id INTEGER NOT NULL,
            capacity_date TEXT NOT NULL,
            max_walkins INTEGER NOT NULL,
            max_appointments INTEGER NOT NULL,
            UNIQUE (service_id, capacity_date)
        );

        CREATE TABLE tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            service_id INTEGER NOT NULL,
            student_id TEXT NOT NULL,
            student_name TEXT NOT NULL,
            contact_encrypted TEXT,
            queue_date TEXT NOT NULL,
            queue_number INTEGER NOT NULL,
            reference_code_hash TEXT NOT NULL UNIQUE,
            cancellation_code_hash TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'waiting',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE (service_id, queue_date, queue_number)
        );

        CREATE TABLE office_calendar (
            day_of_week INTEGER PRIMARY KEY,
            is_open INTEGER NOT NULL,
            opening_time TEXT,
            closing_time TEXT
        );

        CREATE TABLE office_closures (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            closure_date TEXT UNIQUE NOT NULL,
            reason TEXT NOT NULL
        );

        INSERT INTO services (id, service_name, active)
        VALUES (1, 'Transcript of Records (TOR)', 1);

        INSERT INTO office_calendar VALUES
            (0, 1, '08:00', '17:00'),
            (1, 1, '08:00', '17:00'),
            (2, 1, '08:00', '17:00'),
            (3, 1, '08:00', '17:00'),
            (4, 1, '08:00', '17:00'),
            (5, 0, NULL, NULL),
            (6, 0, NULL, NULL);
    """)

    yield connection
    connection.close()


@pytest.fixture
def open_today(db, monkeypatch):
    # Make the test date a Monday.
    monkeypatch.setattr(
        "src.services.queue_service.date",
        type("FakeDate", (date,), {
            "today": classmethod(lambda cls: date(2026, 12, 14))
        }),
    )

    db.execute("""
        INSERT INTO office_capacity (
            service_id, capacity_date,
            max_walkins, max_appointments
        )
        VALUES (1, '2026-12-14', 10, 5)
    """)

    return db


def test_student_can_get_walkin_ticket_without_account(open_today):
    ticket = issue_walkin_ticket(
        open_today,
        1,
        "2026-00001",
        "Test Student",
        "09123456789",
    )

    assert ticket["ticket_id"] is not None
    assert ticket["queue_date"] == "2026-12-14"
    assert ticket["queue_number"] == 1
    assert ticket["status"] == "waiting"


def test_queue_numbers_increase(open_today):
    first_ticket = issue_walkin_ticket(
        open_today, 1, "2026-00001", "Student One"
    )

    second_ticket = issue_walkin_ticket(
        open_today, 1, "2026-00002", "Student Two"
    )

    assert first_ticket["queue_number"] == 1
    assert second_ticket["queue_number"] == 2


def test_contact_information_is_encrypted(open_today):
    ticket = issue_walkin_ticket(
        open_today,
        1,
        "2026-00001",
        "Test Student",
        "09123456789",
    )

    row = open_today.execute(
        "SELECT contact_encrypted FROM tickets WHERE id = ?",
        (ticket["ticket_id"],),
    ).fetchone()

    assert row["contact_encrypted"] != "09123456789"
    assert decrypt_field(row["contact_encrypted"]) == "09123456789"


def test_booking_codes_are_stored_as_hashes(open_today):
    ticket = issue_walkin_ticket(
        open_today, 1, "2026-00001", "Test Student"
    )

    row = open_today.execute(
        """
        SELECT reference_code_hash, cancellation_code_hash
        FROM tickets
        WHERE id = ?
        """,
        (ticket["ticket_id"],),
    ).fetchone()

    assert row["reference_code_hash"] == hash_booking_code(
        ticket["reference_code"]
    )

    assert row["cancellation_code_hash"] == hash_booking_code(
        ticket["cancellation_code"]
    )

    assert row["reference_code_hash"] != ticket["reference_code"]
    assert row["cancellation_code_hash"] != ticket["cancellation_code"]


def test_reference_and_cancellation_codes_are_different(open_today):
    ticket = issue_walkin_ticket(
        open_today, 1, "2026-00001", "Test Student"
    )

    assert ticket["reference_code"] != ticket["cancellation_code"]


def test_invalid_service_is_rejected(open_today):
    with pytest.raises(ValueError, match="service"):
        issue_walkin_ticket(
            open_today, 999, "2026-00001", "Test Student"
        )


def test_inactive_service_is_rejected(open_today):
    open_today.execute(
        "UPDATE services SET active = 0 WHERE id = 1"
    )

    with pytest.raises(ValueError, match="unavailable"):
        issue_walkin_ticket(
            open_today, 1, "2026-00001", "Test Student"
        )


def test_missing_capacity_is_rejected(db, monkeypatch):
    monkeypatch.setattr(
        "src.services.queue_service.date",
        type("FakeDate", (date,), {
            "today": classmethod(lambda cls: date(2026, 12, 14))
        }),
    )

    with pytest.raises(ValueError, match="capacity"):
        issue_walkin_ticket(
            db, 1, "2026-00001", "Test Student"
        )


def test_full_capacity_is_rejected(open_today):
    open_today.execute(
        """
        UPDATE office_capacity
        SET max_walkins = 1
        WHERE service_id = 1
        """
    )

    issue_walkin_ticket(
        open_today, 1, "2026-00001", "Student One"
    )

    with pytest.raises(ValueError, match="full"):
        issue_walkin_ticket(
            open_today, 1, "2026-00002", "Student Two"
        )


def test_closed_office_day_is_rejected(db, monkeypatch):
    monkeypatch.setattr(
        "src.services.queue_service.date",
        type("FakeDate", (date,), {
            "today": classmethod(lambda cls: date(2026, 12, 19))
        }),
    )

    with pytest.raises(ValueError, match="closed"):
        issue_walkin_ticket(
            db, 1, "2026-00001", "Test Student"
        )


def test_special_closure_is_rejected(open_today):
    open_today.execute(
        """
        INSERT INTO office_closures (closure_date, reason)
        VALUES (?, ?)
        """,
        ("2026-12-14", "Special Holiday"),
    )

    with pytest.raises(ValueError, match="closed"):
        issue_walkin_ticket(
            open_today, 1, "2026-00001", "Test Student"
        )


def test_empty_student_id_is_rejected(open_today):
    with pytest.raises(ValueError, match="Student ID"):
        issue_walkin_ticket(
            open_today, 1, "", "Test Student"
        )


def test_empty_student_name_is_rejected(open_today):
    with pytest.raises(ValueError, match="Student name"):
        issue_walkin_ticket(
            open_today, 1, "2026-00001", ""
        )
