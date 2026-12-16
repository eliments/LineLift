
import sqlite3
from datetime import date

from src.services.booking_security import (
    generate_booking_code,
    hash_booking_code,
)
from src.services.encryption import encrypt_field


def issue_walkin_ticket(
    db: sqlite3.Connection,
    service_id: int,
    student_id: str,
    student_name: str,
    contact: str | None = None,
) -> dict:
    """
    Issue a same-day walk-in queue ticket.

    Public students do not need a LineLift account.
    Only booking-code hashes are stored in the database.
    """

    # Validate service ID.
    if not isinstance(service_id, int) or service_id <= 0:
        raise ValueError("Invalid service.")

    # Validate student information.
    if not isinstance(student_id, str) or not student_id.strip():
        raise ValueError("Student ID is required.")

    if not isinstance(student_name, str) or not student_name.strip():
        raise ValueError("Student name is required.")

    if contact is not None and not isinstance(contact, str):
        raise ValueError("Invalid contact information.")

    student_id = student_id.strip()
    student_name = student_name.strip()

    if contact is not None:
        contact = contact.strip()
        if not contact:
            contact = None

    # Walk-in tickets are issued for today only.
    queue_date = date.today().isoformat()
    weekday = date.today().weekday()

    try:
        # Start an immediate transaction when no transaction is active.
        if not db.in_transaction:
            db.execute("BEGIN IMMEDIATE")

        # Check whether the office is open on this weekday.
        office_day = db.execute(
            """
            SELECT is_open, opening_time, closing_time
            FROM office_calendar
            WHERE day_of_week = ?
            """,
            (weekday,),
        ).fetchone()

        if office_day is None or not office_day["is_open"]:
            raise ValueError("The office is closed today.")

        # Check for a special closure.
        closure = db.execute(
            """
            SELECT 1
            FROM office_closures
            WHERE closure_date = ?
            """,
            (queue_date,),
        ).fetchone()

        if closure is not None:
            raise ValueError("The office is closed today.")

        # Check whether the selected service exists.
        service = db.execute(
            """
            SELECT id
            FROM services
            WHERE id = ? AND active = 1
            """,
            (service_id,),
        ).fetchone()

        if service is None:
            raise ValueError("Selected service is unavailable.")

        # Check configured daily capacity.
        capacity = db.execute(
            """
            SELECT max_walkins
            FROM office_capacity
            WHERE service_id = ?
              AND capacity_date = ?
            """,
            (service_id, queue_date),
        ).fetchone()

        if capacity is None:
            raise ValueError(
                "Walk-in capacity has not been configured for today."
            )

        # Count active walk-in tickets.
        current_count = db.execute(
            """
            SELECT COUNT(*)
            FROM tickets
            WHERE service_id = ?
              AND queue_date = ?
              AND status IN ('waiting', 'called')
            """,
            (service_id, queue_date),
        ).fetchone()[0]

        if current_count >= capacity["max_walkins"]:
            raise ValueError("Walk-in capacity is full.")

        # Generate the next queue number.
        next_number = db.execute(
            """
            SELECT COALESCE(MAX(queue_number), 0) + 1
            FROM tickets
            WHERE service_id = ?
              AND queue_date = ?
            """,
            (service_id, queue_date),
        ).fetchone()[0]

        # Generate separate reference and cancellation codes.
        reference_code = generate_booking_code()
        cancellation_code = generate_booking_code()

        reference_hash = hash_booking_code(reference_code)
        cancellation_hash = hash_booking_code(cancellation_code)

        # Encrypt contact information before storing it.
        encrypted_contact = (
            encrypt_field(contact)
            if contact is not None
            else None
        )

        # Store the ticket.
        cursor = db.execute(
            """
            INSERT INTO tickets (
                service_id,
                student_id,
                student_name,
                contact_encrypted,
                queue_date,
                queue_number,
                reference_code_hash,
                cancellation_code_hash
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                service_id,
                student_id,
                student_name,
                encrypted_contact,
                queue_date,
                next_number,
                reference_hash,
                cancellation_hash,
            ),
        )

        ticket_id = cursor.lastrowid

        db.commit()

        # Return the original codes once to the caller.
        return {
            "ticket_id": ticket_id,
            "service_id": service_id,
            "queue_date": queue_date,
            "queue_number": next_number,
            "reference_code": reference_code,
            "cancellation_code": cancellation_code,
            "status": "waiting",
        }

    except Exception:
        if db.in_transaction:
            db.rollback()
        raise
