import { useState } from "react";
import { getActivitySummary } from "../api/activities";
import { useFetch } from "../hooks/useFetch";
import { flattenSummary, formatSummaryValue } from "../utils/summary";

/**
 * Table with EVERY field of the activity's summary record, as the source
 * sent it. Useful to see what exists before deciding what deserves its own
 * chart or statistic.
 */
export default function ActivityData({ activityId }) {
  // Hooks must be called before any early return, so the state is at the top.
  const [showEmpty, setShowEmpty] = useState(false);
  const [filter, setFilter] = useState("");

  const { data, error, loading } = useFetch(
    () => getActivitySummary(activityId),
    [activityId]
  );

  if (error) return <p style={{ color: "red" }}>{error}</p>;
  if (loading) return <p>Loading data...</p>;

  const needle = filter.trim().toLowerCase();
  const rows = flattenSummary(data)
    // Alphabetical order makes a hundred fields easy to scan.
    .sort(([a], [b]) => a.localeCompare(b))
    .filter(([key, value]) => showEmpty || (value !== null && value !== ""))
    .filter(([key]) => key.toLowerCase().includes(needle));

  return (
    <>
      <p>
        <input
          placeholder="Filter fields (e.g. hr, elevation)"
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
        />{" "}
        <label>
          <input
            type="checkbox"
            checked={showEmpty}
            onChange={(e) => setShowEmpty(e.target.checked)}
          />{" "}
          show empty fields
        </label>{" "}
        <span style={{ color: "#888" }}>{rows.length} fields</span>
      </p>

      <table style={{ width: "100%", borderCollapse: "collapse" }}>
        <tbody>
          {rows.map(([key, value]) => (
            <tr key={key} style={{ borderBottom: "1px solid #eee" }}>
              <td style={{ width: "45%", fontFamily: "monospace" }}>{key}</td>
              <td style={{ wordBreak: "break-word" }}>{formatSummaryValue(key, value)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  );
}