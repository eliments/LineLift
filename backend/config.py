
"""Settings. Override with environment variables; never commit real secrets."""
import os
import secrets
from datetime import timedelta


class Config:
    # Signs the login tokens.
    # Set LINELIFT_SECRET in production.
    SECRET_KEY = os.environ.get("LINELIFT_SECRET") or secrets.token_hex(32)

    # JWT authentication settings.
    JWT_SECRET_KEY = SECRET_KEY
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=15)

    # Encryption key for confidential user information.
    # This must be a persistent Fernet key stored securely in the environment.
    FIELD_KEY = os.environ.get("FIELD_KEY")

    TIMEZONE = "Asia/Manila"
    MAX_CONTENT_LENGTH = 64 * 1024

    # Demo accounts.
    # Turn off in production: LINELIFT_SEED_DEMO=0
    SEED_DEMO = os.environ.get("LINELIFT_SEED_DEMO", "1") == "1"

    # Browser API access.
    CORS_ORIGINS = os.environ.get(
        "LINELIFT_CORS_ORIGINS",
        "http://localhost:8000,http://127.0.0.1:8000,http://localhost:5500,http://127.0.0.1:5500",
    ).split(",")

    # Appointment booking rules.
    APPT_OPEN, APPT_CLOSE = "08:00", "17:00"
    APPT_LUNCH = ("12:00", "13:00")
    APPT_SLOT_MINUTES = 30
    APPT_DAYS_AHEAD = 14
    APPT_CHECKIN_EARLY = 15

    # Login protection.
    LOGIN_MAX_FAILURES = 5
    LOGIN_LOCK_SECONDS = 60

    # Database settings.
    REPOSITORY = os.environ.get("LINELIFT_REPOSITORY", "sqlite")
    DATABASE_PATH = os.environ.get("LINELIFT_DB") or os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "linelift.db",
    )
