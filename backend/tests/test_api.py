import os
from fastapi.testclient import TestClient

from app.main import app
from app.database.database import SessionLocal
from app.core.security import hash_password
from app.models.models import User


client = TestClient(app)


def ensure_admin():
    db = SessionLocal()
    if not db.query(User).filter(User.email == "test-admin@smartedu.demo").first():
        db.add(User(name="Test Admin", email="test-admin@smartedu.demo",
                    password_hash=hash_password("Admin@123"), role="admin"))
        db.commit()
    db.close()


def admin_headers():
    ensure_admin()
    response = client.post("/api/auth/login", json={"email": "test-admin@smartedu.demo", "password": "Admin@123"})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_register_and_login():
    email = "student-test@smartedu.demo"
    response = client.post("/api/auth/register", json={
        "name": "Test Student", "email": email, "password": "Student@123", "role": "student"
    })
    assert response.status_code == 200
    response = client.post("/api/auth/login", json={"email": email, "password": "Student@123"})
    assert response.status_code == 200


def test_admin_subject_creation():
    headers = admin_headers()
    response = client.post("/api/subjects", json={"name": "Test Subject", "code": "TEST101", "semester": 1}, headers=headers)
    assert response.status_code in (200, 409)


def test_invalid_login():
    response = client.post("/api/auth/login", json={"email": "missing@smartedu.demo", "password": "Wrong@123"})
    assert response.status_code == 401


def test_public_registration_only_for_students():
    response = client.post("/api/auth/register", json={
        "name": "Unauthorized Admin", "email": "unauthorized-admin@smartedu.demo",
        "password": "Admin@123", "role": "admin"
    })
    assert response.status_code == 403


def test_admin_can_list_users():
    response = client.get("/api/admin/users", headers=admin_headers())
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_student_cannot_create_subject():
    register = client.post("/api/auth/register", json={
        "name": "Role Test Student", "email": "role-test-student@smartedu.demo",
        "password": "Student@123", "role": "student"
    })
    assert register.status_code == 200
    login = client.post("/api/auth/login", json={
        "email": "role-test-student@smartedu.demo", "password": "Student@123"
    })
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    response = client.post("/api/subjects",
                           json={"name": "Forbidden Subject", "code": "FOR101", "semester": 1},
                           headers=headers)
    assert response.status_code == 403


def test_logout_revokes_access_token():
    register = client.post("/api/auth/register", json={
        "name": "Logout Test Student", "email": "logout-test@smartedu.demo",
        "password": "Student@123", "role": "student"
    })
    assert register.status_code == 200
    login = client.post("/api/auth/login", json={
        "email": "logout-test@smartedu.demo", "password": "Student@123"
    })
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    logout = client.post("/api/auth/logout", headers=headers)
    assert logout.status_code == 200
    assert logout.json()["logged_out"] is True
    current = client.get("/api/auth/me", headers=headers)
    assert current.status_code == 401


def test_inactive_user_cannot_login():
    db = SessionLocal()
    account = db.query(User).filter(User.email == "inactive-test@smartedu.demo").first()
    if not account:
        account = User(name="Inactive Test", email="inactive-test@smartedu.demo",
                       password_hash=hash_password("Student@123"), role="student", is_active=False)
        db.add(account)
        db.commit()
    db.close()
    response = client.post("/api/auth/login", json={
        "email": "inactive-test@smartedu.demo", "password": "Student@123"
    })
    assert response.status_code == 403
