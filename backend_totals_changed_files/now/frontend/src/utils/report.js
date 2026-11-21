// Pure functions for the reports page: no React, easy to test.
//
// A weekly row from the API is an object like
//   { week: "2025-03-10", total_time: 7200, total_time_running: 3600, ... }
// whose keys are the columns of the `weeks` table (see models.py).
import { monthsBefore, daysBefore, toIsoDate } from "./dates";
import { ZONES } from "./zones";

/**
 * The columns of the report: suffix = how the sport appears in the field
 * names (null = total over all sports). `color` is used by the pie chart.
 */
export const SPORT_COLUMNS = [
  { key: "total", label: "Total", suffix: null },
  { key: "running", label: "Running", suffix: "running", color: "#e8590c" },
  { key: "cycling", label: "Cycling", suffix: "cycling", color: "#1c7ed6" },
  { key: "bc", label: "BC ski", suffix: "bc", color: "#7048e8" },
  { key: "Xski", label: "XC ski", suffix: "Xski", color: "#0ca678" },
  { key: "strength", label: "Strength", suffix: "strength", color: "#868e96" },
  { key: "flexibility", label: "Flexibility", suffix: "flexibility", color: "#f06595" },
  { key: "climbing", label: "Climbing", suffix: "climbing", color: "#a9803f" },
  { key: "other", label: "Other", suffix: "other", color: "#adb5bd" },
];

// Field names, as in models.py (suffix null = total).
export const timeField = (suffix) =>
  suffix === null ? "total_time" : `total_time_${suffix}`;
export const countField = (suffix) =>
  suffix === null ? "number_activities" : `number_activities_${suffix}`;
// NOTE: the sport columns have a DOUBLE underscore in models.py.
export const elevationField = (suffix) =>
  suffix === null ? "total_elevationGain" : `total__elevationGain_${suffix}`;
export const zoneField = (zone, suffix) =>
  suffix === null ? `z${zone}_time` : `z${zone}_time_${suffix}`;

/**
 * Pie data: time of each activity class. The whole is the total time, so
 * every class (strength, climbing... included) gets its slice and the
 * slices add up to the total. Classes with no time are left out.
 */
export function classSlices(totals) {
  return SPORT_COLUMNS.filter((c) => c.suffix !== null)
    .map((c) => ({ key: c.key, name: c.label, value: totals[timeField(c.suffix)] ?? 0, fill: c.color }))
    .filter((slice) => slice.value > 0);
}

/** The sports that have heart-rate zone columns (strength etc. do not). */
export const ZONE_SPORTS = SPORT_COLUMNS.filter((c) =>
  ["total", "running", "cycling", "bc", "Xski", "other"].includes(c.key)
);

/**
 * Bar chart data: one object per week with the hours in each zone, plus
 * `nohr`, the hours of that week without zone data (no recording, no heart
 * rate or no thresholds), so a bar always adds up to the real time.
 */
export function zoneBars(weeks, suffix) {
  return weeks.map((week) => {
    const hours = {};
    let zoned = 0;
    for (const zone of ZONES) {
      const seconds = week[zoneField(zone.id, suffix)] ?? 0;
      hours[`z${zone.id}`] = seconds / 3600;
      zoned += seconds;
    }
    const total = week[timeField(suffix)] ?? 0;
    return {
      week: week.week,
      ...hours,
      nohr: Math.max(0, total - zoned) / 3600,
    };
  });
}

/** Rows of the numbers table: label + how to read the field of a sport. */
export const TABLE_ROWS = [
  { label: "Time", field: timeField, kind: "duration" },
  { label: "Activities", field: countField, kind: "count" },
  { label: "Elevation gain", field: elevationField, kind: "meters" },
  ...ZONES.map((zone) => ({
    label: `Time in ${zone.label}`,
    field: (suffix) => zoneField(zone.id, suffix),
    kind: "duration",
    color: zone.color,
  })),
];

export const WEEKLY_PRESETS = [
  { id: "8w", label: "Past 8 weeks" },
  { id: "4m", label: "Past 4 months" },
  { id: "6m", label: "Past 6 months" },
  { id: "12m", label: "Past 12 months" },
  { id: "24m", label: "Past 2 years" },
  { id: "custom", label: "Custom" },
];

/** { start, end } ("YYYY-MM-DD") of a preset, ending today. */
export function presetWindow(presetId, today = new Date()) {
  const start =
    presetId === "8w"
      ? daysBefore(56, today)
      : monthsBefore(Number.parseInt(presetId, 10), today);
  return { start: toIsoDate(start), end: toIsoDate(today) };
}
