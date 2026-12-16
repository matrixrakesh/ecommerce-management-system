import { apiRequest, setAccessToken } from "./apiClient";

export async function login(email, password) {
  const data = await apiRequest("/auth/token/", {
    method: "POST",
    body: { email, password },
    skipAuth: true,
  });
  setAccessToken(data.access);
  return data.user;
}

export function register(payload) {
  return apiRequest("/auth/register/", {
    method: "POST",
    body: payload,
    skipAuth: true,
  });
}

export async function restoreSession() {
  try {
    const refreshData = await apiRequest("/auth/token/refresh/", {
      method: "POST",
      skipAuth: true,
    });
    if (!refreshData?.access) {
      setAccessToken(null);
      return null;
    }
    setAccessToken(refreshData.access);
    return await apiRequest("/auth/me/");
  } catch {
    setAccessToken(null);
    return null;
  }
}

export async function logout() {
  try {
    await apiRequest("/auth/logout/", { method: "POST" });
  } finally {
    setAccessToken(null);
  }
}

export function getMe() {
  return apiRequest("/auth/me/");
}
