
"""Accounts: registration, login, password security and tokens."""
import time
from pathlib import Path

import bcrypt
from flask_jwt_extended import create_access_token
from werkzeug.security import check_password_hash

from .errors import ApiError, DuplicateUser
from .encryption import encrypt_contact
from .validation import STUDENT_ID_RE, text

PASSWORD_MIN_LENGTH = 12
PASSWORD_MAX_BYTES = 72
BCRYPT_ROUNDS = 12

BLOCKLIST_PATH = (
    Path(__file__).resolve().parents[2]
    / "src"
    / "data"
    / "blocklist.txt"
)

if not BLOCKLIST_PATH.is_file():
    raise RuntimeError(f"Password blocklist not found: {BLOCKLIST_PATH}")

BLOCKLIST = {
    line.strip().casefold()
    for line in BLOCKLIST_PATH.read_text(encoding="utf-8").splitlines()
    if line.strip()
}

_BCRYPT_PREFIXES = ("$2a$", "$2b$", "$2y$")

# A bcrypt dummy hash helps keep unknown-user login checks comparable.
_DUMMY_HASH = bcrypt.hashpw(
    b"not-a-real-password",
    bcrypt.gensalt(rounds=BCRYPT_ROUNDS),
)


DEMO_ACCOUNTS = [
    # username, name, role, office, password
    ("admin", "System Admin", "admin", None, "admin123"),
    ("registrar", "Registrar Staff", "staff", "REG", "staff123"),
    ("cashier", "Cashier Staff", "staff", "CSH", "staff123"),
    ("idvalidation", "ID Validation Staff", "staff", "IDV", "staff123"),
    ("2412345", "Demo Student", "student", None, "student123"),
]


def validate_new_password(password):
    """Enforce the password policy for newly created accounts."""
    if not isinstance(password, str):
        raise ApiError(400, "Password must be text.", "bad_password")

    if len(password) < PASSWORD_MIN_LENGTH:
        raise ApiError(
            400,
            f"Password must contain at least {PASSWORD_MIN_LENGTH} characters.",
            "weak_password",
        )

    try:
        encoded = password.encode("utf-8")
    except UnicodeEncodeError:
        raise ApiError(400, "Password contains invalid characters.", "bad_password")

    if len(encoded) > PASSWORD_MAX_BYTES:
        raise ApiError(
            400,
            f"Password must not exceed {PASSWORD_MAX_BYTES} UTF-8 bytes.",
            "weak_password",
        )

    if password.casefold() in BLOCKLIST:
        raise ApiError(
            400,
            "That password is too common. Please choose another password.",
            "weak_password",
        )


def hash_password(password):
    """Return a bcrypt password hash using the configured work factor."""
    encoded = password.encode("utf-8")
    return bcrypt.hashpw(
        encoded,
        bcrypt.gensalt(rounds=BCRYPT_ROUNDS),
    ).decode("ascii")


def verify_password(stored_hash, password):
    """Verify bcrypt hashes and older Werkzeug hashes during migration."""
    if not isinstance(stored_hash, str) or not isinstance(password, str):
        return False

    try:
        encoded = password.encode("utf-8")

        if stored_hash.startswith(_BCRYPT_PREFIXES):
            if len(encoded) > PASSWORD_MAX_BYTES:
                return False

            return bcrypt.checkpw(encoded, stored_hash.encode("ascii"))

        # Backward compatibility for accounts created with Werkzeug.
        return check_password_hash(stored_hash, password)

    except (ValueError, TypeError, UnicodeEncodeError):
        return False


def user_view(user):
    """What the outside world may see of an account."""
    return {
        "username": user["username"],
        "name": user["name"],
        "role": user["role"],
        "office": user.get("office"),
        "is_active": bool(user.get("is_active", True)),
    }


def new_user(
    username,
    name,
    role,
    office,
    password,
    contact=None,
    field_key=None,
):
    """Create an account with a bcrypt password hash and encrypted contact."""
    return {
        "username": username,
        "name": name,
        "role": role,
        "office": office,
        "password_hash": hash_password(password),
        "is_active": True,
        "contact_encrypted": encrypt_contact(contact, field_key),
    }


