import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

/**
 * A generic line chart over time. ONE component, reused for heart rate,
 * pace, speed, elevation, cadence and power: only the props change.
 *
 * Props:
 *  - title:    heading above the chart
 *  - data:     array of rows like { minutes: 12.5, hr: 148, ... }
 *  - dataKey:  which field of each row to draw ("hr", "pace"...)
 *  - label:    name shown in the tooltip
 *  - color:    line color
 *  - format:   number -> text, used on the axis AND in the tooltip
 *  - reversed: draw the Y axis upside down. Pace needs this: a LOWER
 *              number is FASTER, and a faster run should be drawn higher.
 *  - domain:   Y axis range; ["auto", "auto"] lets Recharts decide
 */
export default function SeriesChart({
  title,
  data,
  dataKey,
  label,
  color,
  format = (v) => v,
  reversed = false,
  domain = ["auto", "auto"],
}) {
  return (
    <div style={{ marginBottom: 24 }}>
      <h3 style={{ margin: "0 0 8px" }}>{title}</h3>
      <div style={{ width: "100%", height: 220 }}>
        <ResponsiveContainer>
          <LineChart data={data}>
            <CartesianGrid strokeDasharray="3 3" />
            {/* type="number" places points by their real time value;
                with the default (category) every point gets equal spacing. */}
            <XAxis
              dataKey="minutes"
              type="number"
              domain={["dataMin", "dataMax"]}
              tickFormatter={(m) => `${Math.round(m)} min`}
            />
            <YAxis
              reversed={reversed}
              domain={domain}
              tickFormatter={format}
              width={70}
            />
            <Tooltip
              labelFormatter={(m) => `${m.toFixed(1)} min`}
              formatter={(value) => [format(value), label]}
            />
            {/* dot={false}: with ~2000 points dots would be unreadable.
                Animation off: it is slow with this many points. */}
            <Line
              type="monotone"
              dataKey={dataKey}
              stroke={color}
              dot={false}
              isAnimationActive={false}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}