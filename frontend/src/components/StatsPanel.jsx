import { useEffect, useState } from "react";
import { getAthleteStats } from "../api/stats";
import { formatDuration } from "../utils/format";

/**
 * Shows the collected statistics of one athlete.
 *
 * Props:
 *  - athleteId: which athlete's statistics to load
 *
 * Like ActivityList, it loads its own data, so AthletePage only has to
 * say "put the statistics here". It follows the same pattern again:
 * loading / error / success, and ignoring outdated answers.
 */
export default function StatsPanel({ athleteId }) {
  const [stats, setStats] = useState(null); // null = still loading
  const [error, setError] = useState(null);

  useEffect(() => {
    let outdated = false;

    getAthleteStats(athleteId)
      .then((data) => {
        if (!outdated) setStats(data);
      })
      .catch((e) => {
        if (!outdated) setError(e.message);
      });

    return () => {
      outdated = true;
    };
  }, [athleteId]);

  if (error) return <p style={{ color: "red" }}>{error}</p>;
  if (!stats) return <p>Loading statistics...</p>;

  return (
    // Same "label: value" layout used in ActivityPage (a <dl> with a
    // two-column CSS grid). The values come from the backend in seconds;
    // formatDuration turns them into readable text.
    <dl
      style={{
        display: "grid",
        gridTemplateColumns: "220px 1fr",
        rowGap: 8,
        margin: 0,
      }}
    >
      <dt>Total time (all activities)</dt>
      <dd>{formatDuration(stats.total_time_s)}</dd>

      <dt>Total running time</dt>
      <dd>{formatDuration(stats.running_time_s)}</dd>

      <dt>Number of activities</dt>
      <dd>{stats.activity_count}</dd>
    </dl>
  );
}