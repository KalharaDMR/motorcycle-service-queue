# MVP scope

## Goal

Help a customer book a motorcycle full service, check in and see when the bike is expected to be ready. Give reception a practical view of shared capacity and walk-ins.

## Pilot boundary

Start with one configurable service center in Horana. Use six shared bays and a daily intake limit as configurable examples, not fixed product limits. The center's actual operating rules and service durations need confirmation.

## Included

### Customer

- View the pilot center's hours and available full-service arrival times.
- Book a full service and receive a reference and estimated collection time.
- View or cancel an upcoming booking.
- View progress and the ready-for-collection update in the application.

### Reception

- View today's bookings, routine-service and repair walk-ins, and bay occupancy.
- Check in booked customers and register walk-ins in the appropriate queue.
- Assign an available bay, start work, revise the estimated collection time and mark work ready.
- Record collection and mark no-shows after the pilot's proposed 15-minute grace period.
- Record repair intake and an estimated duration after inspection when available.

### Center configuration

- Set opening hours, full-service duration, number of bays and daily intake limit.
- View daily intake, no-shows, wait and service averages, and completed-job totals by worker.

## Scheduling boundaries

- Full-service bookings must fit within opening hours, daily intake and shared bay capacity.
- Repairs may have unknown durations. Staff must review availability before committing capacity affected by those repairs.
- Walk-ins count toward intake and must be considered alongside existing bookings.
- Collection times remain estimates. Staff update them when work runs late.
- The pilot uses in-application status updates. SMS and email delivery are deferred.

## Acceptance criteria

1. A customer can book an available full-service slot and retrieve its confirmation.
2. Two requests cannot both reserve the same last unit of capacity.
3. Cancelling a booking before check-in releases its reserved capacity.
4. Reception can check in a booking, add a walk-in and assign a free bay without assigning the same bay to two active jobs.
5. A customer can see revised estimates and a ready status after staff update the job.
6. Reception can distinguish routine-service and repair queues and review the daily intake total.

## Deferred

- Online repair approval and customer self-service tracking for walk-ins.
- Multiple-center discovery and onboarding.
- Oil-change-specific booking flows, payments, parts inventory and automated diagnosis.
- Native mobile apps, external notifications and advanced analytics.

## Decisions to validate during the pilot

- Confirm full-service and inspection durations with the center.
- Confirm how to allocate shared bays between appointments and both walk-in queues.
- Agree on how much capacity to leave for walk-ins and how to handle repairs with unknown durations.
- Confirm intake counting, the proposed 15-minute no-show grace period and cancellation rules.
- Confirm whether staff can maintain timely status updates during busy periods.

## Success measures

Compare estimated and actual collection times, record booking and check-in completion, and ask customers and staff whether the process reduced uncertainty. Set targets after collecting baseline observations.
