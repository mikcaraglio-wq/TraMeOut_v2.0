// All communication with the backend about activities lives here.
import { jsonOptions, request } from "./client";

// Activities are nested under the athlete, like in the backend URL.
// All filters are optional: start/end ("YYYY-MM-DD", both included),
// sportCategory ("running"...) and limit (the N most recent).
export const getActivities = (athleteId, { start, end, sportCategory, limit } = {}) => {
  const params = new URLSearchParams();
  if (start) params.set("start", start);
  if (end) params.set("end", end);
  if (sportCategory) params.set("sport_category", sportCategory);
  if (limit) params.set("limit", limit);
  const query = params.toString();
  return request(`/athletes/${athleteId}/activities${query ? `?${query}` : ""}`);
};

// One activity, addressed directly by its own id.
export const getActivity = (id) => request(`/activities/${id}`);

// Time series of one activity. Normally already downloaded; if not, the
// FIRST call makes the backend download it, which can take a few seconds.
export const getActivityDetails = (id) => request(`/activities/${id}/details`);

// The complete summary record the source gave for this activity.
export const getActivitySummary = (id) => request(`/activities/${id}/summary`);

// To update the Activity, addressed directly by its own id.
export const updateActivity = (id, activity) =>
  request(`/activities/${id}`, jsonOptions("PUT", activity));