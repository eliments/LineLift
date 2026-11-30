"""Small input checks used by the routes."""
import re
from datetime import date

from flask import request

from .errors import ApiError

STUDENT_ID_RE = re.compile(r"^(?=.*\d)[a-z0-9]{7,}$")   # 7+ letters/numbers, at least one digit
USERNAME_RE = re.compile(r"^[a-z0-9._-]{3,20}$")        # staff/admin usernames


def json_body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError(400, "Send a JSON object in the request body.", "bad_request")
    return data


def text(data, key, min_len=1, max_len=100, strip=True):
    value = data.get(key)
    if not isinstance(value, str):
        raise ApiError(400, f"'{key}' is required.", "bad_request")
    if strip:
        value = value.strip()
    if not min_len <= len(value) <= max_len:
        raise ApiError(400, f"'{key}' must be {min_len} to {max_len} characters.", "bad_request")
    return value


def integer(data, key, lo, hi):
    value = data.get(key)
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ApiError(400, f"'{key}' must be a whole number from {lo} to {hi}.", "bad_request")
    return value


def iso_date(value, field="date"):
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        raise ApiError(400, f"'{field}' must look like 2026-12-25.", "bad_request")
