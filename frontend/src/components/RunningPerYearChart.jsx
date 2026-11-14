import { useEffect, useState } from "react";
// Recharts builds charts by COMPOSING small components, like Lego:
// a chart contains axes, a grid, a tooltip and the bars themselves.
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
import { formatDuration } from "../utils/format";

/**
 * Bar chart: total running time for each year.
 *
 * Props:
 *  - athleteId: which athlete's data to load
 *
 * Same loading pattern as StatsPanel and ActivityList. Three components
 * with the same code is a clear sign: in the cleanup step we'll replace
 * this repetition with a library (TanStack Query) or a custom hook.
 */
export default function RunningPerYearChart({ athleteId }) {
  const [data, setData] = useState(null); // null = still loading
  const [error, setError] = useState(null);

  useEffect(() => {
    let outdated = false;

    getRunningPerYear(athleteId)
      .then((rows) => {
        if (outdated) return;
        // The API gives seconds; hours make a readable axis.
        // We keep the decimals (no rounding): the tooltip needs
        // the exact value to show hours AND minutes.
        setData(
          rows.map((r) => ({ year: r.year, hours: r.running_time_s / 3600 }))
        );
      })
      .catch((e) => {
        if (!outdated) setError(e.message);
      });

    return () => {
      outdated = true;
    };
  }, [athleteId]);

  if (error) return <p style={{ color: "red" }}>{error}</p>;
  if (!data) return <p>Loading chart...</p>;
  if (data.length === 0) return <p>No running activities yet.</p>;

  return (
    // ResponsiveContainer makes the chart fill the width of its parent.
    // It needs a parent with a defined height, otherwise the chart
    // collapses to 0 pixels and nothing appears (a classic Recharts
    // surprise), so we give the height explicitly.
    <div style={{ width: "100%", height: 300 }}>
      <ResponsiveContainer>
        <BarChart data={data}>
          {/* dashed background grid lines */}
          <CartesianGrid strokeDasharray="3 3" />

          {/* dataKey says WHICH field of each object to read:
              X uses data[i].year, Bars use data[i].hours. */}
          <XAxis dataKey="year" />
          <YAxis
            // `label` writes a title next to the axis.
            label={{ value: "Hours", angle: -90, position: "insideLeft" }}
          />

          {/* Popup shown when hovering a bar. The formatter receives the
              value of the bar (hours, as a decimal) and returns
              [text shown, name shown]. We convert back to seconds and
              reuse formatDuration from step 5, so the tooltip says
              "42h 15m" instead of "42.25". */}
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