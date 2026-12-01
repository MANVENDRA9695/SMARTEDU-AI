# SMARTEDU-AI

**AI-Based Student Performance Monitoring & Analysis System**

Developer: Manvendra Singh Tomar  
Project: B.Tech CSE College Major Project

SMARTEDU-AI is a college MVP for student performance monitoring, attendance analysis, academic risk identification, study recommendations, What-If simulation, and an explainable rule-based AI Coach.

## Phase 1 Status

- Fresh SMARTEDU-AI folder: created
- Project structure: frontend, backend, docs, deployment
- PostgreSQL: Docker configuration created; live connection pending
- Existing local prototype: preserved for reuse after verification
- ML model: not trained
- External coding integrations: not live
- External LLM: not connected
- AWS: planned only

## Windows Prerequisites

- Python 3.12 or newer
- Docker Desktop
- PostgreSQL optional when not using Docker
- VS Code

## Phase 1 Verification

```powershell
cd "C:\Users\abhis\OneDrive\Desktop\Manu project 3year\SMARTEDU-AI"
python --version
docker --version
docker compose version
docker compose -f deployment\docker-compose.yml config
```

## Demo Accounts

Demo accounts are intended only for local demonstration. Their exact status will be confirmed after seeding and login tests.

## Safety and Accuracy

- Real and demo records must remain identifiable.
- The initial analysis is rule-based unless an ML model is trained and evaluated.
- Predictions are decision support, not guaranteed outcomes.
- AWS deployment is not claimed unless completed and verified.

## Public Hosting

Render deployment configuration is provided in `render.yaml`. Follow [RENDER_DEPLOYMENT.md](docs/RENDER_DEPLOYMENT.md).

This setup uses Render native Python hosting and Render PostgreSQL. Docker and AWS are not used for public deployment.

No public URL or live deployment is claimed until the Render service and PostgreSQL database have been created and verified.
