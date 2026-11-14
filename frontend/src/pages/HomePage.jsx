import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { createAthlete, deleteAthlete, getAthletes } from "../api/athletes";
import AthleteForm from "../components/AthleteForm";
import SyncControls from "../components/SyncControls";

export default function HomePage() {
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
    // Edits happen in other tabs: refresh the list when this tab regains focus.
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

  return (
    <div style={{ maxWidth: 800, margin: "0 auto", padding: 20 }}>
      <h1>My athletes</h1>

      <p>
        Download from:{" "}
        <select value={provider} onChange={(e) => setProvider(e.target.value)}>
          <option value="garmin">Garmin</option>
          <option value="fake">Fake (testing)</option>
        </select>
      </p>

      {error && <p style={{ color: "red" }}>{error}</p>}

      <ul style={{ listStyle: "none", padding: 0 }}>
        {athletes.map((a) => (
          <li key={a.id} style={{ marginBottom: 16 }}>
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