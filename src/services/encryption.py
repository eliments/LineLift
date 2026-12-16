import os

from cryptography.fernet import Fernet, InvalidToken
from dotenv import load_dotenv

from src.services.rbac import require_permission

load_dotenv()


def get_fernet() -> Fernet:
    """
    Load the encryption key from the FIELD_KEY environment variable.
    """

    key = os.getenv("FIELD_KEY")

    if not key:
        raise RuntimeError(
            "FIELD_KEY environment variable is not configured."
        )

    try:
        return Fernet(key.encode("utf-8"))
    except (ValueError, TypeError):
        raise RuntimeError("FIELD_KEY is invalid.")


def encrypt_field(value: str) -> str:
    """
    Encrypt sensitive text before storing it in the database.
    """

    if not isinstance(value, str):
        raise TypeError("Value must be a string.")

    encrypted = get_fernet().encrypt(value.encode("utf-8"))

    return encrypted.decode("utf-8")


def decrypt_field(encrypted_value: str) -> str:
    """
    Decrypt previously encrypted text.
    """

    if not isinstance(encrypted_value, str):
        raise TypeError("Encrypted value must be a string.")

    try:
        decrypted = get_fernet().decrypt(
            encrypted_value.encode("utf-8")
        )
        return decrypted.decode("utf-8")

    except InvalidToken:
        raise ValueError(
            "Unable to decrypt data. Check the encryption key."
        )


def mask_contact(contact: str) -> str:
    """
    Hide most characters of a contact value.
    """

    if not isinstance(contact, str):
        raise TypeError("Contact must be a string.")

    if len(contact) <= 4:
        return "*" * len(contact)

    return "*" * (len(contact) - 4) + contact[-4:]



def get_user_contact(
    connection,
    actor_id: int,
    target_user_id: int,
) -> str | None:
    """
    Retrieve and decrypt a user's contact information.
    Only users with user:contact:view permission can access it.
    """

    # Check permission before retrieving sensitive information.
    require_permission(
        connection,
        actor_id,
        "user:contact:view",
    )

    row = connection.execute(
        """
        SELECT contact_encrypted
        FROM users
        WHERE id = ?
        """,
        (target_user_id,),
    ).fetchone()

    if row is None:
        raise ValueError("User not found.")

    encrypted_contact = row[0]

    if encrypted_contact is None:
        return None

    return decrypt_field(encrypted_contact)
