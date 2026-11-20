// Communication with the backend about the periodic reports.
import { request } from "./client";

// Weekly rows (one per week, empty weeks included) of a time window.
// start and end are "YYYY-MM-DD" strings.
export const getWeeklyReport = (athleteId, start, end) =>
  request(`/athletes/${athleteId}/reports/weekly?start=${start}&end=${end}`);

// Rebuilds the weekly rows. mode: "all" (from every activity) or "new"
// (from the latest stored week onwards). Answers when the work is done.
export const recalculateWeekly = (athleteId, mode) =>
  request(`/athletes/${athleteId}/reports/weekly/recalculate?mode=${mode}`, {
    method: "POST",
  });
