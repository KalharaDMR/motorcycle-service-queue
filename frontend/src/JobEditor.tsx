import { useEffect, useState, type FormEvent } from "react";
import { StatusBadge } from "./WorkspaceUI";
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
  const [findings, setFindings] = useState(job.inspection_findings ?? "");
  const [quote, setQuote] = useState(job.repair_quote_lkr ?? "");
  const [decision, setDecision] = useState<"pending" | "approved" | "declined">(job.repair_decision ?? "pending");
  const [printing, setPrinting] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    setBayId(job.bay_id ?? "");
    setWorkerId(job.assigned_worker_id ?? "");
    setStatus(job.status as JobStatus);
    setNotes(job.notes ?? "");
    setDelayNote(job.delay_note ?? "");
    setEstimate(toZonedInput(job.estimated_completion_at, timeZone));
    setFindings(job.inspection_findings ?? "");
    setQuote(job.repair_quote_lkr ?? "");
    setDecision(job.repair_decision ?? "pending");
    setError("");
  }, [job, timeZone]);

  useEffect(() => {
    if (!printing) return;
    const finished = () => setPrinting(false);
    window.addEventListener("afterprint", finished);
    window.print();
    return () => window.removeEventListener("afterprint", finished);
  }, [printing]);

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    try {
      const update: JobUpdate = { status, assigned_worker_id: workerId || null, notes, delay_note: delayNote };
      if (job.queue_category === "repair" && current === "waiting") {
        if (findings !== (job.inspection_findings ?? "") || quote !== (job.repair_quote_lkr ?? "") ||
            decision !== (job.repair_decision ?? "pending")) {
          update.inspection_findings = findings || null;
          update.repair_quote_lkr = quote || null;
          update.repair_decision = decision;
        }
      }
      if ((status === "in_service" || status === "delayed") && bayId !== (job.bay_id ?? "")) update.bay_id = bayId || null;
      if (estimate !== toZonedInput(job.estimated_completion_at, timeZone)) {
        update.estimated_completion_at = estimate ? fromZonedInput(estimate, timeZone) : null;
      }
      onSave(job, update);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Invalid collection time.");
    }
  }

  const options = [current, ...(current === "waiting" && job.queue_category === "repair" && decision === "declined"
    ? ["ready" as JobStatus] : transitions[current] ?? [])];
  return (
    <article className="job-card">
      <div className="card-heading"><strong>{job.registration_number}</strong><StatusBadge status={current} /></div>
      <p>{job.customer_name} · {job.service_name} · Queue #{job.queue_number}</p>
      <p>
        {job.started_at ? `Started ${displayTime(job.started_at, timeZone, true)}` : "Not started"}
        {" · "}{job.completed_at ? `Ready ${displayTime(job.completed_at, timeZone, true)}` : "Not ready"}
        {job.collected_at && ` · Collected ${displayTime(job.collected_at, timeZone, true)}`}
      </p>
      <form onSubmit={submit}>
        <div className="fields">
          <label>Assigned worker
            <select disabled={current === "ready" || current === "collected"} required={status === "in_service" || status === "delayed" || (status === "ready" && decision !== "declined")} value={workerId} onChange={(event) => setWorkerId(event.target.value)}>
              <option value="">Unassigned</option>
              {workers.filter((item) => item.role === "worker").map((item) => (
                <option key={item.id} value={item.id}>{item.name}</option>
              ))}
            </select>
          </label>
          <label>Work bay
            <select disabled={status === "waiting" || status === "ready" || status === "collected"} required={status === "in_service" || status === "delayed"} value={bayId} onChange={(e) => setBayId(e.target.value)}>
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
            <input type="datetime-local" disabled={current === "ready" || current === "collected"} value={estimate} onChange={(event) => setEstimate(event.target.value)} />
          </label>
          {job.queue_category === "repair" && current === "waiting" && <>
            <label>Inspection findings
              <textarea maxLength={2000} value={findings} onChange={(e) => { setFindings(e.target.value); setDecision("pending"); setStatus(current); }} />
            </label>
            <label>Repair quote (LKR)
              <input type="number" min="0" step="0.01" value={quote} onChange={(e) => { setQuote(e.target.value); setDecision("pending"); setStatus(current); }} />
            </label>
            <label>Customer decision
              <select value={decision} onChange={(e) => {
                setDecision(e.target.value as "pending" | "approved" | "declined");
                setStatus(current);
              }}>
                <option value="pending">Pending</option>
                <option value="approved">Customer approved</option>
                <option value="declined">Customer declined</option>
              </select>
            </label>
          </>}
          {job.queue_category === "repair" && current !== "waiting" && <p>
            Repair decision · {job.repair_decision ?? "Not recorded"}
          </p>}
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
      {!job.reference && <>
        <button className="secondary" type="button" onClick={() => setPrinting(true)}>Print walk-in receipt</button>
        {printing && <div className="print-receipt">
          <h1>Motorcycle service receipt</h1>
          <p>Registration · {job.registration_number}</p>
          <p>Queue · {job.queue_category} #{job.queue_number}</p>
          <p>Service · {job.service_name}</p>
          <p>Status · {jobLabels[current]}</p>
          <p>Worker · {job.assigned_worker_name ?? "Not assigned"}</p>
          <p>Estimated collection · {job.estimated_completion_at ? displayTime(job.estimated_completion_at, timeZone, true) : "To be confirmed"}</p>
        </div>}
      </>}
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