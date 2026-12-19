# LineLift

LineLift is a queue and appointment system for the Registrar, Cashier, and ID Validation offices of Camarines Sur Polytechnic Colleges (CSPC).

The project uses a Flet client and a Flask backend API.

## Team

- Joseph Ryan Peñaflor: Identity, Access Control, and Encryption
- Carla Eloisa Relorcasa: Queue and Appointment Records, Data Layer, and Summary
- Dean Victor Flores: Audit Log, API Integration, CI, Packaging, and Release

## Requirements

- Python 3.12 or newer
- Git

## Application Architecture

The packaged Flet application is located in `src/linelift/` and is launched through `src/main.py`.

The Flask backend is located in `backend/` and provides authentication, authorization, queue, appointment, and other API services.

The repository also contains a `frontend/` directory with the Flet client and its own requirements file.

## Installation

### 1. Clone the repository

```powershell
git clone <repository-url>
cd LineLift
```

### 2. Create and activate a virtual environment

Run these commands from the project root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install -r backend/requirements.txt
```

For development tools and the packaged application:

```powershell
python -m pip install -e ".[dev]"
```

### 4. Configure environment variables

Create a local `.env` file using `.env.example` as a reference.

Replace all placeholder secrets with securely generated values. Never commit the actual `.env` file or secret keys.

## Running the Application

### 1. Start the Flask Backend

From the project root:

```powershell
cd backend
python app.py
```

Health-check endpoint:

`http://127.0.0.1:5000/api/health`

Keep this terminal running.

### 2. Start the Packaged Flet Application

Open another terminal from the project root:

```powershell
python src/main.py
```

The application connects to the backend at `http://127.0.0.1:5000/api` by default.

Set `LINELIFT_API` to change the backend API URL. Set `LINELIFT_VIEW=web` to run the packaged Flet client in a browser.

## Project Layout

```text
src/
  main.py
  linelift/
    api.py
    config.py
    main.py
    theme.py
    widgets.py
    screens/
    assets/
backend/
  app.py
  linelift/
  tests/
frontend/
  main.py
  api.py
  screens/
  requirements.txt
tests/
docs/
```

## Run Tests

Run the main project tests:

```powershell
python -m pytest tests
```

Run the backend tests:

```powershell
python -m pytest backend/tests
```

## Security

- Passwords are hashed using bcrypt.
- Role-based access control is enforced.
- Confidential contact information is encrypted using Fernet.
- Authentication uses short-lived tokens and account-status checks.
- Administrative actions have additional authorization safeguards.
- Environment secrets must be kept out of version control.

## Quality and Security Checks

The project uses:

- Ruff for linting
- pytest and pytest-cov for testing and coverage
- Bandit for static security analysis
- pip-audit for dependency vulnerability checks

## Packaging and Release

The project includes workflows for building the Windows standalone executable and Android APK.

Release information, version history, and project changes are documented in `CHANGELOG.md` and the GitHub Releases page.

## License

See the `LICENSE` file.

## Project Presentation

Watch our LineLift capstone project presentation:

Watch LineLift: https://youtu.be/sOT496cYwVQ
