import MetricBarChart from "./MetricBarChart";

// "2025-01-01" -> "2025".
function yearLabel(isoDate) {
  return isoDate.slice(0, 4);
}

/**
 * One bar per year; the bar height is the elevation gain (m) in that year.
 * With "Total" selected the bar is split by sport (pie chart colors).
 *
 * Props:
 *  - years:  the yearly rows from the API
 *  - suffix: which sport to draw (null = all sports, stacked by sport)
 */
export default function ElevationYearChart({ years, suffix }) {
  return (
    <MetricBarChart
      periods={years}
      suffix={suffix}
      metric="elevation"
      labelOf={yearLabel}
      title={(label) => `Year ${label}`}
    />
  );
}
