# Docker verification

The Compose stack runs the React frontend, FastAPI backend and PostgreSQL database. The database uses the named `queue_data` volume.

## Local checks

From the repository root:

    docker compose config --quiet
    docker compose build backend frontend
    docker compose up -d
    docker compose ps

Open the frontend at http://localhost:5173. Check the API at http://localhost:8000/api/v1/health and the frontend proxy at http://localhost:5173/api/v1/health.

Check database readiness and migrations:

    docker compose exec -T database pg_isready -U queue -d motorcycle_queue
    docker compose exec -T backend alembic current

A normal `docker compose down` stops the stack and preserves the named volume. Adding `-v` removes volumes and their data.

## Verification performed

Both application images built successfully. The running API and frontend proxy returned status `ok`, PostgreSQL accepted connections, and Alembic reported revision `009_service_lifecycle` at head. Appointment, job and event counts were unchanged across a database container restart.

The CI workflow also starts the stack on a fresh runner and checks both health endpoints. This hosted smoke test still needs a successful GitHub Actions run after the change is pushed.

## Scope

A health check confirms basic availability. A complete browser booking journey and PostgreSQL concurrency tests remain separate checks. The current frontend container runs the Vite development server, so production hosting still needs a deployment-specific build and serving plan.
