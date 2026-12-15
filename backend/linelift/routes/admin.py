"""Admin routes: capacity, report, accounts, closures, daily reset."""
from flask import Blueprint, g, jsonify, request

from .. import auth as svc
from ..errors import ApiError, DuplicateUser
from ..rbac import require_permission
from ..reports import daily_report
from ..utils import get_repo, now_local
from ..validation import USERNAME_RE, integer, iso_date, json_body, text

bp = Blueprint("admin", __name__)


@bp.get("/offices")
@require_permission("capacity.set")
def offices():
    return jsonify(offices=get_repo().list_offices())


@bp.patch("/offices/<office_id>")
@require_permission("capacity.set")
def update_office(office_id):
    repo, data, fields = get_repo(), json_body(), {}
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
    get_repo().clear_tickets(now_local().date().isoformat())
    return jsonify(message="Today's numbers were cleared.")


# ---- accounts ----------------------------------------------------------------
@bp.get("/users")
@require_permission("accounts.manage")
def users():
    return jsonify(users=[svc.user_view(u) for u in get_repo().list_users() if u["role"] != "student"],
                   student_accounts=sum(1 for u in get_repo().list_users() if u["role"] == "student"))


@bp.post("/users")
@require_permission("accounts.manage")
def create_user():
    repo, data = get_repo(), json_body()
    username = text(data, "username", 3, 20).lower()
    if not USERNAME_RE.match(username):
        raise ApiError(400, "Username: 3 to 20 letters, numbers, dots, dashes or underscores.", "bad_request")
    role, name = text(data, "role", 1, 10), text(data, "name", 2, 80)
    password = text(data, "password", 6, 128, strip=False)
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
    try:
        user = svc.new_user(username, name, role, office, password)
        repo.create_user(user)
    except DuplicateUser:
        raise ApiError(409, "That username is taken.", "duplicate_user")
    return jsonify(user=svc.user_view(user)), 201


@bp.delete("/users/<username>")
@require_permission("accounts.manage")
def delete_user(username):
    repo, username = get_repo(), username.lower()
    target = repo.get_user(username)
    if not target:
        raise ApiError(404, "Account not found.", "not_found")
    if username == g.user["username"]:
        raise ApiError(409, "You can't remove your own account.", "conflict")
    if target["role"] == "admin" and sum(1 for u in repo.list_users() if u["role"] == "admin") <= 1:
        raise ApiError(409, "You can't remove the last administrator.", "conflict")
    repo.delete_user(username)
    return jsonify(message="Account removed.")


# ---- closed days ---------------------------------------------------------------
@bp.post("/closures")
@require_permission("calendar.manage")
def add_closure():
    data = json_body()
    day, name = iso_date(data.get("date")), text(data, "name", 2, 80)
    if not get_repo().add_closure(day.isoformat(), name):
        raise ApiError(409, "That date is already marked closed.", "duplicate")
    return jsonify(closures=get_repo().list_closures()), 201


@bp.delete("/closures/<date_iso>")
@require_permission("calendar.manage")
def remove_closure(date_iso):
    if not get_repo().remove_closure(iso_date(date_iso).isoformat()):
        raise ApiError(404, "That date is not in the closure list.", "not_found")
    return jsonify(closures=get_repo().list_closures())
