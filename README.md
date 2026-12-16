# Spenit

A campus-centric intelligent finance management
platform designed for Woxsen University students.

## Proposed Features

- Personal monthly budgeting
- Campus restaurant and cafeteria budgets
- Group expense management
- Smart bill splitting
- Fixed trip budgets
- Predictive spending analysis
- Unusual expense detection
- Budget overrun forecasting

## Technology Stack

- Frontend: React + Vite
- Backend: Python + FastAPI
- Database: SQLite
- Machine Learning: Scikit-learn
- Data Processing: Pandas and NumPy

## Project Structure

- frontend/ - User interface
- backend/ - APIs and database
- ml/ - Machine learning pipeline
- docs/ - Project documentation

## Local Setup

Prerequisites: Python 3.14 (or the version the team agrees on), Node.js 24+ and Git.

### Backend

From the repository root (PowerShell):

```powershell
cd backend
python -m venv .venv            # first time only
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy ..\.env.example .env       # then set SECRET_KEY (see below)
uvicorn app.main:app --reload --port 8000
```

On macOS/Linux, activate with `source .venv/bin/activate`.
- Health check: <http://127.0.0.1:8000/api/v1/health>
- Interactive API docs: <http://127.0.0.1:8000/docs>
- The SQLite file `backend/spenit.db` is created on first start and is git-ignored.

### Backend tests

```powershell
cd backend
pip install -r requirements-dev.txt   # adds pytest and httpx
pytest
```

Tests use a temporary SQLite file and never touch your local database.

### Frontend

```powershell
cd frontend
npm install
npm run dev
```

Open <http://localhost:5173>. Requests to `/api` are proxied to the backend on port 8000. Run the backend first.

### Environment variables

See [`.env.example`](.env.example). Never commit `.env` files.

**`SECRET_KEY` is required.** The backend will not start without a strong, non-placeholder JWT secret in `backend/.env`. Generate one:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Paste the output as `SECRET_KEY=...` in `backend/.env`. Each developer uses their own local secret.

## Documentation

- [Database schema](docs/database-schema.md)
- [API and ML contract](docs/api-contract.md)
- [Collaboration guide](docs/collaboration.md)
- [Security notes](docs/security.md)

## Development Status

Phase 0 (shared foundation) is complete. Phase 1A (authentication: register, login, JWT-protected profile, React login/register pages and a placeholder dashboard) is implemented. Other features are not built yet.