import { apiRequest, clearApiCache, PROFILE_CACHE_TTL_MS } from "@/lib/api-client";
import { clearSession, getAccessToken, getRefreshToken } from "@/lib/auth/session";
import type { AuthResponse, LoginPayload, RegisterPayload } from "./types";

export function login(payload: LoginPayload): Promise<AuthResponse> {
  return apiRequest<AuthResponse>("/auth/login", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function register(payload: RegisterPayload): Promise<AuthResponse> {
  return apiRequest<AuthResponse>("/auth/register", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function logout(): Promise<void> {
  const token = getAccessToken();
  const refreshToken = getRefreshToken();
  try {
    if (token && refreshToken) {
      await apiRequest("/auth/logout", {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
        body: JSON.stringify({ refresh_token: refreshToken }),
      });
    }
  } catch {
    // Revoking on the server is best effort; always clear the local session.
  } finally {
    clearSession();
    clearApiCache();
  }
}

export function getCurrentUser(): Promise<AuthResponse["user"]> {
  const token = getAccessToken();
  return apiRequest<AuthResponse["user"]>("/users/me", {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
    cacheTtlMs: PROFILE_CACHE_TTL_MS,
  });
}

export function requestPasswordReset(email: string): Promise<{ message: string }> {
  return apiRequest<{ message: string }>("/auth/forgot-password", {
    method: "POST",
    body: JSON.stringify({ email }),
  });
}

export function resetPassword(payload: {
  access_token: string;
  refresh_token: string;
  password: string;
}): Promise<{ message: string }> {
  return apiRequest<{ message: string }>("/auth/reset-password", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updateProfile(name: string): Promise<AuthResponse["user"]> {
  const token = getAccessToken();
  return apiRequest<AuthResponse["user"]>("/users/me", {
    method: "PATCH",
    headers: token ? { Authorization: `Bearer ${token}` } : {},
    body: JSON.stringify({ name }),
  }).then((user) => {
    clearApiCache("/users/me");
    return user;
  });
}
