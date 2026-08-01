import { apiRequest } from "@/lib/api-client";
import { getAccessToken } from "@/lib/auth/session";

export type LineConnectionStatus = {
  configured: boolean;
  connected: boolean;
  display_name: string | null;
  picture_url: string | null;
  connected_at: string | null;
  requires_friendship: boolean;
};

function authHeaders(): HeadersInit {
  const token = getAccessToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}

export function getLineStatus() {
  return apiRequest<LineConnectionStatus>("/line/status", { headers: authHeaders() });
}

export function startLineConnection() {
  return apiRequest<{ authorization_url: string }>("/line/connect", {
    method: "POST",
    headers: authHeaders(),
  });
}

export function disconnectLine() {
  return apiRequest<{ message: string }>("/line/connection", {
    method: "DELETE",
    headers: authHeaders(),
  });
}
