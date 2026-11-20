import { Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import { formatDuration } from "../utils/format";

/**
 * Pie chart of the time in each activity class (running, cycling...), the
 * whole being the total time, with a table (class, time, share) under it.
 *
 * Props:
 *  - slices:  [{ key, name, value (seconds), fill }]
 *  - totalS:  total time in seconds (the whole)
 */
export default function ClassPie({ slices, totalS }) {
  return (
    <div style={{ flex: "0 0 260px" }}>
      <div style={{ width: "100%", height: 220 }}>
        <ResponsiveContainer>
          <PieChart>
            <Pie
              data={slices}
              dataKey="value"
              nameKey="name"
              outerRadius="95%"
              startAngle={90}
              endAngle={-270}
              stroke="#fff"
              isAnimationActive={false}
            />
            <Tooltip formatter={(value, name) => [formatDuration(value), name]} />
          </PieChart>
        </ResponsiveContainer>
      </div>

      <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
        <tbody>
          {slices.map((slice) => (
            <tr key={slice.key}>
              <td style={{ width: 14 }}>
                <span
                  style={{
                    display: "inline-block",
                    width: 10,
                    height: 10,
                    background: slice.fill,
                  }}
                />
              </td>
              <td style={{ fontWeight: 600 }}>{slice.name}</td>
              <td style={{ textAlign: "right", whiteSpace: "nowrap" }}>
                {formatDuration(slice.value)}
              </td>
              <td style={{ textAlign: "right", width: 38 }}>
                {Math.round((100 * slice.value) / totalS)}%
              </td>
            </tr>
          ))}
          <tr style={{ borderTop: "1px solid #ccc" }}>
            <td />
            <td style={{ fontWeight: 600 }}>Total</td>
            <td style={{ textAlign: "right", whiteSpace: "nowrap" }}>
              {formatDuration(totalS)}
            </td>
            <td style={{ textAlign: "right" }}>100%</td>
          </tr>
        </tbody>
      </table>
    </div>
  );
}
