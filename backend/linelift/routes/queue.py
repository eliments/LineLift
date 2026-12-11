"""Student and staff queue routes."""
from flask import Blueprint, g, jsonify, request

from .. import queue_service as q
from ..rbac import require_permission
from ..utils import get_repo, now_local
from ..validation import json_body, text

bp = Blueprint("queue", __name__)


# ---- students --------------------------------------------------------------
@bp.post("/tickets")
@require_permission("ticket.create")
def get_number():
    data = json_body()
    ticket = q.issue_ticket(get_repo(), g.user, text(data, "office", 1, 10), text(data, "service", 1, 80), now_local())
    return jsonify(ticket=q.ticket_view(ticket)), 201


@bp.get("/tickets/mine")
@require_permission("queue.view")
def my_number():
    return jsonify(ticket=q.my_ticket(get_repo(), g.user, now_local()))


@bp.delete("/tickets/<ticket_id>")
@require_permission("ticket.cancel.own")
def cancel_number(ticket_id):
    return jsonify(ticket=q.ticket_view(q.cancel_own(get_repo(), g.user, ticket_id, now_local())))


# ---- staff (only their own office) -----------------------------------------
@bp.get("/offices/<office_id>/queue")
@require_permission("queue.call", scope_office=True)
def office_queue(office_id):
    return jsonify(q.staff_queue(get_repo(), office_id, now_local()))


@bp.post("/offices/<office_id>/call-next")
@require_permission("queue.call", scope_office=True)
def call_next(office_id):
    return jsonify(ticket=q.ticket_view(q.call_next(get_repo(), office_id, now_local()), True))


@bp.post("/offices/<office_id>/complete")
@require_permission("queue.complete", scope_office=True)
def complete(office_id):
    result = text(json_body(), "result", 1, 20)
    return jsonify(ticket=q.ticket_view(q.finish(get_repo(), office_id, result, now_local()), True))


@bp.post("/offices/<office_id>/walk-in")
@require_permission("walkin.issue", scope_office=True)
def walk_in(office_id):
    data = request.get_json(silent=True)           # the body is optional for walk-ins
    data = data if isinstance(data, dict) else {}
    name = data["name"].strip()[:80] if isinstance(data.get("name"), str) else None
    service = data["service"] if isinstance(data.get("service"), str) else None
    ticket = q.issue_walk_in(get_repo(), office_id, name or None, service.strip() if service else None, now_local())
    return jsonify(ticket=q.ticket_view(ticket, True)), 201
