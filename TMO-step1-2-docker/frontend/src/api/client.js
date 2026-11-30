// Shared low-level helpers for talking to the backend.

// Vite replaces import.meta.env.VITE_API_URL with a fixed text WHILE BUILDING
// the app (it is not read when the page runs in the browser). If the variable
// is not set, we keep the old default.
export const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

// Sends a request and returns the parsed JSON (or null if there is no body).
// Throws an Error if the server answers with a failure status.
export async function request(path, options = {}) {
  const response = await fetch(`${API_URL}${path}`, options);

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