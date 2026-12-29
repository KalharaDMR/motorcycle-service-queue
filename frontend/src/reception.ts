import { request } from "./centers";

export type BoardAppointment = {
  reference: string;
  starts_at: string;
  customer_name: string;
  registration_number: string;
  service_name: string;
  status: "booked" | "checked_in" | "no_show";
};

export type JobStatus = "waiting" | "in_service" | "delayed" | "ready" | "collected";
export type JobEvent = {
  event_type: string;
  previous_value: string | null;
  new_value: string | null;
  note: string | null;
  occurred_at: string;
};
export type QueueEntry = {
  id: string;
  reference: string | null;
  customer_name: string;
  registration_number: string;
  service_name: string;
  queue_category: "routine" | "repair";
  queue_number: number;
  status: JobStatus | string;
  checked_in_at: string;
  assigned_worker_id: string | null;
  assigned_worker_name: string | null;
  started_at: string | null;
  estimated_completion_at: string | null;
  completed_at: string | null;
  collected_at: string | null;
  inspection_findings: string | null;
  repair_quote_lkr: string | null;
  repair_decision: "pending" | "approved" | "declined" | null;
  repair_decision_at: string | null;
  notes: string | null;
  delay_note: string | null;
  events: JobEvent[];
  bay_id: string | null;
};
export type StaffMember = { id: string; name: string; email: string; role: "worker" | "admin" };
export type JobUpdate = {
  status: JobStatus;
  assigned_worker_id: string | null;
  notes: string | null;
  delay_note: string | null;
  estimated_completion_at?: string | null;
  bay_id?: string | null;
  inspection_findings?: string | null;
  repair_quote_lkr?: string | null;
  repair_decision?: "pending" | "approved" | "declined";
};

export type BayState = {
  id: string; number: number; job_id: string | null; registration_number: string | null;
  worker_name: string | null; status: string | null;
};
export type WalkInInput = {
  service_type_id: string; customer_name: string; contact_phone: string; registration_number: string;
};
export const registerWalkIn = (center: string, data: WalkInInput) =>
  request<QueueEntry>(`/centers/${center}/walk-ins`, { method: "POST", body: JSON.stringify(data) });

export type DailyBoard = {
  date: string;
  center_time_zone: string;
  daily_intake_limit: number;
  booked_count: number;
  checked_in_count: number;
  appointments: BoardAppointment[];
  queues: QueueEntry[];
  bays: BayState[];
  walk_in_count: number;
  no_show_count: number;
  metrics: {
    ready_count: number; collected_count: number;
    average_wait_minutes: number | null; average_service_minutes: number | null;
    worker_totals: { worker_name: string; collected_jobs: number; ready_jobs: number }[];
  };
};

export const getBoard = (center: string, date: string, signal?: AbortSignal) =>
  request<DailyBoard>(`/centers/${center}/daily-board?${new URLSearchParams({ date })}`, { signal });

export const checkIn = (center: string, reference: string) =>
  request<QueueEntry>(`/centers/${center}/appointments/${encodeURIComponent(reference)}/check-in`, { method: "POST" });

export const markNoShow = (center: string, reference: string) =>
  request<{ status: string }>(`/centers/${center}/appointments/${encodeURIComponent(reference)}/no-show`, { method: "POST" });

export const listWorkers = (center: string) => request<StaffMember[]>(`/centers/${center}/workers`);

export const updateJob = (center: string, jobId: string, data: JobUpdate) =>
  request<QueueEntry>(`/centers/${center}/jobs/${jobId}`, { method: "PATCH", body: JSON.stringify(data) });