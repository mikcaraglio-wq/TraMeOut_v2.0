// Shared low-level helpers for talking to the backend.
//
// In step 3 these lived inside athletes.js. Now that a second API file
// (activities.js) needs them, we move them here instead of copying them.
// Rule of thumb: the second time you need the same code, extract it.

export const API_URL = "http://localhost:8000";

// Sends a request and returns the parsed JSON (or null if there is no body).
// Throws an Error if the server answers with a failure status.
export async function request(path, options = {}) {
  const response = await fetch(`${API_URL}${path}`, options);
  if (!response.ok) {
    // Default message, used if the server sends nothing readable.
    let message = `Request failed (${response.status})`;
    try {
      // FastAPI errors look like {"detail": "some text"}. Our ProviderError
      // messages (e.g. "not connected to Garmin, run python -m ...") arrive here.
      const body = await response.json();
      if (typeof body.detail === "string") message = body.detail;
    } catch {
      // The body wasn't JSON: keep the default message.
    }
    throw new Error(message);
  }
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
