import { useEffect, useState } from "react";
import AuthPanel from "./AuthPanel";
import { clearSession, currentUser, storedUser, type AuthResponse, type AuthUser } from "./auth";
import Booking from "./Booking";
import CenterManagement from "./CenterManagement";
import WorkerDashboard from "./WorkerDashboard";
import { BrandMark, WorkshopArt } from "./WorkshopArt";

const workspaces = {
  customer: { title: "Customer workspace", description: "Book a service and follow your motorcycle’s progress.", links: [["My motorcycles", "my-motorcycles"], ["Book a service", "book-service"], ["Find a booking", "find-booking"]] },
  worker: { title: "Workshop dashboard", description: "Manage arrivals, shared bays and service jobs throughout the day.", links: [["Daily board", "daily-board"], ["Work bays", "work-bays"], ["Appointments", "appointments"], ["Service jobs", "service-jobs"]] },
  admin: { title: "Center management", description: "Configure your center, manage staff and review daily performance.", links: [["Settings", "center-settings"], ["Services", "service-types"], ["Staff", "staff"], ["Reports", "reports"]] },
};

function Brand() {
  return <div className="brand"><span className="brand-mark"><BrandMark /></span>
    <span className="brand-name">MotoDesk<small>Service center platform</small></span>
  </div>;
}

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

  if (checking) return <main className="loading-screen"><p role="status">Loading workspace…</p></main>;
  if (!user) return <main className="auth-layout">
    <section className="auth-intro">
      <Brand />
      <div className="auth-intro-content">
        <p className="overline">Workshop operations</p>
        <h1>Motorcycle service, organized.</h1>
        <p>Appointments, workshop queues and collection updates in one place.</p>
        <WorkshopArt />
      </div>
      <div className="auth-foot">Motorcycle Service Queue</div>
    </section>
    <div className="auth-content"><AuthPanel onAuthenticated={authenticated} /></div>
  </main>;

  const workspace = workspaces[user.role];
  return <>
    <div className="topbar">
      <div className="topbar-inner">
        <Brand />
        <div className="profile">
          <span className="avatar" aria-hidden="true">{user.name.charAt(0).toUpperCase()}</span>
          <span className="profile-name">{user.name}<small>{user.role}</small></span>
          <button className="topbar-button" onClick={logout}>Sign out</button>
        </div>
      </div>
    </div>
    <main className="workspace">
      <section className="workspace-hero">
        <div className="hero-copy">
          <p className="overline">Motorcycle Service Queue</p>
          <h1>{workspace.title}</h1>
          <p>{workspace.description}</p>
        </div>
        <WorkshopArt />
      </section>
      <nav className="workspace-nav" aria-label="Workspace sections">
        {workspace.links.map(([label, id]) => <a key={id} href={"#" + id}>{label}</a>)}
      </nav>
      <div className="workspace-content">
        {user.role === "customer" && <Booking customerName={user.name} />}
        {user.role === "worker" && <WorkerDashboard assignedCenterId={user.center_id} workerId={user.id} />}
        {user.role === "admin" && <CenterManagement centerId={user.center_id} />}
      </div>
      <footer className="workspace-footer">MotoDesk <span>Service center platform</span></footer>
    </main>
  </>;
}
