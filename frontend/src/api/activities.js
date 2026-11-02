// All communication with the backend about activities lives here.
import { request } from "./client";

// Activities are nested under the athlete, like in the backend URL.
export const getActivities = (athleteId) =>
  request(`/athletes/${athleteId}/activities`);

// NEW: one activity, addressed directly by its own id.
export const getActivity = (id) => request(`/activities/${id}`);
