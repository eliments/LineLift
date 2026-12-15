import sqlite3

from src.data.seed_demo import DATABASE_PATH
from src.services.rbac import has_permission


def test_live_administrator_contact_permission():
    db = sqlite3.connect(DATABASE_PATH)

    try:
        db.row_factory = sqlite3.Row

        admin = db.execute("""
            SELECT u.id
            FROM users u
            JOIN user_roles ur ON ur.user_id = u.id
            JOIN roles r ON r.id = ur.role_id
            WHERE r.name = 'Administrator'
            AND u.active = 1
            LIMIT 1
        """).fetchone()

        assert admin is not None, "No active Administrator found."

        assert has_permission(
            db,
            admin["id"],
            "user:contact:view"
        ) is True

    finally:
        db.close()