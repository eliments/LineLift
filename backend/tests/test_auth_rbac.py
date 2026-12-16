
import bcrypt
from werkzeug.security import generate_password_hash

from conftest import sign_in
from linelift.encryption import decrypt_contact


def test_register_makes_a_student_even_if_role_is_sent(client):
    r = client.post("/api/auth/register", json={"username": "2499999", "name": "New Student",
                                                "password": "LineLift!Secure2026", "role": "admin"})
    assert r.status_code == 201 and r.json["user"]["role"] == "student"


def test_register_rules(client):
    ok = {"username": "2488888", "name": "Some One", "password": "LineLift!Secure2026"}
    assert client.post("/api/auth/register", json={**ok, "username": "abc"}).status_code == 400
    assert client.post("/api/auth/register", json={**ok, "username": "abcdefgh"}).status_code == 400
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


def test_five_wrong_passwords_lock_login_for_60_seconds(app, client):
    app.extensions["linelift"]["throttle"].clock = ft = FakeTime()

    for _ in range(4):
        r = bad_login(client)
        assert r.status_code == 401
        assert "retry_after" not in r.json["error"]

    fifth = bad_login(client)
    assert fifth.status_code == 401
    assert fifth.json["error"]["retry_after"] == 60

    ft.t += 10
    r = client.post(
        "/api/auth/login",
        json={"username": "2412345", "password": "student123"},
    )
    assert r.status_code == 429
    assert r.json["error"]["retry_after"] == 50
    assert r.headers["Retry-After"] == "50"

    ft.t += 49.5
    assert bad_login(client).json["error"]["retry_after"] == 1

    ft.t += 1
    assert client.post(
        "/api/auth/login",
        json={"username": "2412345", "password": "student123"},
    ).status_code == 200


def test_lockout_escalates_and_successful_login_resets_progression(app, client):
    app.extensions["linelift"]["throttle"].clock = ft = FakeTime()

    # First group of five failures: 60 seconds.
    for _ in range(4):
        bad_login(client)
    assert bad_login(client).json["error"]["retry_after"] == 60

    ft.t += 61

    # Second group of five failures: 120 seconds.
    for _ in range(4):
        bad_login(client)
    assert bad_login(client).json["error"]["retry_after"] == 120

    ft.t += 121

    # Third group of five failures: 180 seconds.
    for _ in range(4):
        bad_login(client)
    assert bad_login(client).json["error"]["retry_after"] == 180

    ft.t += 181

    # A successful login resets the escalation progression.
    assert client.post(
        "/api/auth/login",
        json={"username": "2412345", "password": "student123"},
    ).status_code == 200

    for _ in range(4):
        bad_login(client)
    assert bad_login(client).json["error"]["retry_after"] == 60


def test_lockout_is_per_account_and_a_good_login_resets_the_count(app, client):
    app.extensions["linelift"]["throttle"].clock = FakeTime()
    for _ in range(4):
        bad_login(client)
    assert bad_login(client, "registrar").status_code == 401
    assert client.post("/api/auth/login", json={"username": "2412345", "password": "student123"}).status_code == 200
    for _ in range(4):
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
                                                             "password": "LineLift!Secure2026", "role": "staff", "office": "idv", "current_password": "admin123"})
    assert r.status_code == 201 and r.json["user"]["office"] == "IDV"
    sign_in(client, "idv2", "LineLift!Secure2026")
    assert client.delete("/api/admin/users/admin", headers=admin, json={"current_password": "admin123"}).status_code == 409
    assert client.delete("/api/admin/users/idv2", headers=admin, json={"current_password": "admin123"}).status_code == 200
    assert client.post("/api/admin/users", headers=admin, json={"username": "bad", "name": "Bad Role",
                                                                "password": "LineLift!Secure2026", "role": "student"}).status_code == 400


