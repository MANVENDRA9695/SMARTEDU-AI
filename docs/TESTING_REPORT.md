# SmartEdu-AI Testing Report

Automated tests cover application health, registration and login, invalid login, admin subject creation, and the zero-session attendance formula.

Run:

```powershell
cd "C:\Users\abhis\OneDrive\Desktop\Manu project 3year\SmartEdu-AI\backend"
pytest -q
```

The report is finalized only after the command has been executed in the environment.

## Executed Verification

- Automated pytest result: **5 passed**
- Expanded automated pytest result: **8 passed**
- Local SQLite health endpoint: **healthy**
- Demo student login: **verified**
- Student dashboard from database: **verified**
- Frontend HTTP response: **200**
- Docker/PostgreSQL compose launch: not completed because the Docker image registry download ended with an EOF/network transfer error in this environment
- Fresh SQLite migration verification: **passed**; 14 application and migration tables were created
