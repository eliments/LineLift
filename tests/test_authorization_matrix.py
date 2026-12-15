
import sqlite3
import pytest

from src.services.rbac import has_permission


# All permissions from docs/security_design.md
ROLE_PERMISSIONS = {
    "Student": {
        "queue:view",
        "ticket:create",
        "ticket:cancel_own",
        "appointment:book",
    },
    "Staff": {
        "queue:view",
        "queue:call",
        "queue:complete",
        "walkin:issue",
        "report:view",
    },
    "Administrator": {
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
    },
    "Auditor": {
        "queue:view",
        "report:view",
        "auditlog:read",
    },
}

ALL_PERMISSIONS = {
    permission
    for permissions in ROLE_PERMISSIONS.values()
    for permission in permissions
}

ALL_PERMISSIONS.update({
    "ticket:create",
    "ticket:cancel_own",
    "appointment:book",
    "queue:call",
    "queue:complete",
    "walkin:issue",
    "capacity:set",
    "data:reset",
    "calendar:manage",
    "user:create",
    "user:deactivate",
    "user:assign_role",
    "user:reset_password",
    "user:contact:view",
    "auditlog:read",
})


@pytest.fixture
def db():
    connection = sqlite3.connect(":memory:")

    connection.executescript("""
        CREATE TABLE users (
            id INTEGER PRIMARY KEY,
            username TEXT NOT NULL
        );

        CREATE TABLE roles (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE permissions (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL
        );

        CREATE TABLE user_roles (
            user_id INTEGER NOT NULL,
            role_id INTEGER NOT NULL,
            PRIMARY KEY (user_id, role_id)
        );

        CREATE TABLE role_permissions (
            role_id INTEGER NOT NULL,
            permission_id INTEGER NOT NULL,
            PRIMARY KEY (role_id, permission_id)
        );

        INSERT INTO users VALUES
            (1, 'student'),
            (2, 'staff'),
            (3, 'administrator'),
            (4, 'auditor'),
            (5, 'no_role');
    """)

    # Insert every role.
    for role in ROLE_PERMISSIONS:
        connection.execute(
            "INSERT INTO roles (name) VALUES (?)",
            (role,)
        )

    # Insert every permission.
    for permission in ALL_PERMISSIONS:
        connection.execute(
            "INSERT INTO permissions (name) VALUES (?)",
            (permission,)
        )

    # Assign each role its permissions.
    for role, permissions in ROLE_PERMISSIONS.items():
        role_id = connection.execute(
            "SELECT id FROM roles WHERE name = ?",
            (role,)
        ).fetchone()[0]

        for permission in permissions:
            permission_id = connection.execute(
                "SELECT id FROM permissions WHERE name = ?",
                (permission,)
            ).fetchone()[0]

            connection.execute(
                """
                INSERT INTO role_permissions
                    (role_id, permission_id)
                VALUES (?, ?)
                """,
                (role_id, permission_id)
            )

    # Assign one role to each test user.
    for user_id, role in enumerate(ROLE_PERMISSIONS, start=1):
        role_id = connection.execute(
            "SELECT id FROM roles WHERE name = ?",
            (role,)
        ).fetchone()[0]

        connection.execute(
            """
            INSERT INTO user_roles (user_id, role_id)
            VALUES (?, ?)
            """,
            (user_id, role_id)
        )

    yield connection
    connection.close()


@pytest.mark.parametrize(
    "user_id,role",
    [
        (1, "Student"),
        (2, "Staff"),
        (3, "Administrator"),
        (4, "Auditor"),
    ]
)
@pytest.mark.parametrize(
    "permission",
    sorted(ALL_PERMISSIONS)
)
def test_role_permission_matrix(db, user_id, role, permission):
    expected = permission in ROLE_PERMISSIONS[role]

    assert has_permission(
        db,
        user_id,
        permission
    ) is expected


def test_unknown_permission_is_denied(db):
    assert has_permission(
        db,
        3,
        "unknown:permission"
    ) is False


def test_user_without_role_has_no_permissions(db):
    for permission in ALL_PERMISSIONS:
        assert has_permission(
            db,
            5,
            permission
        ) is False

def test_seed_role_permissions_match_security_design():
    from src.data.seed_demo import ROLE_PERMISSIONS as SEED_PERMISSIONS

    for role, expected_permissions in ROLE_PERMISSIONS.items():
        actual_permissions = set(SEED_PERMISSIONS[role])

        assert actual_permissions == expected_permissions, (
            f"{role} permissions do not match security_design.md. "
            f"Missing: {expected_permissions - actual_permissions}. "
            f"Unexpected: {actual_permissions - expected_permissions}."
        )