# LineLift
LineLift is a queue and appointment system for the Registrar, Cashier, and ID Validation offices of Camarines Sur Polytechnic Colleges (CSPC).

The project includes a Flet desktop application and a Flask backend API.

## Team
- Joseph Ryan Peñaflor: Identity, Access Control, and Encryption
- Carla Eloisa Relorcasa: Queue and Appointment Records, Data Layer, and Summary
- Dean Victor Flores: Audit, Log, API Integration, CI, Packaging, and Release

## Requirements
- Python 3.12 or newer
- Git

## Installation
Clone the repository and open its folder.

Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install the main application dependencies:

```powershell
python -m pip install -r requirements.txt
```

Configure your environment variables using .env.example file. Do not commit your actual .env file or secret keys.

## Run the Flet Application

From the project root:

```powershell
python -m src.main
```

## Run the Flask Backend

From the project root:

```powershell
python -m pip install -r backend/requirements.txt
cd backend
python app.py
```

Health-check endpoint:

http://127.0.0.1:5000/api/health

## Run Tests

From the project root:

```powershell
python -m pytest tests
```

Backend tests:

```powershell
python -m pytest backend/tests
```

## Security
- Passwords are hashed using bcrypt.
- Role-based access control is enforced.
- Confidential contact information is encrypted using Fernet.
- Environment secrets must be kept out of version control.

## License
To be determined by the project team.