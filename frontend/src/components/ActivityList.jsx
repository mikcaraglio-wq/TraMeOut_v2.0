import { useState } from "react";
import { Link } from "react-router-dom";
import { getActivities } from "../api/activities";
import { useFetch } from "../hooks/useFetch";
import { presetWindow } from "../utils/report";
import {
  capitalize,
  formatDateTime,
  formatDistance,
  formatDuration,
  formatElevationGain,
} from "../utils/format";
import ActivityFilters from "./ActivityFilters";

// Without a time window we show only the most recent activities.
const DEFAULT_LIMIT = 30;

/**
 * Activities of one athlete, most recent first, with filters: a time
 * window (default: the last 30 activities) and an activity class.
 * The filtering and sorting are done by the BACKEND.
 */
export default function ActivityList({ athleteId }) {
  const [filters, setFilters] = useState({
    period: "last30",
    customStart: "",
    customEnd: "",
    sportCategory: "",
  });

  // Turn the choices into the parameters of the request.
  // "last30": no dates, just the limit. A time window: no limit, we want
  // every activity in it. null = custom dates not complete or not valid yet.
  let query = { sportCategory: filters.sportCategory };
  if (filters.period === "last30") {
    query.limit = DEFAULT_LIMIT;
  } else if (filters.period === "custom") {
    const { customStart: start, customEnd: end } = filters;
    query = start && end && start <= end ? { ...query, start, end } : null;
  } else {
    query = { ...query, ...presetWindow(filters.period) };
  }

  return (
    <>
      <ActivityFilters
        filters={filters}
        onChange={(patch) => setFilters({ ...filters, ...patch })}
      />
      {query ? (
        <ActivityTable athleteId={athleteId} query={query} />
      ) : (
        <p>Choose a start and an end date.</p>
      )}
    </>
  );
}

/** The table itself: loads the activities matching `query`. */
function ActivityTable({ athleteId, query }) {
  const { data: activities, error, loading } = useFetch(
    () => getActivities(athleteId, query),
    [athleteId, query.start, query.end, query.sportCategory, query.limit]
  );

  if (error) return <p style={{ color: "red" }}>{error}</p>;
  if (loading) return <p>Loading activities...</p>;
  if (activities.length === 0) return <p>No activities found.</p>;

  return (
    <table style={{ width: "100%", borderCollapse: "collapse" }}>
      <thead>
        <tr style={{ textAlign: "left", borderBottom: "2px solid #ccc" }}>
          <th>Date</th>
          <th>Name</th>
          {/* <th>Sport</th> */}
          <th>Duration</th>
          <th>Distance</th>
          <th>Elevation Gain</th>
          <th>Avg HR</th>
        </tr>
      </thead>
      <tbody>
        {activities.map((a) => (
          // `key` must be unique among siblings: the database id is perfect.
          <tr key={a.id} style={{ borderBottom: "1px solid #eee" }}>
            <td>{formatDateTime(a.start_time)}</td>
            <td>
              {/* Opens the detail page in a new tab. rel="noopener noreferrer"
                  stops the new page from controlling this one (security). */}
              <Link
                to={`/activities/${a.id}`}
                target="_blank"
                rel="noopener noreferrer"
              >
                {a.name}
              </Link>
            </td>
            {/* <td>{capitalize(a.sport)}</td> */}
            <td>{formatDuration(a.duration_s)}</td>
            <td>{formatDistance(a.distance_m)}</td>
            <td>{formatElevationGain(a.elevationGain_m)}</td>
            {/* avg_hr is optional: show "-" when missing */}
            <td>{a.avg_hr ?? "-"}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}