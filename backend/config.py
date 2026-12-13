"""Settings. Override with environment variables; never commit real secrets."""
import os
import secrets
from datetime import timedelta


class Config:
    # Signs the login tokens. Set LINELIFT_SECRET in production. Without it a random
    # key is made on every start, so everyone is logged out whenever the server restarts.
    SECRET_KEY = os.environ.get("LINELIFT_SECRET") or secrets.token_hex(32)
    JWT_SECRET_KEY = SECRET_KEY
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=8)

    TIMEZONE = "Asia/Manila"                 # "today" and closed days follow campus time
    MAX_CONTENT_LENGTH = 64 * 1024           # reject huge request bodies

    # Demo accounts (admin / registrar / cashier / idvalidation / 2412345).
    # Turn off in production: LINELIFT_SEED_DEMO=0
    SEED_DEMO = os.environ.get("LINELIFT_SEED_DEMO", "1") == "1"

    # Which front-end addresses may call the API from a browser.
    CORS_ORIGINS = os.environ.get(
        "LINELIFT_CORS_ORIGINS",
        "http://localhost:8000,http://127.0.0.1:8000,http://localhost:5500,http://127.0.0.1:5500",
    ).split(",")

    # Appointment booking rules (campus time). Slots touching the lunch break are not offered.
    APPT_OPEN, APPT_CLOSE = "08:00", "17:00"
    APPT_LUNCH = ("12:00", "13:00")
    APPT_SLOT_MINUTES = 30          # length of one bookable time
    APPT_DAYS_AHEAD = 14            # how far ahead students may book
    APPT_CHECKIN_EARLY = 15         # minutes before the time that check-in opens

    # Login protection: this many wrong passwords in a row lock that username + IP for this many seconds.
    LOGIN_MAX_FAILURES = 5
    LOGIN_LOCK_SECONDS = 30

    # Which data store to use: "sqlite" (a real database file, the default) or "memory" (RAM only, lost on restart).
    # Another database (MySQL, PostgreSQL, ...) can be added in build_repository() in linelift/__init__.py.
    REPOSITORY = os.environ.get("LINELIFT_REPOSITORY", "sqlite")
    # Where the SQLite file is kept (a path, or ":memory:" for a throw-away database).
    DATABASE_PATH = os.environ.get("LINELIFT_DB") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "linelift.db")
