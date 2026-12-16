
import sqlite3

import pytest

from src.services.capacity_service import (
    get_daily_capacity,
    set_daily_capacity,
)


@pytest.fixture
def db():
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    connection.executescript("""
        CREATE TABLE users (
            id INTEGER PRIMARY KEY,
            username TEXT NOT NULL UNIQUE,
            active INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE roles (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            actor_id INTEGER,
            action TEXT NOT NULL,
            target_type TEXT,
            target_id INTEGER,
            details TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE permissions (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE user_roles (
            user_id INTEGER,
            role_id INTEGER,
            PRIMARY KEY (user_id, role_id)
        );

        CREATE TABLE role_permissions (
            role_id INTEGER,
            permission_id INTEGER,
            PRIMARY KEY (role_id, permission_id)
        );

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
            queue_date TEXT NOT NULL,
            status TEXT NOT NULL
        );

        CREATE TABLE appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            service_id INTEGER NOT NULL,
            appointment_date TEXT NOT NULL,
            status TEXT NOT NULL
        );

        CREATE TABLE office_calendar (
            day_of_week INTEGER PRIMARY KEY,
            is_open INTEGER NOT NULL
        );

        CREATE TABLE office_closures (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            closure_date TEXT UNIQUE NOT NULL,
            reason TEXT NOT NULL
        );

        INSERT INTO office_calendar VALUES
            (0, 1),
            (1, 1),
            (2, 1),
            (3, 1),
            (4, 1),
            (5, 0),
            (6, 0);

        INSERT INTO users (id, username) VALUES
            (1, 'staff'),
            (2, 'admin'),
            (3, 'student'),
            (4, 'auditor');

        INSERT INTO roles VALUES
            (1, 'Staff'),
            (2, 'Administrator'),
            (3, 'Student'),
            (4, 'Auditor');

        INSERT INTO permissions VALUES
            (1, 'capacity:set');

        INSERT INTO user_roles VALUES
            (1, 1),
            (2, 2),
            (3, 3),
            (4, 4);

        INSERT INTO role_permissions VALUES
            (1, 1),
            (2, 1);

        INSERT INTO services VALUES
            (1, 'Transcript of Records (TOR)', 1);
    """)

    yield connection
    connection.close()


def test_staff_can_set_capacity(db):
    set_daily_capacity(
        db, 1, 1, "2026-12-14", 50, 20
    )

    result = db.execute(
        "SELECT max_walkins, max_appointments FROM office_capacity"
    ).fetchone()

    assert tuple(result) == (50, 20)


def test_admin_can_set_capacity(db):
    set_daily_capacity(
        db, 2, 1, "2026-12-14", 40, 15
    )

    assert db.execute(
        "SELECT COUNT(*) FROM office_capacity"
    ).fetchone()[0] == 1


@pytest.mark.parametrize("user_id", [3, 4])
def test_student_and_auditor_cannot_set_capacity(db, user_id):
    with pytest.raises(PermissionError):
        set_daily_capacity(
            db, user_id, 1, "2026-12-14", 50, 20
        )


def test_negative_capacity_is_rejected(db):
    with pytest.raises(ValueError):
        set_daily_capacity(
            db, 1, 1, "2026-12-14", -1, 20
        )


def test_weekend_capacity_is_rejected(db):
    with pytest.raises(ValueError, match="office is closed"):
        set_daily_capacity(
            db, 1, 1, "2026-12-19", 50, 20
        )


def test_holiday_capacity_is_rejected(db):
    db.execute(
        """
        INSERT INTO office_closures (closure_date, reason)
        VALUES (?, ?)
        """,
        ("2026-12-14", "Holiday")
    )

    with pytest.raises(ValueError, match="office is closed"):
        set_daily_capacity(
            db, 1, 1, "2026-12-14", 50, 20
        )


def test_invalid_date_is_rejected(db):
    with pytest.raises(ValueError, match="Invalid date"):
        set_daily_capacity(
            db, 1, 1, "not-a-date", 50, 20
        )


def test_cannot_reduce_walkin_capacity_below_existing_tickets(db):
    db.executemany(
        """
        INSERT INTO tickets (service_id, queue_date, status)
        VALUES (?, ?, ?)
        """,
        [
            (1, "2026-12-14", "waiting"),
            (1, "2026-12-14", "called"),
        ],
    )

    with pytest.raises(ValueError, match="walk-in capacity"):
        set_daily_capacity(
            db, 1, 1, "2026-12-14", 1, 20
        )


def test_cannot_reduce_appointment_capacity_below_confirmed_appointments(db):
    db.executemany(
        """
        INSERT INTO appointments (
            service_id, appointment_date, status
        )
        VALUES (?, ?, ?)
        """,
        [
            (1, "2026-12-14", "confirmed"),
            (1, "2026-12-14", "confirmed"),
        ],
    )

    with pytest.raises(ValueError, match="appointment capacity"):
        set_daily_capacity(
            db, 1, 1, "2026-12-14", 50, 1
        )


def test_get_daily_capacity_returns_saved_capacity(db):
    set_daily_capacity(
        db, 1, 1, "2026-12-14", 50, 20
    )

    result = get_daily_capacity(
        db, 1, "2026-12-14"
    )

    assert result == {
        "service_id": 1,
        "capacity_date": "2026-12-14",
        "max_walkins": 50,
        "max_appointments": 20,
    }


def test_get_daily_capacity_returns_none_when_not_configured(db):
    result = get_daily_capacity(
        db, 1, "2026-12-14"
    )

    assert result is None


def test_setting_capacity_creates_audit_log(db):
    set_daily_capacity(
        db, 1, 1, "2026-12-14", 50, 20
    )

    log = db.execute(
        """
        SELECT actor_id, action, target_type, target_id, details
        FROM audit_logs
        """
    ).fetchone()

    assert log["actor_id"] == 1
    assert log["action"] == "CAPACITY_UPDATED"
    assert log["target_type"] == "service"
    assert log["target_id"] == 1
    assert "2026-12-14" in log["details"]
    assert "New walk-in capacity: 50" in log["details"]
    assert "New appointment capacity: 20" in log["details"]


def test_updating_capacity_records_previous_values(db):
    set_daily_capacity(
        db, 1, 1, "2026-12-14", 50, 20
    )

    set_daily_capacity(
        db, 1, 1, "2026-12-14", 40, 15
    )

    logs = db.execute(
        """
        SELECT details
        FROM audit_logs
        ORDER BY id
        """
    ).fetchall()

    assert len(logs) == 2
    assert "Previous walk-in capacity: 50" in logs[1]["details"]
    assert "New walk-in capacity: 40" in logs[1]["details"]
    assert "Previous appointment capacity: 20" in logs[1]["details"]
    assert "New appointment capacity: 15" in logs[1]["details"]


def test_rejected_capacity_change_does_not_create_audit_log(db):
    with pytest.raises(ValueError, match="Capacity cannot be negative"):
        set_daily_capacity(
            db, 1, 1, "2026-12-14", -1, 20
        )

    log_count = db.execute(
        "SELECT COUNT(*) FROM audit_logs"
    ).fetchone()[0]

    assert log_count == 0
