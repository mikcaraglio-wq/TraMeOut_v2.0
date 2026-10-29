import { useEffect, useState } from "react";
import { createAthlete, getAthletes } from "../api/athletes";

// Values the form starts with (and returns to after saving).
const EMPTY_FORM = {
  name: "",
  sex: "M",
  birth_date: "",
  max_hr: "",
  anaerobic_threshold_hr: "",
  aerobic_threshold_hr: "",
};

// Empty input fields give "" but the API expects a number or null.
function toNumberOrNull(value) {
  return value === "" ? null : Number(value);
}

export default function HomePage() {
  // State = data that, when changed, makes React redraw the page.
  const [athletes, setAthletes] = useState([]);
  const [form, setForm] = useState(EMPTY_FORM);
  const [error, setError] = useState(null);

  // Load the list once, when the page first appears.
  useEffect(() => {
    loadAthletes();
  }, []);

  async function loadAthletes() {
    try {
      setAthletes(await getAthletes());
    } catch (e) {
      setError(e.message);
    }
  }

  // One handler for all inputs: uses the input's "name" attribute
  // to know which field of the form to update.
  function handleChange(event) {
    setForm({ ...form, [event.target.name]: event.target.value });
  }

  async function handleSubmit(event) {
    event.preventDefault(); // stops the browser from reloading the page
    try {
      await createAthlete({
        ...form,
        max_hr: toNumberOrNull(form.max_hr),
        anaerobic_threshold_hr: toNumberOrNull(form.anaerobic_threshold_hr),
        aerobic_threshold_hr: toNumberOrNull(form.aerobic_threshold_hr),
      });
      setForm(EMPTY_FORM);
      setError(null);
      loadAthletes(); // refresh the list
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
          <li key={a.id}>{a.name}</li>
        ))}
      </ul>

      <h2>New athlete</h2>
      <form onSubmit={handleSubmit}>
        <p>
          <input name="name" placeholder="Name" value={form.name}
                 onChange={handleChange} required />
        </p>
        <p>
          <select name="sex" value={form.sex} onChange={handleChange}>
            <option value="M">Male</option>
            <option value="F">Female</option>
          </select>
        </p>
        <p>
          Date of birth:{" "}
          <input type="date" name="birth_date" value={form.birth_date}
                 onChange={handleChange} required />
        </p>
        <p>
          <input type="number" name="max_hr" placeholder="Max HR"
                 value={form.max_hr} onChange={handleChange} />
        </p>
        <p>
          <input type="number" name="anaerobic_threshold_hr"
                 placeholder="Anaerobic threshold HR"
                 value={form.anaerobic_threshold_hr} onChange={handleChange} />
        </p>
        <p>
          <input type="number" name="aerobic_threshold_hr"
                 placeholder="Aerobic threshold HR"
                 value={form.aerobic_threshold_hr} onChange={handleChange} />
        </p>
        <button type="submit">Create athlete</button>
      </form>
    </div>
  );
}
