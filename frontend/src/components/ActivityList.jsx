import { Link } from "react-router-dom";
import { getActivities } from "../api/activities";
import { useFetch } from "../hooks/useFetch";
import {
  capitalize,
  formatDateTime,
  formatDistance,
  formatDuration,
} from "../utils/format";

/**
 * Table with all the activities of one athlete, most recent first.
 * The sorting is done by the BACKEND, so we display the list as received.
 */
export default function ActivityList({ athleteId }) {
  const { data: activities, error, loading } = useFetch(
    () => getActivities(athleteId),
    [athleteId]
  );

  if (error) return <p style={{ color: "red" }}>{error}</p>;
  if (loading) return <p>Loading activities...</p>;
  if (activities.length === 0) return <p>No activities yet.</p>;

  return (
    <table style={{ width: "100%", borderCollapse: "collapse" }}>
      <thead>
        <tr style={{ textAlign: "left", borderBottom: "2px solid #ccc" }}>
          <th>Date</th>
          <th>Name</th>
          <th>Sport</th>
          <th>Duration</th>
          <th>Distance</th>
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
            <td>{capitalize(a.sport)}</td>
            <td>{formatDuration(a.duration_s)}</td>
            <td>{formatDistance(a.distance_m)}</td>
            {/* avg_hr is optional: show "-" when missing */}
            <td>{a.avg_hr ?? "-"}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}