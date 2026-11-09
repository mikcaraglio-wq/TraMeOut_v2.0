// All communication with the backend about statistics lives here.
import { request } from "./client";

export const getAthleteStats = (athleteId) =>
  request(`/athletes/${athleteId}/stats`);