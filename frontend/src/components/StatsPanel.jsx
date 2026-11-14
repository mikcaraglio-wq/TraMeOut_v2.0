import { getAthleteStats } from "../api/stats";
import { useFetch } from "../hooks/useFetch";
import { formatDuration } from "../utils/format";

/**
 * Shows the collected statistics of one athlete. All the loading code is
 * one line now: the component only describes WHAT to show.
 */
export default function StatsPanel({ athleteId }) {
  const { data: stats, error, loading } = useFetch(
    () => getAthleteStats(athleteId),
    [athleteId]
  );

  if (error) return <p style={{ color: "red" }}>{error}</p>;
  if (loading) return <p>Loading statistics...</p>;

  return (
    // A <dl> is the HTML element for "label: value" pairs; the CSS grid
    // puts labels in a left column and values in a right column.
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