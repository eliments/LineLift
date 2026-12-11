"""Things only the SQLite database has to prove: data survives a restart, and times keep their meaning."""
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
    first.create_user({"username": "u1", "name": "U One", "role": "student", "office": None, "password_hash": "h"})
    ticket = first.issue_ticket("REG", "2026-11-26", "U One", "u1", "Request TOR", False, now)
    first.add_closure("2026-12-25", "Christmas")
    first.update_office("REG", capacity=7)
    first.revoke_token("abc", 4102444800)
    first.close()

    again = SQLiteRepository(path)                      # "server restarted"
    assert again.get_user("u1")["name"] == "U One"
    assert again.get_ticket(ticket["id"])["created_at"] == now
    assert again.get_office("REG")["capacity"] == 7 and again.get_office("REG")["services"][0] == "Request TOR"
    assert again.list_closures() == [{"date": "2026-12-25", "name": "Christmas"}]
    assert again.is_token_revoked("abc") and not again.is_token_revoked("zzz")
    with pytest.raises(DuplicateUser):
        again.create_user({"username": "u1", "name": "X", "role": "student", "office": None, "password_hash": "h"})
    assert again.issue_ticket("REG", "2026-11-26", "V", "u2", "Request TOR", False, now)["number"] == 2


def test_checked_in_appointment_is_called_before_earlier_numbers():
    repo = SQLiteRepository()
    now = datetime(2026, 11, 26, 10, 0, tzinfo=TZ)
    start = datetime(2026, 11, 26, 10, 30, tzinfo=TZ)
    day = "2026-11-26"
    plain = repo.issue_ticket("REG", day, "Plain", "s1", "Request TOR", False, now)
    appt = repo.book_appointment("REG", start, start + timedelta(minutes=30), "Booked", "s2", "Request TOR", 5, now)
    _, booked_ticket = repo.check_in(appt["id"], now)
    assert booked_ticket["number"] == 2 and booked_ticket["slot_start"] == start
    assert queue_key(booked_ticket) < queue_key(plain)
    assert repo.call_next("REG", day, now)["id"] == booked_ticket["id"]
    assert repo.count_issued("REG", day) == 1            # the check-in ticket does not use the daily limit
