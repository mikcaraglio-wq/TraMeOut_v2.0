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
import { formatDuration } from "../utils/format";
import { zoneBars } from "../utils/report";
import { ZONES } from "../utils/zones";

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
 * One bar per quadrimester; each bar is stacked with the time in each heart-rate
 * zone. Time without zone data (no recording, no heart rate, no
 * thresholds) is the pale top part, so the bar height is the real time.
 *
 * Props:
 *  - quadrimesters:  the quadrimesterly rows from the API
 *  - suffix: which sport to draw (null = all sports)
 */
export default function ZoneQuadrimestersChart({ quadrimesters, suffix }) {
  const data = zoneBars(quadrimesters, suffix).map((bar) => ({
    ...bar,
    label: quadrimesterLabel(bar.period),
  }));

  return (
    <div style={{ width: "100%", height: 320 }}>
      <ResponsiveContainer>
        <BarChart data={data}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="label" minTickGap={14} />
          <YAxis label={{ value: "Hours", angle: -90, position: "insideLeft", style: {textAnchor: 'middle'} }} />
          <Tooltip
            labelFormatter={(label, items) =>
              `Quadrimester of ${items?.[0]?.payload?.quadrimester ?? label}`
            }
            formatter={(hours, name) => [formatDuration(Math.round(hours * 3600)), name]}
          />
          <Legend />
          {ZONES.map((zone) => (
            <Bar
              key={zone.id}
              dataKey={`z${zone.id}`}
              name={zone.label}
              stackId="zones"
              fill={zone.color}
              isAnimationActive={false}
            />
          ))}
          <Bar
            dataKey="nohr"
            name="No zone data"
            stackId="zones"
            fill="#f1f3f5"
            stroke="#ced4da"
            isAnimationActive={false}
          />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

