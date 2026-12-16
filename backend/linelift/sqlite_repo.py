
"""SQLite Repository: the real database. Uses only Python's built-in sqlite3.

Data survives restarts. Writes use BEGIN IMMEDIATE to protect concurrent
queue, appointment, and capacity operations.
"""
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from .errors import (
    AlreadyActive,
    AlreadyBooked,
    DuplicateUser,
    LimitReached,
    NoOneServing,
    NotBookable,
    NotCancellable,
    NotFound,
    QueueEmpty,
    ServingInProgress,
    SlotFull,
)
from .memory_repo import DEFAULT_OFFICES
from .repository import Repository, queue_key


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    username          TEXT PRIMARY KEY,
    name              TEXT NOT NULL,
    role              TEXT NOT NULL CHECK (role IN ('student', 'staff', 'admin', 'auditor')),
    office            TEXT,
    password_hash     TEXT NOT NULL,
    is_active         INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    contact_encrypted TEXT
);

CREATE TABLE IF NOT EXISTS offices (
    id            TEXT PRIMARY KEY,
    name          TEXT NOT NULL,
    capacity      INTEGER NOT NULL,
    avg_minutes   INTEGER NOT NULL,
    slot_capacity INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS office_services (
    office_id TEXT NOT NULL REFERENCES offices(id),
    position  INTEGER NOT NULL,
    service   TEXT NOT NULL,
    PRIMARY KEY (office_id, position)
);

CREATE TABLE IF NOT EXISTS tickets (
    id             TEXT PRIMARY KEY,
    office         TEXT NOT NULL REFERENCES offices(id),
    number         INTEGER NOT NULL,
    day            TEXT NOT NULL,
    name           TEXT,
    student_id     TEXT,
    service        TEXT,
    status         TEXT NOT NULL CHECK (status IN ('waiting', 'serving', 'done', 'no_show', 'cancelled')),
    walk_in        INTEGER NOT NULL DEFAULT 0,
    created_at     TEXT,
    called_at      TEXT,
    done_at        TEXT,
    appointment_id TEXT,
    slot_start     TEXT,
    UNIQUE (office, day, number)
);

CREATE INDEX IF NOT EXISTS ix_tickets_day_office ON tickets (day, office, status);
CREATE INDEX IF NOT EXISTS ix_tickets_student ON tickets (student_id, day);

CREATE TABLE IF NOT EXISTS appointments (
    id         TEXT PRIMARY KEY,
    office     TEXT NOT NULL REFERENCES offices(id),
    day        TEXT NOT NULL,
    start      TEXT NOT NULL,
    "end"      TEXT NOT NULL,
    student_id TEXT NOT NULL,
    name       TEXT,
    service    TEXT,
    status     TEXT NOT NULL CHECK (status IN ('booked', 'checked_in', 'cancelled')),
    ticket_id  TEXT,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_appt_office_start ON appointments (office, start, status);
CREATE INDEX IF NOT EXISTS ix_appt_student ON appointments (student_id, status);
CREATE INDEX IF NOT EXISTS ix_appt_day ON appointments (day);

CREATE TABLE IF NOT EXISTS closures (
    date TEXT PRIMARY KEY,
    name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS revoked_tokens (
    jti        TEXT PRIMARY KEY,
    expires_at INTEGER
);
"""

ACTIVE = ("waiting", "serving")
OFFICE_FIELDS = {"name", "capacity", "avg_minutes", "slot_capacity"}
_STAMP = "%Y-%m-%dT%H:%M:%S.%f"


class SQLiteRepository(Repository):
    def __init__(self, path=":memory:", timezone_name="Asia/Manila"):
        self._tz = ZoneInfo(timezone_name)
        self._lock = threading.RLock()

        self._db = sqlite3.connect(
            path,
            check_same_thread=False,
            isolation_level=None,
            timeout=15,
        )
        self._db.row_factory = sqlite3.Row
        self._db.execute("PRAGMA foreign_keys = ON")

        if path != ":memory:":
            self._db.execute("PRAGMA journal_mode = WAL")

        self._db.executescript(SCHEMA)
        self._migrate_user_roles()
        self._seed_offices()

    def _migrate_user_roles(self):
        """Support Auditor, account activation, and encrypted contact storage."""
        with self._tx() as db:
            row = db.execute(
                "SELECT sql FROM sqlite_master WHERE type = ? AND name = ?",
                ("table", "users"),
            ).fetchone()

            if not row:
                return

            table_sql = row["sql"] or ""
            columns = {
                column["name"]
                for column in db.execute("PRAGMA table_info(users)").fetchall()
            }

            has_auditor = "'auditor'" in table_sql
            has_active = "is_active" in columns
            has_contact = "contact_encrypted" in columns

            if not has_auditor:
                active_value = "is_active" if has_active else "1"
                contact_value = (
                    "contact_encrypted" if has_contact else "NULL"
                )

                db.execute("""
                    CREATE TABLE users_new (
                        username TEXT PRIMARY KEY,
                        name TEXT NOT NULL,
                        role TEXT NOT NULL CHECK (
                            role IN ('student', 'staff', 'admin', 'auditor')
                        ),
                        office TEXT,
                        password_hash TEXT NOT NULL,
                        is_active INTEGER NOT NULL DEFAULT 1
                            CHECK (is_active IN (0, 1)),
                        contact_encrypted TEXT
                    )
                """)

                db.execute(f"""
                    INSERT INTO users_new (
                        username,
                        name,
                        role,
                        office,
                        password_hash,
                        is_active,
                        contact_encrypted
                    )
                    SELECT
                        username,
                        name,
                        role,
                        office,
                        password_hash,
                        {active_value},
                        {contact_value}
                    FROM users
                """)

                db.execute("DROP TABLE users")
                db.execute("ALTER TABLE users_new RENAME TO users")

            else:
                if not has_active:
                    db.execute("""
                        ALTER TABLE users
                        ADD COLUMN is_active INTEGER NOT NULL DEFAULT 1
                        CHECK (is_active IN (0, 1))
                    """)

                if not has_contact:
                    db.execute("""
                        ALTER TABLE users
                        ADD COLUMN contact_encrypted TEXT
                    """)

    # ---- plumbing ------------------------------------------------------------

    @contextmanager
    def _tx(self):
        """Run a write transaction with SQLite's write lock acquired first."""
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            try:
                yield self._db
            except BaseException:
                self._db.execute("ROLLBACK")
                raise
            else:
                self._db.execute("COMMIT")

    def _all(self, sql, args=()):
        with self._lock:
            return self._db.execute(sql, args).fetchall()

    def _one(self, sql, args=()):
        with self._lock:
            return self._db.execute(sql, args).fetchone()

    def _to_text(self, value):
        if value is None:
            return None
        if value.tzinfo is None:
            value = value.replace(tzinfo=self._tz)
        return value.astimezone(timezone.utc).strftime(_STAMP)

    def _to_time(self, value):
        if value is None:
            return None
        return (
            datetime.strptime(value, _STAMP)
            .replace(tzinfo=timezone.utc)
            .astimezone(self._tz)
        )

    def _ticket(self, row):
        if row is None:
            return None

        ticket = dict(row)
        ticket["walk_in"] = bool(ticket["walk_in"])

        for key in ("created_at", "called_at", "done_at", "slot_start"):
            ticket[key] = self._to_time(ticket[key])

        return ticket

    def _appt(self, row):
        if row is None:
            return None

        appointment = dict(row)

        for key in ("start", "end", "created_at"):
            appointment[key] = self._to_time(appointment[key])

        return appointment

    def _seed_offices(self):
        with self._tx() as db:
            if db.execute("SELECT 1 FROM offices LIMIT 1").fetchone():
                return

            for office in DEFAULT_OFFICES:
                db.execute(
                    """
                    INSERT INTO offices
                    (id, name, capacity, avg_minutes, slot_capacity)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        office["id"],
                        office["name"],
                        office["capacity"],
                        office["avg_minutes"],
                        office["slot_capacity"],
                    ),
                )

                db.executemany(
                    """
                    INSERT INTO office_services
                    (office_id, position, service)
                    VALUES (?, ?, ?)
                    """,
                    [
                        (office["id"], index, service)
                        for index, service in enumerate(office["services"])
                    ],
                )

    def close(self):
        with self._lock:
            self._db.close()

    # ---- users ---------------------------------------------------------------

    def get_user(self, username):
        row = self._one(
            "SELECT * FROM users WHERE username = ?",
            (username,),
        )
        return dict(row) if row else None

    def create_user(self, user):
        try:
            with self._tx() as db:
                db.execute(
                    """
                    INSERT INTO users (
                        username,
                        name,
                        role,
                        office,
                        password_hash,
                        is_active,
                        contact_encrypted
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        user["username"],
                        user["name"],
                        user["role"],
                        user.get("office"),
                        user["password_hash"],
                        int(user.get("is_active", True)),
                        user.get("contact_encrypted"),
                    ),
                )
        except sqlite3.IntegrityError:
            raise DuplicateUser(user["username"])

    def list_users(self):
        return [
            dict(row)
            for row in self._all("SELECT * FROM users ORDER BY rowid")
        ]

    def delete_user(self, username):
        with self._tx() as db:
            return (
                db.execute(
                    "DELETE FROM users WHERE username = ?",
                    (username,),
                ).rowcount
                > 0
            )

    def update_password_hash(self, username, password_hash):
        with self._tx() as db:
            return (
                db.execute(
                    "UPDATE users SET password_hash = ? WHERE username = ?",
                    (password_hash, username),
                ).rowcount
                > 0
            )

    def set_user_active(self, username, is_active):
        with self._tx() as db:
            return (
                db.execute(
                    "UPDATE users SET is_active = ? WHERE username = ?",
                    (int(bool(is_active)), username),
                ).rowcount
                > 0
            )

    # ---- offices -------------------------------------------------------------

    def _office(self, row):
        office = dict(row)
        office["services"] = [
            item["service"]
            for item in self._db.execute(
                """
                SELECT service
                FROM office_services
                WHERE office_id = ?
                ORDER BY position
                """,
                (office["id"],),
            )
        ]
        return office

    def list_offices(self):
        with self._lock:
            return [
                self._office(row)
                for row in self._db.execute(
                    "SELECT * FROM offices ORDER BY rowid"
                )
            ]

    def get_office(self, office_id):
        with self._lock:
            row = self._db.execute(
                "SELECT * FROM offices WHERE id = ?",
                (office_id,),
            ).fetchone()

            return self._office(row) if row else None

    def update_office(self, office_id, **fields):
        bad = set(fields) - OFFICE_FIELDS
        if bad:
            raise ValueError(
                f"Cannot update office fields: {sorted(bad)}"
            )

        with self._tx() as db:
            if fields:
                cur = db.execute(
                    "UPDATE offices SET "
                    + ", ".join(f"{key} = ?" for key in fields)
                    + " WHERE id = ?",
                    (*fields.values(), office_id),
                )

                if cur.rowcount == 0:
                    raise KeyError(office_id)

            elif not db.execute(
                "SELECT 1 FROM offices WHERE id = ?",
                (office_id,),
            ).fetchone():
                raise KeyError(office_id)

        return self.get_office(office_id)

    # ---- tickets: ATOMIC -----------------------------------------------------

    @staticmethod
    def _next_number(db, office_id, day):
        return db.execute(
            """
            SELECT COALESCE(MAX(number), 0) + 1
            FROM tickets
            WHERE office = ? AND day = ?
            """,
            (office_id, day),
        ).fetchone()[0]

    @staticmethod
    def _active_for(db, student_id, day):
        return db.execute(
            """
            SELECT 1 FROM tickets
            WHERE student_id = ? AND day = ?
            AND status IN ('waiting', 'serving')
            """,
            (student_id, day),
        ).fetchone() is not None

    def issue_ticket(self, office_id, day, name, student_id, service, walk_in, now):
        with self._tx() as db:
            office = db.execute(
                "SELECT capacity FROM offices WHERE id = ?",
                (office_id,),
            ).fetchone()

            if office is None:
                raise NotFound(office_id)

            issued = db.execute(
                """
                SELECT COUNT(*) FROM tickets
                WHERE office = ? AND day = ?
                AND status != 'cancelled'
                AND appointment_id IS NULL
                """,
                (office_id, day),
            ).fetchone()[0]

            if issued >= office["capacity"]:
                raise LimitReached(office_id)

            if not walk_in and self._active_for(db, student_id, day):
                raise AlreadyActive(student_id)

            ticket_id = uuid.uuid4().hex[:12]

            db.execute(
                """
                INSERT INTO tickets (
                    id, office, number, day, name, student_id,
                    service, status, walk_in, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, 'waiting', ?, ?)
                """,
                (
                    ticket_id,
                    office_id,
                    self._next_number(db, office_id, day),
                    day,
                    name,
                    student_id,
                    service,
                    int(bool(walk_in)),
                    self._to_text(now),
                ),
            )

            return self._ticket(
                db.execute(
                    "SELECT * FROM tickets WHERE id = ?",
                    (ticket_id,),
                ).fetchone()
            )

    def cancel_ticket(self, ticket_id, now):
        with self._tx() as db:
            row = db.execute(
                "SELECT status FROM tickets WHERE id = ?",
                (ticket_id,),
            ).fetchone()

            if row is None:
                raise NotFound(ticket_id)

            if row["status"] != "waiting":
                raise NotCancellable(ticket_id)

            db.execute(
                "UPDATE tickets SET status = 'cancelled' WHERE id = ?",
                (ticket_id,),
            )

            return self._ticket(
                db.execute(
                    "SELECT * FROM tickets WHERE id = ?",
                    (ticket_id,),
                ).fetchone()
            )

    def call_next(self, office_id, day, now):
        with self._tx() as db:
            if db.execute(
                """
                SELECT 1 FROM tickets
                WHERE office = ? AND day = ? AND status = 'serving'
                """,
                (office_id, day),
            ).fetchone():
                raise ServingInProgress(office_id)

            waiting = [
                self._ticket(row)
                for row in db.execute(
                    """
                    SELECT * FROM tickets
                    WHERE office = ? AND day = ? AND status = 'waiting'
                    """,
                    (office_id, day),
                )
            ]

            if not waiting:
                raise QueueEmpty(office_id)

            chosen = sorted(waiting, key=queue_key)[0]

            db.execute(
                """
                UPDATE tickets
                SET status = 'serving', called_at = ?
                WHERE id = ?
                """,
                (self._to_text(now), chosen["id"]),
            )

            return self._ticket(
                db.execute(
                    "SELECT * FROM tickets WHERE id = ?",
                    (chosen["id"],),
                ).fetchone()
            )

    def finish_current(self, office_id, day, status, now):
        with self._tx() as db:
            row = db.execute(
                """
                SELECT id FROM tickets
                WHERE office = ? AND day = ? AND status = 'serving'
                """,
                (office_id, day),
            ).fetchone()

            if row is None:
                raise NoOneServing(office_id)

            db.execute(
                """
                UPDATE tickets
                SET status = ?, done_at = ?
                WHERE id = ?
                """,
                (status, self._to_text(now), row["id"]),
            )

            return self._ticket(
                db.execute(
                    "SELECT * FROM tickets WHERE id = ?",
                    (row["id"],),
                ).fetchone()
            )

    # ---- tickets: reads ------------------------------------------------------

    def get_ticket(self, ticket_id):
        return self._ticket(
            self._one(
                "SELECT * FROM tickets WHERE id = ?",
                (ticket_id,),
            )
        )

    def list_tickets(self, day, office_id=None, statuses=None):
        sql = "SELECT * FROM tickets WHERE day = ?"
        args = [day]

        if office_id is not None:
            sql += " AND office = ?"
            args.append(office_id)

        if statuses is not None:
            statuses = list(statuses)
            sql += f" AND status IN ({','.join('?' * len(statuses))})"
            args += statuses

        return [
            self._ticket(row)
            for row in self._all(
                sql + " ORDER BY office, number",
                args,
            )
        ]

    def active_ticket_for(self, student_id, day):
        return self._ticket(
            self._one(
                """
                SELECT * FROM tickets
                WHERE student_id = ? AND day = ?
                AND status IN ('waiting', 'serving')
                ORDER BY number LIMIT 1
                """,
                (student_id, day),
            )
        )

    def count_issued(self, office_id, day):
        return self._one(
            """
            SELECT COUNT(*) FROM tickets
            WHERE office = ? AND day = ?
            AND status != 'cancelled'
            AND appointment_id IS NULL
            """,
            (office_id, day),
        )[0]

    def clear_tickets(self, day):
        with self._tx() as db:
            db.execute(
                "DELETE FROM tickets WHERE day = ?",
                (day,),
            )
            db.execute(
                """
                UPDATE appointments
                SET status = 'booked', ticket_id = NULL
                WHERE day = ? AND status = 'checked_in'
                """,
                (day,),
            )

    # ---- appointments --------------------------------------------------------

    def book_appointment(
        self, office_id, start, end, name, student_id,
        service, capacity, now
    ):
        with self._tx() as db:
            taken = db.execute(
                """
                SELECT COUNT(*) FROM appointments
                WHERE office = ? AND start = ?
                AND status IN ('booked', 'checked_in')
                """,
                (office_id, self._to_text(start)),
            ).fetchone()[0]

            if taken >= capacity:
                raise SlotFull(office_id)

            if db.execute(
                """
                SELECT 1 FROM appointments
                WHERE office = ? AND student_id = ?
                AND status = 'booked' AND "end" > ?
                """,
                (office_id, student_id, self._to_text(now)),
            ).fetchone():
                raise AlreadyBooked(student_id)

            appt_id = uuid.uuid4().hex[:12]

            db.execute(
                """
                INSERT INTO appointments (
                    id, office, day, start, "end", student_id,
                    name, service, status, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'booked', ?)
                """,
                (
                    appt_id,
                    office_id,
                    start.date().isoformat(),
                    self._to_text(start),
                    self._to_text(end),
                    student_id,
                    name,
                    service,
                    self._to_text(now),
                ),
            )

            return self._appt(
                db.execute(
                    "SELECT * FROM appointments WHERE id = ?",
                    (appt_id,),
                ).fetchone()
            )

    def cancel_appointment(self, appointment_id, now):
        with self._tx() as db:
            row = db.execute(
                "SELECT status FROM appointments WHERE id = ?",
                (appointment_id,),
            ).fetchone()

            if row is None:
                raise NotFound(appointment_id)

            if row["status"] != "booked":
                raise NotCancellable(appointment_id)

            db.execute(
                "UPDATE appointments SET status = 'cancelled' WHERE id = ?",
                (appointment_id,),
            )

            return self._appt(
                db.execute(
                    "SELECT * FROM appointments WHERE id = ?",
                    (appointment_id,),
                ).fetchone()
            )

    def check_in(self, appointment_id, now):
        with self._tx() as db:
            appointment = self._appt(
                db.execute(
                    "SELECT * FROM appointments WHERE id = ?",
                    (appointment_id,),
                ).fetchone()
            )

            if appointment is None:
                raise NotFound(appointment_id)

            if appointment["status"] != "booked":
                raise NotBookable(appointment_id)

            day = now.date().isoformat()

            if self._active_for(db, appointment["student_id"], day):
                raise AlreadyActive(appointment["student_id"])

            ticket_id = uuid.uuid4().hex[:12]

            db.execute(
                """
                INSERT INTO tickets (
                    id, office, number, day, name, student_id,
                    service, status, walk_in, created_at,
                    appointment_id, slot_start
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, 'waiting', 0, ?, ?, ?)
                """,
                (
                    ticket_id,
                    appointment["office"],
                    self._next_number(db, appointment["office"], day),
                    day,
                    appointment["name"],
                    appointment["student_id"],
                    appointment["service"],
                    self._to_text(now),
                    appointment["id"],
                    self._to_text(appointment["start"]),
                ),
            )

            db.execute(
                """
                UPDATE appointments
                SET status = 'checked_in', ticket_id = ?
                WHERE id = ?
                """,
                (ticket_id, appointment["id"]),
            )

            return (
                self._appt(
                    db.execute(
                        "SELECT * FROM appointments WHERE id = ?",
                        (appointment["id"],),
                    ).fetchone()
                ),
                self._ticket(
                    db.execute(
                        "SELECT * FROM tickets WHERE id = ?",
                        (ticket_id,),
                    ).fetchone()
                ),
            )

    def get_appointment(self, appointment_id):
        return self._appt(
            self._one(
                "SELECT * FROM appointments WHERE id = ?",
                (appointment_id,),
            )
        )

    def list_appointments(
        self, day=None, office_id=None, student_id=None, from_day=None
    ):
        where = []
        args = []

        for clause, value in (
            ("day = ?", day),
            ("office = ?", office_id),
            ("student_id = ?", student_id),
            ("day >= ?", from_day),
        ):
            if value is not None:
                where.append(clause)
                args.append(value)

        sql = "SELECT * FROM appointments"

        if where:
            sql += " WHERE " + " AND ".join(where)

        return [
            self._appt(row)
            for row in self._all(
                sql + " ORDER BY start, created_at",
                args,
            )
        ]

    # ---- closed days ---------------------------------------------------------

    def has_closures(self):
        return self._one(
            "SELECT 1 FROM closures LIMIT 1"
        ) is not None

    def list_closures(self):
        return [
            {"date": row["date"], "name": row["name"]}
            for row in self._all(
                "SELECT * FROM closures ORDER BY date"
            )
        ]

    def add_closure(self, date_iso, name):
        with self._tx() as db:
            return (
                db.execute(
                    """
                    INSERT OR IGNORE INTO closures (date, name)
                    VALUES (?, ?)
                    """,
                    (date_iso, name),
                ).rowcount
                > 0
            )

    def remove_closure(self, date_iso):
        with self._tx() as db:
            return (
                db.execute(
                    "DELETE FROM closures WHERE date = ?",
                    (date_iso,),
                ).rowcount
                > 0
            )

    # ---- logged-out tokens ---------------------------------------------------

    def revoke_token(self, jti, expires_at):
        with self._tx() as db:
            db.execute(
                """
                INSERT OR REPLACE INTO revoked_tokens (jti, expires_at)
                VALUES (?, ?)
                """,
                (jti, expires_at),
            )

            db.execute(
                """
                DELETE FROM revoked_tokens
                WHERE expires_at IS NOT NULL AND expires_at < ?
                """,
                (int(datetime.now(timezone.utc).timestamp()),),
            )

    def is_token_revoked(self, jti):
        return self._one(
            "SELECT 1 FROM revoked_tokens WHERE jti = ?",
            (jti,),
        ) is not None
