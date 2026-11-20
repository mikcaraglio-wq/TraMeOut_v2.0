import { formatDuration,formatDistance } from "../utils/format";
import { SPORT_COLUMNS, TABLE_ROWS } from "../utils/report";

function formatCell(value, kind) {
  if (value === undefined) return "–"; // this sport has no such column
  if (kind === "duration") return value === 0 ? "–" : formatDuration(value);
  if (kind === "distance") return value ===0 ? "–" : formatDistance(value);
  if (kind === "meters") return `${Math.round(value)} m`;
  return value; // count
}

/**
 * Table of the totals over the chosen period: one row per measurement
 * (time, number of activities, elevation gain, time in each zone), one
 * column per sport plus the total.
 *
 * Props:
 *  - totals: { field: value } from sumWeeks()
 */
export default function ReportTable({ totals }) {
  const cell = { padding: "4px 8px", textAlign: "right", whiteSpace: "nowrap" };

  return (
    // Scrolls sideways on narrow screens instead of breaking the page.
    <div style={{ overflowX: "auto" }}>
      <table style={{ borderCollapse: "collapse", fontSize: 14, width: "100%" }}>
        <thead>
          <tr style={{ borderBottom: "2px solid #ccc" }}>
            <th style={{ ...cell, textAlign: "left" }} />
            {SPORT_COLUMNS.map((sport) => (
              <th key={sport.key} style={cell}>
                {sport.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {TABLE_ROWS.map((row) => (
            <tr key={row.label} style={{ borderBottom: "1px solid #eee" }}>
              <td style={{ ...cell, textAlign: "left", fontWeight: 600 }}>
                {row.color && (
                  <span
                    style={{
                      display: "inline-block",
                      width: 10,
                      height: 10,
                      background: row.color,
                      marginRight: 6,
                    }}
                  />
                )}
                {row.label}
              </td>
              {SPORT_COLUMNS.map((sport) => (
                <td key={sport.key} style={cell}>
                  {formatCell(totals[row.field(sport.suffix)], row.kind)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
