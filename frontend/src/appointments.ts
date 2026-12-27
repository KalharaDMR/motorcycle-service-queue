import { request } from "./centers";

export type Slot = { starts_at: string; estimated_collection_at: string };
export type Appointment = Slot & {
  reference: string;
  center_id: string;
  service_type_id: string;
  service_name: string;
  center_time_zone: string;
  status: "booked" | "cancelled";
};
export type BookingInput = {
  center_id: string;
  service_type_id: string;
  starts_at: string;
  customer_name: string;
  contact_phone: string;
  registration_number: string;
};

export function getSlots(center: string, service: string, date: string, signal?: AbortSignal) {
  const params = new URLSearchParams({ service_type_id: service, date });
  return request<Slot[]>(`/centers/${center}/availability?${params}`, { signal });
}
export const bookAppointment = (data: BookingInput) =>
  request<Appointment>("/appointments", { method: "POST", body: JSON.stringify(data) });
export const lookupAppointment = (reference: string) =>
  request<Appointment>(`/appointments/${encodeURIComponent(reference)}`);
export const cancelAppointment = (reference: string) =>
  request<Appointment>(`/appointments/${encodeURIComponent(reference)}/cancel`, { method: "POST" });

export function localDate(zone: string, now = new Date()): string {
  const parts = new Intl.DateTimeFormat("en", {
    timeZone: zone, year: "numeric", month: "2-digit", day: "2-digit",
  }).formatToParts(now);
  const part = (type: string) => parts.find((item) => item.type === type)?.value;
  return `${part("year")}-${part("month")}-${part("day")}`;
}

export function displayTime(value: string, zone: string, withDate = false): string {
  return new Intl.DateTimeFormat("en", {
    timeZone: zone, ...(withDate ? { dateStyle: "medium", timeStyle: "short" } : { timeStyle: "short" }),
  }).format(new Date(value));
}