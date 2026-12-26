# Technology stack

## Proposed choices

| Area | Choice | Reason |
| --- | --- | --- |
| Frontend | React with TypeScript | Build reusable customer and reception screens with typed data models |
| Backend | FastAPI with Python | Organize the scheduling API and generate an API description |
| Database | PostgreSQL | Store bookings, jobs and bay assignments in related tables |
| Local environment | Docker Compose | Run the application and database consistently |
| Backend tests | Pytest | Test scheduling rules and API behavior |
| Browser tests | Playwright | Exercise the full-service journey in a browser |
| Automation | GitHub Actions | Run checks and tests on changes |
| Hosting | To be selected | Choose after reviewing cost and pilot needs |

## Trade-offs

This is a two-language stack, so setup and shared API contracts need attention. A single backend keeps the initial deployment and local development manageable. Introduce additional services only if a measured need appears.

## Status

Proposed for the MVP. Confirm the team's familiarity and hosting budget before treating these choices as final.