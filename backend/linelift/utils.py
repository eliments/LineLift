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


def booking_rules():
    c = current_app.config
    return {"open": c["APPT_OPEN"], "close": c["APPT_CLOSE"], "lunch": c["APPT_LUNCH"],
            "minutes": c["APPT_SLOT_MINUTES"], "days_ahead": c["APPT_DAYS_AHEAD"], "early": c["APPT_CHECKIN_EARLY"]}
