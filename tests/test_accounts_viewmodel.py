
import pytest

from src.viewmodels.accounts_viewmodel import AccountsViewModel


@pytest.fixture
def viewmodel_db(monkeypatch):
    class FakeDatabase:
        def close(self):
            self.closed = True

    db = FakeDatabase()
    db.closed = False

    def fake_get_database_connection():
        return db

    monkeypatch.setattr(
        "src.viewmodels.accounts_viewmodel.get_database_connection",
        fake_get_database_connection,
    )

    return db


def test_get_contact_returns_masked_contact(viewmodel_db, monkeypatch):
    monkeypatch.setattr(
        "src.viewmodels.accounts_viewmodel.get_user_contact",
        lambda db, actor_id, user_id: "09123456789",
    )

    viewmodel = AccountsViewModel()

    result = viewmodel.get_contact(2, 1)

    assert result == "*******6789"
    assert viewmodel_db.closed is True


def test_get_contact_returns_none_when_contact_missing(
    viewmodel_db, monkeypatch
):
    monkeypatch.setattr(
        "src.viewmodels.accounts_viewmodel.get_user_contact",
        lambda db, actor_id, user_id: None,
    )

    viewmodel = AccountsViewModel()

    result = viewmodel.get_contact(2, 1)

    assert result is None
    assert viewmodel_db.closed is True


def test_get_contact_closes_database_when_error_occurs(
    viewmodel_db, monkeypatch
):
    def raise_error(db, actor_id, user_id):
        raise PermissionError("Access denied.")

    monkeypatch.setattr(
        "src.viewmodels.accounts_viewmodel.get_user_contact",
        raise_error,
    )

    viewmodel = AccountsViewModel()

    with pytest.raises(PermissionError):
        viewmodel.get_contact(2, 1)

    assert viewmodel_db.closed is True
