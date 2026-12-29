import { useEffect, useState, type FormEvent } from "react";
import { displayTime, localDate } from "./appointments";
import { listCenters, type Center } from "./centers";
import { checkIn, getBoard, listWorkers, updateJob, type DailyBoard, type JobStatus, type QueueEntry, type StaffMember } from "./reception";

const jobLabels: Record<JobStatus, string> = {
  waiting: "Waiting",
  in_service: "In service",
  delayed: "Delayed",
  ready: "Ready",
};

function JobEditor({ job, workers, timeZone, busy, onSave }: {
  job: QueueEntry;
  workers: StaffMember[];
  timeZone: string;
  busy: boolean;
  onSave: (job: QueueEntry, update: {
    status: JobStatus;
    assigned_worker_id: string | null;
    notes: string;
    delay_note: string;
  }) => void;
}) {
  const [workerId, setWorkerId] = useState(job.assigned_worker_id ?? "");
  const [status, setStatus] = useState<JobStatus>((job.status as JobStatus) || "waiting");
  const [notes, setNotes] = useState(job.notes ?? "");
  const [delayNote, setDelayNote] = useState(job.delay_note ?? "");

  useEffect(() => {
    setWorkerId(job.assigned_worker_id ?? "");
    setStatus((job.status as JobStatus) || "waiting");
    setNotes(job.notes ?? "");
    setDelayNote(job.delay_note ?? "");
  }, [job]);

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    onSave(job, { status, assigned_worker_id: workerId || null, notes, delay_note: delayNote });
  }

  return (
    <article className="job-card">
      <strong>{job.registration_number}</strong>
      <span className={`status-${job.status}`}> · {jobLabels[job.status as JobStatus] || job.status}</span>
      <p>{job.customer_name} · {job.service_name} · Queue #{job.queue_number}</p>
      <p>
        {job.started_at ? `Started ${displayTime(job.started_at, timeZone)}` : "Not started"}
        {" · "}
        {job.estimated_completion_at ? `Estimate ${displayTime(job.estimated_completion_at, timeZone)}` : "No estimate"}
        {job.completed_at ? ` · Ready ${displayTime(job.completed_at, timeZone)}` : ""}
      </p>
      {job.delay_note && <p>Delay · {job.delay_note}</p>}
      <form onSubmit={submit}>
        <div className="fields">
          <label>Assigned worker
            <select value={workerId} onChange={(event) => setWorkerId(event.target.value)}>
              <option value="">Unassigned</option>
              {workers.filter((item) => item.role === "worker").map((item) => (
                <option key={item.id} value={item.id}>{item.name}</option>
              ))}
            </select>
          </label>
          <label>Status
            <select value={status} onChange={(event) => setStatus(event.target.value as JobStatus)}>
              {(Object.keys(jobLabels) as JobStatus[]).map((value) => (
                <option key={value} value={value}>{jobLabels[value]}</option>
              ))}
            </select>
          </label>
          <label>Service notes
            <input maxLength={2000} value={notes} onChange={(event) => setNotes(event.target.value)} />
          </label>
          <label>Delay reason
            <input maxLength={300} value={delayNote} onChange={(event) => setDelayNote(event.target.value)} />
          </label>
        </div>
        <div className="actions">
          <button disabled={busy}>{busy ? "Saving…" : "Save job"}</button>
        </div>
      </form>
    </article>
  );
}

