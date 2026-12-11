"""Errors shared across the backend."""


class ApiError(Exception):
    """Raise this anywhere to answer the browser with a clean JSON error."""

    def __init__(self, status, message, code="error", retry_after=None):
        super().__init__(message)
        self.status, self.message, self.code = status, message, code
        self.retry_after = retry_after          # seconds the client must wait (login lockout), or None


class DomainError(Exception):
    """Raised by a repository when a data rule is broken. Services turn these into ApiError."""


class LimitReached(DomainError): ...        # the office's daily number limit is used up
class AlreadyActive(DomainError): ...       # student already holds a waiting/serving number
class ServingInProgress(DomainError): ...   # someone is still being served at this office
class QueueEmpty(DomainError): ...          # nobody is waiting
class NoOneServing(DomainError): ...        # nobody is being served
class NotFound(DomainError): ...
class NotCancellable(DomainError): ...      # ticket is no longer "waiting"
class DuplicateUser(DomainError): ...
class SlotFull(DomainError): ...            # the appointment time already has its maximum bookings
class AlreadyBooked(DomainError): ...       # student already has an upcoming appointment with this office
class NotBookable(DomainError): ...         # appointment is not in "booked" status any more
