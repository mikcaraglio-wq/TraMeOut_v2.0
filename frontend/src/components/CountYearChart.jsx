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

function yearLabel(isoDate) {
  const [year, month, day] = isoDate.split("-").map(Number);
  return new Date(year, month - 1, day).toLocaleDateString("en-US", {
    year: "numeric",
  });
}

/**
 * One bar per year; The bar height is the count in that year.
 *
 * Props:
 *  - years:  the yearly rows from the API
 *  - suffix: which sport to draw (null = all sports)
 */
export default function CountYearChart({ years, suffix }) {
  const data = countBars(years, suffix).map((bar) => ({
    ...bar,
    label: yearLabel(bar.period),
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
              `Year of ${items?.[0]?.payload?.year ?? label}`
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