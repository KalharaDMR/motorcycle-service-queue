# Scheduling approach

## Proposed starting point

Use planned full-service durations and shared bay capacity to offer arrival times. Store times consistently and display them in the center's local time zone.

## Availability

1. Read the center's opening hours, planned duration and daily intake limit.
2. Account for confirmed bookings, known bay assignments and accepted walk-ins.
3. Exclude times that exceed the intake limit or available capacity.
4. Recheck availability when the customer confirms. Ensure competing requests cannot both claim the last available capacity.
5. Release a cancelled booking's reservation according to the agreed intake policy.

## Uncertain work

Repair durations may be unknown. Staff review affected capacity before accepting more bookings. After inspection, staff can record an estimated duration and revise collection times. A ready status is recorded only when work is complete.

## Operational decisions

The center must confirm whether bookings reserve specific bays or pooled capacity, how much room to hold for walk-ins, and how staff prioritize the two queues. The exact scheduling algorithm depends on those answers.
## Implemented booking milestone

The booking API offers start times in 15-minute increments from the center's opening time. It reserves one planned bay for the service duration, checks the daily limit, and rechecks availability when booking. PostgreSQL center-row locking serializes booking and configuration changes. Cancelled bookings release capacity.

The calculation includes planned appointments, today's active bay assignments and waiting walk-ins. A configured repair duration reserves inspection capacity only. Waiting repair walk-ins with unknown completion times hold provisional capacity until closing. Future-day planning does not yet account for work carried overnight. Collection times remain estimates. PostgreSQL concurrency still needs an integration test.