export default function WorkerDashboard({ assignedCenterId, workerId }: {
  assignedCenterId?: string | null;
  workerId?: string;
}) {
  const [centers, setCenters] = useState<Center[]>([]);
  const [centerId, setCenterId] = useState("");
  const [day, setDay] = useState("");
  const [board, setBoard] = useState<DailyBoard | null>(null);
  const [state, setState] = useState("Loading centers…");
  const [query, setQuery] = useState("");
  const [refresh, setRefresh] = useState(0);
  const [busy, setBusy] = useState("");
  const [notice, setNotice] = useState("");
  const [workers, setWorkers] = useState<StaffMember[]>([]);
  const [mineOnly, setMineOnly] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    listCenters(controller.signal).then((data) => {
      const visible = assignedCenterId ? data.filter((item) => item.id === assignedCenterId) : data;
      setCenters(visible);
      if (visible[0]) {
        setCenterId(visible[0].id);
        setDay(localDate(visible[0].time_zone));
      } else {
        setState("No centers configured.");
      }
    }).catch(() => {
      if (!controller.signal.aborted) setState("Unable to load centers.");
    });
    return () => controller.abort();
  }, [assignedCenterId]);

  useEffect(() => {
    if (!centerId) return;
    listWorkers(centerId).then(setWorkers).catch(() => setWorkers([]));
  }, [centerId, refresh]);

  useEffect(() => {
    if (!centerId || !day) return;
    const controller = new AbortController();
    setState("Loading board…");
    setBoard(null);
    getBoard(centerId, day, controller.signal).then((data) => {
      setBoard(data);
      setState("");
    }).catch(() => {
      if (!controller.signal.aborted) setState("Unable to load the daily board.");
    });
    return () => controller.abort();
  }, [centerId, day, refresh]);

  const center = centers.find((item) => item.id === centerId);
  const today = center ? localDate(center.time_zone) : "";
  const matching = board?.appointments.filter((item) => {
    const term = query.trim().toLowerCase();
    return [item.registration_number, item.reference, item.customer_name].some((value) => value.toLowerCase().includes(term));
  }) ?? [];

  async function saveJob(job: QueueEntry, update: {
    status: JobStatus;
    assigned_worker_id: string | null;
    notes: string;
    delay_note: string;
  }) {
    setBusy(job.id);
    setNotice("");
    try {
      await updateJob(centerId, job.id, update);
      setNotice(`${job.registration_number} updated.`);
      setRefresh((value) => value + 1);
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "Unable to update the job.");
    } finally {
      setBusy("");
    }
  }

  async function arrive(reference: string) {
    setBusy(reference);
    setNotice("");
    try {
      const job = await checkIn(centerId, reference);
      setNotice(`Checked in to the ${job.queue_category} queue · No. ${job.queue_number}.`);
      setRefresh((value) => value + 1);
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "Check-in failed.");
    } finally {
      setBusy("");
    }
  }

  return (
    <section>
      <h2>Worker dashboard</h2>
      <p>Check motorcycles in, assign one worker to each job, and record progress separately from the worker profile.</p>
      <div className="panel fields">
        <label>Center<select value={centerId} onChange={(event) => {
          const next = centers.find((item) => item.id === event.target.value);
          if (next) {
            setCenterId(next.id);
            setDay(localDate(next.time_zone));
            setNotice("");
          }
        }}>
          {centers.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
        </select></label>
        <label>Board date<input type="date" value={day} onChange={(event) => setDay(event.target.value)} /></label>
        <div className="actions"><button className="secondary" onClick={() => setRefresh((value) => value + 1)}>Refresh board</button></div>
      </div>
      {state && <p role="status">{state}</p>}
      <p role="status">{notice}</p>
      {board && <>
        <div className="panel">
          <h3>Daily overview</h3>
          <p>{board.booked_count} appointments · {board.checked_in_count} checked in · Daily limit {board.daily_intake_limit}</p>
        </div>
        <section className="panel">
          <h3>Appointments</h3>
          <label>Search registration, reference or customer<input value={query} onChange={(event) => setQuery(event.target.value)} /></label>
          {!matching.length && <p>No matching appointments.</p>}
          <div className="board-list">
            {matching.map((item) => (
              <article className="board-row" key={item.reference}>
                <div>
                  <strong>{item.registration_number}</strong>
                  <p>{item.customer_name} · {item.service_name}</p>
                  <small>{displayTime(item.starts_at, board.center_time_zone)} · {item.status === "checked_in" ? "Checked in" : "Booked"}</small>
                </div>
                {item.status === "booked" && <button disabled={Boolean(busy) || day !== today}
                  onClick={() => arrive(item.reference)}>{busy === item.reference ? "Checking in…" : "Check in"}</button>}
              </article>
            ))}
          </div>
          {day !== today && <small>Check-in is available on the appointment date.</small>}
        </section>
        <section className="panel">
          <h3>Service jobs</h3>
          <label className="check">
            <input type="checkbox" checked={mineOnly} onChange={(event) => setMineOnly(event.target.checked)} />
            Show only motorcycles assigned to me
          </label>
          <div className="queue-columns">
            {(["routine", "repair"] as const).map((category) => {
              const jobs = board.queues.filter((job) => job.queue_category === category && (!mineOnly || job.assigned_worker_id === workerId));
              return <div className={`queue ${category}`} key={category}>
                <h4>{category === "routine" ? "Red · Routine service" : "Blue · Repairs"}</h4>
                {jobs.length === 0 && <p>No bikes in this queue.</p>}
                {jobs.map((job) => (
                  <JobEditor key={job.id} job={job} workers={workers} timeZone={board.center_time_zone} busy={busy === job.id} onSave={saveJob} />
                ))}
              </div>;
            })}
          </div>
        </section>
      </>}
    </section>
  );
}