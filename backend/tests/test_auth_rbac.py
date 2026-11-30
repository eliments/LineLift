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


def test_removed_account_loses_access_immediately(client, admin):
    client.post("/api/admin/users", headers=admin, json={"username": "temp1", "name": "Temp Staff",
                                                         "password": "secret1", "role": "staff", "office": "REG"})
    temp = sign_in(client, "temp1", "secret1")
    client.delete("/api/admin/users/temp1", headers=admin)
    assert client.get("/api/offices/REG/queue", headers=temp).status_code == 401
