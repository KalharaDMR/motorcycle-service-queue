# Service lifecycle verification

Business tests cover repair approval and decline, collection, the no-show grace period, daily metrics and inspection availability. Run the following from the repository root in PowerShell.

```powershell
.\backend\.venv\Scripts\python.exe -m pytest backend/tests/test_service_lifecycle.py backend/tests/test_job_workflow.py backend/tests/test_workshop.py backend/tests/test_migration.py backend/tests/test_workshop_migration.py -q
Set-Location frontend
npm run build
npm test -- src/jobWorkflow.test.ts src/reception.test.ts src/centers.test.ts
```

The migration tests use SQLite. PostgreSQL concurrency, a complete browser journey and deployment still require separate verification. Walk-in receipts are printable snapshots. Walk-in customer self-service tracking and external notifications remain unimplemented.

Daily averages use the time between check-in and first start, and between first start and ready. Service elapsed time includes delays. Worker totals count ready and collected jobs assigned to each worker.

## Business journey integration tests

The SQLite journey test persists a booking through check-in, bay assignment, delay, completion and collection. It checks event history, released capacity and reporting. A second test checks no-show capacity release.

Run from the repository root in PowerShell.

    .\backend\.venv\Scripts\python.exe -m pytest backend/tests/test_business_journey.py backend/tests/test_service_lifecycle.py backend/tests/test_job_workflow.py backend/tests/test_workshop.py backend/tests/test_migration.py backend/tests/test_workshop_migration.py -q

PostgreSQL concurrency and browser-based journeys remain to be verified.
