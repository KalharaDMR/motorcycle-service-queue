# Motorcycle Service Queue

A proposed appointment and queue management platform for motorcycle service centers. The core journey helps customers book a full service, check in and see an estimated collection time.

## Status

Center configuration, appointment booking, reception check-in, JWT authentication, role-based access, and Google sign-in are implemented. Service progress and worker job management remain upcoming. Observations about Manju TVS in Horana are discovery notes and require confirmation with the center. No partnership has been established.

## Run with Docker Compose

Install Docker with its engine running, then from the repository root run

```powershell
docker compose up --build
```

Open http://localhost:5173 for the web app or http://localhost:8000/docs for the API documentation. The database readiness endpoint is at http://localhost:8000/api/v1/ready.

Stop the services with

```powershell
docker compose down
```

The database volume persists between runs. The Compose setup is intended for local development.

## Authentication setup

The web app uses JWT bearer tokens. Set a strong `JWT_SECRET_KEY` in the deployment environment.

For Google sign-in, create a Google OAuth 2.0 Web client and set both:

- `GOOGLE_CLIENT_ID` for the backend token verification.
- `VITE_GOOGLE_CLIENT_ID` for the browser button.

In Docker Compose, set `GOOGLE_CLIENT_ID` in the shell environment; Compose passes the same value to both services.

Copy `.env.example` to `.env` in the repository root and in `backend` if you are not using the Compose defaults. Public registration creates a customer account. On startup the API also creates these Horana pilot accounts when `SEED_DEMO_ACCOUNTS` is not `false` and the pilot center exists:

| Role | Email | Password |
| --- | --- | --- |
| Admin | admin@horana.local | AdminPass1 |
| Worker | kasun@horana.local | WorkerPass1 |
| Worker | nimal@horana.local | WorkerPass1 |
| Worker | dinesh@horana.local | WorkerPass1 |

Set `SEED_DEMO_ACCOUNTS=false` outside local development. `BOOTSTRAP_ADMIN_EMAIL` and `BOOTSTRAP_ADMIN_PASSWORD` reset that admin on every startup. `BOOTSTRAP_ADMIN_CENTER_ID` is optional; omit it to leave the admin unassigned to one center. An admin can create more worker or admin accounts from the Center Management screen. Each checked-in motorcycle is a service job with its own assigned worker, times, status, and notes. A worker account can be assigned to many jobs in one day.

## Vercel and Neon deployment

Configure these Vercel environment variables for Production (and Preview if needed):

- `DATABASE_URL`: the Neon PostgreSQL connection string.
- `JWT_SECRET_KEY`: a strong random value used to sign tokens.
- `SEED_DEMO_ACCOUNTS=false` outside local development.
- `BOOTSTRAP_ADMIN_EMAIL`, `BOOTSTRAP_ADMIN_PASSWORD`, `BOOTSTRAP_ADMIN_NAME`, and optionally `BOOTSTRAP_ADMIN_CENTER_ID` for the initial administrator.
- `GOOGLE_CLIENT_ID` for backend Google credential verification.
- `VITE_GOOGLE_CLIENT_ID` for the browser Google sign-in button.

The API is served at `/api/v1`, and the FastAPI startup process applies pending Alembic migrations before seeding accounts. Redeploy after changing environment variables. After deployment, check `/api/v1/health` and `/api/v1/ready` at the Vercel site.

## Run without application containers

Use Python 3.12 and Node.js 24. Start PostgreSQL with `docker compose up -d database` or supply a matching `DATABASE_URL` for your local database.

In the backend folder, run

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

In a second terminal, from the frontend folder, run

```powershell
npm ci
npm run dev
```

## Checks

From the backend folder run `.\.venv\Scripts\python.exe -m pytest`. From the frontend folder run `npm test` and `npm run build`.

## Documentation

- [Project overview](docs/01-project-overview/README.md)
- [Requirements and MVP scope](docs/02-requirements/README.md)
- [User journeys](docs/03-user-journeys/README.md)
- [Use cases](docs/04-use-cases/README.md)
- [Architecture and contracts](docs/05-architecture/README.md)
- [Testing plan](docs/06-testing/README.md)
- [Deployment plan](docs/07-deployment/README.md)
- [Development roadmap](docs/08-development/roadmap.md)
## Pilot center data

The first migration creates an illustrative Horana Pilot Center with six bays, sample opening hours and three service types. These values can be edited in the web app and require confirmation with the center. The backend container applies migrations on startup.
