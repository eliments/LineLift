# LineLift Functional Requirements Audit

**Project:** LineLift – Queue and Appointment Management System  
**Document:** Functional Requirements Implementation Audit  
**Purpose:** Verify the manuscript's functional requirements against the current source code and automated tests.  
**Status:** Initial implementation-to-test mapping completed; targeted verification gaps remain.

## 1. Audit Rules

Each requirement must be checked against:

1. Its actual implementation in the LineLift source code.
2. Its corresponding automated test function, where one exists.
3. Its measurable fit criterion.
4. Its status in the current prototype.

Use these status labels:

- **Implemented:** The required behavior is supported by the implementation and has relevant verification evidence.
- **Partially implemented:** Some required behavior exists, but part of the requirement remains incomplete or unverified.
- **Deferred:** The feature is intentionally excluded from the current release.

A test function name is not proof that every detail of a requirement is covered. The test's actual assertions must also be reviewed.

## 2. Functional Requirements Audit

### 2.1 Registration and Authentication

| Requirement | Manuscript feature | Relevant implementation / test evidence | Audit status |
|---|---|---|---|
| REQ-F-001 | Register a student account | `backend/linelift/auth.py`; `test_register_rules` | Implemented; student IDs must contain at least 7 lowercase alphanumeric characters and at least one digit. Invalid formats are rejected, valid registration is accepted, and self-registration always assigns the student role. |
| REQ-F-002 | Ensure public registration assigns the student role | `test_register_makes_a_student_even_if_role_is_sent` | Implemented; public registration assigns the student role even when another role is submitted. |
| REQ-F-003 | Authenticate users and issue time-limited access tokens | `backend/linelift/auth.py`; `test_me_and_logout_revokes_token`; `test_jwt_access_token_expires_after_15_minutes`; `test_expired_jwt_is_rejected` | Implemented; access tokens expire after 15 minutes, expired tokens are rejected, and logout revokes the token. |
| REQ-F-004 | Limit repeated failed login attempts | `backend/linelift/auth.py`; `test_five_wrong_passwords_lock_login_for_60_seconds`; `test_lockout_escalates_and_successful_login_resets_progression`; `test_lockout_is_per_account_and_a_good_login_resets_the_count` | Implemented; five failed attempts within the 300-second window trigger an initial 60-second lockout, with escalating lockout periods and successful-login reset. |

### 2.2 Office and Appointment Management

| Requirement | Manuscript feature | Relevant implementation / test evidence | Audit status |
|---|---|---|---|
| REQ-F-005 | View available offices and services | `backend/linelift/queue_service.py`: `board()` and `office_view()`; `src/linelift/api.py`: `board()`; `src/linelift/screens/student.py`: `TicketPanel` and appointment booking screen | Implemented; the public board endpoint supplies office and service information. Automated tests access the board, but do not explicitly verify the complete office and service listing. |
| REQ-F-006 | Display available booking dates | `backend/linelift/appointment_service.py`: `bookable_days()` and `_check_day()`; `backend/linelift/calendar_service.py`: `closed_reason()`; `backend/config.py`: `APPT_DAYS_AHEAD = 14`; `backend/linelift/routes/appointments.py`: `GET /booking/days`; `backend/tests/test_appointments.py`: `test_days_and_slots` | Implemented; returns open dates within the 14-day booking horizon and rejects dates beyond it. |
| REQ-F-007 | Display available appointment slots and capacity | `backend/linelift/appointment_service.py`: `make_slots()` and `slots_for()`; `backend/config.py`: office hours, lunch break, 30-minute slots; `backend/tests/test_appointments.py`: `test_days_and_slots`, `test_slots_today_hide_times_that_already_passed`, `test_a_time_fills_up_and_cancelling_frees_it`, and `test_a_time_cannot_be_overbooked_when_many_race` | Implemented; displays available time slots, remaining capacity, and prevents booking full or elapsed slots. |
| REQ-F-008 | Book an appointment | `backend/linelift/appointment_service.py`: `book()`; `backend/linelift/sqlite_repo.py`: `book_appointment()`; `backend/linelift/routes/appointments.py`: `POST /appointments`; `backend/tests/test_appointments.py`: `test_book_and_list_and_cancel`, `test_booking_rules`, `test_one_upcoming_appointment_per_office`, `test_a_time_fills_up_and_cancelling_frees_it`, and `test_a_time_cannot_be_overbooked_when_many_race` | Implemented; validates appointment details, saves bookings transactionally, and prevents duplicate upcoming appointments and overbooking. |
| REQ-F-009 | View personal appointments | `backend/linelift/appointment_service.py`: `my_appointments()` and `view()`; `backend/linelift/routes/appointments.py`: `GET /appointments/mine`; `src/linelift/api.py`: `my_appointments()`; `backend/tests/test_appointments.py`: `test_book_and_list_and_cancel` and `test_cannot_touch_someone_elses_appointment` | Implemented; retrieves only the authenticated student's appointments, displays appointment details and status, and excludes cancelled appointments. |
| REQ-F-010 | Cancel own appointment before its start time | `backend/linelift/appointment_service.py`: `cancel()` and `_own()`; `backend/linelift/sqlite_repo.py`: `cancel_appointment()`; `backend/linelift/routes/appointments.py`: `DELETE /appointments/<appointment_id>`; `backend/tests/test_appointments.py`: `test_book_and_list_and_cancel` and `test_cannot_touch_someone_elses_appointment` | Implemented; enforces appointment ownership, rejects cancellation when the appointment has started, and saves successful cancellations in SQLite. Automated tests cover normal cancellation and ownership, but do not directly test the after-start rejection. |
| REQ-F-011 | Check in for an eligible appointment | `test_check_in_window_priority_and_daily_limit`; `test_missed_appointment_cannot_check_in`; `test_check_in_blocked_when_student_already_has_a_number` | Implemented |

