import threading

from conftest import TZ, walk_in
from linelift import queue_service
from linelift.errors import ApiError
from datetime import datetime


def get_number(client, headers, office="REG", service="Request TOR"):
    return client.post("/api/tickets", headers=headers, json={"office": office, "service": service})


def test_full_flow_student_and_staff(client, student, registrar):
    r = get_number(client, student)
    assert r.status_code == 201 and r.json["ticket"]["code"] == "REG-001"
    mine = client.get("/api/tickets/mine", headers=student).json["ticket"]
    assert mine["ahead"] == 0 and mine["status"] == "waiting" and "Valid school ID" in mine["bring"]

    called = client.post("/api/offices/REG/call-next", headers=registrar).json["ticket"]
    assert called["code"] == "REG-001" and called["name"] == "Demo Student"
    assert client.get("/api/tickets/mine", headers=student).json["ticket"]["your_turn"] is True
    assert client.get("/api/board").json["offices"][0]["serving"] == "REG-001"

    assert client.post("/api/offices/REG/complete", headers=registrar, json={"result": "done"}).status_code == 200
    assert client.get("/api/tickets/mine", headers=student).json["ticket"] is None


def test_one_active_number_per_student_and_cancel_frees_the_slot(client, student):
    first = get_number(client, student).json["ticket"]
    again = get_number(client, student, "CSH", "RLE")
    assert again.status_code == 409 and again.json["error"]["code"] == "already_active"
    assert client.delete(f"/api/tickets/{first['id']}", headers=student).status_code == 200
    assert get_number(client, student, "CSH", "RLE").status_code == 201


def test_wait_estimate_and_near_alert(client, student, registrar):
    for i in range(3):   # three walk-ins ahead of the student
        walk_in(client, registrar, name=f"Walk {i}")
    get_number(client, student)
    mine = client.get("/api/tickets/mine", headers=student).json["ticket"]
    assert mine["ahead"] == 3 and mine["estimated_wait_minutes"] == 18 and mine["near"] is True


def test_numbers_are_called_in_order_and_one_at_a_time(client, registrar):
    for _ in range(2):
        walk_in(client, registrar)
    assert client.post("/api/offices/REG/call-next", headers=registrar).json["ticket"]["number"] == 1
    assert client.post("/api/offices/REG/call-next", headers=registrar).status_code == 409   # still serving #1
    client.post("/api/offices/REG/complete", headers=registrar, json={"result": "no_show"})
    assert client.post("/api/offices/REG/call-next", headers=registrar).json["ticket"]["number"] == 2


def test_cannot_cancel_someone_elses_or_a_served_number(client, student, registrar, admin):
    t = get_number(client, student).json["ticket"]
    other = client.post("/api/auth/register", json={"username": "2477777", "name": "Other One", "password": "LineLift!Secure2026"})
    other_h = {"Authorization": "Bearer " + other.json["token"]}
    assert client.delete(f"/api/tickets/{t['id']}", headers=other_h).status_code == 404
    client.post("/api/offices/REG/call-next", headers=registrar)
    assert client.delete(f"/api/tickets/{t['id']}", headers=student).status_code == 409


def test_unknown_service_and_office(client, student):
    assert get_number(client, student, "REG", "Haircut").status_code == 400
    assert get_number(client, student, "XYZ").status_code == 404


def test_daily_limit_set_by_admin(client, admin, registrar, student):
    assert client.patch("/api/admin/offices/REG", headers=admin, json={"capacity": 2, "current_password": "admin123"}).status_code == 200
    for _ in range(2):
        assert walk_in(client, registrar).status_code == 201
    r = get_number(client, student)
    assert r.status_code == 409 and r.json["error"]["code"] == "limit_reached"
    assert client.get("/api/board").json["offices"][0]["full"] is True
    assert client.patch("/api/admin/offices/REG", headers=admin, json={"capacity": -1}).status_code == 400


def test_limit_holds_when_many_students_race(app, repo):
    repo.update_office("REG", capacity=5)
    now = datetime(2026, 11, 26, 10, 0, tzinfo=TZ)
    results = []

    def grab(i):
        try:
            queue_service.issue_ticket(repo, {"username": f"s{i:07d}", "name": f"S{i}"}, "REG", "Request TOR", now)
            results.append(True)
        except ApiError:
            results.append(False)

    threads = [threading.Thread(target=grab, args=(i,)) for i in range(60)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert sum(results) == 5
    numbers = [t["number"] for t in repo.list_tickets("2026-11-26", "REG")]
    assert sorted(numbers) == [1, 2, 3, 4, 5]          # no duplicates


def test_report_counts(client, student, registrar, admin, clock):
    get_number(client, student)
    walk_in(client, registrar)
    client.post("/api/offices/REG/call-next", headers=registrar)
    clock.now = clock.now.replace(minute=6)
    client.post("/api/offices/REG/complete", headers=registrar, json={"result": "done"})
    client.post("/api/offices/REG/call-next", headers=registrar)
    client.post("/api/offices/REG/complete", headers=registrar, json={"result": "no_show"})
    reg = client.get("/api/admin/report", headers=admin).json["offices"][0]
    assert (reg["issued"], reg["served"], reg["no_shows"]) == (2, 1, 1)
    assert reg["avg_service_minutes"] == 6.0 and reg["peak_hour"] == "10 AM"


def test_admin_reset_today(client, admin, registrar):
    walk_in(client, registrar)
    assert client.post("/api/admin/reset-today", headers=admin, json={"current_password": "admin123"}).status_code == 200
    assert client.get("/api/board").json["offices"][0]["issued"] == 0


def test_walk_in_must_say_which_service_the_student_wants(client, registrar):
    no_service = client.post("/api/offices/REG/walk-in", headers=registrar, json={"name": "Someone"})
    assert no_service.status_code == 400 and no_service.json["error"]["code"] == "service_required"
    assert client.post("/api/offices/REG/walk-in", headers=registrar, json={"service": "Haircut"}).status_code == 400
    r = walk_in(client, registrar, service="Good Moral Certificate")
    assert r.status_code == 201 and r.json["ticket"]["service"] == "Good Moral Certificate"
    waiting = client.get("/api/offices/REG/queue", headers=registrar).json["waiting"]
    assert waiting[0]["service"] == "Good Moral Certificate"
