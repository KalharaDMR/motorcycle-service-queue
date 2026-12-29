import { useEffect, useState } from "react";
import { displayTime, localDate } from "./appointments";
import { listCenters, type Center } from "./centers";
import JobEditor from "./JobEditor";
import { MetricGrid, StatusBadge } from "./WorkspaceUI";
import WalkInForm from "./WalkInForm";
import { checkIn, getBoard, listWorkers, markNoShow, updateJob, type DailyBoard, type JobUpdate, type QueueEntry, type StaffMember } from "./reception";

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

  async function saveJob(job: QueueEntry, update: JobUpdate) {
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

  async function absent(reference: string) {
    setBusy(reference);
    setNotice("");
    try {
      await markNoShow(centerId, reference);
      setNotice("Appointment marked as no-show.");
      setRefresh((value) => value + 1);
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "Unable to mark no-show.");
    } finally {
      setBusy("");
    }
  }

  return (
    <section>
      <h2>Worker dashboard</h2>
      <p>Check motorcycles in, assign one worker to each job, and record progress separately from the worker profile.</p>
      <div className="panel fields" id="daily-board">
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
          <MetricGrid items={[
            { label: "Appointments", value: board.booked_count, tone: "blue" },
            { label: "Checked in", value: board.checked_in_count, tone: "teal" },
            { label: "Walk-ins", value: board.walk_in_count, tone: "amber" },
            { label: "Daily limit", value: board.daily_intake_limit, tone: "green" },
          ]} />
          <p className="muted">{board.no_show_count} no-shows recorded</p>
        </div>
        {center && day === today && <WalkInForm key={center.id} center={center} onCreated={(message) => {
          setNotice(message);
          setRefresh((value) => value + 1);
        }} />}
        <section className="panel" id="work-bays">
          <h3>Live work bays</h3>
          <div className="queue-columns">{board.bays.map((bay) => (
            <article className={"bay-card " + (bay.job_id ? "bay-occupied" : "bay-free")} key={bay.id}>
              <strong>Bay {bay.number}</strong>
              <StatusBadge status={bay.job_id ? (bay.status ?? "in_service") : "available"} />
              <p>{bay.job_id ? `${bay.registration_number} · ${bay.worker_name || "Unassigned"}` : "Available for work"}</p>
            </article>
          ))}</div>
        </section>
        <section className="panel" id="appointments">
          <h3>Appointments</h3>
          <label>Search registration, reference or customer<input value={query} onChange={(event) => setQuery(event.target.value)} /></label>
          {!matching.length && <p>No matching appointments.</p>}
          <div className="board-list">
            {matching.map((item) => (
              <article className="board-row" key={item.reference}>
                <div>
                  <strong>{item.registration_number}</strong>
                  <p>{item.customer_name} · {item.service_name}</p>
                  <small>{displayTime(item.starts_at, board.center_time_zone)}</small>
                  <StatusBadge status={item.status} />
                </div>
                {item.status === "booked" && <button className="secondary" disabled={Boolean(busy) || Date.now() < new Date(item.starts_at).getTime() + 15 * 60000}
                  onClick={() => absent(item.reference)}>Mark no-show</button>}
                {item.status === "booked" && <button disabled={Boolean(busy) || day !== today}
                  onClick={() => arrive(item.reference)}>{busy === item.reference ? "Checking in…" : "Check in"}</button>}
              </article>
            ))}
          </div>
          {day !== today && <small>Check-in is available on the appointment date.</small>}
        </section>
        <section className="panel" id="service-jobs">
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
                  <JobEditor key={job.id} job={job} workers={workers} bays={board.bays} timeZone={board.center_time_zone} busy={busy === job.id} onSave={saveJob} />
                ))}
              </div>;
            })}
          </div>
        </section>
      </>}
    </section>
  );
}