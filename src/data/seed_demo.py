"""Initialize the LineLift authentication database with demo data."""

import getpass
import os
import sqlite3
from pathlib import Path

import bcrypt
from src.services.encryption import encrypt_field
from src.services.auth import validate_password
from src.data.config import DATABASE_PATH, PROJECT_ROOT


# Project paths
SCHEMA_PATH = PROJECT_ROOT / "src" / "data" / "schema_auth.sql"

# Roles and their permissions from docs/security_design.md
ROLE_PERMISSIONS = {
    "Student": [
        "queue:view",
        "ticket:create",
        "ticket:cancel_own",
        "appointment:book",
    ],
    "Staff": [
        "queue:view",
        "queue:call",
        "queue:complete",
        "walkin:issue",
        "report:view",
    ],
    "Administrator": [
        "queue:view",
        "capacity:set",
        "report:view",
        "data:reset",
        "calendar:manage",
        "user:create",
        "user:deactivate",
        "user:assign_role",
        "user:reset_password",
        "user:contact:view",
        "auditlog:read",
    ],
    "Auditor": [
        "queue:view",
        "report:view",
        "auditlog:read",
    ],
}

# Fictional demonstration accounts
DEMO_USERS = [
    {
        "username": "demo_student",
        "full_name": "Alex Morgan",
        "role": "Student",
        "office": None,
    },
    {
        "username": "demo_staff",
        "full_name": "Taylor Brooks",
        "role": "Staff",
        "office": "Registrar",
    },
    {
        "username": "demo_auditor",
        "full_name": "Jordan Blake",
        "role": "Auditor",
        "office": None,
    },
]


def read_password(username: str) -> str:
    """Read and confirm a password without displaying it."""
    password = getpass.getpass(f"Enter password for {username}: ")
    confirmation = getpass.getpass("Confirm password: ")

    if not password:
        raise ValueError(f"Password for {username} cannot be empty.")

    if password != confirmation:
        raise ValueError(f"Passwords for {username} do not match.")

    return password


def get_password(username: str, env_name: str) -> str:
    """Read a password from an environment variable or secure prompt."""
    password = os.getenv(env_name)

    if password:
        return password

    return read_password(username)


def hash_password(password: str) -> str:
    """Hash a password using bcrypt with cost factor 12."""
    hashed = bcrypt.hashpw(
        password.encode("utf-8"),
        bcrypt.gensalt(rounds=12),
    )
    return hashed.decode("utf-8")


def create_user(
    db: sqlite3.Connection,
    username: str,
    full_name: str,
    role: str,
    password: str,
    office: str | None = None,
    contact: str | None = None,
) -> None:
    """Create a user only if the username does not already exist."""

    existing = db.execute(
        "SELECT id FROM users WHERE username = ?",
        (username,),
    ).fetchone()

    if existing:
        print(f"User already exists: {username}")
        return

    password_error = validate_password(password, username)

    if password_error:
        raise ValueError(
            f"Invalid password for {username}: {password_error}"
        )

    password_hash = hash_password(password)

    # Encrypt contact information before storing it.
    encrypted_contact = (
        encrypt_field(contact) if contact else None
    )

    cursor = db.execute(
        """
        INSERT INTO users (
            username,
            full_name,
            pw_hash,
            office,
            contact_encrypted
        )
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            username,
            full_name,
            password_hash,
            office,
            encrypted_contact,
        ),
    )

    user_id = cursor.lastrowid

    db.execute(
        """
        INSERT OR IGNORE INTO user_roles (user_id, role_id)
        SELECT ?, id FROM roles WHERE name = ?
        """,
        (user_id, role),
    )

    print(f"Created user: {username} ({role})")



def seed_database() -> None:
    """Create the schema and insert roles, permissions, and demo users."""

    if not SCHEMA_PATH.exists():
        raise FileNotFoundError(f"Schema not found: {SCHEMA_PATH}")

    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DATABASE_PATH) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")

        # Step 1: Create database tables.
        schema = SCHEMA_PATH.read_text(encoding="utf-8")
        db.executescript(schema)

        # Step 2: Insert roles and permissions.
        for role, permissions in ROLE_PERMISSIONS.items():
            db.execute(
                "INSERT OR IGNORE INTO roles (name) VALUES (?)",
                (role,),
            )

            for permission in permissions:
                db.execute(
                    "INSERT OR IGNORE INTO permissions (name) VALUES (?)",
                    (permission,),
                )

        # Step 3: Connect each role to its permissions.
        for role, permissions in ROLE_PERMISSIONS.items():
            for permission in permissions:
                db.execute(
                    """
                    INSERT OR IGNORE INTO role_permissions
                        (role_id, permission_id)
                    SELECT r.id, p.id
                    FROM roles r
                    CROSS JOIN permissions p
                    WHERE r.name = ? AND p.name = ?
                    """,
                    (role, permission),
                )

        # Step 4: Create the first administrator if necessary.
        admin_exists = db.execute(
            "SELECT id FROM users WHERE username = ?",
            (os.getenv("ADMIN_USERNAME", "admin"),),
        ).fetchone()

        if admin_exists:
            print("Administrator already exists.")
        else:
            admin_username = os.getenv("ADMIN_USERNAME", "admin")
            admin_name = os.getenv(
                "ADMIN_FULL_NAME",
                "LineLift Administrator",
            )
            admin_password = get_password(
                admin_username,
                "LINELIFT_ADMIN_PASSWORD",
            )

            create_user(
                db=db,
                username=admin_username,
                full_name=admin_name,
                role="Administrator",
                password=admin_password,
            )

        # Step 5: Create fictional demo users.
        for user in DEMO_USERS:
            existing = db.execute(
                "SELECT id FROM users WHERE username = ?",
                (user["username"],),
            ).fetchone()

            if existing:
                print(f"Demo user already exists: {user['username']}")
                continue

            password = get_password(
                user["username"],
                f"LINELIFT_{user['username'].upper()}_PASSWORD",
            )

            create_user(
                db=db,
                username=user["username"],
                full_name=user["full_name"],
                role=user["role"],
                password=password,
                office=user["office"],
            )

    print("\nLineLift database seeding completed successfully.")
    print(f"Database location: {DATABASE_PATH}")


if __name__ == "__main__":
    seed_database()
