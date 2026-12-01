web: cd backend && python -m alembic upgrade head && python seed_demo.py && python create_gla_student.py && python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT
