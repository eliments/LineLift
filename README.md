# LineLift

Web-based queue and appointment management system for CSPC campus offices
(Registrar, Cashier, ID Validation).

## Parts
* `frontend/` - the app, built with **Flet** (Python). Dashboard, sign-in, student, staff and admin screens. See `frontend/README.md`
* `backend/` - **Flask** API: accounts, RBAC, queue rules, closed days, reports. Uses a SQLite database (`backend/linelift.db`, created on first start). See `backend/README.md`
* `index.html`, `css/`, `js/`, `assets/` - the first HTML/JavaScript prototype of the screens, kept for reference. It keeps its data in the browser and does not use the backend

## Run it
Start the backend, then the app (full steps are in `frontend/README.md`):

    cd backend  && pip install -r requirements.txt && python app.py      # terminal 1
    cd frontend && pip install -r requirements.txt && python main.py     # terminal 2

## Demo accounts

|Role|Username / ID|Password|
|-|-|-|
|Admin|admin|admin123|
|Staff|registrar, cashier, idvalidation|staff123|
|Student|2412345|student123|

Students can register their own account (student role only).

## Notes
The backend holds all the rules and the permission checks (RBAC), so the Flet app only shows what the
server allows. Data is saved in a SQLite database file (`backend/linelift.db`) and survives restarts. The database layer is
plugged in through `backend/linelift/repository.py` (see `backend/README.md`). After 5 wrong passwords, sign-in is
locked for 30 seconds.