### 2.3 Queue Operations

| Requirement | Manuscript feature | Relevant implementation / test evidence | Audit status |
|---|---|---|---|
| REQ-F-012 | Issue a queue ticket | `test_full_flow_student_and_staff` | Implemented |
| REQ-F-013 | Prevent multiple active tickets for one student | `test_one_active_number_per_student_and_cancel_frees_the_slot`; `test_limit_holds_when_many_students_race` | Implemented |
| REQ-F-014 | View the student's ticket and queue status | `queue_service.py`: `my_ticket()` and `ticket_view()`; `GET /tickets/mine`; `test_full_flow_student_and_staff`; `test_wait_estimate_and_near_alert` | Implemented; displays ticket status, office name, people ahead, estimated waiting time, near-turn alert, current serving number, and required documents. |
| REQ-F-015 | Cancel an eligible queue ticket | `test_one_active_number_per_student_and_cancel_frees_the_slot`; `test_cannot_cancel_someone_elses_or_a_served_number` | Implemented |
| REQ-F-016 | Staff can access only their assigned office queue | `routes/queue.py`: `office_queue()`, `call_next()`, `complete()`, and `walk_in()`; `rbac.py`: `scope_office=True`; `test_staff_limited_to_own_office` | Implemented; office-specific queue viewing, calling, completion, and walk-in operations enforce assigned-office restrictions. |
| REQ-F-017 | Staff can call the next eligible ticket | `test_numbers_are_called_in_order_and_one_at_a_time`; `test_checked_in_appointment_is_called_before_earlier_numbers` | Implemented |
| REQ-F-018 | Staff can complete the current ticket | `queue_service.py`: `finish()`; `sqlite_repo.py`: `finish_current()`; `test_full_flow_student_and_staff`; `test_numbers_are_called_in_order_and_one_at_a_time` | Implemented; accepts only `done` or `no_show` as completion results and records completion through the repository. Automated tests exercise both valid results, but do not directly test rejection of an invalid result. |
| REQ-F-019 | Staff can issue walk-in tickets | `test_walk_in_must_say_which_service_the_student_wants` | Implemented |

### 2.4 Administration and Reporting

| Requirement | Manuscript feature | Relevant implementation / test evidence | Audit status |
|---|---|---|---|
| REQ-F-020 | Update office queue and appointment capacity settings | `routes/admin.py`: `update_office()`; `test_daily_limit_set_by_admin`; `test_admin_cannot_run_the_queue_and_staff_cannot_set_capacity` | Implemented; administrators can update daily capacity (0–1000), average service time (1–120 minutes), and appointment slot capacity (1–100), with input validation. |
| REQ-F-021 | Create and remove office closure dates | `test_admin_adds_and_removes_closure` | Implemented; supports adding and removing closures, rejects duplicate or invalid dates, and blocks queue transactions on closed dates. |
| REQ-F-022 | Generate daily office performance reports | `test_report_counts` | Implemented; report calculates issued tickets, served tickets, no-shows, cancellations, appointments, average waiting time, average service time, and peak hour. Automated tests verify report counts, average service time, and peak hour, but do not explicitly assert average waiting time. |
| REQ-F-023 | Create and manage staff, administrator, and auditor accounts | `test_admin_creates_staff_and_cannot_remove_self`; `test_admin_can_create_auditor`; `test_admin_can_deactivate_and_reactivate_staff`; `test_deactivated_account_cannot_login`; `test_deactivated_account_loses_existing_jwt_access`; `test_admin_cannot_deactivate_own_account`; `test_admin_can_deactivate_another_admin`; `test_inactive_admin_can_be_deleted_if_another_admin_is_active`; `test_inactive_admin_cannot_access_admin_routes` | Implemented; supports account creation, activation, deactivation, and deletion, with safeguards against self-deactivation, self-deletion, and removing the last active administrator. |
| REQ-F-024 | Reset the current day's queue | `test_admin_reset_today`; `test_reset_today_puts_checked_in_appointments_back` | Implemented; clears the current day's queue and returns checked-in appointments to the booked status. |

## 3. Important Manuscript Corrections

1. REQ-F-003 must state that JWT access tokens expire after **15 minutes**, not eight hours.
2. REQ-F-004 must state that the initial lockout is **60 seconds**, following five failed attempts within a 300-second window. Subsequent lockouts escalate.
3. Deferred features must use separate IDs such as `REQ-D-001`, not reuse implemented functional requirement IDs.
4. Existing manuscript test IDs such as `TC-001` to `TC-026` must be mapped to real test cases and assertions before being retained.
5. Requirements that are only partially verified must not be presented as fully verified without further inspection.

## 4. Automated Test Inventory

The current backend test modules are:

- `backend/tests/test_auth_rbac.py`
- `backend/tests/test_appointments.py`
- `backend/tests/test_backup.py`
- `backend/tests/test_calendar.py`
- `backend/tests/test_queue.py`
- `backend/tests/test_sqlite_repo.py`

The latest recorded full backend test run completed with **141 passed**.

This result confirms that the recorded backend test suite passed. It does not independently prove that every manuscript requirement has been tested.

## 5. Remaining Audit Work

- Complete the remaining requirement-by-requirement implementation and fit-criterion verification.
- Review test assertions for requirements not yet individually verified.
- Record suitable verification methods for requirements without direct automated test coverage.
- Complete and validate the Requirements Traceability Matrix using the required project inputs and official traceability tool when available.
- Confirm that deferred and partially implemented features are clearly identified.
**Current status:** Initial implementation-to-test mapping completed; targeted verification gaps remain.









