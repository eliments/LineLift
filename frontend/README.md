# LineLift app (Flet)

The screens of LineLift, written in Python with [Flet](https://flet.dev). It talks to the Flask
backend in `../backend` over HTTP (REST API), so the backend must be running first.

## Run it
Open two terminals.

**1. Backend**
```bash
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py                      # API on http://127.0.0.1:5000
```

**2. App**
```bash
cd frontend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt    # needs Python 3.10 or newer
python main.py                     # opens the desktop window
```
To run it in a browser instead (students can open it on a phone):
```bash
LINELIFT_VIEW=web python main.py           # Windows PowerShell:  $env:LINELIFT_VIEW="web"; python main.py
# then open http://localhost:8550
```
`flet run main.py` and `flet run --web main.py` also work.

Demo accounts: `admin / admin123`, `registrar`, `cashier`, `idvalidation` (all `staff123`),
student `2412345 / student123`.

## Settings (environment variables)
| Variable | Default | Meaning |
|---|---|---|
| `LINELIFT_API` | `http://127.0.0.1:5000/api` | where the backend is |
| `LINELIFT_VIEW` | `app` | `app` = desktop window, `web` = browser |
| `LINELIFT_PORT` | `8550` | port in web mode |
| `LINELIFT_POLL` | `3` | seconds between live refreshes (queue board, your number, staff queue) |
| `LINELIFT_SHOW_DEMO` | `1` | show the demo-accounts note on the sign-in page (set `0` for the real deployment) |

## How it is organised
```
main.py            app shell: gradient frame, header/footer, page history (Back), live refresh loop
api.py             the only file that talks to the backend (one method per route)
theme.py           colors, buttons, outlined boxes, the LineLift logo
widgets.py         live queue board, closed-day banner, calendar, Back button
screens/
  home.py          dashboard: logo, Get Started, preview text, development team
  splash.py        loading screen (logo slides in from the left, title from the right)
  auth.py          sign in / register
  student.py       get a number, your number, cancel, book appointments, check in
  staff.py         call next, done / no-show, walk-in (with the service), waiting list, today's appointments (own office only)
  admin.py         capacity and appointments per time, report, closures, accounts, permission matrix, clear today
assets/            CSPC logo, team photos, loading-screen background, LineLift mark
```
Pages follow the same history as the old web version: dashboard, then sign-in, then your role's
screen. Back always returns to the page you were just on.

## Notes
- All rules (who may do what, the daily limit, closed days) are enforced by the backend. The app
  only shows what the server allows and shows the server's error messages.
- The login token is kept in memory only, so you sign in again after restarting the app.
- The queue parts refresh every few seconds by asking the server, so a teammate's action shows up
  on everyone's screen without a reload.
