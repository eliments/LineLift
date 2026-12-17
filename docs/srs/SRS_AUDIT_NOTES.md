# LineLift SRS Audit Notes

## Purpose
This document records implementation findings and corrections required before finalizing the Software Requirements Specification (SRS) for the CS 3110 Capstone Manuscript.

## 1. Requirement ID Conflicts
The implemented functional requirements REQ-F-001 through REQ-F-024 are already assigned to system features.

The deferred-features table must not reuse these identifiers.

Correction: Use a separate identifier prefix for deferred requirements, such as REQ-D-001 through REQ-D-005.

## 2. Authentication and Password Requirements

### 2.1 Access Token Expiry
- Previous manuscript statement: Eight hours.
- Verified implementation: JWT access tokens expire after 15 minutes.

### 2.2 Login Throttling
Verified implementation:
- Five failed login attempts within a 300-second window.
- Initial lockout duration: 60 seconds.
- Subsequent lockouts escalate by 60 seconds per consecutive lockout level.
- Successful authentication resets the failure and escalation state.
- Throttle state is maintained in memory.

### 2.3 Password Validation
Verified implementation:
- Minimum password length: 12 characters.
- Maximum password length: 72 UTF-8 bytes.
- Common passwords on the configured blocklist are rejected.
- Password hashing uses bcrypt with 12 rounds.

### 2.4 Password Storage
The requirement must state that password hashes are stored securely and are never included in user-facing API responses. It must not say that password hashes are never stored.

## 3. Database Structure

The SQLite repository defines seven tables:

| Table | Purpose |
|---|---|
| users | User accounts, roles, password hashes, account status, encrypted contact information |
| offices | Office information and queue/appointment capacity |
| office_services | Services associated with offices |
| tickets | Queue tickets and processing status |
| appointments | Appointment bookings and check-in status |
| closures | Office closure dates |
| revoked_tokens | Revoked JWT identifiers and expiry information |

### Verified database constraints
- User roles are restricted to student, staff, admin, and auditor.
- User active status is restricted to 0 or 1.
- Ticket statuses are restricted to waiting, serving, done, no_show, and cancelled.
- Appointment statuses are restricted to booked, checked_in, and cancelled.
- Ticket numbers are unique per office and day.
- Indexes support ticket and appointment queries.
- SQLite foreign-key enforcement is enabled.
- Not every logical relationship has a declared foreign-key constraint.

## 4. API Architecture

The backend uses Flask and five Blueprints:

- Authentication
- Public information
- Queue operations
- Appointment operations
- Administration

The public, authentication, queue, and appointment Blueprints use the `/api` prefix. The administration Blueprint uses `/api/admin`.

The API client is implemented in `src/linelift/api.py` using HTTPX.

Verified client behavior:
- HTTP client timeout: 8 seconds.
- Bearer-token authentication through the Authorization header.
- Centralized request handling.
- Custom ApiError exception handling.
- Short-lived request cache with a default one-second TTL.
- Cache invalidation support.

The frontend communicates with the backend through the shared Api class rather than having individual screens communicate directly with the server.

## 5. Frontend Configuration

Source: `src/linelift/config.py`

- Default backend URL: `http://127.0.0.1:5000/api`
- API URL override: `LINELIFT_API`
- Default live refresh interval: 3 seconds.
- Polling override: `LINELIFT_POLL`
- Default application mode: desktop.
- Browser mode is configurable using `LINELIFT_VIEW`.
- Default web port: 8550.
- Demo notice is enabled by default.

The three-second polling interval and one-second API cache are separate settings and must not be confused.

## 6. Backend Configuration and Constraints

Source: `backend/config.py`

- JWT access-token lifetime: 15 minutes.
- Timezone: Asia/Manila.
- Maximum request body: 64 KiB.
- Appointment hours: 08:00–17:00.
- Lunch break: 12:00–13:00.
- Appointment slot duration: 30 minutes.
- Booking horizon: 14 days.
- Early check-in window: 15 minutes.
- Initial login lockout: 60 seconds.
- Default repository: SQLite.
- Default database file: `backend/linelift.db`.

Production deployment qualifications:
- Configure a persistent secret using LINELIFT_SECRET.
- Configure a persistent Fernet encryption key using FIELD_KEY.
- Disable demo account seeding using LINELIFT_SEED_DEMO=0.
- Review and restrict CORS origins for the deployment environment.

## 7. Existing Backend Verification Tests

The following test modules exist:

- `backend/tests/test_auth_rbac.py`
- `backend/tests/test_appointments.py`
- `backend/tests/test_queue.py`
- `backend/tests/test_calendar.py`
- `backend/tests/test_sqlite_repo.py`
- `backend/tests/test_backup.py`

The latest recorded full backend test run passed 141 tests.

Existing tests cover authentication, authorization, appointments, queue processing, calendar closures, SQLite persistence, and backup/restore behavior.

Requirement-to-test mappings must use actual test functions and must not invent test identifiers or claim that untested behavior has passed.

## 8. Backup and Restore

The backup implementation is located in `backend/linelift/backup.py`.

Verified behavior includes:
- Creating database backups.
- Checking database integrity.
- Preventing accidental overwrite of existing destinations.
- Restoring to a separate destination file.
- Verifying the restored database.
- Cleaning up incomplete restore destinations.

The restore operation does not automatically switch the running application to the restored database.

## 9. Architecture Accuracy

The frontend uses a shared API client and screen modules.

Do not claim strict Model-View-ViewModel (MVVM) separation unless separately implemented and verified.

Do not claim complete audit-event coverage merely because an audit-chain verification component exists.

## 10. Additional Accuracy Checks

Before finalizing the SRS:
- Verify every functional requirement against the current implementation.
- Ensure every requirement has a unique identifier.
- Ensure every requirement has a measurable fit criterion.
- Link every requirement to an actual verification method and test case.
- Verify database constraints and relationships against the actual schema.
- Do not claim full audit logging, accessibility compliance, or production HTTPS unless supported by evidence.
- Keep deferred features separate from implemented functional requirements.
- Distinguish implemented behavior from proposed or future capabilities.

## 11. Status

Initial implementation audit completed for authentication, database structure, API architecture, frontend configuration, backend configuration, and existing backend test inventory.

Remaining work includes requirement-by-requirement verification, complete traceability mapping, UML preparation, and final SRS integration into the CS 3110 manuscript.
