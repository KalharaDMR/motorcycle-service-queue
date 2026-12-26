# System design

## Components

```mermaid
flowchart LR
    C[Customer browser] --> W[Web application]
    R[Reception browser] --> W
    O[Owner browser] --> W
    W --> A[Backend API]
    A --> D[(PostgreSQL)]
```

## Responsibilities

- The web application displays availability, confirmations, job progress and staff dashboards.
- The backend applies booking, intake and job status rules and returns current data.
- The database stores center settings, bays, appointments, jobs and status updates.

## Main data concepts

| Concept | Purpose |
| --- | --- |
| Center | Opening hours, time zone and daily intake limit |
| Bay | A shared work location within a center |
| Service type | Planned duration and queue category |
| Appointment | Customer arrival reservation and estimated collection |
| Service job | Work associated with a booking or walk-in |
| Status update | Recorded change to a job and its time |

A walk-in can have a service job without an appointment. Keep center identifiers on center-owned records to support future expansion.

## Example booking flow

1. The browser requests available full-service times.
2. The backend calculates times from opening hours, planned work and remaining intake.
3. The customer submits a selected time.
4. The backend rechecks capacity and saves the reservation as one operation.
5. The browser displays the confirmation and estimated collection time.

When staff update a job, the customer can refresh the status view to see the latest information. Automatic refresh can be evaluated during implementation.