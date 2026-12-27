# Motorcycle Service Queue

A proposed appointment and queue management platform for motorcycle service centers. The core journey helps customers book a full service, check in and see an estimated collection time.

## Status

Center configuration and appointment booking are implemented. Reception and service progress are planned next. Observations about Manju TVS in Horana are discovery notes and require confirmation with the center. No partnership has been established.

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