def test_admin_can_create_auditor(client, admin):
    response = client.post(
        "/api/admin/users",
        headers=admin,
        json={
            "username": "auditor1",
            "name": "Test Auditor",
            "password": "LineLift!Secure2026",
            "role": "auditor",
            "current_password": "admin123",
        },
    )

    assert response.status_code == 201, response.json
    assert response.json["user"]["role"] == "auditor"
    assert response.json["user"]["office"] is None

    auditor = sign_in(client, "auditor1", "LineLift!Secure2026")

    assert client.get("/api/admin/report", headers=auditor).status_code == 200
    assert client.post("/api/admin/reset-today", headers=auditor).status_code == 403

def test_admin_can_retrieve_decrypted_contact(client, admin):
    created = client.post(
        "/api/admin/users",
        headers=admin,
        json={
            "username": "contact1",
            "name": "Contact Test",
            "password": "LineLift!Secure2026",
            "role": "staff",
            "office": "REG",
            "contact": "09171234567",
            "current_password": "admin123",
        },
    )
    assert created.status_code == 201, created.json

    response = client.post(
        "/api/admin/users/contact1/contact",
        headers=admin,
        json={"current_password": "admin123"},
    )

    assert response.status_code == 200, response.json
    assert response.json["contact"] == "09171234567"
    assert "contact_encrypted" not in response.json


def test_contact_retrieval_rejects_wrong_password(client, admin):
    response = client.post(
        "/api/admin/users/admin/contact",
        headers=admin,
        json={"current_password": "WrongPassword123!"},
    )

    assert response.status_code == 403
    assert response.json["error"]["code"] == "invalid_password"


def test_student_cannot_retrieve_user_contact(client, student):
    response = client.post(
        "/api/admin/users/admin/contact",
        headers=student,
        json={"current_password": "student123"},
    )

    assert response.status_code == 403


def test_staff_cannot_retrieve_user_contact(client, registrar):
    response = client.post(
        "/api/admin/users/admin/contact",
        headers=registrar,
        json={"current_password": "staff123"},
    )

    assert response.status_code == 403


def test_auditor_cannot_retrieve_user_contact(client, admin):
    created = client.post(
        "/api/admin/users",
        headers=admin,
        json={
            "username": "auditor_contact",
            "name": "Auditor Contact",
            "password": "LineLift!Secure2026",
            "role": "auditor",
            "office": "REG",
            "current_password": "admin123",
        },
    )
    assert created.status_code == 201, created.json

    login = client.post(
        "/api/auth/login",
        json={
            "username": "auditor_contact",
            "password": "LineLift!Secure2026",
        },
    )
    assert login.status_code == 200, login.json

    auditor_headers = {
        "Authorization": f"Bearer {login.json['token']}"
    }

    response = client.post(
        "/api/admin/users/admin/contact",
        headers=auditor_headers,
        json={"current_password": "LineLift!Secure2026"},
    )

    assert response.status_code == 403


def test_removed_account_loses_access_immediately(client, admin):
    client.post("/api/admin/users", headers=admin, json={"username": "temp1", "name": "Temp Staff",
                                                         "password": "LineLift!Secure2026", "role": "staff", "office": "REG", "current_password": "admin123"})
    temp = sign_in(client, "temp1", "LineLift!Secure2026")
    client.delete("/api/admin/users/temp1", headers=admin, json={"current_password": "admin123"})
    assert client.get("/api/offices/REG/queue", headers=temp).status_code == 401


def test_new_accounts_use_bcrypt_hash(client, repo):
    password = "LineLift!Secure2026"

    response = client.post(
        "/api/auth/register",
        json={
            "username": "2498765",
            "name": "Bcrypt Test",
            "password": password,
        },
    )

    assert response.status_code == 201

    stored_user = repo.get_user("2498765")
    stored_hash = stored_user["password_hash"]

    assert stored_hash.startswith(("$2a$", "$2b$", "$2y$"))
    assert bcrypt.checkpw(password.encode("utf-8"), stored_hash.encode("ascii"))


