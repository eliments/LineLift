from datetime import datetime
from zoneinfo import ZoneInfo

from flask import current_app


def get_repo():
    return current_app.extensions["linelift"]["repo"]


def now_local():
    """Current campus time. Tests can set app.config["CLOCK"] to a function returning a datetime."""
    tz = ZoneInfo(current_app.config["TIMEZONE"])
    clock = current_app.config.get("CLOCK")
    now = clock() if clock else datetime.now(tz)
    return now.replace(tzinfo=tz) if now.tzinfo is None else now.astimezone(tz)
