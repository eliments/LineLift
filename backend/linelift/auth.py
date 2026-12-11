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
    """Blocks password guessing.

    After `max_failures` (5) wrong passwords in a row for the same username + IP, that person is locked out
    for `lock_seconds` (30). While locked, every attempt is refused (even with the right password) and the
    error says how many seconds are left (`retry_after`). When the lock ends they get a fresh set of 5 tries.
    A correct login clears the count. Wrong passwords older than `window` seconds are forgotten.
    """

    def __init__(self, max_failures=5, lock_seconds=30, window=300, clock=time.monotonic):
        self.max_failures, self.lock_seconds, self.window, self.clock = max_failures, lock_seconds, window, clock
        self._fails = {}          # key -> times of recent wrong passwords
        self._locked_until = {}   # key -> clock time when the lock ends

    def _remaining(self, key):
        """Whole seconds still locked (rounded up), or 0."""
        until = self._locked_until.get(key)
        if until is None:
            return 0
        left = until - self.clock()
        if left <= 0:
            self.reset(key)       # lock over: start again with a clean slate
            return 0
        return int(left) + (left > int(left))

    def _locked_error(self, seconds):
        word = "second" if seconds == 1 else "seconds"
        return ApiError(429, f"Too many wrong attempts. Please wait {seconds} {word} before trying again.",
                        "too_many_attempts", retry_after=seconds)

    def check(self, key):
        seconds = self._remaining(key)
        if seconds:
            raise self._locked_error(seconds)

    def fail(self, key):
        """Record a wrong password. Returns the lock length in seconds if this one triggered the lock, else 0."""
        now = self.clock()
        recent = [t for t in self._fails.get(key, []) if now - t < self.window]
        recent.append(now)
        self._fails[key] = recent
        if len(recent) >= self.max_failures:
            self._locked_until[key] = now + self.lock_seconds
            self._fails.pop(key, None)
            return self.lock_seconds
        return 0

    def reset(self, key):
        self._fails.pop(key, None)
        self._locked_until.pop(key, None)


def authenticate(repo, throttle, username, password, ip):
    key = f"{username}|{ip}"
    throttle.check(key)
    user = repo.get_user(username)
    ok = check_password_hash(user["password_hash"] if user else _DUMMY_HASH, password)
    if not (user and ok):
        locked_for = throttle.fail(key)
        if locked_for:   # that was the last allowed try: tell them right away, so the app can start its countdown
            raise ApiError(401, f"Wrong username or password. Too many wrong attempts: please wait {locked_for} "
                                f"seconds before trying again.", "bad_credentials", retry_after=locked_for)
        raise ApiError(401, "Wrong username or password.", "bad_credentials")
    throttle.reset(key)
    return user


def make_token(user):
    return create_access_token(identity=user["username"],
                               additional_claims={"role": user["role"], "office": user.get("office")})
