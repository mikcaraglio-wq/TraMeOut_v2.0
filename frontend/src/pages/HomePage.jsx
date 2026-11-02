import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { createAthlete, deleteAthlete, getAthletes } from "../api/athletes";
import AthleteForm from "../components/AthleteForm";

export default function HomePage() {
  // `athletes` is the list shown on screen; `error` is a message or null.
  // When setAthletes / setError are called, React redraws the page.
  const [athletes, setAthletes] = useState([]);
  const [error, setError] = useState(null);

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

    // The edit page (and now the athlete page) open in OTHER tabs.
    // When you come back to this tab, the browser fires a "focus" event
    // on the window: we use it to refresh the list, so changes made
    // elsewhere (e.g. a renamed athlete) show up without pressing F5.
    window.addEventListener("focus", loadAthletes);

    // Cleanup: when this page disappears we stop listening, otherwise
    // the listener would stay active forever (a "memory leak").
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
    // If the user cancels, we leave the function without doing anything.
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

      {/* `error && <p>` : if error is null nothing is drawn,
          otherwise the paragraph is drawn. */}
      {error && <p style={{ color: "red" }}>{error}</p>}

      <ul>
        {/* .map() turns each athlete into a <li>. React needs a unique
            `key` on each item to track them efficiently when the list changes. */}
        {athletes.map((a) => (
          <li key={a.id} style={{ marginBottom: 8 }}>
            {/* NEW in step 4: the name is a link to the athlete page.
                - target="_blank" asks the browser to open a new tab.
                - rel="noopener noreferrer" is a security good practice for
                  links opening new tabs: the new page cannot access, or
                  take control of, the page that opened it. */}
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
