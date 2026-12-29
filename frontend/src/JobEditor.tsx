import { useEffect, useState, type FormEvent } from "react";
import { displayTime } from "./appointments";
import { fromZonedInput, jobLabels, toZonedInput, transitions } from "./jobWorkflow";
import type { BayState, JobStatus, JobUpdate, QueueEntry, StaffMember } from "./reception";

export default function JobEditor({ job, workers, bays, timeZone, busy, onSave }: {
  job: QueueEntry;
  workers: StaffMember[];
  bays: BayState[];
  timeZone: string;
  busy: boolean;
  onSave: (job: QueueEntry, update: JobUpdate) => void;
}) {
  const current = job.status as JobStatus;
  const [bayId, setBayId] = useState(job.bay_id ?? "");
  const [workerId, setWorkerId] = useState(job.assigned_worker_id ?? "");
  const [status, setStatus] = useState<JobStatus>(current);
  const [notes, setNotes] = useState(job.notes ?? "");
  const [delayNote, setDelayNote] = useState(job.delay_note ?? "");
  const [estimate, setEstimate] = useState(() => toZonedInput(job.estimated_completion_at, timeZone));
  const [error, setError] = useState("");

  useEffect(() => {
    setBayId(job.bay_id ?? "");
    setWorkerId(job.assigned_worker_id ?? "");
    setStatus(job.status as JobStatus);
    setNotes(job.notes ?? "");
    setDelayNote(job.delay_note ?? "");
    setEstimate(toZonedInput(job.estimated_completion_at, timeZone));
    setError("");
  }, [job, timeZone]);

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    try {
      const update: JobUpdate = { status, assigned_worker_id: workerId || null, notes, delay_note: delayNote };
      if ((status === "in_service" || status === "delayed") && bayId !== (job.bay_id ?? "")) update.bay_id = bayId || null;
      if (estimate !== toZonedInput(job.estimated_completion_at, timeZone)) {
        update.estimated_completion_at = estimate ? fromZonedInput(estimate, timeZone) : null;
      }
      onSave(job, update);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Invalid collection time.");
    }
  }

  const options = [current, ...(transitions[current] ?? [])];
  return (
    <article className="job-card">
      <strong>{job.registration_number}</strong>
      <span> · {jobLabels[current] ?? job.status}</span>
      <p>{job.customer_name} · {job.service_name} · Queue #{job.queue_number}</p>
      <p>
        {job.started_at ? `Started ${displayTime(job.started_at, timeZone, true)}` : "Not started"}
        {" · "}{job.completed_at ? `Ready ${displayTime(job.completed_at, timeZone, true)}` : "Not ready"}
      </p>
      <form onSubmit={submit}>
        <div className="fields">
          <label>Assigned worker
            <select disabled={current === "ready"} required={status !== "waiting"} value={workerId} onChange={(event) => setWorkerId(event.target.value)}>
              <option value="">Unassigned</option>
              {workers.filter((item) => item.role === "worker").map((item) => (
                <option key={item.id} value={item.id}>{item.name}</option>
              ))}
            </select>
          </label>
          <label>Work bay
            <select disabled={status === "waiting" || status === "ready"} required={status === "in_service" || status === "delayed"} value={bayId} onChange={(e) => setBayId(e.target.value)}>
              <option value="">Choose bay</option>
              {bays.filter((bay) => !bay.job_id || bay.job_id === job.id).map((bay) => (
                <option key={bay.id} value={bay.id}>Bay {bay.number}</option>
              ))}
            </select>
          </label>
          <label>Status
            <select value={status} onChange={(event) => setStatus(event.target.value as JobStatus)}>
              {options.map((value) => <option key={value} value={value}>{jobLabels[value] ?? value}</option>)}
            </select>
          </label>
          <label>Estimated collection ({timeZone})
            <input type="datetime-local" disabled={current === "ready"} value={estimate} onChange={(event) => setEstimate(event.target.value)} />
          </label>
          <label>Service notes
            <input maxLength={2000} value={notes} onChange={(event) => setNotes(event.target.value)} />
          </label>
          {status === "delayed" && <label>Delay reason
            <input required maxLength={300} value={delayNote} onChange={(event) => setDelayNote(event.target.value)} />
          </label>}
        </div>
        <div className="actions"><button disabled={busy}>{busy ? "Saving…" : "Save job"}</button></div>
        <p role="status">{error}</p>
      </form>
      {!!job.events?.length && <details>
        <summary>Job history</summary>
        <ul>{job.events.map((event, index) => <li key={index}>
          {displayTime(event.occurred_at, timeZone, true)} · {event.event_type.replace("_", " ")}
          {" · "}{event.previous_value ?? "—"} → {event.new_value ?? "—"}{event.note ? ` · ${event.note}` : ""}
        </li>)}</ul>
      </details>}
    </article>
  );
}