import { request } from "./centers";

export type Role = "customer" | "worker" | "admin";
export type AuthUser = {
  id: string;
  email: string;
  name: string;
  role: Role;
  center_id: string | null;
};
export type AuthResponse = {
  access_token: string;
  token_type: "bearer";
  user: AuthUser;
};

export const login = (email: string, password: string) =>
  request<AuthResponse>("/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });

export const register = (name: string, email: string, password: string) =>
  request<AuthResponse>("/auth/register", {
    method: "POST",
    body: JSON.stringify({ name, email, password }),
  });

export const googleLogin = (credential: string) =>
  request<AuthResponse>("/auth/google", {
    method: "POST",
    body: JSON.stringify({ credential }),
  });

export const currentUser = () => request<AuthUser>("/auth/me");

export function saveSession(response: AuthResponse) {
  localStorage.setItem("access_token", response.access_token);
  localStorage.setItem("auth_user", JSON.stringify(response.user));
}

export function clearSession() {
  localStorage.removeItem("access_token");
  localStorage.removeItem("auth_user");
}

export function storedUser(): AuthUser | null {
  const value = localStorage.getItem("auth_user");
  if (!value) return null;
  try {
    return JSON.parse(value) as AuthUser;
  } catch {
    clearSession();
    return null;
  }
}
