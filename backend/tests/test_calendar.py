from datetime import datetime

from conftest import TZ, walk_in


def test_weekend_blocks_numbers_and_calling(client, student, registrar, clock):
    clock.now = datetime(2026, 11, 28, 9, 0, tzinfo=TZ)            # Saturday
    r = client.post("/api/tickets", headers=student, json={"office": "REG", "service": "Request TOR"})
    assert r.status_code == 409 and r.json["error"]["code"] == "closed_day"
    assert walk_in(client, registrar).status_code == 409
    assert client.post("/api/offices/REG/call-next", headers=registrar).status_code == 409
    today = client.get("/api/board").json["today"]
    assert today["closed"] and today["reason"] == "Saturday"
    assert today["next_open"] == "2026-12-01"          # Sunday and Bonifacio Day (Nov 30) are skipped


def test_holiday_is_closed_and_next_open_skips_it(client, student, clock):
    clock.now = datetime(2026, 11, 30, 9, 0, tzinfo=TZ)            # Bonifacio Day (Monday)
    assert client.post("/api/tickets", headers=student, json={"office": "REG", "service": "Request TOR"}).status_code == 409
    today = client.get("/api/board").json["today"]
    assert today["reason"] == "Bonifacio Day" and today["next_open"] == "2026-12-01"


def test_month_view_lists_holidays(client):
    month = client.get("/api/calendar?year=2026&month=11").json
    assert [c["name"] for c in month["closures"]] == ["All Saints' Day", "All Souls' Day", "Bonifacio Day"]
    assert month["days"][0]["closed"] and not month["days"][2]["closed"]     # Nov 1 closed, Nov 3 open
    assert client.get("/api/calendar?year=2026&month=13").status_code == 400


def test_admin_adds_and_removes_closure(client, admin, student, clock):
    r = client.post("/api/admin/closures", headers=admin, json={"date": "2026-11-26", "name": "Foundation Day", "current_password": "admin123"})
    assert r.status_code == 201
    assert client.post("/api/admin/closures", headers=admin, json={"date": "2026-11-26", "name": "Again", "current_password": "admin123"}).status_code == 409
    assert client.post("/api/tickets", headers=student, json={"office": "REG", "service": "Request TOR"}).status_code == 409
    assert client.delete("/api/admin/closures/2026-11-26", headers=admin, json={"current_password": "admin123"}).status_code == 200
    assert client.post("/api/tickets", headers=student, json={"office": "REG", "service": "Request TOR"}).status_code == 201
    assert client.post("/api/admin/closures", headers=admin, json={"date": "nope", "name": "Bad"}).status_code == 400
