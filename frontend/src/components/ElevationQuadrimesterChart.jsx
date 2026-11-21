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

// "2025-04-01" -> "Mar 25". Built by hand: new Date("2025-03-10") would be
// read as UTC and could show the previous day (see utils/dates.js).
function quadrimesterLabel(isoDate) {
  const [year, month, day] = isoDate.split("-").map(Number);
  return new Date(year, month - 1, day).toLocaleDateString("en-US", {
    month: "short",
    year: "2-digit",
  });
}

/**
 * One bar per quadrimester; The bar height is the distance (km) in that quadrimester.
 *
 * Props:
 *  - quadrimesters:  the quadrimesterly rows from the API
 *  - suffix: which sport to draw (null = all sports)
 */
export default function ElevationQuadrimesterChart({ quadrimesters, suffix }) {
  const data = elevationBars(quadrimesters, suffix).map((bar) => ({
    ...bar,
    label: quadrimesterLabel(bar.quadrimester),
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
              `Quadrimester of ${items?.[0]?.payload?.quadrimester ?? label}`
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
