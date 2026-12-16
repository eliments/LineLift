"""
THE DATABASE SEAM.

Everything in this backend talks to data only through this class. To use a real database
(MySQL, PostgreSQL, ...), write a class that subclasses Repository and implements every
method below, then return it from build_repository() in linelift/__init__.py.
Nothing else in the project needs to change. memory_repo.py is a complete working example.

Data shapes (plain dicts):
  user    {"username", "name", "role": student|staff|admin|auditor, "office": "REG"|None, "password_hash", "is_active": True}
  office  {"id", "name", "capacity", "avg_minutes", "slot_capacity", "services": [str]}
  ticket  {"id", "office", "number", "day": "YYYY-MM-DD", "name", "student_id", "service",
           "status": waiting|serving|done|no_show|cancelled, "walk_in": bool,
           "created_at", "called_at", "done_at",
           "appointment_id": str|None, "slot_start": datetime|None}   (timestamps are timezone-aware datetimes)
  appointment {"id", "office", "day", "start", "end", "student_id", "name", "service",
           "status": booked|checked_in|cancelled, "ticket_id": str|None, "created_at"}
  closure {"date": "YYYY-MM-DD", "name"}

WAITING ORDER: use queue_key() below to order waiting tickets. Students who checked in for an appointment
are served first (by appointment time), then everyone else by number. call_next must follow it.

IMPORTANT: the methods marked ATOMIC must run inside one database transaction (or
lock the office row) so two requests at the same moment can never break a rule, for
example 60 students tapping "Get number" together must not push an office past its limit.
"""
from abc import ABC, abstractmethod


def queue_key(ticket):
    """Sort key for waiting tickets: checked-in appointments first (earliest time), then by number."""
    if ticket.get("slot_start"):
        return (0, ticket["slot_start"], ticket["number"])
    return (1, ticket["number"], 0)


class Repository(ABC):
    # ---- users -------------------------------------------------------------
    @abstractmethod
    def get_user(self, username): """Return the user dict or None."""

    @abstractmethod
    def create_user(self, user): """Save a user. Raise DuplicateUser if the username exists."""

    @abstractmethod
    def list_users(self): """Return all users."""

    @abstractmethod
    def delete_user(self, username): """Delete a user. Return True if it existed."""

    @abstractmethod
    def update_password_hash(self, username, password_hash):
        """Replace a user's password hash. Return True if the user existed."""


    @abstractmethod
    def set_user_active(self, username, is_active):
        """Activate or deactivate an account. Return True if the user existed."""

    # ---- offices -----------------------------------------------------------
    @abstractmethod
    def list_offices(self): """Return all offices."""

    @abstractmethod
    def get_office(self, office_id): """Return the office dict or None."""

    @abstractmethod
    def update_office(self, office_id, **fields): """Update capacity and/or avg_minutes. Return the office."""

    # ---- tickets: ATOMIC operations ---------------------------------------
    @abstractmethod
    def issue_ticket(self, office_id, day, name, student_id, service, walk_in, now):
        """ATOMIC. In one transaction:
        1. count today's tickets of this office that are not cancelled; if count >= capacity raise LimitReached
        2. if walk_in is False and student_id already has a waiting/serving ticket today raise AlreadyActive
        3. number = (highest number ever issued by this office today) + 1  (numbers are never reused)
        4. insert the ticket with status "waiting" and return it."""

    @abstractmethod
    def cancel_ticket(self, ticket_id, now):
        """ATOMIC. Set status "cancelled" only if it is still "waiting". Raise NotFound or NotCancellable."""

    @abstractmethod
    def call_next(self, office_id, day, now):
        """ATOMIC. Raise ServingInProgress if someone is serving. Otherwise take the waiting ticket with
        the lowest number (raise QueueEmpty if none), set it "serving" and called_at=now, return it."""

    @abstractmethod
    def finish_current(self, office_id, day, status, now):
        """ATOMIC. Set the serving ticket to status ("done" or "no_show") with done_at=now and return it.
        Raise NoOneServing if nobody is being served."""

    # ---- tickets: reads ----------------------------------------------------
    @abstractmethod
    def get_ticket(self, ticket_id): """Return the ticket or None."""

    @abstractmethod
    def list_tickets(self, day, office_id=None, statuses=None):
        """Tickets of that day (optionally one office / certain statuses), ordered by office then number."""

    @abstractmethod
    def active_ticket_for(self, student_id, day): """The student's waiting/serving ticket today, or None."""

    @abstractmethod
    def count_issued(self, office_id, day):
        """Tickets issued today that are not cancelled. Tickets from appointment check-ins are NOT counted:
        appointments are outside the daily number limit."""

    @abstractmethod
    def clear_tickets(self, day):
        """Delete all tickets of that day (admin reset) and put that day's checked_in appointments back to booked."""

    # ---- appointments ------------------------------------------------------
    @abstractmethod
    def book_appointment(self, office_id, start, end, name, student_id, service, capacity, now):
        """ATOMIC. In one transaction: if "booked"/"checked_in" appointments of this office starting at `start`
        number >= capacity raise SlotFull; if the student already has a "booked" appointment with this office whose
        end is still in the future raise AlreadyBooked; otherwise insert it with status "booked" and return it."""

    @abstractmethod
    def cancel_appointment(self, appointment_id, now):
        """ATOMIC. Set status "cancelled" only if it is still "booked". Raise NotFound or NotCancellable."""

    @abstractmethod
    def check_in(self, appointment_id, now):
        """ATOMIC. The appointment must be "booked" (else NotBookable; NotFound if missing). If the student already has
        a waiting/serving ticket today raise AlreadyActive. Create a ticket in the office's number sequence that does
        NOT count towards the daily limit, with appointment_id and slot_start set; set the appointment to "checked_in"
        with ticket_id. Return (appointment, ticket)."""

    @abstractmethod
    def get_appointment(self, appointment_id): """Return the appointment or None."""

    @abstractmethod
    def list_appointments(self, day=None, office_id=None, student_id=None, from_day=None):
        """Appointments filtered by exact day, office, student, and/or day >= from_day. Ordered by start."""

    # ---- closed days (holidays and school closures) ------------------------
    @abstractmethod
    def has_closures(self): """True if any closure is stored."""

    @abstractmethod
    def list_closures(self): """Return all closures, sorted by date."""

    @abstractmethod
    def add_closure(self, date_iso, name): """Add a closure. Return False if that date already exists."""

    @abstractmethod
    def remove_closure(self, date_iso): """Remove a closure. Return True if it existed."""

    # ---- logged-out login tokens -------------------------------------------
    @abstractmethod
    def revoke_token(self, jti, expires_at): """Remember that this token id was logged out."""

    @abstractmethod
    def is_token_revoked(self, jti): """True if the token id was logged out."""
