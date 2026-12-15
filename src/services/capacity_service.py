"""Manage daily Registrar office capacity."""

import sqlite3
from datetime import date

from src.services.rbac import require_permission, record_audit_log



def set_daily_capacity(
    db: sqlite3.Connection,
    user_id: int,
    service_id: int,
    capacity_date: str,
    max_walkins: int,
    max_appointments: int,
) -> None:
    """Set the daily walk-in and appointment limits."""

    # 1. Check user permission
    require_permission(db, user_id, "capacity:set")

    # 2. Validate the selected date
    try:
        selected_date = date.fromisoformat(capacity_date)
        if selected_date.isoformat() != capacity_date:
            raise ValueError("Invalid date. Use YYYY-MM-DD format.")
    except ValueError:
        raise ValueError("Invalid date. Use YYYY-MM-DD format.")

    weekday = selected_date.weekday()

    # 3. Check regular office schedule
    office_day = db.execute(
        """
        SELECT is_open
        FROM office_calendar
        WHERE day_of_week = ?
        """,
        (weekday,),
    ).fetchone()

    if office_day is None or office_day["is_open"] != 1:
        raise ValueError("The office is closed on this date.")

    # 4. Check holidays and special closures
    holiday = db.execute(
        """
        SELECT reason
        FROM office_closures
        WHERE closure_date = ?
        """,
        (capacity_date,),
    ).fetchone()

    if holiday:
        raise ValueError(
            f"The office is closed: {holiday['reason']}"
        )

    # 5. Validate capacity values
    if max_walkins < 0 or max_appointments < 0:
        raise ValueError("Capacity cannot be negative.")

    # 6. Check whether the service exists
    service = db.execute(
        "SELECT id FROM services WHERE id = ? AND active = 1",
        (service_id,),
    ).fetchone()

    if service is None:
        raise ValueError("Service does not exist or is inactive.")

    # 7. Count existing active walk-in tickets
    existing_walkins = db.execute(
        """
        SELECT COUNT(*)
        FROM tickets
        WHERE service_id = ?
        AND queue_date = ?
        AND status IN ('waiting', 'called')
        """,
        (service_id, capacity_date),
    ).fetchone()[0]

    # 8. Count existing confirmed appointments
    existing_appointments = db.execute(
        """
        SELECT COUNT(*)
        FROM appointments
        WHERE service_id = ?
        AND appointment_date = ?
        AND status = 'confirmed'
        """,
        (service_id, capacity_date),
    ).fetchone()[0]

    # Get the previous capacity settings
    previous_capacity = db.execute(
        """
        SELECT max_walkins, max_appointments
        FROM office_capacity
        WHERE service_id = ?
        AND capacity_date = ?
        """,
        (service_id, capacity_date),
    ).fetchone()

    # 9. Prevent capacity from going below existing bookings
    if max_walkins < existing_walkins:
        raise ValueError(
            f"Cannot reduce walk-in capacity below "
            f"{existing_walkins} existing active tickets."
        )

    if max_appointments < existing_appointments:
        raise ValueError(
            f"Cannot reduce appointment capacity below "
            f"{existing_appointments} confirmed appointments."
        )

    # 10. Save the daily capacity
    db.execute(
        """
        INSERT INTO office_capacity (
            service_id,
            capacity_date,
            max_walkins,
            max_appointments
        )
        VALUES (?, ?, ?, ?)
        ON CONFLICT(service_id, capacity_date)
        DO UPDATE SET
            max_walkins = excluded.max_walkins,
            max_appointments = excluded.max_appointments
        """,
        (
            service_id,
            capacity_date,
            max_walkins,
            max_appointments,
        ),
    )

    # Record the capacity change in the audit log
    if previous_capacity is None:
        old_walkins = "Not configured"
        old_appointments = "Not configured"
    else:
        old_walkins = previous_capacity["max_walkins"]
        old_appointments = previous_capacity["max_appointments"]

    record_audit_log(
        connection=db,
        actor_id=user_id,
        action="CAPACITY_UPDATED",
        target_type="service",
        target_id=service_id,
        details=(
            f"Date: {capacity_date}; "
            f"Previous walk-in capacity: {old_walkins}; "
            f"New walk-in capacity: {max_walkins}; "
            f"Previous appointment capacity: {old_appointments}; "
            f"New appointment capacity: {max_appointments}"
        ),
    )

    # 11. Commit the changes
    db.commit()


def get_daily_capacity(
    db: sqlite3.Connection,
    service_id: int,
    capacity_date: str,
) -> dict | None:
    """Retrieve capacity settings for a service and date."""

    row = db.execute(
        """
        SELECT
            service_id,
            capacity_date,
            max_walkins,
            max_appointments
        FROM office_capacity
        WHERE service_id = ?
        AND capacity_date = ?
        """,
        (service_id, capacity_date),
    ).fetchone()

    if row is None:
        return None

    return dict(row)
