import { useEffect, useState } from "react";
import { getSyncStatus, startSync } from "../api/sync";

/**
 * Turns a status from the backend into { text, color } to display.
 * Returns null when there is nothing to say. Kept as a separate pure
 * function: it is just "data in, text out", no React.
 */
function describe(status) {
  if (status === null || status.state === "idle") return null;

  if (status.state === "running") {
    const text =
      status.phase === "summaries"
        ? "Downloading the activity list..."
        : `Downloading details: ${status.done + status.failed} / ${status.total}`;
    return { text, color: "#555" };
  }

  if (status.state === "failed") {
    return { text: `Download failed: ${status.message}`, color: "red" };
  }

  // state === "done"
  let text = `Done: ${status.added} new activities, details downloaded for ${status.done}`;
  if (status.failed > 0) text += `, ${status.failed} failed (retried next time)`;
  text += ".";
  if (status.message) text += ` ${status.message}`;
  const hasProblems = status.failed > 0 || status.message !== "";
  return { text, color: hasProblems ? "darkorange" : "green" };
}

/**
 * The two download buttons of ONE athlete, plus the progress text.
 *
 * Each athlete gets its own SyncControls, with its own state, so downloads
 * of different athletes are independent (they use different Garmin accounts).
 *
 * Props:
 *  - athlete:  the athlete object (we only need its id)
 *  - provider: which data source to use ("garmin", "fake")
 */
export default function SyncControls({ athlete, provider }) {
  const [status, setStatus] = useState(null);
  const [error, setError] = useState(null);

  // When the component appears, ask whether a download is ALREADY running
  // (for example you refreshed the page while it was working).
  useEffect(() => {
    let outdated = false;
    getSyncStatus(athlete.id)
      .then((s) => {
        if (!outdated) setStatus(s);
      })
      .catch((e) => {
        if (!outdated) setError(e.message);
      });
    return () => {
      outdated = true;
    };
  }, [athlete.id]);

  const running = status !== null && status.state === "running";

  // POLLING: while a download is running, ask for the progress every
  // 1.5 seconds. The effect depends on `running`: it starts the timer when
  // running becomes true, and the cleanup function stops it when it becomes
  // false (or when the component disappears). No leftover timers.
  useEffect(() => {
    if (!running) return;
    const timer = setInterval(async () => {
      try {
        setStatus(await getSyncStatus(athlete.id));
      } catch (e) {
        setError(e.message);
      }
    }, 1500);
    return () => clearInterval(timer);
  }, [running, athlete.id]);

  async function handleStart(mode) {
    setError(null);
    try {
      setStatus(await startSync(athlete.id, mode, provider));
    } catch (e) {
      setError(e.message); // e.g. "A download is already running..."
    }
  }

  const info = describe(status);

  return (
    <>
      <button type="button" disabled={running} onClick={() => handleStart("all")}>
        Download all
      </button>{" "}
      <button type="button" disabled={running} onClick={() => handleStart("new")}>
        Download new
      </button>
      {error && <div style={{ color: "red" }}>{error}</div>}
      {info && <div style={{ color: info.color }}>{info.text}</div>}
    </>
  );
}