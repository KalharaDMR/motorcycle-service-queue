# Deployment

## Proposed delivery workflow

1. Run the frontend and backend tests for each proposed change.
2. Build application containers after checks pass.
3. Run the application and PostgreSQL locally with Docker Compose.
4. Choose a hosting provider after comparing cost, availability and operational needs.
5. Document the release and rollback process once hosting is selected.

GitHub Actions is the proposed automation platform. Hosting and release environments remain open decisions.

## Documentation to add during implementation

- Local startup and test commands
- Container build instructions
- Release steps and operational checks
- Database backup and recovery procedures