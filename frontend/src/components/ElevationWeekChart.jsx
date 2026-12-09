import MetricBarChart from "./MetricBarChart";

// "2025-03-10" -> "10 Mar". Built by hand: new Date("2025-03-10") would be
// read as UTC and could show the previous day (see utils/dates.js).
function weekLabel(isoDate) {
  const [year, month, day] = isoDate.split("-").map(Number);
  return new Date(year, month - 1, day).toLocaleDateString(undefined, {
    day: "numeric",
    month: "short",
  });
}

/**
 * One bar per week; the bar height is the elevation gain (m) in that week.
 * With "Total" selected the bar is split by sport (pie chart colors).
 *
 * Props:
 *  - weeks:  the weekly rows from the API
 *  - suffix: which sport to draw (null = all sports, stacked by sport)
 */
export default function ElevationWeekChart({ weeks, suffix }) {
  return (
    <MetricBarChart
      periods={weeks}
      suffix={suffix}
      metric="elevation"
      labelOf={weekLabel}
      title={(label) => `Week of ${label}`}
    />
  );
}
