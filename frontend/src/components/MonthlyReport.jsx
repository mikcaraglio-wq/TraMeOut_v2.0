import { useState } from "react";
import { getMonthlyReport } from "../api/reports";
import { useFetch } from "../hooks/useFetch";
import { classSlices, sumMonths, timeField, ZONE_SPORTS } from "../utils/report";
import ClassPie from "./ClassPie";
import ReportTable from "./ReportTable";
import ZoneMonthsChart from "./ZoneMonthsChart";
import DistanceMonthChart from "./DistanceMonthChart";
import ElevationMonthChart from "./ElevationMonthChart";
import CountMonthChart from "./CountMonthChart";

/**
 * The monthly report of one athlete for a time window: numbers table,
 * pie chart of the time per activity class, and bar chart of the heart-rate
 * zones month by month.
 *
 * Props:
 *  - athleteId
 *  - start, end: "YYYY-MM-DD"
 */
export default function MonthlyReport({ athleteId, start, end }) {
  const { data: months, error, loading } = useFetch(
    () => getMonthlyReport(athleteId, start, end),
    [athleteId, start, end]
  );
  // Sport shown in the bar chart ("total", "running"...).
  const [zoneSport, setZoneSport] = useState("total");

  if (error) return <p style={{ color: "red" }}>{error}</p>;
  if (loading) return <p>Loading report...</p>;

  const totals = sumMonths(months);
  const totalS = totals[timeField(null)] ?? 0;

  if (totalS === 0) {
    return (
      <p>
        No activities in this period. If you expected some, press
        &ldquo;Recalculate reports&rdquo; for this athlete on the home page.
      </p>
    );
  }

  const sport = ZONE_SPORTS.find((s) => s.key === zoneSport);

  return (
    <>
      <h3>Totals ({months.length} months)</h3>
      <ReportTable totals={totals} />

      <h3>Time per activity class</h3>
      <ClassPie slices={classSlices(totals)} totalS={totalS} />

      <h3>
        Time in heart-rate zones, distance, and elevation gain per month{" "}
        <select
          value={zoneSport}
          onChange={(e) => setZoneSport(e.target.value)}
          style={{ fontSize: 14 }}
        >
          {ZONE_SPORTS.map((s) => (
            <option key={s.key} value={s.key}>
              {s.label}
            </option>
          ))}
        </select>
      </h3>
      <ZoneMonthsChart months={months} suffix={sport.suffix} />

      <DistanceMonthChart months={months} suffix={sport.suffix} />

      <ElevationMonthChart months={months} suffix={sport.suffix} />

      <CountMonthChart months={months} suffix={sport.suffix} />


    </>
  );
}
