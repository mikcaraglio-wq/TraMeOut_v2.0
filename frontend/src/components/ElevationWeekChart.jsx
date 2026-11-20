import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { formatElevationGain } from "../utils/format";
import { elevationBars } from "../utils/report";

// "2025-03-10" -> "10 Mar". Built by hand: new Date("2025-03-10") would be
// read as UTC and could show the previous day (see utils/dates.js).
function weekLabel(isoDate) {
  const [year, month, day] = isoDate.split("-").map(Number);
  return new Date(year, month - 1, day).toLocaleDateString(undefined, {
    day: "numeric",
    month: "short",
  });
}

/**
 * One bar per week; The bar height is the distance (km) in that week.
 *
 * Props:
 *  - weeks:  the weekly rows from the API
 *  - suffix: which sport to draw (null = all sports)
 */
export default function ElevationWeekChart({ weeks, suffix }) {
  const data = elevationBars(weeks, suffix).map((bar) => ({
    ...bar,
    label: weekLabel(bar.week),
  }));

  return (
    <div style={{ width: "100%", height: 320 }}>
      <ResponsiveContainer>
        <BarChart data={data}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="label" minTickGap={14} />
          <YAxis label={{ value: "Elevation Gain (m)", angle: -90, position: "insideLeft", style: {textAnchor: 'middle'} }} />
          <Tooltip
            labelFormatter={(label, items) =>
              `Week of ${items?.[0]?.payload?.week ?? label}`
            }
            formatter={(elevation) => formatElevationGain(elevation)}
          />
          <Bar
            dataKey="elevation"
            fill="#0d7c09"
            stroke="#07430f"
            isAnimationActive={false}
          />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
