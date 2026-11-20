import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { createAthlete, deleteAthlete, getAthletes } from "../api/athletes";
import AthleteForm from "../components/AthleteForm";
import ReportControls from "../components/ReportControls";
import SyncControls from "../components/SyncControls";

export default function HomePage() {
  // `athletes` is the list shown on screen; `error` is a message or null.
  // When a setter is called, React redraws the page.
  const [athletes, setAthletes] = useState([]);
  const [error, setError] = useState(null);

  // Which data source the download buttons use. It must match a name
  // registered in the backend (providers/__init__.py).
  const [provider, setProvider] = useState("garmin");

  async function loadAthletes() {
    try {
      setAthletes(await getAthletes());
    } catch (e) {
      setError(e.message);
    }
  }

  useEffect(() => {
    loadAthletes();
    // The edit and athlete pages open in OTHER tabs. When you come back to
    // this tab the browser fires a "focus" event: we use it to refresh the
    // list, so changes made elsewhere show up without pressing F5.
    window.addEventListener("focus", loadAthletes);
    // Cleanup: stop listening when this page disappears.
    return () => window.removeEventListener("focus", loadAthletes);
  }, []); // [] = run only once, at the beginning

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

  return (
    <div style={{ maxWidth: 800, margin: "0 auto", padding: 20 }}>
      <h1>My athletes</h1>

      {/* `value` + `onChange` make this a "controlled" input: the React
          state is the single source of truth. */}
      <p>
        Download from:{" "}
        <select value={provider} onChange={(e) => setProvider(e.target.value)}>
          <option value="garmin">Garmin</option>
          <option value="fake">Fake (testing)</option>
        </select>
      </p>

      {/* `cond && <jsx>`: drawn only when the condition is true. */}
      {error && <p style={{ color: "red" }}>{error}</p>}

      <ul style={{ listStyle: "none", padding: 0 }}>
        {/* .map() turns each athlete into a <li>. React needs a unique
            `key` on each item to track them when the list changes. */}
        {athletes.map((a) => (
          <li key={a.id} style={{ marginBottom: 16 }}>
            {/* target="_blank" opens a new tab. */}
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
            {/* All the download logic lives in this component. */}
            <SyncControls athlete={a} provider={provider} />
            {/* Weekly report buttons: recalculate all / update recent. */}
            <div style={{ marginTop: 4 }}>
              <ReportControls athlete={a} />
            </div>
          </li>
        ))}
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