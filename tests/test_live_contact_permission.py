
import sqlite3

from src.data.seed_demo import SCHEMA_PATH
from src.services.rbac import has_permission


def test_live_administrator_contact_permission(tmp_path):
    database_path = tmp_path / "test_contact.db"
    db = sqlite3.connect(database_path)

    try:
        db.execute("PRAGMA foreign_keys = ON")
        db.row_factory = sqlite3.Row

        schema = SCHEMA_PATH.read_text(encoding="utf-8")
        db.executescript(schema)

        # Create a test Administrator.
        cursor = db.execute(
            """
            INSERT INTO users (username, full_name, pw_hash)
            VALUES (?, ?, ?)
            """,
            ("test_admin", "Test Administrator", "test-hash"),
        )
        admin_id = cursor.lastrowid

        # Create the Administrator role.
        cursor = db.execute(
            "INSERT INTO roles (name) VALUES (?)",
            ("Administrator",),
        )
        role_id = cursor.lastrowid

        # Create the contact-view permission.
        cursor = db.execute(
            "INSERT INTO permissions (name) VALUES (?)",
            ("user:contact:view",),
        )
        permission_id = cursor.lastrowid

        # Connect the Administrator to the role.
        db.execute(
            """
            INSERT INTO user_roles (user_id, role_id)
            VALUES (?, ?)
            """,
            (admin_id, role_id),
        )

        # Grant the permission to the role.
        db.execute(
            """
            INSERT INTO role_permissions (role_id, permission_id)
            VALUES (?, ?)
            """,
            (role_id, permission_id),
        )

        assert has_permission(
            db,
            admin_id,
            "user:contact:view",
        ) is True

    finally:
        db.close()
