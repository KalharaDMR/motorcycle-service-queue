import { request } from "./centers";
import type { AuthUser } from "./auth";

export type ProvisionUser = {
  email: string;
  name: string;
  password: string;
  role: "worker" | "admin";
};

export const listCenterUsers = (centerId: string) =>
  request<AuthUser[]>(`/admin/centers/${centerId}/users`);

export const provisionCenterUser = (centerId: string, data: ProvisionUser) =>
  request<AuthUser>(`/admin/centers/${centerId}/users`, {
    method: "POST",
    body: JSON.stringify(data),
  });
