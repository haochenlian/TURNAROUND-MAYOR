// Thin API client. Token lives in memory + sessionStorage (fine for a game).

let _token = sessionStorage.getItem("tm_token") || null;

export function setToken(t) {
  _token = t;
  if (t) sessionStorage.setItem("tm_token", t);
  else sessionStorage.removeItem("tm_token");
}

export function getToken() {
  return _token;
}

async function request(path, options = {}) {
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
  if (_token) headers["Authorization"] = `Bearer ${_token}`;

  let res;
  try {
    res = await fetch(path, { ...options, headers });
  } catch {
    throw new Error("The account service is unavailable. Please try again.");
  }

  const body = await res.json().catch(() => ({}));
  if (!res.ok) {
    const fallback = res.status >= 500
      ? "The account service is unavailable. Please try again."
      : `Request failed (${res.status})`;
    throw new Error(body.error || fallback);
  }
  return body;
}

export const api = {
  health: () => request("/api/health"),
  register: (email, password, displayName) =>
    request("/api/auth/register", { method: "POST", body: JSON.stringify({ email, password, displayName }) }),
  login: (email, password) =>
    request("/api/auth/login", { method: "POST", body: JSON.stringify({ email, password }) }),
  me: () => request("/api/auth/me"),
};
