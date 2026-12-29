export type Hours = { weekday: number; opens_at: string; closes_at: string };
export type Service = {
  id: string;
  name: string;
  queue_category: "routine" | "repair";
  planned_minutes: number | null;
  is_active: boolean;
};
export type ServiceInput = Omit<Service, "id">;
export type Center = {
  id: string;
  name: string;
  time_zone: string;
  daily_intake_limit: number;
  hours: Hours[];
  bays: { id: string; number: number; is_active: boolean }[];
  services: Service[];
};
export type CenterInput = {
  name: string;
  time_zone: string;
  daily_intake_limit: number;
  bay_count: number;
  hours: Hours[];
};

export async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const token = typeof localStorage === "undefined" ? null : localStorage.getItem("access_token");
  const response = await fetch(`/api/v1${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options?.headers,
    },
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    const detail = body.detail;
    const message = typeof detail === "string"
      ? detail
      : Array.isArray(detail)
        ? detail.map((item) => (item && typeof item.msg === "string" ? item.msg : "")).filter(Boolean).join(" ")
        : "";
    throw new Error(message || "Please check the entered values.");
  }
  return response.json() as Promise<T>;
}

export const listCenters = (signal?: AbortSignal) => request<Center[]>("/centers", { signal });
export const saveCenter = (id: string, data: CenterInput) =>
  request<Center>(`/centers/${id}/settings`, { method: "PUT", body: JSON.stringify(data) });
export const saveService = (centerId: string, data: ServiceInput, id?: string) =>
  request<Service>(`/centers/${centerId}/services${id ? `/${id}` : ""}`, {
    method: id ? "PUT" : "POST",
    body: JSON.stringify(data),
  });