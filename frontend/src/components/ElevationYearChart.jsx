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


function yearLabel(isoDate) {
  const [year, month, day] = isoDate.split("-").map(Number);
  return new Date(year, month - 1, day).toLocaleDateString("en-US", {
    year: "numeric",
  });
}

/**
 * One bar per year; The bar height is the distance (km) in that year.
 *
 * Props:
 *  - years:  the yearly rows from the API
 *  - suffix: which sport to draw (null = all sports)
 */
export default function ElevationYearChart({ years, suffix }) {
  const data = elevationBars(years, suffix).map((bar) => ({
    ...bar,
    label: yearLabel(bar.period),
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
              `Year of ${items?.[0]?.payload?.year ?? label}`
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