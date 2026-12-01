# LineLift backend (Flask)

The server side of LineLift: accounts, role-based access control (RBAC), the queue rules,
closed days and reports. **It has no database.** All data goes through one class,
`linelift/repository.py`, so the database can be added later without touching the logic.
Until then an in-memory version (`linelift/memory_repo.py`) runs everything. Its data is lost
when the server stops.

## Run it
```bash
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py                      # http://127.0.0.1:5000/api/health
pytest                             # 40 tests
```
Demo accounts (turn off with `LINELIFT_SEED_DEMO=0`): `admin / admin123`, `registrar`, `cashier`,
`idvalidation` (all `staff123`), student `2412345 / student123`.

Environment variables: `LINELIFT_SECRET` (token signing key, required in production),
`LINELIFT_CORS_ORIGINS` (comma-separated front-end addresses), `LINELIFT_SEED_DEMO`.

## How requests are protected
Log in at `/api/auth/login`, then send `Authorization: Bearer <token>` on every protected route.
Each route names the permission it needs (`@require_permission(...)` in `rbac.py`):

| Role | Permissions |
|---|---|
| student | `queue.view`, `ticket.create`, `ticket.cancel.own`, `appointment.book` |
| staff | `queue.view`, `queue.call`, `queue.complete`, `walkin.issue` (own office only) |
| admin | `queue.view`, `capacity.set`, `reports.view`, `accounts.manage`, `data.reset`, `calendar.manage` |

The role is read from the database on every request, so a removed account loses access at once.
Passwords are hashed (Werkzeug), five wrong logins lock a username+IP for five minutes, logout
revokes the token, and registration can only ever create a student.

## Routes
Errors are always `{"error": {"code": "...", "message": "..."}}`.

| Method & path | Who | What |
|---|---|---|
| GET `/api/health` | anyone | server check |
| GET `/api/board` | anyone | live board: now serving, waiting, slots left per office, today's open/closed status |
| GET `/api/calendar?year=&month=` | anyone | month with closed days and reasons |
| GET `/api/permissions` | anyone | the RBAC matrix |
| POST `/api/auth/register` | anyone | `{username, name, password}` creates a student, returns a token |
| POST `/api/auth/login` | anyone | `{username, password}` returns `{user, token}` |
| POST `/api/auth/logout` | logged in | revokes the token |
| GET `/api/auth/me` | logged in | the signed-in account |
| POST `/api/tickets` | student | `{office, service}` get a number |
| GET `/api/tickets/mine` | logged in | active number, people ahead, estimated wait, "near" alert, documents to bring |
| DELETE `/api/tickets/<id>` | student (owner) | cancel a waiting number |
| GET `/api/offices/<id>/queue` | staff (own office) | serving + waiting list with names |
| POST `/api/offices/<id>/call-next` | staff (own office) | call the next number |
| POST `/api/offices/<id>/complete` | staff (own office) | `{result: "done" or "no_show"}` |
| POST `/api/offices/<id>/walk-in` | staff (own office) | `{service, name?}`. The service is required: the student decides what they need |
| GET `/api/admin/offices` | admin | offices with capacity and minutes per student |
| PATCH `/api/admin/offices/<id>` | admin | `{capacity, avg_minutes, slot_capacity}` ("students to accommodate", wait estimate, bookings per time) |
| GET `/api/admin/report?date=` | admin | issued, served, no-shows, cancelled, avg wait, avg service, peak hour |
| POST `/api/admin/reset-today` | admin | clear today's numbers |
| GET / POST `/api/admin/users` | admin | list / create staff or admin accounts |
| DELETE `/api/admin/users/<username>` | admin | remove an account (not yourself or the last admin) |
| POST `/api/admin/closures` | admin | `{date, name}` add a closed day |
| DELETE `/api/admin/closures/<date>` | admin | remove a closed day |

### Appointments (book a day and time)
| Method & path | Who | What |
|---|---|---|
| GET `/api/booking/days` | logged in | open days the student may book (today up to 14 days ahead; weekends and holidays left out) |
| GET `/api/offices/<id>/slots?date=` | logged in | the times of that day with `left` spots and whether each is bookable |
| POST `/api/appointments` | student | `{office, date, time, service}` book a time (`time` like `09:00`) |
| GET `/api/appointments/mine` | student | upcoming appointments with status, `can_check_in` and `can_cancel` |
| DELETE `/api/appointments/<id>` | student (owner) | cancel before the time starts |
| POST `/api/appointments/<id>/check-in` | student (owner) | on the day, from 15 minutes before the time until it ends: creates the student's queue number |
| GET `/api/offices/<id>/appointments?date=` | staff (own office) | who booked which time, and who has checked in |

How it works:
* Times are 30 minutes long, 8:00 AM to 5:00 PM, with the 12:00 to 1:00 PM lunch break left out. Change them in `config.py` (`APPT_*`).
* Each office accepts a number of bookings per time (`slot_capacity`, set by the admin; default 5, ID Validation 8).
* A student can hold one upcoming appointment per office.
* Checking in creates a normal queue number. It does **not** use up the office's daily limit, and checked-in students are called **first**, ordered by their appointment time, then everyone else by number (see `queue_key` in `repository.py`).
* An appointment that was not checked in before its time ended shows as `missed`. If an admin closes that day later, it shows as `closed`.

Rules enforced here: one active number per student, the daily limit per office, no numbers or
calling on weekends and holidays, numbers called in order one at a time, cancelling only your own
waiting number, and campus time (`Asia/Manila`) for "today".

## Adding the database (for the teammate who does it)
1. Create a class that subclasses `Repository` (`linelift/repository.py`) and implement every method.
   The docstrings explain what each must do and the shape of the data.
2. Return it from `build_repository()` in `linelift/__init__.py` (the comment there shows how).
3. Run `pytest`. The same tests pass against any correct implementation.

**The methods marked ATOMIC must run in one database transaction** (or lock the office row):
`issue_ticket`, `cancel_ticket`, `call_next`, `finish_current`, `book_appointment`, `cancel_appointment`, `check_in`. This is what stops 60 students tapping
"Get number" at the same moment from going past the daily limit or getting the same number.
`test_limit_holds_when_many_students_race` and `test_a_time_cannot_be_overbooked_when_many_race` check exactly that.
The appointment methods are part of the same `Repository` class, and `call_next` must order the waiting tickets with `queue_key`.
