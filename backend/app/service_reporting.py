from app.models import ServiceJob
from app.scheduling import as_utc
from app.schemas import DailyMetrics, WorkerTotal


def daily_metrics(jobs: list[ServiceJob]) -> DailyMetrics:
    waits = [(as_utc(job.started_at) - as_utc(job.checked_in_at)).total_seconds() / 60
             for job in jobs if job.started_at]
    durations = [(as_utc(job.completed_at) - as_utc(job.started_at)).total_seconds() / 60
                 for job in jobs if job.started_at and job.completed_at]
    workers: dict[str, WorkerTotal] = {}
    for job in jobs:
        if not job.assigned_worker_id or not job.assigned_worker_name or job.status not in {"ready", "collected"}:
            continue
        entry = workers.setdefault(job.assigned_worker_id, WorkerTotal(
            worker_name=job.assigned_worker_name, collected_jobs=0, ready_jobs=0,
        ))
        if job.status == "collected":
            entry.collected_jobs += 1
        else:
            entry.ready_jobs += 1
    return DailyMetrics(
        ready_count=sum(job.status == "ready" for job in jobs),
        collected_count=sum(job.status == "collected" for job in jobs),
        average_wait_minutes=round(sum(waits) / len(waits), 1) if waits else None,
        average_service_minutes=round(sum(durations) / len(durations), 1) if durations else None,
        worker_totals=sorted(workers.values(), key=lambda entry: entry.worker_name),
    )
