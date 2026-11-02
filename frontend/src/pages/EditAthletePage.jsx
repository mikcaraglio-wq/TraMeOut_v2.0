import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { getAthlete, updateAthlete } from "../api/athletes";
import AthleteForm from "../components/AthleteForm";

export default function EditAthletePage() {
  // useParams reads the ":id" part of the URL /athletes/:id/edit
  const { id } = useParams();
  const [athlete, setAthlete] = useState(null);
  const [error, setError] = useState(null);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    getAthlete(id).then(setAthlete).catch((e) => setError(e.message));
  }, [id]);

  async function handleSubmit(data) {
    try {
      await updateAthlete(id, data);
      setError(null);
      setSaved(true);
    } catch (e) {
      setError(e.message);
      setSaved(false);
    }
  }

  if (error && !athlete) return <p style={{ color: "red" }}>{error}</p>;
  if (!athlete) return <p>Loading...</p>;

  return (
    <div style={{ maxWidth: 700, margin: "0 auto", padding: 20 }}>
      <h1>Edit {athlete.name}</h1>
      {error && <p style={{ color: "red" }}>{error}</p>}
      {saved && <p style={{ color: "green" }}>Saved. You can close this tab.</p>}
      <AthleteForm
        initialAthlete={athlete}
        submitLabel="Save changes"
        onSubmit={handleSubmit}
      />
    </div>
  );
}
