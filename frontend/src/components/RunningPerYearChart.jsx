// Recharts builds charts by COMPOSING small components, like Lego.
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { getRunningPerYear } from "../api/stats";
import { useFetch } from "../hooks/useFetch";
import { formatDuration } from "../utils/format";

/** Bar chart: total running time for each year. */
export default function RunningPerYearChart({ athleteId }) {
  // The fetcher can transform the result with .then(): the API gives
  // seconds, the chart wants hours. The hook doesn't care what the
  // promise resolves to.
  const { data, error, loading } = useFetch(
    () =>
      getRunningPerYear(athleteId).then((rows) =>
        rows.map((r) => ({ year: r.year, hours: r.running_time_s / 3600 }))
      ),
    [athleteId]
  );

  if (error) return <p style={{ color: "red" }}>{error}</p>;
  if (loading) return <p>Loading chart...</p>;
  if (data.length === 0) return <p>No running activities yet.</p>;

  return (
    // ResponsiveContainer needs a parent with an explicit height, otherwise
    // the chart collapses to 0 pixels and nothing appears.
    <div style={{ width: "100%", height: 300 }}>
      <ResponsiveContainer>
        <BarChart data={data}>
          <CartesianGrid strokeDasharray="3 3" />
          {/* dataKey says WHICH field of each object to read. */}
          <XAxis dataKey="year" />
          <YAxis label={{ value: "Hours", angle: -90, position: "insideLeft" }} />
          {/* Tooltip: convert hours back to seconds and show "42h 15m". */}
          <Tooltip
            formatter={(hours) => [
              formatDuration(Math.round(hours * 3600)),
              "Running time",
            ]}
          />
          <Bar dataKey="hours" fill="#4a90d9" />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}