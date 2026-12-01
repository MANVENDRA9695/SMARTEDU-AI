# SMARTEDU-AI Setup Guide

## 1. Windows Local Setup

1. Python 3.12 ya newer install karein.
2. VS Code me SMARTEDU-AI folder open karein.
3. PowerShell me project ke root folder par aayein.
4. Virtual environment create aur activate karein.
5. Python dependencies install karein.
6. `.env.example` ko `.env` me copy karein.
7. Demo records seed karein.
8. FastAPI server start karein.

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
