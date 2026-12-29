import { useEffect, useState } from "react";
import { getBoard, type DailyBoard } from "./reception";
import { displayTime, localDate } from "./appointments";

export default function AdminReport({ centerId, timeZone }: { centerId: string; timeZone: string }) {
  const [date, setDate] = useState(() => localDate(timeZone));
  const [board, setBoard] = useState<DailyBoard | null>(null);
  const [notice, setNotice] = useState("");

  useEffect(() => {
    getBoard(centerId, date).then(setBoard).catch((error) => {
      setNotice(error instanceof Error ? error.message : "Unable to load report.");
    });
  }, [centerId, date]);

  return (
    <section className="panel">
      <h2>Daily report</h2>
      <label>Report date<input type="date" value={date} onChange={(e) => setDate(e.target.value)} /></label>
      {board && <>
        <p>{board.booked_count} appointments · {board.walk_in_count} walk-ins · {board.checked_in_count} bookings checked in · {board.queues.length} workshop jobs</p>
        <p>
          Waiting {board.queues.filter((job) => job.status === "waiting").length}
          {" · "}In service {board.queues.filter((job) => job.status === "in_service").length}
          {" · "}Delayed {board.queues.filter((job) => job.status === "delayed").length}
          {" · "}Ready {board.metrics.ready_count} · Collected {board.metrics.collected_count} · No-shows {board.no_show_count}
        </p>
        <p>Average wait · {board.metrics.average_wait_minutes === null ? "—" : board.metrics.average_wait_minutes + " min"}</p>
        <p>Average service time · {board.metrics.average_service_minutes === null ? "—" : board.metrics.average_service_minutes + " min"}</p>
        <h3>Completed work by worker</h3>
        {board.metrics.worker_totals.length === 0 && <p>No finished jobs.</p>}
        <ul>{board.metrics.worker_totals.map((worker, index) => <li key={index}>
          {worker.worker_name} · {worker.ready_jobs} ready · {worker.collected_jobs} collected
        </li>)}</ul>
        <div className="board-list">
          {board.queues.map((job) => (
            <article className="board-row" key={job.id}>
              <div>
                <strong>{job.registration_number}</strong>
                <p>{job.service_name} · {job.status.replace("_", " ")}</p>
                <small>
                  {job.assigned_worker_name || "Unassigned"}
                  {job.estimated_completion_at ? ` · Estimate ${displayTime(job.estimated_completion_at, timeZone)}` : ""}
                  {job.delay_note ? ` · ${job.delay_note}` : ""}
                </small>
              </div>
            </article>
          ))}
        </div>
      </>}
      <p role="status">{notice}</p>
    </section>
  );
}
