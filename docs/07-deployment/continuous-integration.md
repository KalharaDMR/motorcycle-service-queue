# Continuous integration

The GitHub Actions workflow in `.github/workflows/ci.yml` runs on pushes and pull requests targeting `main` or `development`. It can also be started manually from the Actions tab.

## Jobs

- Backend business tests install Python 3.12 dependencies and run the selected workflow, scheduling and SQLite migration tests.
- Frontend tests and build install Node 24 dependencies with the lockfile, run Vitest and build the production frontend.
- Docker builds run after both test jobs succeed and build the backend and frontend images.

A failed job stops the dependent Docker build. Open the workflow run in GitHub Actions to see the failing step and its output.

## Local checks

From the repository root, run the backend tests using the project environment.

    .\backend\.venv\Scripts\python.exe -m pytest backend/tests/test_business_journey.py backend/tests/test_service_lifecycle.py backend/tests/test_job_workflow.py backend/tests/test_workshop.py backend/tests/test_migration.py backend/tests/test_workshop_migration.py -q

From the frontend directory, run `npm ci`, `npm test` and `npm run build`. Docker images can be built with `docker build -t motorcycle-queue-backend ./backend` and `docker build -t motorcycle-queue-frontend ./frontend` from the repository root.

This workflow builds images locally on the runner. Publishing images, deployment, PostgreSQL concurrency and browser journeys remain separate milestones.
