// Communication with the backend about downloading activities.
import { request } from "./client";

// Starts a background download and returns its (initial) status.
// mode: "all" or "new"; provider: a name registered in the backend.
// The default value protects us if a caller forgets the argument
// (otherwise the URL would contain the text "provider=undefined").
export const startSync = (athleteId, mode, provider = "garmin") =>
  request(`/athletes/${athleteId}/sync?mode=${mode}&provider=${provider}`, {
    method: "POST",
  });

// Current progress. The frontend calls it repeatedly ("polling").
export const getSyncStatus = (athleteId) =>
  request(`/athletes/${athleteId}/sync/status`);