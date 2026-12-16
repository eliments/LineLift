"""Role-based access control. Same matrix as the front end, but enforced on the server."""
from functools import wraps

from flask import g
from flask_jwt_extended import get_jwt_identity, jwt_required

from .errors import ApiError
from .utils import get_repo


PERMISSIONS = {
    "student": {
        "queue.view",
        "ticket.create",
        "ticket.cancel.own",
        "appointment.book",
    },
    "staff": {
        "queue.view",
        "queue.call",
        "queue.complete",
        "walkin.issue",
        "reports.view",
    },
    "admin": {
        "capacity.set",
        "reports.view",
        "accounts.manage",
        "data.reset",
        "calendar.manage",
        "queue.view",
        "user:contact:view",
    },
    "auditor": {
        "queue.view",
        "reports.view",
    },
}

PERMISSION_LABELS = {
    "queue.view": "View the queue and booking information",
    "ticket.create": "Get a queue number",
    "ticket.cancel.own": "Cancel own queue number",
    "appointment.book": "Book, cancel and check in to own appointments",
    "queue.call": "Call next student (own office only)",
    "queue.complete": "Complete queue ticket (own office only)",
    "walkin.issue": "Issue walk-in number (own office only)",
    "capacity.set": "Manage office capacity",
    "reports.view": "View reports",
    "accounts.manage": "Manage staff and admin accounts",
    "data.reset": "Clear today's numbers",
    "calendar.manage": "Manage holidays and closures",
    "user:contact:view": "View unmasked user contact information",
}


def has_permission(role, permission):
    return permission in PERMISSIONS.get(role, ())


def permission_matrix():
    return [
        {
            "permission": permission,
            "label": label,
            "roles": [
                role
                for role in ("student", "staff", "admin", "auditor")
                if has_permission(role, permission)
            ],
        }
        for permission, label in PERMISSION_LABELS.items()
    ]


def current_user():
    """Return the account only if it still exists and is active."""
    user = get_repo().get_user(get_jwt_identity())

    if user is None or not user.get("is_active", True):
        return None

    return user


def require_permission(permission, scope_office=False):
    """Protect a route. The caller must be logged in and their role must hold `permission`.
    With scope_office=True, staff may only act on their own office (route needs <office_id>)."""
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = current_user()
            if user is None:
                raise ApiError(401, "This account no longer exists. Please sign in again.", "unauthorized")
            if not has_permission(user["role"], permission):
                raise ApiError(403, "Your role isn't allowed to do that.", "forbidden")
            if scope_office and user["role"] == "staff":
                if str(kwargs.get("office_id", "")).upper() != user.get("office"):
                    raise ApiError(403, "You can only manage your own office.", "forbidden")
            g.user = user
            return fn(*args, **kwargs)
        return jwt_required()(wrapper)
    return decorator
