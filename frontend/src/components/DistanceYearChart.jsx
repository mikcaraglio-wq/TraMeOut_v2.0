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
import { formatDistance } from "../utils/format";
import { distanceBars } from "../utils/report";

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
export default function DistanceYearChart({ years, suffix }) {
  const data = distanceBars(years, suffix).map((bar) => ({
    ...bar,
    label: yearLabel(bar.period),
  }));

  return (
    <div style={{ width: "100%", height: 320 }}>
      <ResponsiveContainer>
        <BarChart data={data}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="label" minTickGap={14} />
          <YAxis label={{ value: "Distance (km)", angle: -90, position: "insideLeft", style: {textAnchor: 'middle'} }} />
          <Tooltip
            labelFormatter={(label, items) =>
              `Year of ${items?.[0]?.payload?.year ?? label}`
            }
            formatter={(distance) => formatDistance(Math.round(distance*1000.))}
          />
          <Bar
            dataKey="distance"
            fill="#110a90"
            stroke="#051d35"
            isAnimationActive={false}
          />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}