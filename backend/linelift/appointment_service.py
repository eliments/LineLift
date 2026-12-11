"""Appointments: students pick a day and a time, check in when it is time, and get served first."""
from datetime import datetime, timedelta

from . import queue_service
from .calendar_service import closed_reason
from .errors import (AlreadyActive, AlreadyBooked, ApiError, NotBookable, NotCancellable, NotFound, SlotFull)
from .timeutil import time_label


def _hm(text):
    hour, minute = text.split(":")
    return int(hour), int(minute)


def make_slots(day, rules, tz):
    """All bookable (start, end) times of one day. Times touching the lunch break are left out."""
    def at(text):
        h, m = _hm(text)
        return datetime(day.year, day.month, day.day, h, m, tzinfo=tz)
    step, closing = timedelta(minutes=rules["minutes"]), at(rules["close"])
    lunch_start, lunch_end = at(rules["lunch"][0]), at(rules["lunch"][1])
    slots, start = [], at(rules["open"])
    while start + step <= closing:
        if not (start < lunch_end and start + step > lunch_start):
            slots.append((start, start + step))
        start += step
    return slots


def bookable_days(repo, today, rules):
    """Open days from today up to the booking limit."""
    days = []
    for i in range(rules["days_ahead"] + 1):
        d = today + timedelta(days=i)
        if not closed_reason(repo, d):
            days.append({"date": d.isoformat(), "label": d.strftime("%a, %b %d").replace(" 0", " ")})
    return days


def _check_day(repo, day, now, rules):
    today = now.date()
    if day < today:
        raise ApiError(400, "That date has already passed.", "bad_date")
    if day > today + timedelta(days=rules["days_ahead"]):
        raise ApiError(400, f"You can book up to {rules['days_ahead']} days ahead.", "too_far")
    reason = closed_reason(repo, day)
    if reason:
        raise ApiError(409, f"Offices are closed on that day ({reason}). Pick another day.", "closed_day")


def _office(repo, office_id):
    office = repo.get_office(str(office_id).upper())
    if not office:
        raise ApiError(404, "That office does not exist.", "not_found")
    return office


def slots_for(repo, office_id, day, now, rules):
    office = _office(repo, office_id)
    _check_day(repo, day, now, rules)
    booked = {}
    for a in repo.list_appointments(day=day.isoformat(), office_id=office["id"]):
        if a["status"] in ("booked", "checked_in"):
            booked[a["start"]] = booked.get(a["start"], 0) + 1
    out = []
    for start, end in make_slots(day, rules, now.tzinfo):
        left = max(0, office["slot_capacity"] - booked.get(start, 0))
        out.append({"time": start.strftime("%H:%M"), "label": time_label(start), "start": start.isoformat(),
                    "booked": booked.get(start, 0), "left": left, "bookable": start > now and left > 0})
    return {"office": office["id"], "date": day.isoformat(), "slot_minutes": rules["minutes"],
            "capacity": office["slot_capacity"], "slots": out}


def view(repo, a, now, rules, private=False):
    """An appointment as the outside world sees it, with a status that also knows about time."""
    status = a["status"]
    if status == "booked":
        if closed_reason(repo, a["start"].date()):
            status = "closed"
        elif now > a["end"]:
            status = "missed"
    early = timedelta(minutes=rules["early"])
    out = {"id": a["id"], "office": a["office"], "service": a["service"], "date": a["day"],
           "time": time_label(a["start"]), "start": a["start"].isoformat(), "end": a["end"].isoformat(),
           "status": status, "can_cancel": status == "booked" and now < a["start"],
           "can_check_in": status == "booked" and a["start"] - early <= now <= a["end"],
           "check_in_opens": time_label(a["start"] - early)}
    if a.get("ticket_id"):
        ticket = repo.get_ticket(a["ticket_id"])
        out["ticket_code"] = queue_service.code(ticket) if ticket else None
    if private:
        out["name"] = a["name"]
    return out


def book(repo, user, office_id, day, hhmm, service, now, rules):
    office = _office(repo, office_id)
    if service not in office["services"]:
        raise ApiError(400, "That service is not offered by this office.", "bad_service")
    _check_day(repo, day, now, rules)
    slot = next(((s, e) for s, e in make_slots(day, rules, now.tzinfo) if s.strftime("%H:%M") == hhmm), None)
    if not slot:
        raise ApiError(400, "That is not a bookable time.", "bad_slot")
    if slot[0] <= now:
        raise ApiError(409, "That time has already started. Pick a later time.", "slot_passed")
    try:
        a = repo.book_appointment(office["id"], slot[0], slot[1], user["name"], user["username"], service,
                                  office["slot_capacity"], now)
    except SlotFull:
        raise ApiError(409, "That time is full. Please pick another.", "slot_full")
    except AlreadyBooked:
        raise ApiError(409, f"You already have an upcoming appointment with {office['name']}. "
                            "Cancel it first to book a new one.", "already_booked")
    return view(repo, a, now, rules)


def my_appointments(repo, user, now, rules):
    rows = repo.list_appointments(student_id=user["username"], from_day=now.date().isoformat())
    return [{**view(repo, a, now, rules), "office_name": (repo.get_office(a["office"]) or {}).get("name", a["office"])}
            for a in rows if a["status"] != "cancelled"]


def _own(repo, user, appointment_id):
    a = repo.get_appointment(appointment_id)
    if not a or a["student_id"] != user["username"]:
        raise ApiError(404, "Appointment not found.", "not_found")     # same answer: don't reveal others' bookings
    return a


def cancel(repo, user, appointment_id, now, rules):
    a = _own(repo, user, appointment_id)
    if now >= a["start"]:
        raise ApiError(409, "This appointment has already started, so it can't be cancelled.", "not_cancellable")
    try:
        return view(repo, repo.cancel_appointment(a["id"], now), now, rules)
    except (NotFound, NotCancellable):
        raise ApiError(409, "This appointment can't be cancelled any more.", "not_cancellable")


def check_in(repo, user, appointment_id, now, rules):
    a = _own(repo, user, appointment_id)
    v = view(repo, a, now, rules)
    messages = {"checked_in": "You already checked in for this appointment.",
                "missed": "This time has ended, so you can no longer check in. Please book a new appointment.",
                "closed": "Offices are closed on that day. Please book a new appointment.",
                "cancelled": "This appointment was cancelled."}
    if v["status"] in messages:
        raise ApiError(409, messages[v["status"]], "cannot_check_in")
    if not v["can_check_in"]:
        raise ApiError(409, f"Check-in opens at {v['check_in_opens']}.", "too_early")
    try:
        appt, ticket = repo.check_in(a["id"], now)
    except AlreadyActive:
        raise ApiError(409, "You already have an active number. Finish or cancel it first.", "already_active")
    except (NotFound, NotBookable):
        raise ApiError(409, "This appointment can't be checked in.", "cannot_check_in")
    return view(repo, appt, now, rules), queue_service.ticket_view(ticket)


def staff_list(repo, office_id, day, now, rules):
    office = _office(repo, office_id)
    return [view(repo, a, now, rules, private=True)
            for a in repo.list_appointments(day=day.isoformat(), office_id=office["id"]) if a["status"] != "cancelled"]
