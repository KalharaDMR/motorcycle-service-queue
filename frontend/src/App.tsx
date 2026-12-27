import { useState } from "react";
import Booking from "./Booking";
import CenterManagement from "./CenterManagement";

export default function App() {
  const [page, setPage] = useState<"booking" | "centers">("booking");
  return (
    <main>
      <header>
        <p className="eyebrow">Service center platform</p>
        <h1>Motorcycle Service Queue</h1>
        <nav className="navigation" aria-label="Main navigation">
          <button className={page === "booking" ? "" : "secondary"} aria-current={page === "booking" ? "page" : undefined} onClick={() => setPage("booking")}>Appointments</button>
          <button className={page === "centers" ? "" : "secondary"} aria-current={page === "centers" ? "page" : undefined} onClick={() => setPage("centers")}>Center management</button>
        </nav>
      </header>
      {page === "booking" ? <Booking /> : <CenterManagement />}
    </main>
  );
}