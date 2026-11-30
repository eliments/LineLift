"""Open routes: anyone may call these (the live board is public, like the dashboard)."""
from datetime import date

from flask import Blueprint, jsonify, request

from .. import calendar_service, queue_service
from ..errors import ApiError
from ..rbac import permission_matrix
from ..utils import get_repo, now_local

bp = Blueprint("public", __name__)


@bp.get("/health")
def health():
    return jsonify(status="ok", time=now_local().isoformat())


@bp.get("/board")
def board():
    return jsonify(queue_service.board(get_repo(), now_local()))


@bp.get("/calendar")
def calendar():
    today = now_local().date()
    try:
        year, month = int(request.args.get("year", today.year)), int(request.args.get("month", today.month))
        date(year, month, 1)
    except ValueError:
        raise ApiError(400, "Use ?year=2026&month=11.", "bad_request")
    return jsonify(calendar_service.month_view(get_repo(), year, month))


@bp.get("/permissions")
def permissions():
    return jsonify(permissions=permission_matrix())
