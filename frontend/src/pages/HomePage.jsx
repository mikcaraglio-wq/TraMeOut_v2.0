import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { createAthlete, deleteAthlete, getAthletes } from "../api/athletes";
import { syncAthlete } from "../api/sync";
import AthleteForm from "../components/AthleteForm";

export default function HomePage() {
  const [athletes, setAthletes] = useState([]);
  const [error, setError] = useState(null);

  // NEW in step 9:
  //  - syncingId: id of the athlete being downloaded now (null = none).
  //    It disables the buttons so you cannot start two downloads at once,
  //    and it shows "Downloading...".
  //  - syncMessage: result of the last download, shown below the list.
  const [syncingId, setSyncingId] = useState(null);
  const [syncMessage, setSyncMessage] = useState(null);

  async function loadAthletes() {
    try {
      setAthletes(await getAthletes());
    } catch (e) {
      setError(e.message);
    }
  }

  useEffect(() => {
    loadAthletes();
    // Refresh when you come back to this tab (edits happen in other tabs).
    window.addEventListener("focus", loadAthletes);
    return () => window.removeEventListener("focus", loadAthletes);
  }, []);

  async function handleCreate(data) {
    try {
      await createAthlete(data);
      setError(null);
      loadAthletes();
    } catch (e) {
      setError(e.message);
    }
  }

  async function handleDelete(athlete) {
    if (!window.confirm(`Delete ${athlete.name}? This cannot be undone.`)) {
      return;
    }
    try {
      await deleteAthlete(athlete.id);
      loadAthletes();
    } catch (e) {
      setError(e.message);
    }
  }

  // mode is "all" or "new", exactly what the backend expects.
  async function handleSync(athlete, mode) {
    setSyncingId(athlete.id);
    setSyncMessage(null);
    setError(null);
    try {
      const result = await syncAthlete(athlete.id, mode);
      setSyncMessage(
        `${athlete.name}: ${result.added} new activities added ` +
          `(${result.fetched} received, ${result.skipped} already present).`
      );
    } catch (e) {
      setError(`Download failed for ${athlete.name}: ${e.message}`);
    } finally {
      // `finally` runs on success AND on failure, so the buttons are
      // always re-enabled, whatever happened.
      setSyncingId(null);
    }
  }

  return (
    <div style={{ maxWidth: 800, margin: "0 auto", padding: 20 }}>
      <h1>My athletes</h1>

      {error && <p style={{ color: "red" }}>{error}</p>}
      {syncMessage && <p style={{ color: "green" }}>{syncMessage}</p>}

      <ul style={{ listStyle: "none", padding: 0 }}>
        {athletes.map((a) => {
          // True only for the athlete whose download is in progress.
          const isSyncing = syncingId === a.id;
          return (
            <li key={a.id} style={{ marginBottom: 12 }}>
              <Link to={`/athletes/${a.id}`} target="_blank" rel="noopener noreferrer">
                <strong>{a.name}</strong>
              </Link>{" "}
              <Link
                to={`/athletes/${a.id}/edit`}
                target="_blank"
                rel="noopener noreferrer"
              >
                <button type="button">Edit</button>
              </Link>{" "}
              <button type="button" onClick={() => handleDelete(a)}>
                Delete
              </button>{" "}
              {/* `disabled={syncingId !== null}` disables the buttons of
                  ALL athletes while any download runs. */}
              <button
                type="button"
                disabled={syncingId !== null}
                onClick={() => handleSync(a, "all")}
              >
                Download all
              </button>{" "}
              <button
                type="button"
                disabled={syncingId !== null}
                onClick={() => handleSync(a, "new")}
              >
                Download new
              </button>
              {isSyncing && <em> Downloading...</em>}
            </li>
          );
        })}
      </ul>

      <h2>New athlete</h2>
      <AthleteForm
        submitLabel="Create athlete"
        onSubmit={handleCreate}
        resetOnSubmit
      />
    </div>
  );
}