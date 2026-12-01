#!/bin/sh
set -e

cd /app/backend
python -m alembic upgrade head
python seed_demo.py
python create_gla_student.py
exec python -m uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