def test_registration_rejects_blocklisted_and_overlong_passwords(client):
    base = {
        "username": "2498766",
        "name": "Password Test",
    }

    blocked = client.post(
        "/api/auth/register",
        json={**base, "password": "administrator"},
    )
    assert blocked.status_code == 400

    too_long = client.post(
        "/api/auth/register",
        json={**base, "password": "A" * 73},
    )
    assert too_long.status_code == 400


def test_admin_rejects_blocklisted_password(client, admin):
    response = client.post(
        "/api/admin/users",
        headers=admin,
        json={
            "username": "weakpass",
            "name": "Weak Password Test",
            "password": "administrator",
            "role": "staff",
            "office": "REG",
            "current_password": "admin123",
        },
    )

    assert response.status_code == 400


def test_legacy_password_hash_upgrades_after_successful_login(client, repo):
    password = "Legacy!Password2026"

    repo.create_user({
        "username": "legacy1",
        "name": "Legacy Account",
        "role": "student",
        "office": None,
        "password_hash": generate_password_hash(password),
    })

    response = client.post(
        "/api/auth/login",
        json={"username": "legacy1", "password": password},
    )

    assert response.status_code == 200

    updated_user = repo.get_user("legacy1")
    updated_hash = updated_user["password_hash"]

    assert updated_hash.startswith(("$2a$", "$2b$", "$2y$"))
    assert bcrypt.checkpw(password.encode("utf-8"), updated_hash.encode("ascii"))


def test_jwt_access_token_expires_after_15_minutes(app):
    from datetime import timedelta

    assert app.config["JWT_ACCESS_TOKEN_EXPIRES"] == timedelta(minutes=15)


def test_expired_jwt_is_rejected(client, student):
    from datetime import timedelta
    from flask_jwt_extended import create_access_token

    with client.application.app_context():
        token = create_access_token(
            identity="2412345",
            expires_delta=timedelta(seconds=-1),
        )

    response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401


def test_admin_can_deactivate_and_reactivate_staff(client, admin):
    created = client.post(
        "/api/admin/users",
        headers=admin,
        json={
            "username": "status1",
            "name": "Status Test",
            "password": "LineLift!Secure2026",
            "role": "staff",
            "office": "REG",
            "current_password": "admin123",
        },
    )
    assert created.status_code == 201
    assert created.json["user"]["is_active"] is True

    deactivated = client.patch(
        "/api/admin/users/status1/status",
        headers=admin,
        json={"is_active": False, "current_password": "admin123"},
    )
    assert deactivated.status_code == 200
    assert deactivated.json["user"]["is_active"] is False

    activated = client.patch(
        "/api/admin/users/status1/status",
        headers=admin,
        json={"is_active": True, "current_password": "admin123"},
    )
    assert activated.status_code == 200
    assert activated.json["user"]["is_active"] is True


def test_deactivated_account_cannot_login(client, admin):
    client.post(
        "/api/admin/users",
        headers=admin,
        json={
            "username": "status2",
            "name": "Inactive Test",
            "password": "LineLift!Secure2026",
            "role": "staff",
            "office": "REG",
            "current_password": "admin123",
        },
    )

    client.patch(
        "/api/admin/users/status2/status",
        headers=admin,
        json={"is_active": False, "current_password": "admin123"},
    )

    response = client.post(
        "/api/auth/login",
        json={
            "username": "status2",
            "password": "LineLift!Secure2026",
        },
    )

    assert response.status_code == 401


def test_deactivated_account_loses_existing_jwt_access(client, admin):
    client.post(
        "/api/admin/users", headers=admin,
        json={
            "username": "status3",
            "name": "JWT Status Test",
            "password": "LineLift!Secure2026",
            "role": "staff",
            "office": "REG",
            "current_password": "admin123",
        },
    )

    staff_token = sign_in(client, "status3", "LineLift!Secure2026")

    deactivated = client.patch(
        "/api/admin/users/status3/status",
        headers=admin,
        json={"is_active": False, "current_password": "admin123"},
    )
    assert deactivated.status_code == 200

    response = client.get("/api/offices/REG/queue", headers=staff_token)
    assert response.status_code == 401


