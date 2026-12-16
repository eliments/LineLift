
"""Encryption helpers for confidential LineLift user information."""

from cryptography.fernet import Fernet, InvalidToken

from .errors import ApiError


def get_fernet(key):
    """Create a Fernet instance using the configured persistent key."""
    if not key:
        raise RuntimeError(
            "FIELD_KEY is missing. Configure a persistent Fernet key "
            "before storing or viewing confidential information."
        )

    try:
        return Fernet(key.encode("ascii") if isinstance(key, str) else key)
    except (TypeError, ValueError, UnicodeEncodeError):
        raise RuntimeError("FIELD_KEY is invalid. Use a valid Fernet key.")


def encrypt_contact(contact, key):
    """Encrypt a contact value before storing it in the database."""
    if contact is None or contact == "":
        return None

    if not isinstance(contact, str):
        raise ApiError(400, "Contact information must be text.", "bad_contact")

    encrypted = get_fernet(key).encrypt(contact.encode("utf-8"))
    return encrypted.decode("ascii")


def decrypt_contact(encrypted_contact, key):
    """Decrypt a stored contact value."""
    if not encrypted_contact:
        return None

    try:
        decrypted = get_fernet(key).decrypt(
            encrypted_contact.encode("ascii")
        )
        return decrypted.decode("utf-8")
    except (InvalidToken, UnicodeEncodeError, UnicodeDecodeError):
        raise RuntimeError(
            "Unable to decrypt contact information. Check FIELD_KEY."
        )


def mask_contact(contact):
    """Return a masked contact value for display."""
    if not contact:
        return None

    if len(contact) <= 4:
        return "*" * len(contact)

    return "*" * (len(contact) - 4) + contact[-4:]
