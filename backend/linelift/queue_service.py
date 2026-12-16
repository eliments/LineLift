"""The queue rules: getting numbers, cancelling, calling, finishing, walk-ins."""
from .calendar_service import closed_reason, next_open_day, today_status
from .errors import (AlreadyActive, ApiError, LimitReached, NoOneServing, NotCancellable, NotFound,
                     QueueEmpty, ServingInProgress)
from .repository import queue_key
from .timeutil import time_label

DOCS = {  # what to bring, shown to the student when they get a number
    "Request TOR": "Valid school ID, request form, clearance",
    "Good Moral Certificate": "Valid school ID, clearance",
    "Certificate of Registration": "Valid school ID",
    "Certificate of Enrollment": "Valid school ID",
    "RLE": "Assessment form, valid school ID",
    "Pay Other Fees": "Valid school ID",
    "ID Validation": "Valid school ID, Certificate of Registration",
}
NEAR = 3   # "almost your turn" alert when this many people or fewer are ahead


def code(ticket):
    return f"{ticket['office']}-{ticket['number']:03d}"


def _iso(value):
    return value.isoformat() if value else None


def ticket_view(t, private=False):
    view = {"id": t["id"], "code": code(t), "office": t["office"], "number": t["number"],
            "service": t["service"], "status": t["status"], "walk_in": t["walk_in"],
            "created_at": _iso(t["created_at"]), "called_at": _iso(t["called_at"]),
            "done_at": _iso(t["done_at"]), "appointment": bool(t.get("appointment_id")),
            "slot_time": time_label(t["slot_start"]) if t.get("slot_start") else None}
    if private:                       # names only go to staff
        view["name"] = t["name"]
    return view


def _office(repo, office_id):
    office = repo.get_office(str(office_id).upper())
    if not office:
        raise ApiError(404, "That office does not exist.", "not_found")
    return office


def _require_open(repo, now):
    reason = closed_reason(repo, now.date())
    if reason:
        nxt = next_open_day(repo, now.date()).strftime("%A, %B %d")
        raise ApiError(409, f"No transactions today ({reason}). Offices are open again on {nxt}.",
                       "closed_day")


def _serving(repo, office_id, day):
    rows = repo.list_tickets(day, office_id, ("serving",))
    return rows[0] if rows else None


def office_view(repo, office, day):
    issued = repo.count_issued(office["id"], day)
    serving = _serving(repo, office["id"], day)
    return {"id": office["id"], "name": office["name"], "services": office["services"],
            "capacity": office["capacity"], "avg_minutes": office["avg_minutes"], "issued": issued,
            "slots_left": max(0, office["capacity"] - issued), "full": issued >= office["capacity"],
            "serving": code(serving) if serving else None,
            "waiting": len(repo.list_tickets(day, office["id"], ("waiting",)))}


def board(repo, now):
    day = now.date().isoformat()
    return {"today": today_status(repo, now.date()),
            "offices": [office_view(repo, o, day) for o in repo.list_offices()]}


def issue_ticket(repo, user, office_id, service, now):
    office = _office(repo, office_id)
    if service not in office["services"]:
        raise ApiError(400, "That service is not offered by this office.", "bad_service")
    _require_open(repo, now)
    try:
        return repo.issue_ticket(office["id"], now.date().isoformat(), user["name"], user["username"],
                                 service, False, now)
    except AlreadyActive:
        raise ApiError(409, "You already have an active number. Cancel it to get a new one.",
                       "already_active")
    except LimitReached:
        raise ApiError(409, f"Daily limit reached for {office['name']}. No more numbers today.",
                       "limit_reached")


def issue_walk_in(repo, office_id, name, service, now):
    """The student decides what they want, so the staff member must say which service."""
    office = _office(repo, office_id)
    if not service:
        raise ApiError(400, "Choose the service the student wants.", "service_required")
    if service not in office["services"]:
        raise ApiError(400, "That service is not offered by this office.", "bad_service")
    _require_open(repo, now)
    try:
        return repo.issue_ticket(office["id"], now.date().isoformat(), name or "Walk-in student",
                                 "walkin", service, True, now)
    except LimitReached:
        raise ApiError(409, f"Daily limit reached for {office['name']}.", "limit_reached")


def my_ticket(repo, user, now):
    """The student's active number with people ahead and the wait estimate, or None."""
    day = now.date().isoformat()
    mine = repo.active_ticket_for(user["username"], day)
    if not mine:
        return None
    office = _office(repo, mine["office"])
    line = sorted(repo.list_tickets(day, office["id"], ("waiting",)), key=queue_key)
    ahead = next((i for i, t in enumerate(line) if t["id"] == mine["id"]), 0)
    serving = _serving(repo, office["id"], day)
    waiting = mine["status"] == "waiting"
    return {**ticket_view(mine), "office_name": office["name"], "ahead": ahead if waiting else 0,
            "estimated_wait_minutes": ahead * office["avg_minutes"] if waiting else 0,
            "near": waiting and ahead <= NEAR, "your_turn": mine["status"] == "serving",
            "now_serving": code(serving) if serving else None,
            "bring": DOCS.get(mine["service"], "Valid school ID")}


def cancel_own(repo, user, ticket_id, now):
    ticket = repo.get_ticket(ticket_id)
    if not ticket or ticket["student_id"] != user["username"]:
        raise ApiError(404, "Number not found.", "not_found")      # same answer: don't reveal others' numbers
    try:
        return repo.cancel_ticket(ticket_id, now)
    except NotFound:
        raise ApiError(404, "Number not found.", "not_found")
    except NotCancellable:
        raise ApiError(409, "This number is already being served or finished.", "not_cancellable")


def call_next(repo, office_id, now):
    office = _office(repo, office_id)
    _require_open(repo, now)
    try:
        return repo.call_next(office["id"], now.date().isoformat(), now)
    except ServingInProgress:
        raise ApiError(409, "Finish the current student first.", "serving_in_progress")
    except QueueEmpty:
        raise ApiError(409, "No one is waiting.", "queue_empty")


def finish(repo, office_id, result, now):
    office = _office(repo, office_id)
    status = {"done": "done", "no_show": "no_show"}.get(result)
    if not status:
        raise ApiError(400, "'result' must be 'done' or 'no_show'.", "bad_request")
    try:
        return repo.finish_current(office["id"], now.date().isoformat(), status, now)
    except NoOneServing:
        raise ApiError(409, "Nobody is being served right now.", "no_one_serving")


def staff_queue(repo, office_id, now):
    office = _office(repo, office_id)
    day = now.date().isoformat()
    serving = _serving(repo, office["id"], day)
    waiting = [{**ticket_view(t, True), "waited_minutes": int((now - t["created_at"]).total_seconds() // 60)}
               for t in sorted(repo.list_tickets(day, office["id"], ("waiting",)), key=queue_key)]
    return {"office": office_view(repo, office, day),
            "serving": ticket_view(serving, True) if serving else None, "waiting": waiting}
