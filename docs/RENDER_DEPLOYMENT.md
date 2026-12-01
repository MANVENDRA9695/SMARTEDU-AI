# SMARTEDU-AI - Render Public Deployment

## Before Deployment

This guide prepares public deployment. It does not claim that deployment has occurred.

This configuration uses **Render native Python hosting**. Docker and AWS are not required.

You need:

1. A Render account.
2. GitHub repository access, or manual repository connection.
3. Approval to use the free or paid PostgreSQL plan.
4. A review of demo accounts and public data.

## Render Blueprint

The repository includes `render.yaml`. In Render:

1. Select **New > Blueprint**.
2. Connect this GitHub repository.
3. Review `smartedu-db` and `smartedu-ai`.
4. Approve resource creation.
5. Wait for the first migration and health check.

## Public Demo Accounts

The startup script can seed:

- Admin: `admin@smartedu.demo`
- Teacher: `teacher@smartedu.demo`
- Student: `2415001888`

The GLA password `XXQ2` should be treated as a demo/local password unless the account owner changes it after deployment.

## Secrets

Render generates `JWT_SECRET`. Do not copy it into source files or screenshots.

Database credentials are supplied by Render through `DATABASE_URL`.

## Start Behavior

Every Render native service start:

1. Runs Alembic migrations.
2. Seeds demo records using idempotent checks.
3. Creates or updates the GLA demo student account.
4. Starts Uvicorn.

## Production Notes

- Use HTTPS through Render.
- Restrict CORS with the final frontend origin instead of `*` before production use.
- Replace demo accounts and passwords before accepting real student data.
- Render free database and web services may sleep or expire according to Render plan terms.
- Verify costs and retention before storing actual academic records.
