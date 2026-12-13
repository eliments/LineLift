# LineLift

LineLift is a queue and appointment system for the Registrar, Cashier and ID Validation offices of Camarines Sur Polytechnic Colleges (CSPC), built with Flet.

## Team

- Joseph Ryan Peñaflor
- Carla Eloisa Relorcasa: Queue and Appointment Records, Data Layer, Summary
- Dean Victor Flores: Audit, log, API integration, CI, packaging and release
## Application architecture

The active Flet client lives in `src/linelift/` and is launched through `src/main.py`.
The package separates API access (`api.py`), configuration (`config.py`), presentation
(`theme.py`, `widgets.py`, and `screens/`), and static resources (`assets/`). The Flask
service remains isolated in `backend/` and exposes the API consumed by the client.

### Run locally

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m pip install -r backend/requirements.txt
python backend/app.py
# In a second terminal:
python src/main.py
```

Set `LINELIFT_API` to the backend API base URL when it differs from
`http://127.0.0.1:5000/api`. Set `LINELIFT_VIEW=web` to run the Flet web client.

### Project layout

```text
src/
  main.py                 # application launcher
  app_info.py             # application metadata
  linelift/
    api.py                # backend HTTP client
    config.py             # environment-based settings
    main.py               # Flet application controller
    theme.py              # shared visual theme
    widgets.py            # reusable UI widgets
    screens/              # role-based and public screens
    assets/               # packaged images and static assets
backend/                  # Flask API and persistence layer
tests/                    # client/application tests
backend/tests/            # backend tests
docs/                     # project and release evidence
```
