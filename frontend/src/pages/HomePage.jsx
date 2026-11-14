import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { createAthlete, deleteAthlete, getAthletes } from "../api/athletes";
import { syncAthlete } from "../api/sync";
import AthleteForm from "../components/AthleteForm";

export default function HomePage() {
  // `athletes` is the list shown on screen; `error` is a message or null.
  // When a setter (setAthletes, setError...) is called, React redraws the page.
  const [athletes, setAthletes] = useState([]);
  const [error, setError] = useState(null);

  // State for downloading activities (step 9):
  //  - syncingId:   id of the athlete being downloaded now (null = none).
  //                 It disables the buttons so you cannot start two
  //                 downloads at once, and shows "Downloading...".
  //  - syncMessage: result of the last download, shown below the title.
  //  - provider:    NEW in 9b. The data source used by the download buttons.
  //                 It must match a name registered in the backend
  //                 (providers/__init__.py).
  const [syncingId, setSyncingId] = useState(null);
  const [syncMessage, setSyncMessage] = useState(null);
  const [provider, setProvider] = useState("garmin");

  // Ask the backend for the list and store it in the state.
  async function loadAthletes() {
    try {
      setAthletes(await getAthletes());
    } catch (e) {
      setError(e.message);
    }
  }

  useEffect(() => {
    // Load once when the page appears.
    loadAthletes();

    // The edit and athlete pages open in OTHER tabs. When you come back
    // to this tab the browser fires a "focus" event: we use it to refresh
    // the list, so changes made elsewhere show up without pressing F5.
    window.addEventListener("focus", loadAthletes);

    // Cleanup: stop listening when this page disappears.
    return () => window.removeEventListener("focus", loadAthletes);
  }, []); // [] = run only once, at the beginning

  // Called by the form when you press "Create athlete".
  async function handleCreate(data) {
    try {
      await createAthlete(data);
      setError(null);
      loadAthletes(); // refresh the list to include the new athlete
    } catch (e) {
      setError(e.message);
    }
  }

  async function handleDelete(athlete) {
    // window.confirm shows a native yes/no dialog and returns true/false.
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
      // The THIRD argument is the one that was missing: without it the
      // URL contained "provider=undefined".
      const result = await syncAthlete(athlete.id, mode, provider);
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

      {/* NEW in 9b: choose the data source. `value` + `onChange` make this
          a "controlled" input: React state is the single source of truth. */}
      <p>
        Download from:{" "}
        <select value={provider} onChange={(e) => setProvider(e.target.value)}>
          <option value="garmin">Garmin</option>
          <option value="fake">Fake (testing)</option>
        </select>
      </p>

      {/* `cond && <jsx>`: drawn only when the condition is true. */}
      {error && <p style={{ color: "red" }}>{error}</p>}
      {syncMessage && <p style={{ color: "green" }}>{syncMessage}</p>}

      <ul style={{ listStyle: "none", padding: 0 }}>
        {/* .map() turns each athlete into a <li>. React needs a unique
            `key` on each item to track them when the list changes. */}
        {athletes.map((a) => {
          // True only for the athlete whose download is in progress.
          const isSyncing = syncingId === a.id;
          return (
            <li key={a.id} style={{ marginBottom: 12 }}>
              {/* target="_blank" opens a new tab; rel="noopener noreferrer"
                  stops the new page from controlling this one (security). */}
              <Link
                to={`/athletes/${a.id}`}
                target="_blank"
                rel="noopener noreferrer"
              >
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
              {/* `disabled={syncingId !== null}` disables the download
                  buttons of ALL athletes while any download is running. */}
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