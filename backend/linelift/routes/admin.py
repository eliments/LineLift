
"""Admin routes: capacity, report, accounts, closures, daily reset."""
from flask import Blueprint, current_app, g, jsonify, request

from .. import auth as svc
from ..errors import ApiError, DuplicateUser
from ..rbac import require_permission
from ..reports import daily_report
from ..utils import get_repo, now_local
from ..validation import USERNAME_RE, integer, iso_date, json_body, text
from ..encryption import decrypt_contact

bp = Blueprint("admin", __name__)

def verify_admin_password(data):
    """Require the authenticated administrator's current password."""
    password = text(data, "current_password", 1, 128, strip=False)
    user = get_repo().get_user(g.user["username"])

    if not user or not svc.verify_password(
        user.get("password_hash"),
        password,
    ):
        raise ApiError(
            403,
            "Current password is incorrect.",
            "invalid_password",
        )


@bp.get("/offices")
@require_permission("capacity.set")
def offices():
    return jsonify(offices=get_repo().list_offices())


@bp.patch("/offices/<office_id>")
@require_permission("capacity.set")
def update_office(office_id):
    repo, data, fields = get_repo(), json_body(), {}
    verify_admin_password(data)
    if not repo.get_office(office_id.upper()):
        raise ApiError(404, "That office does not exist.", "not_found")
    if "capacity" in data:
        fields["capacity"] = integer(data, "capacity", 0, 1000)
    if "avg_minutes" in data:
        fields["avg_minutes"] = integer(data, "avg_minutes", 1, 120)
    if "slot_capacity" in data:
        fields["slot_capacity"] = integer(data, "slot_capacity", 1, 100)
    if not fields:
        raise ApiError(400, "Send 'capacity', 'avg_minutes' and/or 'slot_capacity'.", "bad_request")
    return jsonify(office=repo.update_office(office_id.upper(), **fields))


@bp.get("/report")
@require_permission("reports.view")
def report():
    day = iso_date(request.args["date"]) if "date" in request.args else now_local().date()
    return jsonify(daily_report(get_repo(), day.isoformat()))


@bp.post("/reset-today")
@require_permission("data.reset")
def reset_today():
    data = json_body()
    verify_admin_password(data)

    get_repo().clear_tickets(now_local().date().isoformat())
    return jsonify(message="Today's numbers were cleared.")


# ---- accounts ----------------------------------------------------------------
@bp.get("/users")
@require_permission("accounts.manage")
def users():
    return jsonify(users=[svc.user_view(u) for u in get_repo().list_users() if u["role"] != "student"],
                   student_accounts=sum(1 for u in get_repo().list_users() if u["role"] == "student"))

@bp.post("/users/<username>/contact")
@require_permission("user:contact:view")
def get_user_contact(username):
    repo = get_repo()
    target = repo.get_user(username.lower())

    if not target:
        raise ApiError(404, "Account not found.", "not_found")

    data = json_body()
    verify_admin_password(data)

    try:
        contact = decrypt_contact(
            target.get("contact_encrypted"),
            current_app.config.get("FIELD_KEY"),
        )
    except RuntimeError:
        raise ApiError(
            500,
            "Unable to retrieve contact information.",
            "contact_unavailable",
        )

    return jsonify(contact=contact)


@bp.post("/users")
@require_permission("accounts.manage")
def create_user():
    repo, data = get_repo(), json_body()
    verify_admin_password(data)
    username = text(data, "username", 3, 20).lower()
    if not USERNAME_RE.match(username):
        raise ApiError(400, "Username: 3 to 20 letters, numbers, dots, dashes or underscores.", "bad_request")
    role, name = text(data, "role", 1, 10), text(data, "name", 2, 80)
    password = text(data, "password", 1, 128, strip=False)
    svc.validate_new_password(password)

    if role not in ("staff", "admin", "auditor"):
        raise ApiError(
            400,
            "Role must be 'staff', 'admin' or 'auditor'. Students register themselves.",
            "bad_request",
        )

    office = None
    if role == "staff":
        office = text(data, "office", 1, 10).upper()
        if not repo.get_office(office):
            raise ApiError(400, "Staff accounts need an existing office.", "bad_request")

    contact = data.get("contact")
    if contact is not None:
        contact = text(data, "contact", 7, 100)

    try:
        user = svc.new_user(
            username,
            name,
            role,
            office,
            password,
            contact=contact,
            field_key=current_app.config.get("FIELD_KEY"),
        )
        repo.create_user(user)
    except DuplicateUser:
        raise ApiError(409, "That username is taken.", "duplicate_user")

    return jsonify(user=svc.user_view(user)), 201


@bp.patch("/users/<username>/status")
@require_permission("accounts.manage")
def update_user_status(username):
    repo = get_repo()
    username = username.lower()

    target = repo.get_user(username)

    if not target:
        raise ApiError(404, "Account not found.", "not_found")

    data = json_body()

    if type(data.get("is_active")) is not bool:
        raise ApiError(
            400,
            "'is_active' must be true or false.",
            "bad_request",
        )

    is_active = data["is_active"]

    if not is_active:
        if username == g.user["username"]:
            raise ApiError(
                409,
                "You can't deactivate your own account.",
                "conflict",
            )

        if target["role"] == "admin" and target.get("is_active", True):
            active_admins = sum(
                1
                for user in repo.list_users()
                if user["role"] == "admin"
                and user.get("is_active", True)
            )

            if active_admins <= 1:
                raise ApiError(
                    409,
                    "You can't remove the last active administrator.",
                    "conflict",
                )

    verify_admin_password(data)

    if not repo.set_user_active(username, is_active):
        raise ApiError(404, "Account not found.", "not_found")

    return jsonify(
        user=svc.user_view(repo.get_user(username)),
        message="Account activated." if is_active else "Account deactivated.",
    )


@bp.delete("/users/<username>")
@require_permission("accounts.manage")
def delete_user(username):
    repo = get_repo()
    username = username.lower()
    target = repo.get_user(username)

    if not target:
        raise ApiError(404, "Account not found.", "not_found")

    if username == g.user["username"]:
        raise ApiError(
            409,
            "You can't remove your own account.",
            "conflict",
        )

    if target["role"] == "admin" and target.get("is_active", True):
        active_admins = sum(
            1
            for user in repo.list_users()
            if user["role"] == "admin"
            and user.get("is_active", True)
        )

        if active_admins <= 1:
            raise ApiError(
                409,
                "You can't remove the last active administrator.",
                "conflict",
            )

    data = json_body()
    verify_admin_password(data)

    repo.delete_user(username)

    return jsonify(message="Account removed.")


# ---- closed days ---------------------------------------------------------------
@bp.post("/closures")
@require_permission("calendar.manage")
def add_closure():
    data = json_body()
    day, name = iso_date(data.get("date")), text(data, "name", 2, 80)
    verify_admin_password(data)
    if not get_repo().add_closure(day.isoformat(), name):
        raise ApiError(409, "That date is already marked closed.", "duplicate")
    return jsonify(closures=get_repo().list_closures()), 201


@bp.delete("/closures/<date_iso>")
@require_permission("calendar.manage")
def remove_closure(date_iso):
    data = json_body()
    day = iso_date(date_iso)
    verify_admin_password(data)

    if not get_repo().remove_closure(day.isoformat()):
        raise ApiError(404, "That date is not in the closure list.", "not_found")
    return jsonify(closures=get_repo().list_closures())
