# Development roadmap

## Delivery order

| Milestone | Depends on | Acceptance |
| --- | --- | --- |
| 1. Foundation | None | Web app and API start locally, basic tests pass, and the Compose stack runs |
| 2. Center configuration | 1 | Staff can maintain hours, services, bays and intake limits |
| 3. Booking | 2 | Customers can see available slots, book and cancel without overbooking |
| 4. Reception | 3 | Staff can check in bookings and register walk-ins in separate queues |
| 5. Service operations | 4 | Staff can assign bays, update progress and revise estimates |
| 6. Customer tracking | 5 | Customers can view confirmation, progress and collection readiness |
| 7. End-to-end verification | 2–6 | Automated tests cover the main journey and scheduling exceptions |
| 8. Delivery | 7 | Automated pipeline builds and tests changes, and a hosted demo is available |
| 9. Portfolio handover | 8 | Setup guide, demo and project decisions are documented |

Add tests alongside each feature. Milestone 7 brings the full journey together.

## Initial task backlog

These tasks can be copied into GitHub Issues. They have not been created on GitHub.

| ID | Task | Depends on | Done when |
| --- | --- | --- | --- |
| F01 | Scaffold React and FastAPI | None | Web page displays API health and smoke tests pass |
| F02 | Add PostgreSQL and Compose | F01 | All three services start and the API reports database readiness |
| F03 | Verify local setup | F01, F02 | Setup guide reproduces startup and test commands |
| C01 | Implement center data model and migrations | F02 | A center, hours, services and bays can be stored |
| C02 | Add center settings screens and API | C01 | Staff can update and view center settings |
| B01 | Calculate available full-service slots | C02 | Slots respect hours, intake and bay capacity |
| B02 | Confirm and cancel bookings | B01 | Competing requests cannot reserve the same capacity |
| R01 | Build daily reception board | B02 | Staff see bookings, queues and bay occupancy |
| R02 | Add check-in and walk-ins | R01 | Each accepted bike appears once in intake and the correct queue |
| S01 | Add bay assignment and job updates | R02 | Staff can start, revise and complete a job |
| T01 | Add customer progress view | S01 | Customers see the latest estimate and ready status |
| V01 | Exercise full journey and exceptions | T01 | Automated integration and browser tests pass |
| D01 | Add delivery pipeline and hosted demo | V01 | Builds and tests run automatically and the demo is documented |

## Current progress

Center configuration is implemented with a migration, API and editing screen. Local tests cover the API and initial migration. The full PostgreSQL Compose stack still needs verification with a running Docker engine. Next is full-service slot calculation.
## Booking milestone progress

Full-service availability, booking, lookup and cancellation are implemented. The web app includes appointment and center-management views. Next is the reception board with check-in and walk-ins.
## Reception milestone progress

Customer, worker and admin views are separated in the web interface. The worker board lists daily appointments, supports searching by registration or reference, and checks arriving bikes into independent red and blue queues. Check-in is available on the appointment's local date. A repeated check-in returns the existing queue entry.

The dashboard switcher is for navigating the current development views. Separate logins have not been implemented. Walk-in registration, bay assignment and service progress remain upcoming work.
## Service workflow refinement

New check-ins enter the queue unassigned. A worker is explicitly selected before service starts. Jobs move from Waiting to In service, then to Ready, with Delayed returning to In service before completion. The worker view supports center-local collection estimates and records assignment, status and estimate changes in job history.

Ready records the service completion time. Collection, walk-ins and actual bay occupancy remain separate upcoming milestones. Existing assignments from earlier check-ins are preserved for manual review.
## Walk-ins and shared bays

Workers can register routine and repair walk-ins in the daily queues. Walk-ins count toward the daily intake limit. Starting service requires an assigned worker and a free active bay. A bay remains occupied during a delay and is released when the job becomes Ready.

The live bay board shows current occupancy across all dates. Booking availability accounts for planned bookings, today's active bay assignments and waiting walk-ins. Waiting walk-ins are provisionally placed in available capacity, with unknown repair durations held until closing. Staff should review estimates when work overruns. Future-day capacity does not yet account for work carried overnight.

Walk-ins do not yet have a customer self-service tracking reference. Collection and no-show handling remain upcoming work.