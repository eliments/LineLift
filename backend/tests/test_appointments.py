import threading
from datetime import datetime

from conftest import TZ, sign_in, walk_in
from linelift import appointment_service
from linelift.errors import ApiError

DAY = "2026-11-27"          # Friday, the day after the fake "today" (Thursday Nov 26, 10:00)


def book(client, headers, time="09:00", day=DAY, office="REG", service="Request TOR"):
    return client.post("/api/appointments", headers=headers,
                       json={"office": office, "date": day, "time": time, "service": service})


def new_student(client, username):
    r = client.post("/api/auth/register", json={"username": username, "name": f"Student {username}", "password": "LineLift!Secure2026"})
    return {"Authorization": "Bearer " + r.json["token"]}


def test_days_and_slots(client, student):
    days = client.get("/api/booking/days", headers=student).json["days"]
    assert days[0]["date"] == "2026-11-26" and "2026-11-28" not in [d["date"] for d in days]   # weekend skipped
    assert "2026-11-30" not in [d["date"] for d in days]                                        # Bonifacio Day skipped
    slots = client.get(f"/api/offices/REG/slots?date={DAY}", headers=student).json["slots"]
    times = [s["time"] for s in slots]
    assert times[0] == "08:00" and times[-1] == "16:30" and len(times) == 16
    assert "12:00" not in times and "12:30" not in times                                        # lunch break
    assert slots[0]["label"] == "8:00 AM" and slots[0]["left"] == 5 and slots[0]["bookable"]


def test_slots_today_hide_times_that_already_passed(client, student):
    slots = client.get("/api/offices/REG/slots?date=2026-11-26", headers=student).json["slots"]
    by_time = {s["time"]: s for s in slots}
    assert not by_time["09:30"]["bookable"] and not by_time["10:00"]["bookable"] and by_time["10:30"]["bookable"]


def test_book_and_list_and_cancel(client, student):
    r = book(client, student)
    assert r.status_code == 201 and r.json["appointment"]["time"] == "9:00 AM"
    mine = client.get("/api/appointments/mine", headers=student).json["appointments"]
    assert len(mine) == 1 and mine[0]["status"] == "booked" and mine[0]["can_cancel"] and mine[0]["office_name"] == "Registrar"
    assert client.delete(f"/api/appointments/{mine[0]['id']}", headers=student).status_code == 200
    assert client.get("/api/appointments/mine", headers=student).json["appointments"] == []
    assert book(client, student).status_code == 201                  # cancelling freed the way to book again


def test_booking_rules(client, student):
    assert book(client, student, day="2026-11-28").status_code == 409                     # Saturday
    assert book(client, student, day="2026-11-30").json["error"]["code"] == "closed_day"   # holiday
    assert book(client, student, day="2026-11-25").status_code == 400                      # past day
    assert book(client, student, day="2026-12-30").json["error"]["code"] == "too_far"
    assert book(client, student, time="12:00").json["error"]["code"] == "bad_slot"         # lunch
    assert book(client, student, time="09:30", day="2026-11-26").json["error"]["code"] == "slot_passed"
    assert book(client, student, service="Haircut").status_code == 400
    assert book(client, student, office="XYZ").status_code == 404


def test_one_upcoming_appointment_per_office(client, student):
    assert book(client, student).status_code == 201
    again = book(client, student, time="10:00")
    assert again.status_code == 409 and again.json["error"]["code"] == "already_booked"
    assert book(client, student, office="CSH", service="RLE").status_code == 201          # another office is fine


def test_a_time_fills_up_and_cancelling_frees_it(client, admin, student):
    client.patch("/api/admin/offices/REG", headers=admin, json={"slot_capacity": 1, "current_password": "admin123"})
    assert book(client, student).status_code == 201
    other = new_student(client, "2466666")
    full = book(client, other)
    assert full.status_code == 409 and full.json["error"]["code"] == "slot_full"
    slot = client.get(f"/api/offices/REG/slots?date={DAY}", headers=other).json["slots"][2]   # 09:00
    assert slot["time"] == "09:00" and slot["left"] == 0 and not slot["bookable"]
    mine = client.get("/api/appointments/mine", headers=student).json["appointments"][0]
    client.delete(f"/api/appointments/{mine['id']}", headers=student)
    assert book(client, other).status_code == 201


def test_cannot_touch_someone_elses_appointment(client, student):
    a = book(client, student).json["appointment"]
    other = new_student(client, "2455555")
    assert client.delete(f"/api/appointments/{a['id']}", headers=other).status_code == 404
    assert client.post(f"/api/appointments/{a['id']}/check-in", headers=other).status_code == 404


