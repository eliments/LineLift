-- LineLift identity and access control tables
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
    full_name TEXT NOT NULL,
    pw_hash TEXT NOT NULL,
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    failed_attempts INTEGER NOT NULL DEFAULT 0,
    locked_until TEXT,
    office TEXT,
    contact_encrypted TEXT
);

CREATE TABLE IF NOT EXISTS roles (
    id INTEGER PRIMARY KEY,
    name TEXT UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS permissions (
    id INTEGER PRIMARY KEY,
    name TEXT UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS user_roles (
    user_id INTEGER NOT NULL,
    role_id INTEGER NOT NULL,
    PRIMARY KEY (user_id, role_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (role_id) REFERENCES roles(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS role_permissions (
    role_id INTEGER NOT NULL,
    permission_id INTEGER NOT NULL,
    PRIMARY KEY (role_id, permission_id),
    FOREIGN KEY (role_id) REFERENCES roles(id) ON DELETE CASCADE,
    FOREIGN KEY (permission_id) REFERENCES permissions(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS revoked_tokens (
    jti TEXT UNIQUE NOT NULL,
    expires_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    actor_id INTEGER,
    action TEXT NOT NULL,
    target_type TEXT,
    target_id INTEGER,
    details TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (actor_id) REFERENCES users(id)
);

-- Prevent modification of existing audit records.
CREATE TRIGGER IF NOT EXISTS prevent_audit_log_update
BEFORE UPDATE ON audit_logs
BEGIN
    SELECT RAISE(ABORT, 'Audit logs cannot be modified.');
END;

-- Prevent deletion of existing audit records.
CREATE TRIGGER IF NOT EXISTS prevent_audit_log_delete
BEFORE DELETE ON audit_logs
BEGIN
    SELECT RAISE(ABORT, 'Audit logs cannot be deleted.');
END;


-- ==========================================
-- REGISTRAR QUEUE MANAGEMENT TABLES
-- ==========================================

-- 1. Registrar services
CREATE TABLE IF NOT EXISTS services (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    service_name TEXT NOT NULL UNIQUE,
    description TEXT,
    active INTEGER NOT NULL DEFAULT 1
        CHECK (active IN (0, 1))
);
-- 2. Queue tickets
CREATE TABLE IF NOT EXISTS tickets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    service_id INTEGER NOT NULL,
    student_id TEXT NOT NULL,
    student_name TEXT NOT NULL,
    contact_encrypted TEXT,
    queue_date TEXT NOT NULL,
    queue_number INTEGER NOT NULL,
    reference_code_hash TEXT NOT NULL UNIQUE,
    cancellation_code_hash TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'waiting'
        CHECK (
            status IN (
                'waiting',
                'called',
                'completed',
                'cancelled',
                'no_show'
            )
        ),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (service_id) REFERENCES services(id),
    UNIQUE (service_id, queue_date, queue_number)
);

-- 3. Scheduled appointments
CREATE TABLE IF NOT EXISTS appointments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    service_id INTEGER NOT NULL,
    student_id TEXT NOT NULL,
    student_name TEXT NOT NULL,
    contact_encrypted TEXT,
    appointment_date TEXT NOT NULL,
    appointment_time TEXT NOT NULL,
    reference_code_hash TEXT NOT NULL UNIQUE,
    cancellation_code_hash TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'confirmed'
        CHECK (
            status IN (
                'confirmed',
                'completed',
                'cancelled',
                'no_show'
            )
        ),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (service_id) REFERENCES services(id),
    UNIQUE (appointment_date, appointment_time, student_id)
);

-- 4. Daily office capacity
CREATE TABLE IF NOT EXISTS office_capacity (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    service_id INTEGER NOT NULL,
    capacity_date TEXT NOT NULL,
    max_walkins INTEGER NOT NULL DEFAULT 50
        CHECK (max_walkins >= 0),
    max_appointments INTEGER NOT NULL DEFAULT 20
        CHECK (max_appointments >= 0),

    FOREIGN KEY (service_id) REFERENCES services(id),
    UNIQUE (service_id, capacity_date)
);

CREATE TABLE IF NOT EXISTS appointment_slot_capacity (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    service_id INTEGER NOT NULL,
    appointment_date TEXT NOT NULL,
    appointment_time TEXT NOT NULL,
    max_students INTEGER NOT NULL
        CHECK (max_students >= 0),

    FOREIGN KEY (service_id) REFERENCES services(id),

    UNIQUE (service_id, appointment_date, appointment_time)
);

-- 5. Regular office calendar
CREATE TABLE IF NOT EXISTS office_calendar (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    day_of_week INTEGER NOT NULL UNIQUE
        CHECK (day_of_week BETWEEN 0 AND 6),
    is_open INTEGER NOT NULL DEFAULT 1
        CHECK (is_open IN (0, 1)),
    opening_time TEXT,
    closing_time TEXT,

    CHECK (
        is_open = 0
        OR (
            opening_time IS NOT NULL
            AND closing_time IS NOT NULL
            AND opening_time < closing_time
        )
    )
);

-- 6. Useful indexes
CREATE INDEX IF NOT EXISTS idx_tickets_status
ON tickets(status);

CREATE INDEX IF NOT EXISTS idx_tickets_service_date
ON tickets(service_id, created_at);

CREATE INDEX IF NOT EXISTS idx_appointments_date
ON appointments(appointment_date);

CREATE INDEX IF NOT EXISTS idx_appointments_status
ON appointments(status);

-- ==========================================
-- OFFICE HOLIDAYS AND SPECIAL CLOSURES
-- ==========================================

CREATE TABLE IF NOT EXISTS office_closures (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    closure_date TEXT NOT NULL UNIQUE,
    reason TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);