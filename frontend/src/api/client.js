import axios from "axios";

// In production this points at the site server's LAN address
// (e.g. http://192.168.1.50:8000), not the cloud: devices talk to the
// local server, which is the one thing that syncs outward.
const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "http://localhost:8000",
});

api.interceptors.request.use((config) => {
  try {
    const token = localStorage.getItem("token");
    if (token) config.headers.Authorization = `Bearer ${token}`;
  } catch {
    /* storage unavailable */
  }
  return config;
});

// Expired or invalid token: back to the login page.
api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401 && !err.config.url.includes("/auth/")) {
      try {
        localStorage.removeItem("token");
      } catch {
        /* ignore */
      }
      window.location.href = "/";
    }
    return Promise.reject(err);
  }
);

// A permission block (403) is never shown as raw error text anywhere in the app: the menu already
// hides what a role can't use, so a 403 means a page quietly skips that one section instead.
export function errorMessage(err) {
  if (err.response?.status === 403) return "";
  const d = err.response?.data?.detail;
  if (typeof d === "string") return d;
  if (Array.isArray(d)) return d.map((x) => `${x.loc?.slice(1).join(".")}: ${x.msg}`).join("; ");
  return "Could not reach the server.";
}

export function modules() {
  try {
    return JSON.parse(localStorage.getItem("modules") || "[]");
  } catch {
    return [];
  }
}

export function can(module) {
  return modules().includes(module);
}

export default api;
