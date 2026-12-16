"""Appointment routes: pick a day and time, book, cancel, check in. Staff see their office's bookings."""
from flask import Blueprint, g, jsonify, request

from .. import appointment_service as svc
from ..rbac import require_permission
from ..utils import booking_rules, get_repo, now_local
from ..validation import iso_date, json_body, text

bp = Blueprint("appointments", __name__)


def _day_arg(now):
    return iso_date(request.args["date"]) if "date" in request.args else now.date()


@bp.get("/booking/days")
@require_permission("queue.view")
def days():
    now = now_local()
    return jsonify(days=svc.bookable_days(get_repo(), now.date(), booking_rules()))


@bp.get("/offices/<office_id>/slots")
@require_permission("queue.view")
def slots(office_id):
    now = now_local()
    return jsonify(svc.slots_for(get_repo(), office_id, _day_arg(now), now, booking_rules()))


@bp.post("/appointments")
@require_permission("appointment.book")
def book():
    data, now = json_body(), now_local()
    appt = svc.book(get_repo(), g.user, text(data, "office", 1, 10), iso_date(data.get("date")),
                    text(data, "time", 4, 5), text(data, "service", 1, 80), now, booking_rules())
    return jsonify(appointment=appt), 201


@bp.get("/appointments/mine")
@require_permission("appointment.book")
def mine():
    return jsonify(appointments=svc.my_appointments(get_repo(), g.user, now_local(), booking_rules()))


@bp.delete("/appointments/<appointment_id>")
@require_permission("appointment.book")
def cancel(appointment_id):
    return jsonify(appointment=svc.cancel(get_repo(), g.user, appointment_id, now_local(), booking_rules()))


@bp.post("/appointments/<appointment_id>/check-in")
@require_permission("appointment.book")
def check_in(appointment_id):
    appt, ticket = svc.check_in(get_repo(), g.user, appointment_id, now_local(), booking_rules())
    return jsonify(appointment=appt, ticket=ticket)


@bp.get("/offices/<office_id>/appointments")
@require_permission("queue.call", scope_office=True)
def office_appointments(office_id):
    now = now_local()
    return jsonify(appointments=svc.staff_list(get_repo(), office_id, _day_arg(now), now, booking_rules()))
