
import sqlite3


def get_user_roles(connection: sqlite3.Connection, user_id: int) -> set[str]:
    """Return all roles assigned to a user."""
    rows = connection.execute(
        """
        SELECT r.name
        FROM roles r
        JOIN user_roles ur ON ur.role_id = r.id
        WHERE ur.user_id = ?
        """,
        (user_id,),
    ).fetchall()

    return {row[0] for row in rows}


def get_user_permissions(connection: sqlite3.Connection, user_id: int) -> set[str]:
    """Return all permissions assigned to a user's roles."""
    rows = connection.execute(
        """
        SELECT DISTINCT p.name
        FROM permissions p
        JOIN role_permissions rp ON rp.permission_id = p.id
        JOIN user_roles ur ON ur.role_id = rp.role_id
        WHERE ur.user_id = ?
        """,
        (user_id,),
    ).fetchall()

    return {row[0] for row in rows}


def has_role(connection: sqlite3.Connection, user_id: int, role_name: str) -> bool:
    return role_name in get_user_roles(connection, user_id)


def has_permission(
    connection: sqlite3.Connection,
    user_id: int,
    permission_name: str,
) -> bool:
    return permission_name in get_user_permissions(connection, user_id)


def require_permission(
    connection: sqlite3.Connection,
    user_id: int,
    permission_name: str,
) -> None:
    """Reject inactive, nonexistent, or unauthorized users."""
    user = connection.execute(
        "SELECT active FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()

    if user is None or user[0] != 1:
        raise PermissionError(
            "Access denied. User account is inactive or does not exist."
        )

    if not has_permission(connection, user_id, permission_name):
        raise PermissionError(
            f"Access denied. Required permission: {permission_name}"
        )


def require_no_self_escalation(actor_id: int, target_user_id: int) -> None:
    if actor_id == target_user_id:
        raise PermissionError("You cannot change your own role.")


def require_auditor_exclusivity(
    connection: sqlite3.Connection,
    target_user_id: int,
    role_name: str,
) -> None:
    current_roles = get_user_roles(connection, target_user_id)

    if role_name == "Auditor" and current_roles:
        raise PermissionError("Auditor role must be assigned exclusively.")

    if "Auditor" in current_roles:
        raise PermissionError(
            "An Auditor cannot be assigned additional roles."
        )


def require_last_admin_protection(
    connection: sqlite3.Connection,
    target_user_id: int,
) -> None:
    if not has_role(connection, target_user_id, "Administrator"):
        return

    count = connection.execute(
        """
        SELECT COUNT(DISTINCT u.id)
        FROM users u
        JOIN user_roles ur ON ur.user_id = u.id
        JOIN roles r ON r.id = ur.role_id
        WHERE r.name = 'Administrator'
          AND u.active = 1
        """
    ).fetchone()[0]

    if count <= 1:
        raise PermissionError(
            "The last active Administrator cannot be removed or deactivated."
        )


def assign_role(
    connection: sqlite3.Connection,
    actor_id: int,
    target_user_id: int,
    role_name: str,
) -> None:
    require_permission(connection, actor_id, "user:assign_role")
    require_no_self_escalation(actor_id, target_user_id)

    target = connection.execute(
        "SELECT id FROM users WHERE id = ? AND active = 1",
        (target_user_id,),
    ).fetchone()

    if target is None:
        raise ValueError("Target user does not exist or is inactive.")

    role = connection.execute(
        "SELECT id FROM roles WHERE name = ?",
        (role_name,),
    ).fetchone()

    if role is None:
        raise ValueError("Invalid role.")

    require_auditor_exclusivity(connection, target_user_id, role_name)

    existing = connection.execute(
        """
        SELECT 1 FROM user_roles
        WHERE user_id = ? AND role_id = ?
        """,
        (target_user_id, role[0]),
    ).fetchone()

    if existing:
        return

    connection.execute(
        "INSERT INTO user_roles (user_id, role_id) VALUES (?, ?)",
        (target_user_id, role[0]),
    )

    record_audit_log(
        connection,
        actor_id,
        "ROLE_ASSIGNED",
        "user",
        target_user_id,
        f"Assigned role: {role_name}",
    )

    connection.commit()


def remove_role(
    connection: sqlite3.Connection,
    actor_id: int,
    target_user_id: int,
    role_name: str,
) -> None:
    require_permission(connection, actor_id, "user:assign_role")
    require_no_self_escalation(actor_id, target_user_id)

    role = connection.execute(
        "SELECT id FROM roles WHERE name = ?",
        (role_name,),
    ).fetchone()

    if role is None:
        raise ValueError("Invalid role.")

    if role_name == "Administrator":
        require_last_admin_protection(connection, target_user_id)

    connection.execute(
        """
        DELETE FROM user_roles
        WHERE user_id = ? AND role_id = ?
        """,
        (target_user_id, role[0]),
    )

    record_audit_log(
        connection,
        actor_id,
        "ROLE_REMOVED",
        "user",
        target_user_id,
        f"Removed role: {role_name}",
    )

    connection.commit()


def deactivate_user(
    connection: sqlite3.Connection,
    actor_id: int,
    target_user_id: int,
) -> None:
    require_permission(connection, actor_id, "user:deactivate")
    require_no_self_escalation(actor_id, target_user_id)

    target = connection.execute(
        "SELECT id, active FROM users WHERE id = ?",
        (target_user_id,),
    ).fetchone()

    if target is None:
        raise ValueError("User does not exist.")

    if target[1] != 1:
        return

    require_last_admin_protection(connection, target_user_id)

    connection.execute(
        "UPDATE users SET active = 0 WHERE id = ?",
        (target_user_id,),
    )

    record_audit_log(
        connection,
        actor_id,
        "USER_DEACTIVATED",
        "user",
        target_user_id,
        "User account deactivated.",
    )

    connection.commit()


def record_audit_log(
    connection: sqlite3.Connection,
    actor_id: int,
    action: str,
    target_type: str | None = None,
    target_id: int | None = None,
    details: str | None = None,
) -> None:
    connection.execute(
        """
        INSERT INTO audit_logs (
            actor_id, action, target_type, target_id, details
        )
        VALUES (?, ?, ?, ?, ?)
        """,
        (actor_id, action, target_type, target_id, details),
    )


def get_audit_logs(
    connection: sqlite3.Connection,
    actor_id: int,
    limit: int = 100,
) -> list[dict]:
    require_permission(connection, actor_id, "auditlog:read")

    if isinstance(limit, bool) or not isinstance(limit, int):
        raise ValueError("Limit must be an integer.")

    if not 1 <= limit <= 500:
        raise ValueError("Limit must be between 1 and 500.")

    rows = connection.execute(
        """
        SELECT id, actor_id, action, target_type,
               target_id, details, created_at
        FROM audit_logs
        ORDER BY id DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()

    columns = [
        "id", "actor_id", "action", "target_type",
        "target_id", "details", "created_at",
    ]

    return [dict(zip(columns, row)) for row in rows]
