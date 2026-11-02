import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getActivities } from "../api/activities";
import {
  capitalize,
  formatDateTime,
  formatDistance,
  formatDuration,
} from "../utils/format";

/**
 * Table with all the activities of one athlete, most recent first.
 *
 * Props:
 *  - athleteId: which athlete's activities to load
 *
 * The component loads its own data. This keeps AthletePage simple:
 * it just says "put the activity list here" and doesn't need to know
 * how it works.
 *
 * The sorting is done by the BACKEND (order_by in the router), so here
 * we simply display the list in the order received.
 */
export default function ActivityList({ athleteId }) {
  // null = still loading. After loading it is an array (possibly empty).
  const [activities, setActivities] = useState(null);
  const [error, setError] = useState(null);

  // Same pattern as AthletePage: load when the page appears (or when
  // athleteId changes), and ignore answers that arrive too late.
  useEffect(() => {
    let outdated = false;

    getActivities(athleteId)
      .then((data) => {
        if (!outdated) setActivities(data);
      })
      .catch((e) => {
        if (!outdated) setError(e.message);
      });

    return () => {
      outdated = true;
    };
  }, [athleteId]);

  // Special cases first (early returns), then the normal table.
  if (error) return <p style={{ color: "red" }}>{error}</p>;
  if (activities === null) return <p>Loading activities...</p>;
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
                  is the same security good practice used on the home page. */}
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
