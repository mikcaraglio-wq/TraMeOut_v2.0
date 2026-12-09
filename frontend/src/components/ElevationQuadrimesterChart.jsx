import MetricBarChart from "./MetricBarChart";

// "2025-05-01" -> "May 25". Built by hand: new Date("2025-05-01") would be
// read as UTC and could show the previous day (see utils/dates.js).
function quadrimesterLabel(isoDate) {
  const [year, month, day] = isoDate.split("-").map(Number);
  return new Date(year, month - 1, day).toLocaleDateString("en-US", {
    month: "short",
    year: "2-digit",
  });
}

/**
 * One bar per quadrimester; the bar height is the elevation gain (m) in that quadrimester.
 * With "Total" selected the bar is split by sport (pie chart colors).
 *
 * Props:
 *  - quadrimesters:  the quadrimesterly rows from the API
 *  - suffix: which sport to draw (null = all sports, stacked by sport)
 */
export default function ElevationQuadrimesterChart({ quadrimesters, suffix }) {
  return (
    <MetricBarChart
      periods={quadrimesters}
      suffix={suffix}
      metric="elevation"
      labelOf={quadrimesterLabel}
      title={(label) => `Quadrimester of ${label}`}
    />
  );
}
