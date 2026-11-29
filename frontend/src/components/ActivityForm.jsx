import { useState } from "react";

const EMPTY_FORM = {
  name: "",
  description: "",
};

// Inputs work with strings, the API works with numbers/null.
// These two helpers convert in each direction.
const numberOrNull = (value) => (value === "" ? null : Number(value));
const stringOrEmpty = (value) => (value === null ? "" : String(value));

function toFormValues(activity) {
  return {
    name: activity.name,
    description: activity.description,
  };
}

function toPayload(form) {
  return {
    ...form,
  };
}

/**
 * Reusable activity form, used both to create and to edit.
 *
 * Props:
 *  - initialActivity: existing activity (edit) or undefined (create)
 *  - submitLabel:    text of the button
 *  - onSubmit:       async function receiving the data ready for the API
 *  - resetOnSubmit:  clear the form after saving (useful for "create")
 *
 * The form keeps its own state. It is initialised only once, so the parent
 * must render it after the activity has been loaded.
 */
export default function ActivityForm({
  initialActivity,
  submitLabel,
  onSubmit,
  resetOnSubmit = false,
}) {
  const [form, setForm] = useState(
    initialActivity ? toFormValues(initialActivity) : EMPTY_FORM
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
        <input name="description" placeholder="Description" value={form.description}
               onChange={handleChange} required />
      </p>
      <button type="submit">{submitLabel}</button>
    </form>
  );
}
