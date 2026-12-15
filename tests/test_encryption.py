
import pytest
from cryptography.fernet import Fernet

from src.services.encryption import (
    encrypt_field,
    decrypt_field,
    mask_contact,
)


@pytest.fixture
def encryption_key(monkeypatch):
    key = Fernet.generate_key().decode("utf-8")
    monkeypatch.setenv("FIELD_KEY", key)


def test_encrypt_and_decrypt(encryption_key):
    original = "09123456789"

    encrypted = encrypt_field(original)

    assert encrypted != original
    assert decrypt_field(encrypted) == original


def test_mask_contact():
    assert mask_contact("09123456789") == "*******6789"


def test_mask_short_contact():
    assert mask_contact("1234") == "****"


def test_invalid_encryption_key(monkeypatch):
    monkeypatch.setenv("FIELD_KEY", "invalid-key")

    with pytest.raises(RuntimeError):
        encrypt_field("09123456789")


def test_missing_encryption_key(monkeypatch):
    monkeypatch.delenv("FIELD_KEY", raising=False)

    with pytest.raises(RuntimeError):
        encrypt_field("09123456789")


def test_wrong_key_cannot_decrypt(monkeypatch):
    first_key = Fernet.generate_key().decode("utf-8")
    monkeypatch.setenv("FIELD_KEY", first_key)

    encrypted = encrypt_field("09123456789")

    second_key = Fernet.generate_key().decode("utf-8")
    monkeypatch.setenv("FIELD_KEY", second_key)

    with pytest.raises(ValueError):
        decrypt_field(encrypted)
