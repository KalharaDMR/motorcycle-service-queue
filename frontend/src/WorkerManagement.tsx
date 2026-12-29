import { useEffect, useState, type FormEvent } from "react";
import { listCenterUsers, provisionCenterUser, type ProvisionUser } from "./admin";
import type { AuthUser } from "./auth";

export default function WorkerManagement({ centerId }: { centerId: string }) {
  const [users, setUsers] = useState<AuthUser[]>([]);
  const [form, setForm] = useState<ProvisionUser>({
    email: "", name: "", password: "", role: "worker",
  });
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    listCenterUsers(centerId).then(setUsers).catch((error) => {
      setNotice(error instanceof Error ? error.message : "Unable to load users.");
    });
  }, [centerId]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setNotice("");
    try {
      const created = await provisionCenterUser(centerId, form);
      setUsers((current) => [...current, created].sort((a, b) => a.name.localeCompare(b.name)));
      setForm({ email: "", name: "", password: "", role: "worker" });
      setNotice("Account created.");
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "Unable to create account.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="panel" id="staff">
      <h2>Worker and admin accounts</h2>
      <ul>{users.map((user) => <li key={user.id}>{user.name} · {user.email} · {user.role}</li>)}</ul>
      <form onSubmit={submit}>
        <div className="fields">
          <label>Name<input required maxLength={150} value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></label>
          <label>Email<input required type="email" maxLength={320} value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></label>
          <label>Password<input required type="password" minLength={8} maxLength={128} value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} /></label>
          <label>Role<select value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value as ProvisionUser["role"] })}>
            <option value="worker">Worker</option><option value="admin">Admin</option>
          </select></label>
        </div>
        <div className="actions"><button disabled={busy}>{busy ? "Creating…" : "Create account"}</button></div>
        <p role="status">{notice}</p>
      </form>
    </section>
  );
}
