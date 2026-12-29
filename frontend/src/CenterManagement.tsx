import { useEffect, useState, type FormEvent } from "react";
import { listCenters, saveCenter, saveService, type Center, type CenterInput, type Service, type ServiceInput } from "./centers";
import AdminReport from "./AdminReport";
import WorkerManagement from "./WorkerManagement";

const days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

type DayForm = { weekday: number; enabled: boolean; opens_at: string; closes_at: string };
type CenterForm = Omit<CenterInput, "hours"> & { hours: DayForm[] };

function toForm(center: Center): CenterForm {
  return {
    name: center.name,
    time_zone: center.time_zone,
    daily_intake_limit: center.daily_intake_limit,
    bay_count: center.bays.filter((bay) => bay.is_active).length,
    hours: days.map((_, weekday) => {
      const hours = center.hours.find((day) => day.weekday === weekday);
      return {
        weekday,
        enabled: Boolean(hours),
        opens_at: hours?.opens_at.slice(0, 5) ?? "08:00",
        closes_at: hours?.closes_at.slice(0, 5) ?? "17:00",
      };
    }),
  };
}

function message(error: unknown): string {
  return error instanceof Error ? error.message : "Something went wrong.";
}

function Settings({ center, onSave }: { center: Center; onSave: (center: Center) => void }) {
  const [form, setForm] = useState(() => toForm(center));
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);

  function changeDay(index: number, patch: Partial<DayForm>) {
    setForm((current) => ({
      ...current,
      hours: current.hours.map((day, i) => i === index ? { ...day, ...patch } : day),
    }));
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setNotice("");
    setBusy(true);
    try {
      const updated = await saveCenter(center.id, {
        ...form,
        hours: form.hours.filter((day) => day.enabled).map(({ weekday, opens_at, closes_at }) => ({
          weekday, opens_at, closes_at,
        })),
      });
      setForm(toForm(updated));
      onSave(updated);
      setNotice("Center settings saved.");
    } catch (error) {
      setNotice(message(error));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="panel" id="center-settings" onSubmit={submit}>
      <h2>Center settings</h2>
      <div className="fields">
        <label>Center name<input required maxLength={150} value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></label>
        <label>Time zone<input required value={form.time_zone} onChange={(e) => setForm({ ...form, time_zone: e.target.value })} /></label>
        <label>Daily intake limit<input type="number" min="1" max="1000" required value={form.daily_intake_limit} onChange={(e) => setForm({ ...form, daily_intake_limit: Number(e.target.value) })} /></label>
        <label>Shared work bays<input type="number" min="1" max="100" required value={form.bay_count} onChange={(e) => setForm({ ...form, bay_count: Number(e.target.value) })} /></label>
      </div>
      <h3>Opening hours</h3>
      <div className="hours">
        {form.hours.map((day, index) => (
          <div className="day" key={day.weekday}>
            <label className="check"><input type="checkbox" checked={day.enabled} onChange={(e) => changeDay(index, { enabled: e.target.checked })} />{days[day.weekday]}</label>
            <input aria-label={`${days[day.weekday]} opening time`} type="time" required disabled={!day.enabled} value={day.opens_at} onChange={(e) => changeDay(index, { opens_at: e.target.value })} />
            <span>to</span>
            <input aria-label={`${days[day.weekday]} closing time`} type="time" required disabled={!day.enabled} value={day.closes_at} onChange={(e) => changeDay(index, { closes_at: e.target.value })} />
          </div>
        ))}
      </div>
      <button disabled={busy}>{busy ? "Saving…" : "Save center settings"}</button>
      <p role="status">{notice}</p>
    </form>
  );
}

const emptyService: ServiceInput = { name: "", queue_category: "routine", planned_minutes: 55, is_active: true };

