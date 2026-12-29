export function MetricGrid({ items }: { items: { label: string; value: string | number; tone?: "teal" | "blue" | "amber" | "green" }[] }) {
  return <div className="metric-grid">{items.map((item) => <div className={"metric metric-" + (item.tone ?? "teal")} key={item.label}>
    <span className="metric-label">{item.label}</span>
    <strong>{item.value}</strong>
  </div>)}</div>;
}

const statusLabels: Record<string, string> = {
  waiting: "Waiting", in_service: "In service", delayed: "Delayed", ready: "Ready",
  available: "Available", collected: "Collected", booked: "Booked", checked_in: "Checked in", no_show: "No-show", cancelled: "Cancelled",
};

export function StatusBadge({ status }: { status: string }) {
  return <span className={"status-badge status-" + status}>
    <span className="status-dot" aria-hidden="true" />{statusLabels[status] ?? status}
  </span>;
}
