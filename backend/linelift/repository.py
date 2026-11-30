"""
THE DATABASE SEAM.

Everything in this backend talks to data only through this class. To use a real database
(MySQL, PostgreSQL, ...), write a class that subclasses Repository and implements every
method below, then return it from build_repository() in linelift/__init__.py.
Nothing else in the project needs to change. memory_repo.py is a complete working example.

Data shapes (plain dicts):
  user    {"username", "name", "role": student|staff|admin, "office": "REG"|None, "password_hash"}
  office  {"id", "name", "capacity", "avg_minutes", "services": [str]}
  ticket  {"id", "office", "number", "day": "YYYY-MM-DD", "name", "student_id", "service",
           "status": waiting|serving|done|no_show|cancelled, "walk_in": bool,
           "created_at", "called_at", "done_at"}     (timestamps are timezone-aware datetimes)
  closure {"date": "YYYY-MM-DD", "name"}

IMPORTANT: the four methods marked ATOMIC must run inside one database transaction (or
lock the office row) so two requests at the same moment can never break a rule, for
example 60 students tapping "Get number" together must not push an office past its limit.
"""
from abc import ABC, abstractmethod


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
    def count_issued(self, office_id, day): """Tickets issued today that are not cancelled."""

    @abstractmethod
    def clear_tickets(self, day): """Delete all tickets of that day (admin reset)."""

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
