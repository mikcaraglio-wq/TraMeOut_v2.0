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
import { countBars } from "../utils/report";

// "2025-03-01" -> "Mar 25". Built by hand: new Date("2025-03-01") would be
// read as UTC and could show the previous day (see utils/dates.js).
function monthLabel(isoDate) {
  const [year, month, day] = isoDate.split("-").map(Number);
  return new Date(year, month - 1, day).toLocaleDateString("en-US", {
    month: "short",
    year: "2-digit",
  });
}

/**
 * One bar per month; The bar height is the count in that month.
 *
 * Props:
 *  - months:  the monthly rows from the API
 *  - suffix: which sport to draw (null = all sports)
 */
export default function CountMonthChart({ months, suffix }) {
  const data = countBars(months, suffix).map((bar) => ({
    ...bar,
    label: monthLabel(bar.period),
  }));

  return (
    <div style={{ width: "100%", height: 320 }}>
      <ResponsiveContainer>
        <BarChart data={data}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="label" minTickGap={14} />
          <YAxis label={{ value: "Count", angle: -90, position: "insideLeft", style: {textAnchor: 'middle'} }} />
          <Tooltip
            labelFormatter={(label, items) =>
              `Month of ${items?.[0]?.payload?.month ?? label}`
            }
          />
          <Bar
            dataKey="count"
            fill="#b710b1"
            stroke="#480449"
            isAnimationActive={false}
          />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}