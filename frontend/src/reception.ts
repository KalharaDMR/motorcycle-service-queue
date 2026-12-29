import { request } from "./centers";

export type BoardAppointment = {
  reference: string;
  starts_at: string;
  customer_name: string;
  registration_number: string;
  service_name: string;
  status: "booked" | "checked_in";
};

export type JobStatus = "waiting" | "in_service" | "delayed" | "ready";
export type JobEvent = {
  event_type: string;
  previous_value: string | null;
  new_value: string | null;
  note: string | null;
  occurred_at: string;
};
export type QueueEntry = {
  id: string;
  reference: string;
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
  notes: string | null;
  delay_note: string | null;
  events: JobEvent[];
};
export type StaffMember = { id: string; name: string; email: string; role: "worker" | "admin" };
export type JobUpdate = {
  status: JobStatus;
  assigned_worker_id: string | null;
  notes: string | null;
  delay_note: string | null;
  estimated_completion_at?: string | null;
};

export type DailyBoard = {
  date: string;
  center_time_zone: string;
  daily_intake_limit: number;
  booked_count: number;
  checked_in_count: number;
  appointments: BoardAppointment[];
  queues: QueueEntry[];
};

export const getBoard = (center: string, date: string, signal?: AbortSignal) =>
  request<DailyBoard>(`/centers/${center}/daily-board?${new URLSearchParams({ date })}`, { signal });

export const checkIn = (center: string, reference: string) =>
  request<QueueEntry>(`/centers/${center}/appointments/${encodeURIComponent(reference)}/check-in`, { method: "POST" });

export const listWorkers = (center: string) => request<StaffMember[]>(`/centers/${center}/workers`);

export const updateJob = (center: string, jobId: string, data: JobUpdate) =>
  request<QueueEntry>(`/centers/${center}/jobs/${jobId}`, { method: "PATCH", body: JSON.stringify(data) });