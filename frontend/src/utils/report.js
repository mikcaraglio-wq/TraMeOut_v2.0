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
export const distanceField = (suffix) =>
  suffix === null ? "total_distance" : `total_distance_${suffix}`;
export const elevationField = (suffix) =>
  suffix === null ? "total_elevationGain" : `total_elevationGain_${suffix}`;
export const zoneField = (zone, suffix) =>
  suffix === null ? `z${zone}_time` : `z${zone}_time_${suffix}`;
 
/** Sums the weekly rows: { field: total over the weeks } for every numeric field. */
export function sumWeeks(weeks) {
  const totals = {};
  for (const week of weeks) {
    for (const [field, value] of Object.entries(week)) {
      if (field === "period") continue;
      totals[field] = (totals[field] ?? 0) + (value ?? 0);
    }
  }
  return totals;
}
 
/** Sums the monthly rows: { field: total over the months } for every numeric field. */
export function sumMonths(months) {
  const totals = {};
  for (const month of months) {
    for (const [field, value] of Object.entries(month)) {
      if (field === "period") continue;
      totals[field] = (totals[field] ?? 0) + (value ?? 0);
    }
  }
  return totals;
}
 
/** Sums the quadrimesterly rows: { field: total over the quadrimesters } for every numeric field. */
export function sumQuadrimesters(quadrimesters) {
  const totals = {};
  for (const quadrimester of quadrimesters) {
    for (const [field, value] of Object.entries(quadrimester)) {
      if (field === "period") continue;
      totals[field] = (totals[field] ?? 0) + (value ?? 0);
    }
  }
  return totals;
}
 
/** Sums the yearly rows: { field: total over the years } for every numeric field. */
export function sumYears(years) {
  const totals = {};
  for (const year of years) {
    for (const [field, value] of Object.entries(year)) {
      if (field === "period") continue;
      totals[field] = (totals[field] ?? 0) + (value ?? 0);
    }
  }
  return totals;
}
 
 
 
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
export function zoneBars(periods, suffix) {
  return periods.map((period) => {
    const hours = {};
    let zoned = 0;
    for (const zone of ZONES) {
      const seconds = period[zoneField(zone.id, suffix)] ?? 0;
      hours[`z${zone.id}`] = seconds / 3600;
      zoned += seconds;
    }
    const total = period[timeField(suffix)] ?? 0;
    return {
      period: period.period,
      ...hours,
      nohr: Math.max(0, total - zoned) / 3600,
    };
  });
}
 
/**
 * Bar chart data: one object per week. The bar height is the distance
 */
export function distanceBars(periods, suffix) {
  return periods.map((period) => {
    const total_m = period[distanceField(suffix)] ?? 0;
    return {
      period: period.period,
      distance: total_m/1000.,
    };
  });
}
 
export function elevationBars(periods, suffix) {
  return periods.map((period) => {
    const total_m = period[elevationField(suffix)] ?? 0;
    return {
      period: period.period,
      elevation: total_m,
    };
  });
}

export function countBars(periods, suffix) {
  return periods.map((period) => {
    const total_count = period[countField(suffix)] ?? 0;
    return {
      period: period.period,
      count: total_count,
    };
  });
}
 
/** The sports that make up the stacked "Total" bars (every class, no total). */
export const STACK_SPORTS = SPORT_COLUMNS.filter((c) => c.suffix !== null);

/**
 * Part of the total that no sport column accounts for (should normally
 * be 0). Drawn as a pale segment on top, so the bar height is always the
 * real total.
 */
export const UNCLASSIFIED = { key: "unclassified", label: "Unclassified", color: "#dee2e6" };

/**
 * Stacked bar chart data, for the "Total" filter: one object per period
 * with the value of every sport, the total, and the unclassified rest.
 *
 *   field: one of distanceField, elevationField, countField
 *   scale: multiplies every value (1/1000 turns meters into km)
 *
 *   sportStackBars([{ period: "2025-03-10", total_distance: 30000,
 *                     total_distance_running: 20000,
 *                     total_distance_cycling: 10000 }], distanceField, 1 / 1000)
 *   -> [{ period: "2025-03-10", running: 20, cycling: 10, ..., total: 30,
 *         unclassified: 0 }]
 */
export function sportStackBars(periods, field, scale = 1) {
  return periods.map((period) => {
    const bar = { period: period.period };
    let parts = 0;
    for (const sport of STACK_SPORTS) {
      const raw = period[field(sport.suffix)] ?? 0;
      bar[sport.key] = raw * scale;
      parts += raw;
    }
    const total = period[field(null)] ?? 0;
    // Tolerance: sums of decimals are never exactly equal.
    const rest = total - parts;
    bar.total = total * scale;
    bar[UNCLASSIFIED.key] = rest > 1e-6 * Math.max(1, total) ? rest * scale : 0;
    return bar;
  });
}

/**
 * The series of the stacked chart that have at least one non-zero value,
 * so the legend does not list sports that never appear (e.g. no distance
 * for strength). Same order (and colors) as the pie chart.
 */
export function activeStackSeries(bars) {
  return [...STACK_SPORTS, UNCLASSIFIED].filter((s) =>
    bars.some((bar) => bar[s.key] > 0)
  );
}

/** Rows of the numbers table: label + how to read the field of a sport. */
export const TABLE_ROWS = [
  { label: "Time", field: timeField, kind: "duration" },
  { label: "Activities", field: countField, kind: "count" },
  { label: "Distance", field: distanceField, kind: "distance" },
  { label: "Elevation Gain", field: elevationField, kind: "meters" },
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
 
export const MONTHLY_PRESETS = [
  { id: "12m", label: "Past year" },
  { id: "18m", label: "Past 1.5 years" },
  { id: "24m", label: "Past 2 years" },
  { id: "30m", label: "Past 2.5 years" },
  { id: "36m", label: "Past 3 years" },
  { id: "custom", label: "Custom" },
];
 
export const QUADRIMESTERLY_PRESETS = [
  { id: "12m", label: "Past year" },
  { id: "24m", label: "Past 2 years" },
  { id: "36m", label: "Past 3 years" },
  { id: "48m", label: "Past 4 years" },
  { id: "60m", label: "Past 5 years" },
  { id: "custom", label: "Custom" },
];
 
export const YEARLY_PRESETS = [
  { id: "3y", label: "Past 3 years" },
  { id: "4y", label: "Past 4 years" },
  { id: "5y", label: "Past 5 years" },
  { id: "6y", label: "Past 6 years" },
  { id: "7y", label: "Past 7 years" },
  { id: "custom", label: "Custom" },
];
 
 
 
/** { start, end } ("YYYY-MM-DD") of a preset, ending today. */
export function presetWindow(presetId, today = new Date()) {
  const amount = Number.parseInt(presetId, 10);
  let start;
  if (presetId === "8w") start = daysBefore(56, today);
  else if (presetId.endsWith("y")) start = monthsBefore(amount * 12, today); // "3y" = 3 years
  else start = monthsBefore(amount, today); // "4m" = 4 months
  return { start: toIsoDate(start), end: toIsoDate(today) };
}