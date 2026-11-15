// Helpers to display a source's summary record (Garmin's has about a
// hundred fields, some nested). Pure functions, no React.
import { formatDuration } from "./format";

/**
 * Turns a nested object into a flat list of [key, value] pairs, joining
 * nested keys with dots:
 *   { a: 1, b: { c: 2 } }  ->  [["a", 1], ["b.c", 2]]
 * Arrays are kept as values (they are shown as JSON text).
 */
export function flattenSummary(object, prefix = "") {
  const rows = [];
  for (const [key, value] of Object.entries(object)) {
    const path = prefix ? `${prefix}.${key}` : key;
    const isNestedObject =
      value !== null && typeof value === "object" && !Array.isArray(value);
    if (isNestedObject) {
      rows.push(...flattenSummary(value, path)); // recursion: same function, one level down
    } else {
      rows.push([path, value]);
    }
  }
  return rows;
}

// Garmin's key names tell us the unit, for the main ones.
const DURATION_KEYS = new Set(["duration", "movingDuration", "elapsedDuration"]); // seconds
const SPEED_KEYS = new Set(["averageSpeed", "maxSpeed"]); // meters per second

/** One value as text. Unknown keys are shown as they are (rounded). */
export function formatSummaryValue(key, value) {
  if (value === null || value === undefined) return "-";
  if (typeof value === "boolean") return value ? "yes" : "no";
  if (Array.isArray(value)) return JSON.stringify(value);

  if (typeof value === "number") {
    if (DURATION_KEYS.has(key)) {
      return `${formatDuration(Math.round(value))} (${Math.round(value)} s)`;
    }
    if (key === "distance") return `${(value / 1000).toFixed(2)} km`;
    if (SPEED_KEYS.has(key)) return `${(value * 3.6).toFixed(1)} km/h`;
    return String(Math.round(value * 100) / 100); // at most 2 decimals
  }
  return String(value);
}