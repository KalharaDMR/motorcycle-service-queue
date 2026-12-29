import { useEffect, useState, type FormEvent } from "react";
import { listCenters, type Center } from "./centers";
import { StatusBadge } from "./WorkspaceUI";
import {
  bookAppointment, cancelAppointment, displayTime, getSlots, localDate, lookupAppointment, myBookings,
  type Appointment, type JobStatus, type Slot,
} from "./appointments";

const jobLabels: Record<JobStatus, string> = {
  waiting: "Waiting",
  in_service: "In service",
  delayed: "Delayed",
  ready: "Ready",
  collected: "Collected",
};

function errorText(error: unknown) {
  return error instanceof Error ? error.message : "Something went wrong.";
}

function Confirmation({ appointment, onUpdate }: {
  appointment: Appointment; onUpdate: (value: Appointment) => void;
}) {
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  async function cancel() {
    setBusy(true);
    setNotice("");
    try {
      onUpdate(await cancelAppointment(appointment.reference));
      setNotice("Booking cancelled.");
    } catch (error) {
      setNotice(errorText(error));
    } finally {
      setBusy(false);
    }
  }
  return (
    <section className="panel">
      <h2>Booking details</h2>
      <p><strong>Reference</strong> <span className="reference">{appointment.reference}</span></p>
      <StatusBadge status={appointment.job_status ?? appointment.status} />
      <p>{appointment.service_name}</p>
      {appointment.registration_number && <p>Motorcycle · {appointment.registration_number}</p>}
      <p>Arrival · {displayTime(appointment.starts_at, appointment.center_time_zone, true)}</p>
      <p>Estimated collection · {appointment.estimated_collection_at ? displayTime(appointment.estimated_collection_at, appointment.center_time_zone, true) : "After inspection"}</p>
      <p>Assigned worker · {appointment.assigned_worker_name || "Not assigned yet"}</p>
      <p>Service progress · {appointment.job_status ? jobLabels[appointment.job_status] : "Not checked in"}</p>
      {appointment.collected_at && <p>Collected · {displayTime(appointment.collected_at, appointment.center_time_zone, true)}</p>}
      {appointment.actual_completion_at && <p>Ready · {displayTime(appointment.actual_completion_at, appointment.center_time_zone, true)}</p>}
      {appointment.status === "booked" && <button className="secondary" disabled={busy} onClick={cancel}>Cancel booking</button>}
      <p role="status">{notice}</p>
    </section>
  );
}

function BookingForm({ center, customerName, onBooked }: {
  center: Center; customerName: string; onBooked: (value: Appointment) => void;
}) {
  const services = center.services.filter((service) =>
    service.is_active && service.planned_minutes);
  const preferred = services.find((service) => service.name.toLowerCase() === "full service") ?? services[0];
  const [serviceId, setServiceId] = useState(preferred?.id ?? "");
  const [date, setDate] = useState(() => localDate(center.time_zone));
  const [slots, setSlots] = useState<Slot[]>([]);
  const [selected, setSelected] = useState("");
  const [slotState, setSlotState] = useState("Loading");
  const [refresh, setRefresh] = useState(0);
  const [name, setName] = useState(customerName);
  const [phone, setPhone] = useState("");
  const [bike, setBike] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    setSlots([]);
    setSelected("");
    if (!serviceId || !date) {
      setSlotState("Choose a service and date");
      return () => controller.abort();
    }
    setSlotState("Loading");
    getSlots(center.id, serviceId, date, controller.signal).then((data) => {
      setSlots(data);
      setSlotState(data.length ? "Available" : "No slots available for this date");
    }).catch(() => {
      if (!controller.signal.aborted) setSlotState("Unable to load slots");
    });
    return () => controller.abort();
  }, [center.id, serviceId, date, refresh]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selected) return;
    setBusy(true);
    setNotice("");
    try {
      const result = await bookAppointment({
        center_id: center.id, service_type_id: serviceId, starts_at: selected,
        customer_name: name, contact_phone: phone, registration_number: bike,
      });
      onBooked(result);
      setName("");
      setPhone("");
      setBike("");
      setRefresh((value) => value + 1);
    } catch (error) {
      setNotice(errorText(error));
      setRefresh((value) => value + 1);
    } finally {
      setBusy(false);
    }
  }

  const selectedSlot = slots.find((slot) => slot.starts_at === selected);
  const selectedService = services.find((service) => service.id === serviceId);
  return (
    <form className="panel" id="book-service" onSubmit={submit}>
      <h2>Book a service</h2>
      <p>{center.name} · Times shown in {center.time_zone}</p>
      <div className="fields">
        <label>Service<select required value={serviceId} onChange={(e) => setServiceId(e.target.value)}>
          {!services.length && <option value="">No bookable services</option>}
          {services.map((service) => <option key={service.id} value={service.id}>{service.name}</option>)}
        </select></label>
        <label>Date<input required type="date" min={localDate(center.time_zone)} value={date} onChange={(e) => setDate(e.target.value)} /></label>
      </div>
      <h3>Available arrival times</h3>
      <p role="status">{slotState}</p>
      <div className="slots">
        {slots.map((slot) => (
          <button key={slot.starts_at} type="button" className={selected === slot.starts_at ? "slot selected" : "slot"}
            aria-pressed={selected === slot.starts_at} onClick={() => setSelected(slot.starts_at)}>
            {displayTime(slot.starts_at, center.time_zone)}
          </button>
        ))}
      </div>
      {selectedService?.queue_category === "repair" && <p>Book an inspection. Repair cost and collection time are confirmed after diagnosis.</p>}
      {selectedSlot?.estimated_collection_at && <p>Estimated collection · {displayTime(selectedSlot.estimated_collection_at, center.time_zone, true)}</p>}
      <h3>Customer and motorcycle</h3>
      <div className="fields">
        <label>Name<input required maxLength={150} value={name} onChange={(e) => setName(e.target.value)} /></label>
        <label>Phone<input required type="tel" maxLength={30} value={phone} onChange={(e) => setPhone(e.target.value)} /></label>
        <label>Motorcycle registration number<input required maxLength={40} placeholder="Registration number" value={bike} onChange={(e) => setBike(e.target.value)} /></label>
      </div>
      <div className="actions"><button disabled={!selected || busy}>{busy ? "Booking…" : "Confirm booking"}</button></div>
      <p role="status">{notice}</p>
    </form>
  );
}

