from src.services.auth import validate_password


def test_password_too_short():
    result = validate_password("short123", "student")

    assert result is not None
    assert "12 characters" in result


def test_password_exceeds_72_bytes():
    password = "a" * 73

    result = validate_password(password, "student")

    assert result is not None
    assert "72 UTF-8 bytes" in result


def test_password_exceeds_72_bytes_with_unicode():
    # Each "é" uses 2 bytes in UTF-8.
    password = "\u00e9" * 37

    result = validate_password(password, "student")

    assert result is not None
    assert "72 UTF-8 bytes" in result


def test_common_password_is_rejected():
    result = validate_password("Administrator", "student")

    assert result is not None
    assert "too common" in result


def test_password_same_as_username_is_rejected():
    result = validate_password("studentaccount", "StudentAccount")

    assert result is not None
    assert "username" in result


def test_valid_password_is_accepted():
    result = validate_password(
        "RiverStone!2026",
        "student"
    )

    assert result is None