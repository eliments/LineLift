from conftest import sign_in


def test_register_makes_a_student_even_if_role_is_sent(client):
    r = client.post("/api/auth/register", json={"username": "2499999", "name": "New Student",
                                                "password": "secret1", "role": "admin"})
    assert r.status_code == 201 and r.json["user"]["role"] == "student"


def test_register_rules(client):
    ok = {"username": "2488888", "name": "Some One", "password": "secret1"}
    assert client.post("/api/auth/register", json={**ok, "username": "abc"}).status_code == 400
    assert client.post("/api/auth/register", json={**ok, "username": "abcdefgh"}).status_code == 400  # no digit
    assert client.post("/api/auth/register", json={**ok, "password": "123"}).status_code == 400
    assert client.post("/api/auth/register", json=ok).status_code == 201
    assert client.post("/api/auth/register", json=ok).status_code == 409


def test_login_wrong_password_and_lockout(client):
    for _ in range(5):
        assert client.post("/api/auth/login", json={"username": "2412345", "password": "nope"}).status_code == 401
    assert client.post("/api/auth/login", json={"username": "2412345", "password": "student123"}).status_code == 429


class FakeTime:
    """Stands in for the throttle's clock so lockout tests do not really wait."""
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


def bad_login(client, username="2412345"):
    return client.post("/api/auth/login", json={"username": username, "password": "nope"})


def test_five_wrong_passwords_lock_login_for_30_seconds(app, client):
    app.extensions["linelift"]["throttle"].clock = ft = FakeTime()
    for _ in range(4):
        r = bad_login(client)
        assert r.status_code == 401 and "retry_after" not in r.json["error"]
    fifth = bad_login(client)                                   # the 5th wrong one tells them to wait at once
    assert fifth.status_code == 401 and fifth.json["error"]["retry_after"] == 30
    ft.t += 10                                                  # still locked, even with the RIGHT password
    r = client.post("/api/auth/login", json={"username": "2412345", "password": "student123"})
    assert r.status_code == 429 and r.json["error"]["code"] == "too_many_attempts"
    assert r.json["error"]["retry_after"] == 20 and r.headers["Retry-After"] == "20"
    ft.t += 19.5                                                # 0.5 s left: rounds up, never shows 0
    assert bad_login(client).json["error"]["retry_after"] == 1
    ft.t += 1                                                   # lock over
    assert client.post("/api/auth/login", json={"username": "2412345", "password": "student123"}).status_code == 200


def test_after_the_lock_the_student_gets_five_fresh_tries(app, client):
    app.extensions["linelift"]["throttle"].clock = ft = FakeTime()
    for _ in range(5):
        bad_login(client)
    ft.t += 31
    for _ in range(4):
        assert bad_login(client).status_code == 401             # not locked again until 5 more wrong ones
    assert bad_login(client).json["error"]["retry_after"] == 30


def test_lockout_is_per_account_and_a_good_login_resets_the_count(app, client):
    app.extensions["linelift"]["throttle"].clock = FakeTime()
    for _ in range(4):
        bad_login(client)
    assert bad_login(client, "registrar").status_code == 401    # other accounts are not affected
    assert client.post("/api/auth/login", json={"username": "2412345", "password": "student123"}).status_code == 200
    for _ in range(4):                                          # the good login wiped the 4 earlier failures
        assert bad_login(client).status_code == 401


def test_me_and_logout_revokes_token(client, student):
    assert client.get("/api/auth/me", headers=student).json["user"]["username"] == "2412345"
    assert client.post("/api/auth/logout", headers=student).status_code == 200
    assert client.get("/api/auth/me", headers=student).status_code == 401


def test_routes_need_a_login(client):
    assert client.post("/api/tickets", json={}).status_code == 401
    assert client.get("/api/admin/report").status_code == 401


def test_students_cannot_use_staff_or_admin_routes(client, student):
    assert client.post("/api/offices/REG/call-next", headers=student).status_code == 403
    assert client.get("/api/admin/report", headers=student).status_code == 403
    assert client.patch("/api/admin/offices/REG", headers=student, json={"capacity": 5}).status_code == 403


def test_staff_limited_to_own_office(client, registrar, cashier):
    assert client.get("/api/offices/REG/queue", headers=registrar).status_code == 200
    assert client.get("/api/offices/CSH/queue", headers=registrar).status_code == 403
    assert client.post("/api/offices/REG/call-next", headers=cashier).status_code == 403


def test_admin_cannot_run_the_queue_and_staff_cannot_set_capacity(client, admin, registrar):
    assert client.post("/api/offices/REG/call-next", headers=admin).status_code == 403
    assert client.patch("/api/admin/offices/REG", headers=registrar, json={"capacity": 5}).status_code == 403


def test_admin_creates_staff_and_cannot_remove_self(client, admin):
    r = client.post("/api/admin/users", headers=admin, json={"username": "idv2", "name": "Second Staff",
                                                             "password": "secret1", "role": "staff", "office": "idv"})
    assert r.status_code == 201 and r.json["user"]["office"] == "IDV"
    sign_in(client, "idv2", "secret1")
    assert client.delete("/api/admin/users/admin", headers=admin).status_code == 409
    assert client.delete("/api/admin/users/idv2", headers=admin).status_code == 200
    assert client.post("/api/admin/users", headers=admin, json={"username": "bad", "name": "Bad Role",
                                                                "password": "secret1", "role": "student"}).status_code == 400

def test_admin_can_create_auditor(client, admin):
    response = client.post(
        "/api/admin/users",
        headers=admin,
        json={
            "username": "auditor1",
            "name": "Test Auditor",
            "password": "secret1",
            "role": "auditor",
        },
    )

    assert response.status_code == 201, response.json
    assert response.json["user"]["role"] == "auditor"
    assert response.json["user"]["office"] is None

    auditor = sign_in(client, "auditor1", "secret1")

    assert client.get("/api/admin/report", headers=auditor).status_code == 200
    assert client.post("/api/admin/reset-today", headers=auditor).status_code == 403


def test_removed_account_loses_access_immediately(client, admin):
    client.post("/api/admin/users", headers=admin, json={"username": "temp1", "name": "Temp Staff",
                                                         "password": "secret1", "role": "staff", "office": "REG"})
    temp = sign_in(client, "temp1", "secret1")
    client.delete("/api/admin/users/temp1", headers=admin)
    assert client.get("/api/offices/REG/queue", headers=temp).status_code == 401
