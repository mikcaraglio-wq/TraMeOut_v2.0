// All communication with the backend about athletes lives here.
// Components never call fetch() directly: if the API changes,
// we fix it in one place only.

const API_URL = "http://localhost:8000";

export async function getAthletes() {
  const response = await fetch(`${API_URL}/athletes`);
  if (!response.ok) throw new Error("Could not load athletes");
  return response.json();
}

export async function createAthlete(athlete) {
  const response = await fetch(`${API_URL}/athletes`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(athlete),
  });
  if (!response.ok) throw new Error("Could not create athlete");
  return response.json();
}
