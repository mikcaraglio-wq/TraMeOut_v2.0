// Communication with the backend about downloading activities.
import { request } from "./client";

// mode: "all"  -> download everything
//       "new"  -> download only what is newer than what we have
// POST because the action changes data on the server.
export const syncAthlete = (athleteId, mode) =>
  request(`/athletes/${athleteId}/sync?mode=${mode}`, { method: "POST" });