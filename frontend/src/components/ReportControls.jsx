import { useState } from "react";
import { recalculateAll } from "../api/reports";

/**
 * The two weekly-report buttons of ONE athlete (home page):
 *  - "Recalculate reports": rebuild every week from all activities
 *  - "Update reports":      recompute from the latest stored week|month|quadrimester|year onwards,
 *                           to pick up activities added by a recent download
 *
 * The backend answers when the calculation is finished, so we only need a
 * "busy" flag to disable the buttons meanwhile.
 *
 * Props:
 *  - athlete: the athlete object (we only need its id)
 */
export default function ReportControls({ athlete }) {
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState(null); // { text, color } or null

  async function handleClick(mode) {
    setBusy(true);
    setMessage({ text: "Calculating reports...", color: "#555" });
    try {
      const result = await recalculateAll(athlete.id, mode);
      setMessage({
        text:
          mode === "all"
            ? `Reports recalculated: ${result.weeks_written} weeks.`
            : `Reports updated: ${result.weeks_written} weeks recomputed, ${result.months_written} months recomputed` +
              (result.since ? ` (from ${result.since}).` : "."),
        color: "green",
      });
    } catch (e) {
      setMessage({ text: e.message, color: "red" });
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <button type="button" disabled={busy} onClick={() => handleClick("all")}>
        Recalculate reports
      </button>{" "}
      <button type="button" disabled={busy} onClick={() => handleClick("new")}>
        Update reports
      </button>
      {message && <div style={{ color: message.color }}>{message.text}</div>}
    </>
  );
}