function Services({ center, onSave }: { center: Center; onSave: (service: Service) => void }) {
  const [editing, setEditing] = useState<string | undefined>();
  const [form, setForm] = useState<ServiceInput>(emptyService);
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);

  function edit(service?: Service) {
    setEditing(service?.id);
    setForm(service ? {
      name: service.name, queue_category: service.queue_category,
      planned_minutes: service.planned_minutes, is_active: service.is_active,
    } : emptyService);
    setNotice("");
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setNotice("");
    try {
      const saved = await saveService(center.id, form, editing);
      onSave(saved);
      setEditing(undefined);
      setForm(emptyService);
      setNotice("Service saved.");
    } catch (error) {
      setNotice(message(error));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="panel" id="service-types">
      <h2>Service types</h2>
      <ul className="service-list">
        {center.services.map((service) => (
          <li key={service.id}>
            <span><strong>{service.name}</strong><small>{service.queue_category} · {service.planned_minutes ? `${service.planned_minutes} min` : "Duration unknown"}{!service.is_active && " · Inactive"}</small></span>
            <button className="secondary" type="button" onClick={() => edit(service)}>Edit</button>
          </li>
        ))}
      </ul>
      <form onSubmit={submit}>
        <h3>{editing ? "Edit service" : "Add service"}</h3>
        <div className="fields">
          <label>Service name<input required maxLength={100} value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></label>
          <label>Queue<select value={form.queue_category} onChange={(e) => setForm({ ...form, queue_category: e.target.value as ServiceInput["queue_category"] })}>
            <option value="routine">Routine / red</option><option value="repair">Repair / blue</option>
          </select></label>
          <label>{form.queue_category === "repair" ? "Inspection minutes for online booking" : "Planned minutes"}<input type="number" min="1" max="1440" required={form.queue_category === "routine"} value={form.planned_minutes ?? ""} onChange={(e) => setForm({ ...form, planned_minutes: e.target.value ? Number(e.target.value) : null })} /></label>
          <label className="check"><input type="checkbox" checked={form.is_active} onChange={(e) => setForm({ ...form, is_active: e.target.checked })} />Active</label>
        </div>
        <div className="actions"><button disabled={busy}>{busy ? "Saving…" : "Save service"}</button>
          {editing && <button className="secondary" type="button" onClick={() => edit()}>Cancel edit</button>}
        </div>
        <p role="status">{notice}</p>
      </form>
    </section>
  );
}

export default function CenterManagement({ centerId }: { centerId?: string | null }) {
  const [centers, setCenters] = useState<Center[]>([]);
  const [state, setState] = useState("Loading");
  const [selected, setSelected] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    listCenters(controller.signal).then((data) => {
      const visible = centerId ? data.filter((item) => item.id === centerId) : data;
      setCenters(visible);
      setSelected(visible[0]?.id ?? "");
      setState(data.length ? "Connected" : "No centers configured");
    }).catch(() => {
      if (!controller.signal.aborted) setState("Unable to load centers");
    });
    return () => controller.abort();
  }, [centerId]);

  const center = centers.find((item) => item.id === selected);

  function updateCenter(updated: Center) {
    setCenters((current) => current.map((item) => item.id === updated.id ? updated : item));
  }

  function updateService(service: Service) {
    setCenters((current) => current.map((item) => item.id !== selected ? item : {
      ...item,
      services: [...item.services.filter((existing) => existing.id !== service.id), service].sort((a, b) => a.name.localeCompare(b.name)),
    }));
  }

  return (
    <section>
      <header>
        <h2>Center management</h2>
        <p>Configure the center, staff the workshop, and review the day’s jobs.</p>
        <p className="connection" role="status">Center data — {state}</p>
      </header>
      {center && <>
        {centers.length > 1 && <label>Center<select value={selected} onChange={(e) => setSelected(e.target.value)}>
          {centers.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
        </select></label>}
        <Settings key={center.id} center={center} onSave={updateCenter} />
        <Services key={center.id} center={center} onSave={updateService} />
        <WorkerManagement centerId={center.id} />
        <AdminReport centerId={center.id} timeZone={center.time_zone} />
      </>}
    </section>
  );
}