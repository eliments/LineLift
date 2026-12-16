
import sqlite3


def get_user_roles(connection: sqlite3.Connection, user_id: int) -> set[str]:
    """
    Return all roles assigned to a user.
    """

    cursor = connection.execute(
        """
        SELECT DISTINCT r.name
        FROM roles r
        JOIN user_roles ur ON ur.role_id = r.id
        WHERE ur.user_id = ?
        """,
        (user_id,)
    )

    return {row[0] for row in cursor.fetchall()}


def get_user_permissions(
    connection: sqlite3.Connection,
    user_id: int
) -> set[str]:
    """
    Return all permissions granted to a user through their roles.
    """

    cursor = connection.execute(
        """
        SELECT DISTINCT p.name
        FROM permissions p
        JOIN role_permissions rp
            ON rp.permission_id = p.id
        JOIN user_roles ur
            ON ur.role_id = rp.role_id
        WHERE ur.user_id = ?
        """,
        (user_id,)
    )

    return {row[0] for row in cursor.fetchall()}


def has_role(
    connection: sqlite3.Connection,
    user_id: int,
    role_name: str
) -> bool:
    """
    Check whether a user has a specific role.
    """

    if not isinstance(role_name, str) or not role_name:
        return False

    return role_name in get_user_roles(connection, user_id)



def has_permission(
    connection: sqlite3.Connection,
    user_id: int,
    permission_name: str
) -> bool:
    """
    Check whether an active user has a specific permission.
    """

    if not isinstance(permission_name, str) or not permission_name:
        return False

    columns = {
        row[1]
        for row in connection.execute(
            "PRAGMA table_info(users)"
        ).fetchall()
    }

    active_column = None

    if "active" in columns:
        active_column = "active"
    elif "is_active" in columns:
        active_column = "is_active"

    if active_column is not None:
        cursor = connection.execute(
            f"SELECT {active_column} FROM users WHERE id = ?",
            (user_id,)
        )

        user = cursor.fetchone()

        if user is None or user[0] != 1:
            return False

    return permission_name in get_user_permissions(
        connection,
        user_id
    )


def require_permission(
    connection: sqlite3.Connection,
    user_id: int,
    permission_name: str
) -> None:
    """
    Allow an action only if the user has the required permission.

    Raises PermissionError if access is denied.
    """

    if not has_permission(connection, user_id, permission_name):
        raise PermissionError(
            f"Access denied. Required permission: {permission_name}"
        )



def require_no_self_escalation(
    actor_id: int,
    target_user_id: int
) -> None:
    """Prevent users from changing their own role assignments."""

    if actor_id == target_user_id:
        raise PermissionError(
            "You cannot change your own role assignments."
        )


def require_auditor_exclusivity(
    connection: sqlite3.Connection,
    user_id: int,
    new_role: str
) -> None:
    """Prevent Auditors from having additional roles."""

    current_roles = get_user_roles(connection, user_id)

    if new_role == "Auditor" and current_roles:
        raise PermissionError(
            "Auditors cannot have another role."
        )

    if "Auditor" in current_roles and new_role != "Auditor":
        raise PermissionError(
            "An Auditor cannot be assigned another role."
        )


def require_last_admin_protection(
    connection: sqlite3.Connection,
    user_id: int
) -> None:
    """Protect the last active Administrator."""

    is_admin = has_role(
        connection,
        user_id,
        "Administrator"
    )

    if not is_admin:
        return

    active_admins = connection.execute(
        """
        SELECT COUNT(DISTINCT u.id)
        FROM users u
        JOIN user_roles ur ON ur.user_id = u.id
        JOIN roles r ON r.id = ur.role_id
        WHERE r.name = 'Administrator'
          AND u.active = 1
        """
    ).fetchone()[0]

    if active_admins <= 1:
        raise PermissionError(
            "The last active Administrator cannot be removed."
        )


