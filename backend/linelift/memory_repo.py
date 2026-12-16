"""In-memory Repository: runs the whole API with no database. Data is lost when the server stops."""
import threading
import uuid

from .errors import (AlreadyActive, AlreadyBooked, DuplicateUser, LimitReached, NoOneServing, NotBookable,
                     NotCancellable, NotFound, QueueEmpty, ServingInProgress, SlotFull)
from .repository import Repository, queue_key

ACTIVE = ("waiting", "serving")

DEFAULT_OFFICES = [
    {"id": "REG", "name": "Registrar", "capacity": 50, "avg_minutes": 6, "slot_capacity": 5,
     "services": ["Request TOR", "Good Moral Certificate", "Certificate of Registration",
                  "Certificate of Enrollment"]},
    {"id": "CSH", "name": "Cashier", "capacity": 50, "avg_minutes": 4, "slot_capacity": 5,
     "services": ["RLE", "Pay Other Fees"]},
    {"id": "IDV", "name": "ID Validation", "capacity": 50, "avg_minutes": 2, "slot_capacity": 8,
     "services": ["ID Validation"]},
]


class MemoryRepository(Repository):
    def __init__(self):
        self._lock = threading.RLock()      # one lock = every ATOMIC method is safe across threads
        self._users, self._tickets, self._closures, self._revoked = {}, {}, {}, {}
        self._appointments = {}
        self._seq = {}                      # (office, day) -> last number issued
        self._offices = {o["id"]: {**o, "services": list(o["services"])} for o in DEFAULT_OFFICES}

    # users
    def get_user(self, username):
        with self._lock:
            u = self._users.get(username)
            return dict(u) if u else None

    def create_user(self, user):
        with self._lock:
            if user["username"] in self._users:
                raise DuplicateUser(user["username"])

            account = dict(user)
            account.setdefault("is_active", True)

            self._users[user["username"]] = account

    def list_users(self):
        with self._lock:
            return [dict(u) for u in self._users.values()]

    def delete_user(self, username):
        with self._lock:
            return self._users.pop(username, None) is not None

    def update_password_hash(self, username, password_hash):
        with self._lock:
            user = self._users.get(username)
            if user is None:
                return False
            user["password_hash"] = password_hash
            return True

    def set_user_active(self, username, is_active):
        with self._lock:
            user = self._users.get(username)

            if user is None:
                return False

            user["is_active"] = bool(is_active)
            return True

    # offices
    def list_offices(self):
        with self._lock:
            return [dict(o) for o in self._offices.values()]

    def get_office(self, office_id):
        with self._lock:
            o = self._offices.get(office_id)
            return dict(o) if o else None

    def update_office(self, office_id, **fields):
        with self._lock:
            self._offices[office_id].update(fields)
            return dict(self._offices[office_id])

    # tickets (atomic)
    def issue_ticket(self, office_id, day, name, student_id, service, walk_in, now):
        with self._lock:
            if self.count_issued(office_id, day) >= self._offices[office_id]["capacity"]:
                raise LimitReached(office_id)
            if not walk_in and self.active_ticket_for(student_id, day):
                raise AlreadyActive(student_id)
            number = self._seq.get((office_id, day), 0) + 1
            self._seq[(office_id, day)] = number
            ticket = {"id": uuid.uuid4().hex[:12], "office": office_id, "number": number, "day": day,
                      "name": name, "student_id": student_id, "service": service, "status": "waiting",
                      "walk_in": walk_in, "created_at": now, "called_at": None, "done_at": None,
                      "appointment_id": None, "slot_start": None}
            self._tickets[ticket["id"]] = ticket
            return dict(ticket)

    def cancel_ticket(self, ticket_id, now):
        with self._lock:
            t = self._tickets.get(ticket_id)
            if not t:
                raise NotFound(ticket_id)
            if t["status"] != "waiting":
                raise NotCancellable(ticket_id)
            t["status"] = "cancelled"
            return dict(t)

    def call_next(self, office_id, day, now):
        with self._lock:
            mine = [t for t in self._tickets.values() if t["office"] == office_id and t["day"] == day]
            if any(t["status"] == "serving" for t in mine):
                raise ServingInProgress(office_id)
            waiting = sorted((t for t in mine if t["status"] == "waiting"), key=queue_key)
            if not waiting:
                raise QueueEmpty(office_id)
            waiting[0].update(status="serving", called_at=now)
            return dict(waiting[0])

    def finish_current(self, office_id, day, status, now):
        with self._lock:
            for t in self._tickets.values():
                if t["office"] == office_id and t["day"] == day and t["status"] == "serving":
                    t.update(status=status, done_at=now)
                    return dict(t)
            raise NoOneServing(office_id)

    # tickets (reads)
    def get_ticket(self, ticket_id):
        with self._lock:
            t = self._tickets.get(ticket_id)
            return dict(t) if t else None

    def list_tickets(self, day, office_id=None, statuses=None):
        with self._lock:
            rows = [t for t in self._tickets.values() if t["day"] == day
                    and (office_id is None or t["office"] == office_id)
                    and (statuses is None or t["status"] in statuses)]
            return [dict(t) for t in sorted(rows, key=lambda t: (t["office"], t["number"]))]

    def active_ticket_for(self, student_id, day):
        with self._lock:
            for t in self._tickets.values():
                if t["student_id"] == student_id and t["day"] == day and t["status"] in ACTIVE:
                    return dict(t)
            return None

    def count_issued(self, office_id, day):
        with self._lock:
            return sum(1 for t in self._tickets.values()
                       if t["office"] == office_id and t["day"] == day and t["status"] != "cancelled"
                       and not t["appointment_id"])

    def clear_tickets(self, day):
        with self._lock:
            for tid in [k for k, t in self._tickets.items() if t["day"] == day]:
                del self._tickets[tid]
            for key in [k for k in self._seq if k[1] == day]:
                del self._seq[key]
            for a in self._appointments.values():
                if a["day"] == day and a["status"] == "checked_in":
                    a.update(status="booked", ticket_id=None)

    # appointments
    def book_appointment(self, office_id, start, end, name, student_id, service, capacity, now):
        with self._lock:
            mine = [a for a in self._appointments.values() if a["office"] == office_id]
            if sum(1 for a in mine if a["start"] == start and a["status"] in ("booked", "checked_in")) >= capacity:
                raise SlotFull(office_id)
            if any(a["student_id"] == student_id and a["status"] == "booked" and a["end"] > now for a in mine):
                raise AlreadyBooked(student_id)
            appt = {"id": uuid.uuid4().hex[:12], "office": office_id, "day": start.date().isoformat(),
                    "start": start, "end": end, "student_id": student_id, "name": name, "service": service,
                    "status": "booked", "ticket_id": None, "created_at": now}
            self._appointments[appt["id"]] = appt
            return dict(appt)

    def cancel_appointment(self, appointment_id, now):
        with self._lock:
            a = self._appointments.get(appointment_id)
            if not a:
                raise NotFound(appointment_id)
            if a["status"] != "booked":
                raise NotCancellable(appointment_id)
            a["status"] = "cancelled"
            return dict(a)

    def check_in(self, appointment_id, now):
        with self._lock:
            a = self._appointments.get(appointment_id)
            if not a:
                raise NotFound(appointment_id)
            if a["status"] != "booked":
                raise NotBookable(appointment_id)
            day = now.date().isoformat()
            if self.active_ticket_for(a["student_id"], day):
                raise AlreadyActive(a["student_id"])
            number = self._seq.get((a["office"], day), 0) + 1
            self._seq[(a["office"], day)] = number
            ticket = {"id": uuid.uuid4().hex[:12], "office": a["office"], "number": number, "day": day,
                      "name": a["name"], "student_id": a["student_id"], "service": a["service"], "status": "waiting",
                      "walk_in": False, "created_at": now, "called_at": None, "done_at": None,
                      "appointment_id": a["id"], "slot_start": a["start"]}
            self._tickets[ticket["id"]] = ticket
            a.update(status="checked_in", ticket_id=ticket["id"])
            return dict(a), dict(ticket)

    def get_appointment(self, appointment_id):
        with self._lock:
            a = self._appointments.get(appointment_id)
            return dict(a) if a else None

    def list_appointments(self, day=None, office_id=None, student_id=None, from_day=None):
        with self._lock:
            rows = [a for a in self._appointments.values()
                    if (day is None or a["day"] == day) and (office_id is None or a["office"] == office_id)
                    and (student_id is None or a["student_id"] == student_id)
                    and (from_day is None or a["day"] >= from_day)]
            return [dict(a) for a in sorted(rows, key=lambda a: (a["start"], a["created_at"]))]

    # closures
    def has_closures(self):
        with self._lock:
            return bool(self._closures)

    def list_closures(self):
        with self._lock:
            return [{"date": d, "name": n} for d, n in sorted(self._closures.items())]

    def add_closure(self, date_iso, name):
        with self._lock:
            if date_iso in self._closures:
                return False
            self._closures[date_iso] = name
            return True

    def remove_closure(self, date_iso):
        with self._lock:
            return self._closures.pop(date_iso, None) is not None

    # tokens
    def revoke_token(self, jti, expires_at):
        with self._lock:
            self._revoked[jti] = expires_at

    def is_token_revoked(self, jti):
        with self._lock:
            return jti in self._revoked
