// All communication with the backend about activities lives here.
import { request } from "./client";

// Activities are nested under the athlete, like in the backend URL.
export const getActivities = (athleteId) =>
  request(`/athletes/${athleteId}/activities`);

// One activity, addressed directly by its own id.
export const getActivity = (id) => request(`/activities/${id}`);

// Time series of one activity. Normally already downloaded; if not, the
// FIRST call makes the backend download it, which can take a few seconds.
export const getActivityDetails = (id) => request(`/activities/${id}/details`);

// The complete summary record the source gave for this activity.
export const getActivitySummary = (id) => request(`/activities/${id}/summary`);