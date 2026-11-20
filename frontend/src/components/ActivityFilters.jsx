// The choices of the activity list filters.
const ACTIVITY_PERIODS = [
  { id: "last30", label: "Last 30 activities" },
  { id: "1m", label: "Past month" },
  { id: "3m", label: "Past 3 months" },
  { id: "6m", label: "Past 6 months" },
  { id: "12m", label: "Past year" },
  { id: "custom", label: "Custom" },
];

// value = Activity.sport_category in the backend (app/sports.py)
const ACTIVITY_CLASSES = [
  { id: "", label: "All classes" },
  { id: "running", label: "Running" },
  { id: "cycling", label: "Cycling" },
  { id: "backcountry_skiing", label: "Backcountry skiing" },
  { id: "cross_country_skiing", label: "Cross-country skiing" },
  { id: "strength", label: "Strength" },
  { id: "flexibility", label: "Flexibility" },
  { id: "climbing", label: "Climbing" },
  { id: "other", label: "Other" },
];

/**
 * The controls above the activity list.
 *
 * Props:
 *  - filters:  { period, customStart, customEnd, sportCategory }
 *  - onChange: called with the part that changed, e.g. { period: "3m" }
 */
export default function ActivityFilters({ filters, onChange }) {
  return (
    <p>
      Period:{" "}
      <select
        value={filters.period}
        onChange={(e) => onChange({ period: e.target.value })}
      >
        {ACTIVITY_PERIODS.map((p) => (
          <option key={p.id} value={p.id}>
            {p.label}
          </option>
        ))}
      </select>
      {filters.period === "custom" && (
        <>
          {" "}
          <input
            type="date"
            value={filters.customStart}
            max={filters.customEnd || undefined}
            onChange={(e) => onChange({ customStart: e.target.value })}
          />{" "}
          &ndash;{" "}
          <input
            type="date"
            value={filters.customEnd}
            min={filters.customStart || undefined}
            onChange={(e) => onChange({ customEnd: e.target.value })}
          />
        </>
      )}{" "}
      Class:{" "}
      <select
        value={filters.sportCategory}
        onChange={(e) => onChange({ sportCategory: e.target.value })}
      >
        {ACTIVITY_CLASSES.map((c) => (
          <option key={c.id} value={c.id}>
            {c.label}
          </option>
        ))}
      </select>
    </p>
  );
}
