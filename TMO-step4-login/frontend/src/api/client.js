// Shared low-level helpers for talking to the backend.

// Vite replaces import.meta.env.VITE_API_URL with a fixed text WHILE BUILDING
// the app (it is not read when the page runs in the browser). If the variable
// is not set, we keep the old default.
export const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

// ---- Login token ----------------------------------------------------------
// After a successful login the server gives us a token. We keep it in
// localStorage (it survives closing the tab) and send it with every request.
// Trade-off: any JavaScript running on this page could read it. React escapes
// everything it draws, so for this app that is an acceptable risk.
const TOKEN_KEY = "tmo_token";
// Event fired when we log in/out or the server says "not logged in", so that
// App.jsx can show or hide the login page.
export const AUTH_EVENT = "tmo-auth-changed";

export function getToken() {
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null; // storage can be blocked by browser settings
  }
}

function saveToken(token) {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    else localStorage.removeItem(TOKEN_KEY);
  } catch {
    // ignore: without storage you simply have to log in again
  }
  window.dispatchEvent(new Event(AUTH_EVENT));
}

export function logout() {
  saveToken(null);
}

// Sends a request and returns the parsed JSON (or null if there is no body).
// Throws an Error if the server answers with a failure status.
export async function request(path, options = {}) {
  // Add the login token to the headers, keeping any headers already there.
  const headers = { ...(options.headers ?? {}) };
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;

  const response = await fetch(`${API_URL}${path}`, { ...options, headers });

  // 401 = "not logged in / session expired". Forget the dead token: App.jsx
  // hears the event and shows the login page. (A wrong password at login also
  // answers 401, but that case must just show its error message.)
  if (response.status === 401 && path !== "/auth/login") {
    saveToken(null);
  }

  if (!response.ok) {
    // Default message, used if the server sends nothing readable.
    let message = `Request failed (${response.status})`;
    try {
      // FastAPI errors look like {"detail": "some text"}. Our own messages
      // (e.g. "Athlete 2 is not connected to Garmin. Run: ...") arrive here.
      const body = await response.json();
      if (typeof body.detail === "string") message = body.detail;
    } catch {
      // The body wasn't JSON: keep the default message.
    }
    throw new Error(message);
  }

  // DELETE answers 204 with no body, so there is no JSON to parse.
  if (response.status === 204) return null;
  return response.json();
}

// Options shared by POST and PUT: send `body` as JSON.
export function jsonOptions(method, body) {
  return {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  };
}

// Checks the shared password; on success stores the token it gets back.
export async function login(password) {
  const data = await request("/auth/login", jsonOptions("POST", { password }));
  saveToken(data.access_token);
}
