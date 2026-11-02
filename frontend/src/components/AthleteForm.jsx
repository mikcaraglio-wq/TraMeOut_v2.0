import { useState } from "react";

const EMPTY_FORM = {
  name: "",
  sex: "M",
  birth_date: "",
  max_hr: "",
  anaerobic_threshold_hr: "",
  aerobic_threshold_hr: "",
};

// Inputs work with strings, the API works with numbers/null.
// These two helpers convert in each direction.
const numberOrNull = (value) => (value === "" ? null : Number(value));
const stringOrEmpty = (value) => (value === null ? "" : String(value));

function toFormValues(athlete) {
  return {
    name: athlete.name,
    sex: athlete.sex,
    birth_date: athlete.birth_date,
    max_hr: stringOrEmpty(athlete.max_hr),
    anaerobic_threshold_hr: stringOrEmpty(athlete.anaerobic_threshold_hr),
    aerobic_threshold_hr: stringOrEmpty(athlete.aerobic_threshold_hr),
  };
}

function toPayload(form) {
  return {
    ...form,
    max_hr: numberOrNull(form.max_hr),
    anaerobic_threshold_hr: numberOrNull(form.anaerobic_threshold_hr),
    aerobic_threshold_hr: numberOrNull(form.aerobic_threshold_hr),
  };
}

/**
 * Reusable athlete form, used both to create and to edit.
 *
 * Props:
 *  - initialAthlete: existing athlete (edit) or undefined (create)
 *  - submitLabel:    text of the button
 *  - onSubmit:       async function receiving the data ready for the API
 *  - resetOnSubmit:  clear the form after saving (useful for "create")
 *
 * The form keeps its own state. It is initialised only once, so the parent
 * must render it after the athlete has been loaded.
 */
export default function AthleteForm({
  initialAthlete,
  submitLabel,
  onSubmit,
  resetOnSubmit = false,
}) {
  const [form, setForm] = useState(
    initialAthlete ? toFormValues(initialAthlete) : EMPTY_FORM
  );

  function handleChange(event) {
    setForm({ ...form, [event.target.name]: event.target.value });
  }

  async function handleSubmit(event) {
    event.preventDefault();
    await onSubmit(toPayload(form));
    if (resetOnSubmit) setForm(EMPTY_FORM);
  }

  return (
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
      <button type="submit">{submitLabel}</button>
    </form>
  );
}
