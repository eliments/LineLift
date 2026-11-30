"""Accounts: registration, login (with a brute-force limit) and tokens."""
import time

from flask_jwt_extended import create_access_token
from werkzeug.security import check_password_hash, generate_password_hash

from .errors import ApiError, DuplicateUser
from .validation import STUDENT_ID_RE, text

DEMO_ACCOUNTS = [  # username, name, role, office, password
    ("admin", "System Admin", "admin", None, "admin123"),
    ("registrar", "Registrar Staff", "staff", "REG", "staff123"),
    ("cashier", "Cashier Staff", "staff", "CSH", "staff123"),
    ("idvalidation", "ID Validation Staff", "staff", "IDV", "staff123"),
    ("2412345", "Demo Student", "student", None, "student123"),
]
_DUMMY_HASH = generate_password_hash("not-a-real-password")   # keeps login timing the same for unknown users


def user_view(user):
    """What the outside world may see of an account (never the password hash)."""
    return {"username": user["username"], "name": user["name"], "role": user["role"],
            "office": user.get("office")}


def new_user(username, name, role, office, password):
    return {"username": username, "name": name, "role": role, "office": office,
            "password_hash": generate_password_hash(password)}


def seed_demo_users(repo):
    for username, name, role, office, password in DEMO_ACCOUNTS:
        try:
            repo.create_user(new_user(username, name, role, office, password))
        except DuplicateUser:
            pass


def register_student(repo, data):
    """Self-registration. The role is ALWAYS student; any 'role' sent by the client is ignored."""
    username = text(data, "username", 1, 40).lower()
    name = text(data, "name", 2, 80)
    password = text(data, "password", 6, 128, strip=False)
    if not STUDENT_ID_RE.match(username):
        raise ApiError(400, "Student ID must be 7 or more letters or numbers and include a number, "
                            "like 2412345.", "bad_student_id")
    try:
        user = new_user(username, name, "student", None, password)
        repo.create_user(user)
    except DuplicateUser:
        raise ApiError(409, "That ID is already registered. Sign in instead.", "duplicate_user")
    return user


class LoginThrottle:
    """Blocks guessing: 5 wrong passwords for the same username+IP locks it for 5 minutes."""

    def __init__(self, max_failures=5, window=300, clock=time.monotonic):
        self.max_failures, self.window, self.clock, self._fails = max_failures, window, clock, {}

    def _recent(self, key):
        now = self.clock()
        self._fails[key] = [t for t in self._fails.get(key, []) if now - t < self.window]
        return self._fails[key]

    def check(self, key):
        if len(self._recent(key)) >= self.max_failures:
            raise ApiError(429, "Too many wrong attempts. Try again in a few minutes.", "too_many_attempts")

    def fail(self, key):
        self._recent(key).append(self.clock())

    def reset(self, key):
        self._fails.pop(key, None)


def authenticate(repo, throttle, username, password, ip):
    key = f"{username}|{ip}"
    throttle.check(key)
    user = repo.get_user(username)
    ok = check_password_hash(user["password_hash"] if user else _DUMMY_HASH, password)
    if not (user and ok):
        throttle.fail(key)
        raise ApiError(401, "Wrong username or password.", "bad_credentials")
    throttle.reset(key)
    return user


def make_token(user):
    return create_access_token(identity=user["username"],
                               additional_claims={"role": user["role"], "office": user.get("office")})
