import hashlib
import secrets


def generate_booking_code() -> str:
    """
    Generate a secure random code for a booking.
    """

    return secrets.token_urlsafe(32)


def hash_booking_code(code: str) -> str:
    """
    Hash a booking code before storing it in the database.
    """

    if not isinstance(code, str) or not code:
        raise ValueError("A valid booking code is required.")

    return hashlib.sha256(code.encode("utf-8")).hexdigest()
