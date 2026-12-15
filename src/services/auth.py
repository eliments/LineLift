import bcrypt
import secrets
import os
import jwt
import sqlite3

from pathlib import Path
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv

load_dotenv()

# Locate the blocklist file inside src/data/
DATA_DIR = Path(__file__).resolve().parents[1] / "data"
BLOCKLIST_PATH = DATA_DIR / "blocklist.txt"

# Login security settings
MAX_FAILED_ATTEMPTS = 5
LOCKOUT_MINUTES = 15

# JWT configuration
TOKEN_EXPIRY_MINUTES = 15

# bcrypt configuration
BCRYPT_COST = 12

# Dummy hash for login timing protection.
# This will be used in Step 6 when a username does not exist.
DUMMY_PASSWORD_HASH = bcrypt.hashpw(
    secrets.token_bytes(32),
    bcrypt.gensalt(rounds=BCRYPT_COST)
)


def load_blocklist():
    """Read the common-password blocklist from the file."""
    with BLOCKLIST_PATH.open("r", encoding="utf-8") as file:
        return {
            line.strip().casefold()
            for line in file
            if line.strip()
        }


def validate_password(plain: str, username: str) -> str | None:
    """Validate a password and return an error message or None."""

    if not isinstance(plain, str) or not isinstance(username, str):
        return "Password and username must be valid text."

    if len(plain) < 12:
        return "Password must contain at least 12 characters."

    if len(plain.encode("utf-8")) > 72:
        return "Password must not exceed 72 UTF-8 bytes."

    if plain.casefold() in load_blocklist():
        return "This password is too common. Please choose another one."

    if plain.casefold() == username.casefold():
        return "Password must not be the same as your username."

    return None


def hash_password(plain: str) -> str:
    """
    Hash a password using bcrypt with cost factor 12.

    Returns the password hash as a string.
    """

    if not isinstance(plain, str):
        raise ValueError("Password must be valid text.")

    password_bytes = plain.encode("utf-8")

    if len(password_bytes) > 72:
        raise ValueError("Password must not exceed 72 UTF-8 bytes.")

    hashed = bcrypt.hashpw(
        password_bytes,
        bcrypt.gensalt(rounds=BCRYPT_COST)
    )

    return hashed.decode("utf-8")


def verify_password(plain: str, stored_hash: str) -> bool:
    """
    Verify a password against its stored bcrypt hash.

    Returns True if the password matches.
    Returns False if it does not match or the hash is invalid.
    """

    if not isinstance(plain, str) or not isinstance(stored_hash, str):
        return False

    try:
        password_bytes = plain.encode("utf-8")

        if len(password_bytes) > 72:
            return False

        return bcrypt.checkpw(
            password_bytes,
            stored_hash.encode("utf-8")
        )

    except (ValueError, TypeError, UnicodeError):
        return False

def verify_user_password(
    connection: sqlite3.Connection,
    user_id: int,
    plain: str,
) -> bool:
    """
    Verify the current password of an active user.

    Used for password re-entry before sensitive actions.
    """

    if not isinstance(plain, str) or not plain:
        return False

    user = connection.execute(
        """
        SELECT pw_hash, active
        FROM users
        WHERE id = ?
        """,
        (user_id,),
    ).fetchone()

    if user is None or not user["active"]:
        return False

    return verify_password(plain, user["pw_hash"])


def authenticate_user(
    connection: sqlite3.Connection,
    username: str,
    plain: str
) -> tuple[bool, dict | None, str]:
    """
    Authenticate a user using their username and password.

    Returns:
        (True, user_data, success_message) on success.
        (False, None, error_message) on failure.
    """

    if not isinstance(username, str) or not isinstance(plain, str):
        return False, None, "Invalid username or password."

    # Use UTC so timestamps are consistent across devices.
    now = datetime.now(timezone.utc)

    # Find the account.
    connection.row_factory = sqlite3.Row

    user = connection.execute(
        """
        SELECT id, username, full_name, pw_hash,
               active, failed_attempts, locked_until, office
        FROM users
        WHERE username = ?
        """,
        (username,)
    ).fetchone()

    # If the account does not exist, verify against the dummy hash.
    # This helps reduce timing differences during login.
    if user is None:
        verify_password(plain, DUMMY_PASSWORD_HASH)
        return False, None, "Invalid username or password."

    # Verify the submitted password.
    password_correct = verify_password(plain, user["pw_hash"])

    # Check whether the account is currently locked.
    locked_until = None

    if user["locked_until"]:
        try:
            locked_until = datetime.fromisoformat(user["locked_until"])

            if locked_until.tzinfo is None:
                locked_until = locked_until.replace(tzinfo=timezone.utc)

        except ValueError:
            # Treat an invalid lock timestamp as locked for safety.
            return False, None, "Invalid username or password."

    if locked_until and now < locked_until:
        return False, None, "Invalid username or password."

    # Check whether the account is active.
    if not user["active"]:
        return False, None, "Invalid username or password."

    # Incorrect password: increase failed attempts.
    if not password_correct:
        failed_attempts = user["failed_attempts"] + 1
        new_locked_until = None

        # Lock the account after reaching the limit.
        if failed_attempts >= MAX_FAILED_ATTEMPTS:
            new_locked_until = (
                now + timedelta(minutes=LOCKOUT_MINUTES)
            ).isoformat()

        with connection:
            connection.execute(
                """
                UPDATE users
                SET failed_attempts = ?,
                    locked_until = ?
                WHERE id = ?
                """,
                (failed_attempts, new_locked_until, user["id"])
            )

        return False, None, "Invalid username or password."

    # Successful login: reset failed attempts.
    with connection:
        connection.execute(
            """
            UPDATE users
            SET failed_attempts = 0,
                locked_until = NULL
            WHERE id = ?
            """,
            (user["id"],)
        )

    # Do not expose the stored password hash to the caller.
    user_data = {
        "id": user["id"],
        "username": user["username"],
        "full_name": user["full_name"],
        "office": user["office"],
    }

    return True, user_data, "Login successful."

