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
pytest                             # 24 tests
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
| student | `queue.view`, `ticket.create`, `ticket.cancel.own` |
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
| POST `/api/offices/<id>/walk-in` | staff (own office) | optional `{name, service}` |
| GET `/api/admin/offices` | admin | offices with capacity and minutes per student |
| PATCH `/api/admin/offices/<id>` | admin | `{capacity, avg_minutes}` ("students to accommodate") |
| GET `/api/admin/report?date=` | admin | issued, served, no-shows, cancelled, avg wait, avg service, peak hour |
| POST `/api/admin/reset-today` | admin | clear today's numbers |
| GET / POST `/api/admin/users` | admin | list / create staff or admin accounts |
| DELETE `/api/admin/users/<username>` | admin | remove an account (not yourself or the last admin) |
| POST `/api/admin/closures` | admin | `{date, name}` add a closed day |
| DELETE `/api/admin/closures/<date>` | admin | remove a closed day |

Rules enforced here: one active number per student, the daily limit per office, no numbers or
calling on weekends and holidays, numbers called in order one at a time, cancelling only your own
waiting number, and campus time (`Asia/Manila`) for "today".

## Adding the database (for the teammate who does it)
1. Create a class that subclasses `Repository` (`linelift/repository.py`) and implement every method.
   The docstrings explain what each must do and the shape of the data.
2. Return it from `build_repository()` in `linelift/__init__.py` (the comment there shows how).
3. Run `pytest`. The same tests pass against any correct implementation.

**The four methods marked ATOMIC must run in one database transaction** (or lock the office row):
`issue_ticket`, `cancel_ticket`, `call_next`, `finish_current`. This is what stops 60 students tapping
"Get number" at the same moment from going past the daily limit or getting the same number.
`test_limit_holds_when_many_students_race` checks exactly that.