function MyServices({ refresh, onOpen }: { refresh: number; onOpen: (appointment: Appointment) => void }) {
  const [bookings, setBookings] = useState<Appointment[]>([]);
  const [notice, setNotice] = useState("Loading your bookings…");

  useEffect(() => {
    myBookings().then((data) => {
      setBookings(data);
      setNotice(data.length ? "" : "You have no bookings yet.");
    }).catch((error) => setNotice(errorText(error)));
  }, [refresh]);

  return (
    <section className="panel" id="my-motorcycles">
      <h2>My motorcycles</h2>
      <p>Track each booking, the assigned worker, and when the motorcycle should be ready.</p>
      {notice && <p role="status">{notice}</p>}
      <div className="board-list">
        {bookings.map((item) => (
          <article className="board-row" key={item.reference}>
            <div>
              <div className="card-heading"><strong>{item.registration_number || item.reference}</strong><StatusBadge status={item.job_status ?? item.status} /></div>
              <p>{item.service_name}</p>
              <small>
                Worker · {item.assigned_worker_name || "Not assigned"}
                {" · "}Collection · {(item.estimated_collection_at ? displayTime(item.estimated_collection_at, item.center_time_zone, true) : "After inspection")}
              </small>
            </div>
            <button className="secondary" type="button" onClick={() => onOpen(item)}>View</button>
          </article>
        ))}
      </div>
    </section>
  );
}

export default function Booking({ customerName = "" }: { customerName?: string }) {
  const [centers, setCenters] = useState<Center[]>([]);
  const [centerId, setCenterId] = useState("");
  const [state, setState] = useState("Loading centers");
  const [appointment, setAppointment] = useState<Appointment | null>(null);
  const [revision, setRevision] = useState(0);
  const [reference, setReference] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    listCenters(controller.signal).then((data) => {
      setCenters(data);
      setCenterId(data[0]?.id ?? "");
      setState(data.length ? "" : "No centers configured");
    }).catch(() => {
      if (!controller.signal.aborted) setState("Unable to load centers");
    });
    return () => controller.abort();
  }, []);

  async function lookup(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setNotice("");
    try {
      setAppointment(await lookupAppointment(reference.trim()));
    } catch (error) {
      setNotice(errorText(error));
    } finally {
      setBusy(false);
    }
  }

  const center = centers.find((item) => item.id === centerId);
  return <>
    {state && <p role="status">{state}</p>}
    {centers.length > 1 && <label>Center<select value={centerId} onChange={(e) => setCenterId(e.target.value)}>
      {centers.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
    </select></label>}
    <MyServices refresh={revision} onOpen={setAppointment} />
    {center && <BookingForm key={center.id} center={center} customerName={customerName} onBooked={(value) => {
      setAppointment(value);
      setRevision((current) => current + 1);
    }} />}
    <form className="panel" id="find-booking" onSubmit={lookup}>
      <h2>Find a booking</h2>
      <label>Booking reference<input required value={reference} onChange={(e) => setReference(e.target.value)} /></label>
      <div className="actions"><button disabled={busy}>Find booking</button></div>
      <p role="status">{notice}</p>
    </form>
    {appointment && <Confirmation key={appointment.reference + appointment.status} appointment={appointment} onUpdate={(value) => {
      setAppointment(value);
      setRevision((current) => current + 1);
    }} />}
  </>;
}