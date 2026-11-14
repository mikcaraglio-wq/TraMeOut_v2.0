// Communication with the backend about downloading activities.
import { request } from "./client";

// mode:     "all" or "new"
// provider: "garmin" or "fake"  (the names registered in the backend)
export const syncAthlete = (athleteId, mode, provider) =>
  request(`/athletes/${athleteId}/sync?mode=${mode}&provider=${provider}`, {
    method: "POST",
  });