import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { createAthlete, deleteAthlete, getAthletes } from "../api/athletes";
import AthleteForm from "../components/AthleteForm";

export default function HomePage() {
  const [athletes, setAthletes] = useState([]);
  const [error, setError] = useState(null);

  async function loadAthletes() {
    try {
      setAthletes(await getAthletes());
    } catch (e) {
      setError(e.message);
    }
  }

  useEffect(() => {
    loadAthletes();

    // The edit page opens in ANOTHER tab. When you come back to this tab
    // the browser fires a "focus" event: we use it to refresh the list.
    window.addEventListener("focus", loadAthletes);
    // Cleanup: remove the listener when the page disappears.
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
    // confirm() shows a native yes/no dialog and returns true/false.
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
    <div style={{ maxWidth: 700, margin: "0 auto", padding: 20 }}>
      <h1>My athletes</h1>

      {error && <p style={{ color: "red" }}>{error}</p>}

      <ul>
        {athletes.map((a) => (
          <li key={a.id} style={{ marginBottom: 8 }}>
            {a.name}{" "}
            {/* target="_blank" opens the link in a new tab */}
            <Link to={`/athletes/${a.id}/edit`} target="_blank">
              <button type="button">Edit</button>
            </Link>{" "}
            <button type="button" onClick={() => handleDelete(a)}>
              Delete
            </button>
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