def assign_role(connection, actor_id, target_user_id, role_name):
    require_permission(connection, actor_id, "user:assign_role")
    require_no_self_escalation(actor_id, target_user_id)

    role = connection.execute(
        "SELECT id FROM roles WHERE name = ?",
        (role_name,)
    ).fetchone()

    if role is None:
        raise ValueError("Role does not exist.")

    target = connection.execute(
        "SELECT id FROM users WHERE id = ?",
        (target_user_id,)
    ).fetchone()

    if target is None:
        raise ValueError("Target user does not exist.")

    current_roles = get_user_roles(connection, target_user_id)

    if role_name in current_roles:
        return

    require_auditor_exclusivity(connection, target_user_id, role_name)

    connection.execute(
        """
        INSERT INTO user_roles (user_id, role_id)
        VALUES (?, ?)
        """,
        (target_user_id, role[0])
    )

    record_audit_log(
        connection,
        actor_id,
        "ROLE_ASSIGNED",
        "user",
        target_user_id,
        f"Assigned role: {role_name}"
    )


def remove_role(connection, actor_id, target_user_id, role_name):
    require_permission(connection, actor_id, "user:assign_role")
    require_no_self_escalation(actor_id, target_user_id)

    role = connection.execute(
        "SELECT id FROM roles WHERE name = ?",
        (role_name,)
    ).fetchone()

    if role is None:
        raise ValueError("Role does not exist.")

    target = connection.execute(
        "SELECT active FROM users WHERE id = ?",
        (target_user_id,)
    ).fetchone()

    if target is None:
        raise ValueError("Target user does not exist.")

    if role_name == "Administrator" and target[0] == 1:
        require_last_admin_protection(connection, target_user_id)

    cursor = connection.execute(
        """
        DELETE FROM user_roles
        WHERE user_id = ? AND role_id = ?
        """,
        (target_user_id, role[0])
    )

    if cursor.rowcount > 0:
        record_audit_log(
            connection,
            actor_id,
            "ROLE_REMOVED",
            "user",
            target_user_id,
            f"Removed role: {role_name}"
        )


def deactivate_user(connection, actor_id, target_user_id):
    require_permission(connection, actor_id, "user:deactivate")

    target = connection.execute(
        "SELECT active FROM users WHERE id = ?",
        (target_user_id,)
    ).fetchone()

    if target is None:
        raise ValueError("Target user does not exist.")

    if target[0] == 0:
        return

    if has_role(connection, target_user_id, "Administrator"):
        require_last_admin_protection(connection, target_user_id)

    connection.execute(
        "UPDATE users SET active = 0 WHERE id = ?",
        (target_user_id,)
    )

    record_audit_log(
        connection,
        actor_id,
        "USER_DEACTIVATED",
        "user",
        target_user_id,
        "User account deactivated."
    )

def record_audit_log(
    connection,
    actor_id,
    action,
    target_type=None,
    target_id=None,
    details=None
):
    """
    Record an important action in the audit_logs table.
    """

    connection.execute(
        """
        INSERT INTO audit_logs (
            actor_id,
            action,
            target_type,
            target_id,
            details
        )
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            actor_id,
            action,
            target_type,
            target_id,
            details
        )
    )

def get_audit_logs(connection, actor_id, limit=100):
    """
    Retrieve audit logs if the user has permission.

    Returns:
        A list of audit log records.
    """

    require_permission(connection, actor_id, "auditlog:read")

    if not isinstance(limit, int) or isinstance(limit, bool):
        raise ValueError("Limit must be an integer.")

    if limit < 1 or limit > 500:
        raise ValueError("Limit must be between 1 and 500.")

    cursor = connection.execute(
        """
        SELECT
            id,
            actor_id,
            action,
            target_type,
            target_id,
            details,
            created_at
        FROM audit_logs
        ORDER BY id DESC
        LIMIT ?
        """,
        (limit,)
    )

    columns = [description[0] for description in cursor.description]

    return [
        dict(zip(columns, row))
        for row in cursor.fetchall()
    ]