def test_admin_cannot_deactivate_own_account(client, admin):
    response = client.patch(
        "/api/admin/users/admin/status",
        headers=admin,
        json={"is_active": False},
    )

    assert response.status_code == 409


def test_admin_cannot_deactivate_another_admin_without_valid_boolean(client, admin):
    response = client.patch(
        "/api/admin/users/admin/status",
        headers=admin,
        json={"is_active": "false"},
    )

    assert response.status_code == 400


def test_admin_can_deactivate_another_admin(client, admin):
    created = client.post(
        "/api/admin/users",
        headers=admin,
        json={
            "username": "admin2",
            "name": "Second Administrator",
            "password": "LineLift!Secure2026",
            "role": "admin",
            "current_password": "admin123",
        },
    )
    assert created.status_code == 201

    response = client.patch(
        "/api/admin/users/admin2/status",
        headers=admin,
        json={"is_active": False, "current_password": "admin123"},
    )

    assert response.status_code == 200
    assert response.json["user"]["is_active"] is False


def test_inactive_admin_can_be_deleted_if_another_admin_is_active(client, admin):
    created = client.post(
        "/api/admin/users",
        headers=admin,
        json={
            "username": "admin3",
            "name": "Third Administrator",
            "password": "LineLift!Secure2026",
            "role": "admin",
            "current_password": "admin123",
        },
    )
    assert created.status_code == 201

    deactivated = client.patch(
        "/api/admin/users/admin3/status",
        headers=admin,
        json={"is_active": False, "current_password": "admin123"},
    )
    assert deactivated.status_code == 200

    deleted = client.delete("/api/admin/users/admin3", headers=admin, json={"current_password": "admin123"})
    assert deleted.status_code == 200


def test_inactive_admin_cannot_access_admin_routes(client, admin):
    created = client.post(
        "/api/admin/users",
        headers=admin,
        json={
            "username": "inactiveadmin",
            "name": "Inactive Administrator",
            "password": "LineLift!Secure2026",
            "role": "admin",
            "current_password": "admin123",
        },
    )

    assert created.status_code == 201

    inactive_admin = sign_in(client, "inactiveadmin", "LineLift!Secure2026")

    deactivated = client.patch(
        "/api/admin/users/inactiveadmin/status",
        headers=admin,
        json={"is_active": False, "current_password": "admin123"},
    )

    assert deactivated.status_code == 200

    response = client.get("/api/admin/users", headers=inactive_admin)
    assert response.status_code == 401


# ---- encrypted contact tests -------------------------------------------------

def test_student_registration_encrypts_contact(app, client, repo):
    contact = "09123456789"

    response = client.post(
        "/api/auth/register",
        json={
            "username": "2498768",
            "name": "Contact Test Student",
            "password": "LineLift!Secure2026",
            "contact": contact,
        },
    )

    assert response.status_code == 201, response.json

    stored_user = repo.get_user("2498768")
    encrypted = stored_user["contact_encrypted"]

    assert encrypted is not None
    assert encrypted != contact
    assert decrypt_contact(encrypted, app.config["FIELD_KEY"]) == contact

    assert "contact" not in response.json["user"]
    assert "contact_encrypted" not in response.json["user"]


def test_admin_creates_staff_with_encrypted_contact(app, client, repo, admin):
    contact = "09987654321"

    response = client.post(
        "/api/admin/users",
        headers=admin,
        json={
            "username": "contactstaff",
            "name": "Contact Staff",
            "password": "LineLift!Secure2026",
            "role": "staff",
            "office": "REG",
            "contact": contact,
            "current_password": "admin123",
        },
    )

    assert response.status_code == 201, response.json

    stored_user = repo.get_user("contactstaff")
    encrypted = stored_user["contact_encrypted"]

    assert encrypted is not None
    assert encrypted != contact
    assert decrypt_contact(encrypted, app.config["FIELD_KEY"]) == contact

    assert "contact" not in response.json["user"]
    assert "contact_encrypted" not in response.json["user"]
