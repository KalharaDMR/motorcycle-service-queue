# API contract

## Conventions

Proposed JSON API under /api/v1. Times use ISO 8601 with an offset. Dates in availability requests refer to the center's local date. Endpoint shapes are a design draft and will be refined into an OpenAPI specification during implementation.

## Authentication and role access

JWT bearer tokens are returned by password, customer registration and Google sign-in endpoints. Protected endpoints enforce role and center scope.

| Method and path | Access | Result |
| --- | --- | --- |
| POST /auth/register | Public | Creates a customer account and returns a JWT |
| POST /auth/login | Public | Verifies email/password and returns a JWT |
| POST /auth/google | Public | Verifies a Google ID token and returns a JWT |
| GET /auth/me | Authenticated | Returns the current account |
| GET /admin/centers/{center_id}/users | Admin | Lists center worker/admin accounts |
| POST /admin/centers/{center_id}/users | Admin | Creates a worker or admin account |

Customer booking and cancellation require the `customer` role and ownership of the booking. Worker daily-board and check-in operations require the `worker` role and center assignment. Center settings and service updates require the `admin` role. Admin access to daily reports is also supported.

## Customer endpoints

| Method and path | Input | Result |
| --- | --- | --- |
| GET /centers/{center_id} | Center ID | Name, time zone, opening hours and service types |
| GET /centers/{center_id}/availability | date, service_type_id query parameters | Available full-service start times and estimated collection times |
| POST /appointments | Center, service type, selected start, customer and motorcycle registration number | 201 with reference, arrival time, estimated collection and status |
| GET /appointments/{reference} | Booking reference | Booking confirmation and current job status, if checked in |
| POST /appointments/{reference}/cancel | Booking reference | Updated appointment status |
| GET /appointments/{reference}/progress | Booking reference | Latest status and estimated collection time, when known |

Customer self-service repair booking is outside the MVP. How customers establish access to their own booking remains an implementation decision.

## Center operations endpoints

| Method and path | Input | Result |
| --- | --- | --- |
| GET /centers/{center_id}/daily-board | date | Bookings, both waiting queues, bay occupancy and intake totals |
| POST /appointments/{reference}/check-in | Arrival details if needed | 201 with the new waiting job |
| POST /centers/{center_id}/walk-ins | Service type and customer/bike details | 201 with job ID and queue number |
| POST /jobs/{job_id}/assign-bay | Bay ID | Assignment and updated job |
| POST /jobs/{job_id}/status | New status and optional note | Updated job and timestamp |
| PATCH /jobs/{job_id}/estimate | Estimated collection time or unknown | Updated estimate |
| POST /jobs/{job_id}/collect | Job ID | Collected job |
| POST /appointments/{reference}/no-show | Appointment reference | Updated appointment status |
| GET /centers/{center_id}/settings | Center ID | Hours, services, bays and intake limit |
| PUT /centers/{center_id}/settings | Updated settings | Saved configuration |
| GET /centers/{center_id}/daily-summary | date | Intake and completed-job totals |

Repair inspection and approval are recorded by staff through job status and notes. Bay assignment and job start must check that the bay is available. Staff operations and customer access need an agreed access model before implementation.

## Example booking request

```json
{
  "center_id": "center-1",
  "service_type_id": "full-service",
  "starts_at": "2026-12-28T09:00:00+05:30",
  "customer_name": "Sample Customer",
  "contact_phone": "0700000000",
  "registration_number": "ABC-1234"
}
```

## Example booking response

```json
{
  "reference": "MSQ-EXAMPLE",
  "status": "booked",
  "starts_at": "2026-12-28T09:00:00+05:30",
  "estimated_collection_at": "2026-12-28T09:55:00+05:30"
}
```

Times and identifiers are examples. The server calculates the collection estimate from the configured duration and rechecks availability at confirmation.

## Responses and business errors

| HTTP status | Example code | Meaning |
| --- | --- | --- |
| 400 | invalid_request | Required information is missing or invalid |
| 404 | not_found | Referenced record does not exist |
| 409 | slot_unavailable | Capacity changed before booking was confirmed |
| 409 | intake_limit_reached | The daily intake limit is reached |
| 409 | invalid_transition | The current job state does not allow the action |
| 409 | bay_occupied | The selected bay is already in use |

Return a consistent error object with code and message. On slot_unavailable, the client requests fresh availability and offers another time.

## Open decisions

Confirm cancellation and no-show rules, the exact capacity-block workflow, and how staff record approval of repair work. Define detailed request and response schemas and pagination where needed when implementing the API.
## Implemented center configuration

GET /centers lists centers with hours, bays and services. PUT /centers/{center_id}/settings updates the center profile, hours, active bay count and daily intake limit. POST /centers/{center_id}/services creates a service and PUT /centers/{center_id}/services/{service_id} updates it. The migration supplies one illustrative pilot center.

## Implemented appointment endpoints

- GET /centers/{center_id}/availability accepts date and service_type_id and returns available arrival and estimated collection times.
- POST /appointments accepts center_id, service_type_id, starts_at, customer_name, contact_phone and registration_number.
- GET /appointments/{reference} returns the booking confirmation.
- POST /appointments/{reference}/cancel cancels an upcoming booking.

The API currently offers active routine services with planned durations. Repairs and reception progress are planned for a later milestone.
## Implemented reception endpoints

- GET /centers/{center_id}/daily-board accepts an optional local date and returns appointments and daily queues.
- POST /centers/{center_id}/appointments/{reference}/check-in creates or returns the appointment's queue entry.
- A checked-in appointment retains its planned bay reservation and counts toward the daily limit.