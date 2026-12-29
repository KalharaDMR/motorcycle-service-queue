# Database design

## Approach

Proposed PostgreSQL model for the single-center pilot. Center identifiers keep records grouped as the product grows. Use timezone-aware timestamps for events and the center's local date for daily intake.

## Tables

| Table | Main fields | Purpose |
| --- | --- | --- |
| centers | id, name, time_zone, daily_intake_limit | Center settings |
| users | id, center_id, email, name, role, password_hash, google_sub | Authentication and role accounts |
| opening_hours | id, center_id, weekday, opens_at, closes_at | Recurring local opening hours |
| bays | id, center_id, label, is_active | Shared work bays |
| service_types | id, center_id, name, queue_category, planned_minutes | Center service settings |
| appointments | id, center_id, service_type_id, planned_bay_id, reference, customer_name, contact_phone, registration_number, starts_at, planned_ends_at, estimated_collection_at, status, created_at | Full-service reservations |
| service_jobs | id, center_id, appointment_id, service_type_id, queue_category, daily_queue_number, customer_name, contact_phone, registration_number, status, checked_in_at, assigned_worker_id, assigned_worker_name, estimated_collection_at, collected_at | Work for a booking or walk-in |
| bay_assignments | id, center_id, bay_id, job_id, assigned_at, released_at | Actual bay use |
| capacity_blocks | id, center_id, bay_id, starts_at, ends_at, reason | Staff-recorded unavailable periods for walk-ins, repairs or closures |
| job_status_events | id, job_id, previous_status, new_status, occurred_at, note | History of job progress |

IDs are generated identifiers. Fields such as appointment_id, planned_bay_id, estimated_collection_at, collected_at and released_at may be absent where applicable. A confirmed appointment requires a planned bay and interval. Customer contact and bike details for a booked job can be read through its appointment, with walk-in details stored on the job.

## Relationships

```mermaid
erDiagram
    CENTERS ||--o{ OPENING_HOURS : has
    CENTERS ||--o{ BAYS : has
    CENTERS ||--o{ SERVICE_TYPES : offers
    CENTERS ||--o{ USERS : assigns
    SERVICE_TYPES ||--o{ APPOINTMENTS : booked_as
    BAYS ||--o{ APPOINTMENTS : planned_for
    APPOINTMENTS o|--o| SERVICE_JOBS : becomes
    SERVICE_TYPES ||--o{ SERVICE_JOBS : describes
    SERVICE_JOBS ||--o{ BAY_ASSIGNMENTS : uses
    BAYS ||--o{ BAY_ASSIGNMENTS : hosts
    BAYS ||--o{ CAPACITY_BLOCKS : has
    SERVICE_JOBS ||--o{ JOB_STATUS_EVENTS : records
    USERS ||--o{ SERVICE_JOBS : assigned_to
```

## Business constraints

- Related bays, services, jobs and appointments must belong to the same center.
- A job may reference one appointment. An appointment creates at most one job at check-in.
- Each newly checked-in service job has one assigned worker. The worker ID and worker name are recorded on the job.
- A confirmed appointment has a positive planned interval inside opening hours. Its planned bay cannot overlap another confirmed reservation or a capacity block.
- Recheck capacity and save a booking as one transaction so simultaneous requests cannot claim the same bay and interval.
- Only one unreleased assignment may exist for a bay or a job at a time. Release the assignment when work leaves the bay.
- Queue numbers are unique per center, local date and queue category.
- Count a reservation and its checked-in job once for daily intake. Proposed policy excludes cancellations before check-in and retains no-shows in the intake count.
- Repairs may lack an estimated collection time. Record a capacity block when staff determine an occupied period. Staff must review affected future bookings when the end time is unknown.

## State changes

Appointments move from booked to checked_in, cancelled or no_show. Jobs move from waiting to in_service to ready to collected. Repair jobs may pass through inspection and awaiting_approval before work begins. Save each job status change with its timestamp.

## Decisions pending

Confirm whether planning a specific bay is practical, how to handle center closures and how staff should revise affected reservations when work overruns. The schema is a proposal. Center and appointment migrations are implemented.