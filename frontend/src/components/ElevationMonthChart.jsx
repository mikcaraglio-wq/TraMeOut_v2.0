import MetricBarChart from "./MetricBarChart";

// "2025-03-01" -> "Mar 25". Built by hand: new Date("2025-03-01") would be
// read as UTC and could show the previous day (see utils/dates.js).
function monthLabel(isoDate) {
  const [year, month, day] = isoDate.split("-").map(Number);
  return new Date(year, month - 1, day).toLocaleDateString("en-US", {
    month: "short",
    year: "2-digit",
  });
}

/**
 * One bar per month; the bar height is the elevation gain (m) in that month.
 * With "Total" selected the bar is split by sport (pie chart colors).
 *
 * Props:
 *  - months:  the monthly rows from the API
 *  - suffix: which sport to draw (null = all sports, stacked by sport)
 */
export default function ElevationMonthChart({ months, suffix }) {
  return (
    <MetricBarChart
      periods={months}
      suffix={suffix}
      metric="elevation"
      labelOf={monthLabel}
      title={(label) => `Month of ${label}`}
    />
  );
}
