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

### 1. Clone the repository

```powershell
git clone <repository-url>
cd LineLift
```

### 2. Create and activate a virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

Install the backend dependencies:

```powershell
python -m pip install -r backend/requirements.txt
```

Install the frontend dependencies:

```powershell
python -m pip install -r frontend/requirements.txt
```

### 4. Configure environment variables

Create your local `.env` file using `.env.example` as a reference.

Replace all placeholder secrets with securely generated values. Never commit your actual `.env` file or secret keys.

The backend reads environment variables directly. Make sure the required secrets are configured before running the application.

## Running the Application

### 1. Start the Flask Backend

From the project root:

```powershell

cd backend
python app.py
```

Health-check endpoint:

http://127.0.0.1:5000/api/health

Keep this terminal running.

### 2. Start the Flet Frontend

Open another terminal from the project root:

```powershell
cd frontend
python main.py
```

The frontend connects to the backend at `http://127.0.0.1:5000/api` by default.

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
- Environment secrets must be kept out of version control.

## License

To be determined by the project team.