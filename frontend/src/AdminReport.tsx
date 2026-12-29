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
          {" · "}Ready {board.queues.filter((job) => job.status === "ready").length}
        </p>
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
