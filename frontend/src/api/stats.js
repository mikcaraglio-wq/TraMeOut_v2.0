// All communication with the backend about statistics lives here.
import { request } from "./client";

export const getAthleteStats = (athleteId) =>
  request(`/athletes/${athleteId}/stats`);

// NEW: running time for each year.
export const getRunningPerYear = (athleteId) =>
  request(`/athletes/${athleteId}/stats/running-per-year`);