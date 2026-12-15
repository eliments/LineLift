from src.services.auth import (
    hash_password,
    verify_password,
    BCRYPT_COST,
)


def test_password_is_not_stored_as_plaintext():
    password = "RiverStone!2026"

    hashed = hash_password(password)

    assert hashed != password
    assert password not in hashed


def test_same_password_produces_different_hashes():
    password = "RiverStone!2026"

    hash1 = hash_password(password)
    hash2 = hash_password(password)

    assert hash1 != hash2


def test_correct_password_is_accepted():
    password = "RiverStone!2026"

    hashed = hash_password(password)

    assert verify_password(password, hashed) is True


def test_wrong_password_is_rejected():
    hashed = hash_password("RiverStone!2026")

    assert verify_password("WrongPassword123!", hashed) is False


def test_corrupted_hash_returns_false():
    result = verify_password(
        "RiverStone!2026",
        "this-is-not-a-valid-bcrypt-hash"
    )

    assert result is False


def test_invalid_hash_type_returns_false():
    result = verify_password("RiverStone!2026", None)

    assert result is False


def test_bcrypt_cost_factor_is_12():
    hashed = hash_password("RiverStone!2026")

    assert hashed.startswith("$2b$12$")
    assert BCRYPT_COST == 12