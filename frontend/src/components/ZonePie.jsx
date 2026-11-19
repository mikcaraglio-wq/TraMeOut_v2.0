import { Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import { formatClock } from "../utils/format";
import { ZONES, zoneRangeLabel } from "../utils/zones";

/**
 * Pie chart of the time spent in each heart-rate zone, with a small table
 * under it (zone, bpm range, time, share).
 *
 * Props:
 *  - seconds: seconds in zones 0 to 5, an array of 6 numbers
 *  - limits:  the six zone limits (to write the bpm ranges)
 */
export default function ZonePie({ seconds, limits }) {
  const total = seconds.reduce((sum, s) => sum + s, 0);

  // One slice per zone that was actually visited. The color travels inside
  // the data: Recharts reads `fill` from each entry.
  const slices = ZONES.filter((zone) => seconds[zone.id] > 0).map((zone) => ({
    name: zone.label,
    value: seconds[zone.id],
    fill: zone.color,
  }));

  return (
    // A fixed width: the page puts this block to the left of the summary.
    <div style={{ flex: "0 0 220px", textAlign: "left" }}>
      <div style={{ width: "100%", height: 180 }}>
        <ResponsiveContainer>
          <PieChart>
            <Pie
              data={slices}
              dataKey="value"
              nameKey="name"
              outerRadius="95%"
              // Start at 12 o'clock and go clockwise, zone 0 first.
              startAngle={90}
              endAngle={-270}
              stroke="#fff"
              isAnimationActive={false}
            />
            <Tooltip formatter={(value, name) => [formatClock(value), name]} />
          </PieChart>
        </ResponsiveContainer>
      </div>

      {/* The table doubles as the color key. All six zones are listed,
          even with 0:00, so the key is always complete. */}
      <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
        <tbody>
          {ZONES.map((zone) => (
            <tr key={zone.id}>
              <td style={{ width: 14 }}>
                <span
                  style={{
                    display: "inline-block",
                    width: 10,
                    height: 10,
                    background: zone.color,
                  }}
                />
              </td>
              <td style={{ fontWeight: 600 }}>{zone.label}</td>
              <td style={{ color: "#888", whiteSpace: "nowrap" }}>
                {zoneRangeLabel(zone.id, limits)}
              </td>
              <td style={{ textAlign: "right", whiteSpace: "nowrap" }}>
                {formatClock(seconds[zone.id])}
              </td>
              <td style={{ textAlign: "right", width: 38 }}>
                {Math.round((100 * seconds[zone.id]) / total)}%
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
