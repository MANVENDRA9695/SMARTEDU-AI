# SMARTEDU-AI Testing Report

Automated tests cover health, registration, login, logout, inactive accounts, role permissions, attendance projection, and the zero-session attendance formula.

Run:

```powershell
cd "C:\Users\abhis\OneDrive\Desktop\Manu project 3year\SmartEdu-AI\backend"
pytest -q
```

The report is finalized only after the command has been executed in the environment.

## Executed Verification

- Latest automated pytest result: **13 passed**
- Local SQLite health endpoint: **healthy**
- Demo student login: **verified**
- Student dashboard from database: **verified**
- Frontend HTTP response: **200**
- Docker/PostgreSQL compose launch: Docker image/database setup was not the selected public deployment path
- Fresh SQLite migration verification: **passed**
- 26 application/migration tables were created in the fresh migration test
