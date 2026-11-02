// All communication with the backend about athletes lives here.

const API_URL = "http://localhost:8000";

// Small helper so we don't repeat the same error handling everywhere.
async function request(path, options = {}) {
  const response = await fetch(`${API_URL}${path}`, options);
  if (!response.ok) {
    throw new Error(`Request failed (${response.status})`);
  }
  // DELETE answers 204 with no body, so there is no JSON to parse.
  if (response.status === 204) return null;
  return response.json();
}

// Options shared by POST and PUT.
function jsonOptions(method, body) {
  return {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  };
}

export const getAthletes = () => request("/athletes");
export const getAthlete = (id) => request(`/athletes/${id}`);
export const createAthlete = (athlete) =>
  request("/athletes", jsonOptions("POST", athlete));
export const updateAthlete = (id, athlete) =>
  request(`/athletes/${id}`, jsonOptions("PUT", athlete));
export const deleteAthlete = (id) =>
  request(`/athletes/${id}`, { method: "DELETE" });
