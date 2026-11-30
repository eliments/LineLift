import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from linelift import create_app  # noqa: E402

TZ = ZoneInfo("Asia/Manila")


class Clock:
    """A fake clock so tests don't depend on the real date. Starts Thursday, Nov 26 2026, 10:00."""
    def __init__(self):
        self.now = datetime(2026, 11, 26, 10, 0, tzinfo=TZ)

    def __call__(self):
        return self.now


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def app(clock):
    return create_app({"TESTING": True, "CLOCK": clock, "SECRET_KEY": "x" * 40, "JWT_SECRET_KEY": "x" * 40})


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def repo(app):
    return app.extensions["linelift"]["repo"]


def sign_in(client, username, password):
    r = client.post("/api/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200, r.json
    return {"Authorization": "Bearer " + r.json["token"]}


@pytest.fixture
def student(client):
    return sign_in(client, "2412345", "student123")


@pytest.fixture
def registrar(client):
    return sign_in(client, "registrar", "staff123")


@pytest.fixture
def cashier(client):
    return sign_in(client, "cashier", "staff123")


@pytest.fixture
def admin(client):
    return sign_in(client, "admin", "admin123")
