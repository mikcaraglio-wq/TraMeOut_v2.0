import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { getActivity, updateActivity } from "../api/activities"; 
import ActivityForm from "../components/ActivityForm";

export default function EditActivityPage() {
  // useParams reads the ":id" part of the URL /athletes/:id/edit
  const { id } = useParams();
  const [activity, setActivity] = useState(null);
  const [error, setError] = useState(null);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    getActivity(id).then(setActivity).catch((e) => setError(e.message));
  }, [id]);

  async function handleSubmit(data) {
    try {
      await updateActivity(id, data);
      setError(null);
      setSaved(true);
    } catch (e) {
      setError(e.message);
      setSaved(false);
    }
  }

  if (error && !activity) return <p style={{ color: "red" }}>{error}</p>;
  if (!activity) return <p>Loading...</p>;

  return (
    <div style={{ maxWidth: 700, margin: "0 auto", padding: 20 }}>
      <h1>Edit {activity.name}</h1>
      {error && <p style={{ color: "red" }}>{error}</p>}
      {saved && <p style={{ color: "green" }}>Saved. You can close this tab.</p>}
      <ActivityForm
        initialActivity={activity}
        submitLabel="Save changes"
        onSubmit={handleSubmit}
      />
    </div>
  );
}
