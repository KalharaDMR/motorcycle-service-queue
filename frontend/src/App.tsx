import { useEffect, useState } from "react";
import AuthPanel from "./AuthPanel";
import { clearSession, currentUser, storedUser, type AuthResponse, type AuthUser } from "./auth";
import Booking from "./Booking";
import CenterManagement from "./CenterManagement";
import WorkerDashboard from "./WorkerDashboard";

export default function App() {
  const [user, setUser] = useState<AuthUser | null>(() => storedUser());
  const [checking, setChecking] = useState(true);

  useEffect(() => {
    if (!localStorage.getItem("access_token")) {
      setChecking(false);
      return;
    }
    currentUser().then(setUser).catch(() => {
      clearSession();
      setUser(null);
    }).finally(() => setChecking(false));
  }, []);

  function authenticated(response: AuthResponse) {
    setUser(response.user);
  }

  function logout() {
    clearSession();
    setUser(null);
  }

  if (checking) return <main><p role="status">Checking session…</p></main>;
  if (!user) return <main><AuthPanel onAuthenticated={authenticated} /></main>;

  return (
    <main>
      <header>
        <p className="eyebrow">Service center platform</p>
        <h1>Motorcycle Service Queue</h1>
        <p>{user.name} · {user.role}</p>
        <button className="secondary" onClick={logout}>Sign out</button>
      </header>
      {user.role === "customer" && <Booking customerName={user.name} />}
      {user.role === "worker" && <WorkerDashboard assignedCenterId={user.center_id} workerId={user.id} />}
      {user.role === "admin" && <CenterManagement centerId={user.center_id} />}
    </main>
  );
}