def get_jwt_secret() -> str:
    secret = os.getenv("JWT_SECRET")

    if not secret or len(secret.encode("utf-8")) < 32:
        raise RuntimeError(
            "JWT_SECRET must contain at least 32 bytes."
    )

    return secret


def require_jwt_secret() -> None:
    """Check that the JWT secret is configured before startup."""
    get_jwt_secret()


def issue_token(user_id: int) -> str:
    """
    Create a signed JWT for an authenticated user.
    """

    if type(user_id) is not int or user_id <= 0:
        raise ValueError("A valid user ID is required.")

    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=TOKEN_EXPIRY_MINUTES)

    payload = {
        "sub": str(user_id),
        "exp": expires_at,
        "jti": secrets.token_urlsafe(32),
    }

    return jwt.encode(
        payload,
        get_jwt_secret(),
        algorithm="HS256"
    )


def user_from_token(
    connection: sqlite3.Connection,
    token: str
) -> int | None:
    """
    Validate a JWT and return its user ID.

    Returns None if the token is invalid, expired, revoked,
    or belongs to an inactive or deleted account.
    """

    if not isinstance(token, str) or not token:
        return None

    try:
        payload = jwt.decode(
            token,
            get_jwt_secret(),
            algorithms=["HS256"],
            options={"require": ["sub", "exp", "jti"]}
        )

        # Only the three approved claims are allowed.
        if set(payload.keys()) != {"sub", "exp", "jti"}:
            return None

        user_id = int(payload["sub"])
        jti = payload["jti"]

        if user_id <= 0 or not isinstance(jti, str) or not jti:
            return None

        user = connection.execute(
            "SELECT id FROM users WHERE id = ?",
            (user_id,)
        ).fetchone()

        if user is None:
            return None

    except (jwt.InvalidTokenError, TypeError, ValueError, RuntimeError):
        return None

    # Reject revoked tokens.
    revoked = connection.execute(
        """
        SELECT 1
        FROM revoked_tokens
        WHERE jti = ?
        """,
        (jti,)
    ).fetchone()

    if revoked is not None:
        return None

    # Check the user's current database status.
    user = connection.execute(
        """
        SELECT active
        FROM users
        WHERE id = ?
        """,
        (user_id,)
    ).fetchone()

    if user is None or not user[0]:
        return None

    return user_id


def logout(
    connection: sqlite3.Connection,
    token: str
) -> bool:
    """
    Revoke a JWT by storing its unique ID in revoked_tokens.

    Returns True if the token was revoked.
    Returns False if the token is invalid.
    """

    if not isinstance(token, str) or not token:
        return False

    try:
        payload = jwt.decode(
            token,
            get_jwt_secret(),
            algorithms=["HS256"],
            options={
                "require": ["sub", "exp", "jti"],
                "verify_exp": False,
            }
        )

        if set(payload.keys()) != {"sub", "exp", "jti"}:
            return False

        user_id = int(payload["sub"])
        jti = payload["jti"]
        expires_at = int(payload["exp"])

        if user_id <= 0 or not isinstance(jti, str) or not jti:
            return False

    except (jwt.InvalidTokenError, TypeError, ValueError, RuntimeError):
        return False

    try:
        with connection:
            connection.execute(
                """
                INSERT OR IGNORE INTO revoked_tokens (jti, expires_at)
                VALUES (?, ?)
                """,
                (jti, expires_at)
            )

            inserted = connection.execute(
                "SELECT changes()"
            ).fetchone()[0]

        return inserted == 1

    except sqlite3.Error:
        return False
