const BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

export const tokenStore = {
  get: () => localStorage.getItem("gl_token"),
  set: (t) => localStorage.setItem("gl_token", t),
  clear: () => localStorage.removeItem("gl_token"),
};

export class ApiError extends Error {
  constructor(status, code, data) {
    super(code);
    this.status = status;
    this.code = code;
    this.data = data;
  }
}

export async function api(path, { method = "GET", json, form } = {}) {
  const headers = {};
  const token = tokenStore.get();
  if (token) headers.Authorization = `Bearer ${token}`;
  let body;
  if (json !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(json);
  } else if (form) {
    body = form; // le navigateur fixe le Content-Type multipart
  }
  let res;
  try {
    res = await fetch(`${BASE}/api/v1${path}`, { method, headers, body });
  } catch {
    throw new ApiError(0, "network", null);
  }
  if (res.status === 204) return null;
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    if (res.status === 401 && token) {
      tokenStore.clear();
      window.dispatchEvent(new Event("gl-logout"));
    }
    const d = data && data.detail;
    const code = (d && (d.code || (typeof d === "string" ? d : null))) || (res.status === 422 ? "invalid_input" : "generic");
    throw new ApiError(res.status, code, d);
  }
  return data;
}
