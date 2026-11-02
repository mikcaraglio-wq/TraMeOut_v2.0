// All communication with the backend about athletes lives here.
// The generic helpers now come from client.js.
import { jsonOptions, request } from "./client";

export const getAthletes = () => request("/athletes");
export const getAthlete = (id) => request(`/athletes/${id}`);
export const createAthlete = (athlete) =>
  request("/athletes", jsonOptions("POST", athlete));
export const updateAthlete = (id, athlete) =>
  request(`/athletes/${id}`, jsonOptions("PUT", athlete));
export const deleteAthlete = (id) =>
  request(`/athletes/${id}`, { method: "DELETE" });
