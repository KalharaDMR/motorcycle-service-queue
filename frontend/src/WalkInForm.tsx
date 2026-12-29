import { useState, type FormEvent } from "react";
import type { Center } from "./centers";
import { registerWalkIn } from "./reception";

export default function WalkInForm({ center, onCreated }: { center: Center; onCreated: (message: string) => void }) {
  const services = center.services.filter((service) => service.is_active);
  const [service, setService] = useState(services[0]?.id ?? "");
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [registration, setRegistration] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setNotice("");
    try {
      const job = await registerWalkIn(center.id, {
        service_type_id: service, customer_name: name, contact_phone: phone, registration_number: registration,
      });
      onCreated(`Walk-in registered · ${job.queue_category} queue #${job.queue_number}.`);
      setName("");
      setPhone("");
      setRegistration("");
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "Unable to register walk-in.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="panel" onSubmit={submit}>
      <h3>Register walk-in</h3>
      <div className="fields">
        <label>Motorcycle registration<input required maxLength={40} value={registration} onChange={(e) => setRegistration(e.target.value)} /></label>
        <label>Customer name<input required maxLength={150} value={name} onChange={(e) => setName(e.target.value)} /></label>
        <label>Phone<input required type="tel" maxLength={30} value={phone} onChange={(e) => setPhone(e.target.value)} /></label>
        <label>Service<select required value={service} onChange={(e) => setService(e.target.value)}>
          {!services.length && <option value="">No active services</option>}
          {services.map((item) => <option key={item.id} value={item.id}>{item.name} · {item.queue_category === "routine" ? "Red" : "Blue"}</option>)}
        </select></label>
      </div>
      <div className="actions"><button disabled={busy || !service}>{busy ? "Registering…" : "Register walk-in"}</button></div>
      <p role="status">{notice}</p>
    </form>
  );
}