def test_check_in_window_priority_and_daily_limit(client, admin, student, registrar, clock):
    assert book(client, student, time="10:30", day="2026-11-26").status_code == 201
    appt = client.get("/api/appointments/mine", headers=student).json["appointments"][0]
    early = client.post(f"/api/appointments/{appt['id']}/check-in", headers=student)
    assert early.status_code == 409 and early.json["error"]["code"] == "too_early" and "10:15 AM" in early.json["error"]["message"]

    walk_in(client, registrar, name="Waiting first")                 # a regular number taken before the check-in
    client.patch("/api/admin/offices/REG", headers=admin, json={"capacity": 1, "current_password": "admin123"})         # daily limit now used up
    assert walk_in(client, registrar).status_code == 409

    clock.now = clock.now.replace(hour=10, minute=20)
    done = client.post(f"/api/appointments/{appt['id']}/check-in", headers=student)
    assert done.status_code == 200 and done.json["ticket"]["appointment"] and done.json["ticket"]["slot_time"] == "10:30 AM"
    mine = client.get("/api/tickets/mine", headers=student).json["ticket"]
    assert mine["ahead"] == 0                                        # appointment holders are served first
    assert client.get("/api/appointments/mine", headers=student).json["appointments"][0]["status"] == "checked_in"
    assert client.get("/api/board").json["offices"][0]["issued"] == 1                          # not counted in the daily limit

    first = client.post("/api/offices/REG/call-next", headers=registrar).json["ticket"]
    assert first["appointment"] is True and first["name"] == "Demo Student"      # called before "Waiting first"
    assert client.post(f"/api/appointments/{appt['id']}/check-in", headers=student).status_code == 409   # already checked in


def test_check_in_blocked_when_student_already_has_a_number(client, student, clock):
    book(client, student, time="10:30", day="2026-11-26")
    client.post("/api/tickets", headers=student, json={"office": "CSH", "service": "RLE"})
    clock.now = clock.now.replace(hour=10, minute=25)
    appt = client.get("/api/appointments/mine", headers=student).json["appointments"][0]
    r = client.post(f"/api/appointments/{appt['id']}/check-in", headers=student)
    assert r.status_code == 409 and r.json["error"]["code"] == "already_active"


def test_missed_appointment_cannot_check_in(client, student, clock):
    book(client, student, time="10:30", day="2026-11-26")
    clock.now = clock.now.replace(hour=11, minute=5)
    appt = client.get("/api/appointments/mine", headers=student).json["appointments"][0]
    assert appt["status"] == "missed" and not appt["can_check_in"]
    assert client.post(f"/api/appointments/{appt['id']}/check-in", headers=student).status_code == 409


def test_holiday_added_later_marks_booking_closed(client, admin, student):
    book(client, student)
    client.post("/api/admin/closures", headers=admin, json={"date": DAY, "name": "Suspension", "current_password": "admin123"})
    assert client.get("/api/appointments/mine", headers=student).json["appointments"][0]["status"] == "closed"


def test_staff_see_their_office_appointments_only(client, student, registrar, cashier):
    book(client, student)
    rows = client.get(f"/api/offices/REG/appointments?date={DAY}", headers=registrar).json["appointments"]
    assert len(rows) == 1 and rows[0]["name"] == "Demo Student" and rows[0]["time"] == "9:00 AM"
    assert client.get(f"/api/offices/REG/appointments?date={DAY}", headers=cashier).status_code == 403
    assert client.get(f"/api/offices/REG/appointments?date={DAY}", headers=student).status_code == 403


def test_appointment_permissions(client, admin, registrar):
    assert book(client, admin).status_code == 403
    assert book(client, registrar).status_code == 403
    assert client.post("/api/appointments", json={}).status_code == 401


def test_reset_today_puts_checked_in_appointments_back(client, admin, student, clock):
    book(client, student, time="10:30", day="2026-11-26")
    clock.now = clock.now.replace(hour=10, minute=20)
    appt = client.get("/api/appointments/mine", headers=student).json["appointments"][0]
    client.post(f"/api/appointments/{appt['id']}/check-in", headers=student)
    client.post("/api/admin/reset-today", headers=admin, json={"current_password": "admin123"})
    assert client.get("/api/appointments/mine", headers=student).json["appointments"][0]["status"] == "booked"


def test_a_time_cannot_be_overbooked_when_many_race(app, repo):
    repo.update_office("REG", slot_capacity=3)
    now = datetime(2026, 11, 26, 10, 0, tzinfo=TZ)
    rules = {"open": "08:00", "close": "17:00", "lunch": ("12:00", "13:00"), "minutes": 30, "days_ahead": 14, "early": 15}
    results = []

    def grab(i):
        try:
            appointment_service.book(repo, {"username": f"s{i:07d}", "name": f"S{i}"}, "REG",
                                     datetime(2026, 11, 27).date(), "09:00", "Request TOR", now, rules)
            results.append(True)
        except ApiError:
            results.append(False)

    threads = [threading.Thread(target=grab, args=(i,)) for i in range(40)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert sum(results) == 3
