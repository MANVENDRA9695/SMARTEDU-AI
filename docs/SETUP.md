# SmartEdu-AI Setup

## Windows Local Setup

1. Install Python 3.12 or newer.
2. Open PowerShell in the SmartEdu-AI folder.
3. Create a virtual environment.
4. Install requirements.
5. Copy `.env.example` to `.env`.
6. Seed demo records.
7. Start Uvicorn.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
Copy-Item .env.example .env
cd backend
python seed_demo.py
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

## Docker Setup

Docker Desktop must be running.

```powershell
docker compose -f deployment\docker-compose.yml up --build -d
```

## Database Migration

```powershell
cd "C:\Users\abhis\OneDrive\Desktop\Manu project 3year\SmartEdu-AI\backend"
..\.venv\Scripts\python.exe -m alembic upgrade head
```