def seed_demo_users(repo):
    """Create development accounts if they do not already exist."""
    for username, name, role, office, password in DEMO_ACCOUNTS:
        try:
            repo.create_user(
                new_user(username, name, role, office, password)
            )
        except DuplicateUser:
            pass


def register_student(repo, data, field_key=None):
    """Self-registration. The role is ALWAYS student."""
    username = text(data, "username", 1, 40).lower()
    name = text(data, "name", 2, 80)
    password = text(data, "password", 1, 128, strip=False)

    validate_new_password(password)

    if not STUDENT_ID_RE.match(username):
        raise ApiError(
            400,
            "Student ID must be 7 or more letters or numbers and include a number, "
            "like 2412345.",
            "bad_student_id",
        )

    contact = data.get("contact")
    if contact is not None:
        contact = text(data, "contact", 7, 100)

    try:
        user = new_user(
            username,
            name,
            "student",
            None,
            password,
            contact=contact,
            field_key=field_key,
        )
        repo.create_user(user)
    except DuplicateUser:
        raise ApiError(
            409,
            "That ID is already registered. Sign in instead.",
            "duplicate_user",
        )

    return user



class LoginThrottle:
    """Blocks repeated incorrect password attempts with escalating lockouts."""

    def __init__(self, max_failures=5, lock_seconds=60, window=300, clock=time.monotonic):
        self.max_failures = max_failures
        self.lock_seconds = lock_seconds
        self.window = window
        self.clock = clock
        self._fails = {}
        self._locked_until = {}
        self._lockout_level = {}

    def _remaining(self, key):
        until = self._locked_until.get(key)

        if until is None:
            return 0

        left = until - self.clock()

        if left <= 0:
            self._locked_until.pop(key, None)
            self._fails.pop(key, None)
            return 0

        return int(left) + (left > int(left))

    def _locked_error(self, seconds):
        word = "second" if seconds == 1 else "seconds"

        return ApiError(
            429,
            f"Too many wrong attempts. Please wait {seconds} {word} before trying again.",
            "too_many_attempts",
            retry_after=seconds,
        )

    def check(self, key):
        seconds = self._remaining(key)

        if seconds:
            raise self._locked_error(seconds)

    def fail(self, key):
        now = self.clock()
        recent = [
            timestamp
            for timestamp in self._fails.get(key, [])
            if now - timestamp < self.window
        ]
        recent.append(now)
        self._fails[key] = recent

        if len(recent) >= self.max_failures:
            level = self._lockout_level.get(key, 0) + 1
            self._lockout_level[key] = level

            duration = self.lock_seconds * level
            self._locked_until[key] = now + duration
            self._fails.pop(key, None)
            return duration

        return 0

    def reset(self, key):
        self._fails.pop(key, None)
        self._locked_until.pop(key, None)
        self._lockout_level.pop(key, None)


def authenticate(repo, throttle, username, password, ip):
    key = f"{username}|{ip}"
    throttle.check(key)

    user = repo.get_user(username)
    stored_hash = user["password_hash"] if user else _DUMMY_HASH.decode("ascii")

    ok = verify_password(stored_hash, password)

    if not (user and ok and user.get("is_active", True)):
        locked_for = throttle.fail(key)

        if locked_for:
            raise ApiError(
                401,
                "Wrong username or password. Too many wrong attempts: "
                f"please wait {locked_for} seconds before trying again.",
                "bad_credentials",
                retry_after=locked_for,
            )

        raise ApiError(
            401,
            "Wrong username or password.",
            "bad_credentials",
        )

    throttle.reset(key)

    # Upgrade a legacy Werkzeug hash after a successful login.
    if not stored_hash.startswith(_BCRYPT_PREFIXES):
        try:
            password_bytes = password.encode("utf-8")
        except UnicodeEncodeError:
            password_bytes = b""

        if 0 < len(password_bytes) <= PASSWORD_MAX_BYTES:
            upgraded_hash = hash_password(password)

            if repo.update_password_hash(username, upgraded_hash):
                user["password_hash"] = upgraded_hash

    return user


def make_token(user):
    return create_access_token(
        identity=user["username"],
        additional_claims={
            "role": user["role"],
            "office": user.get("office"),
        },
    )
