import { useState } from "react";
import { getYearlyReport } from "../api/reports";
import { useFetch } from "../hooks/useFetch";
import { classSlices, sumYears, timeField, ZONE_SPORTS } from "../utils/report";
import ClassPie from "./ClassPie";
import ReportTable from "./ReportTable";
import ZoneYearsChart from "./ZoneYearsChart";
import DistanceYearChart from "./DistanceYearChart";
import ElevationYearChart from "./ElevationYearChart";
import CountYearChart from "./CountYearChart";

/**
 * The yearly report of one athlete for a time window: numbers table,
 * pie chart of the time per activity class, and bar chart of the heart-rate
 * zones year by year.
 *
 * Props:
 *  - athleteId
 *  - start, end: "YYYY-MM-DD"
 */
export default function YearlyReport({ athleteId, start, end }) {
  const { data: years, error, loading } = useFetch(
    () => getYearlyReport(athleteId, start, end),
    [athleteId, start, end]
  );
  // Sport shown in the bar chart ("total", "running"...).
  const [zoneSport, setZoneSport] = useState("total");

  if (error) return <p style={{ color: "red" }}>{error}</p>;
  if (loading) return <p>Loading report...</p>;

  const totals = sumYears(years);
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
      <h3>Totals ({years.length} years)</h3>
      <ReportTable totals={totals} />

      <h3>Time per activity class</h3>
      <ClassPie slices={classSlices(totals)} totalS={totalS} />

      <h3>
        Time in heart-rate zones, distance, and elevation gain per year{" "}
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
      <ZoneYearsChart years={years} suffix={sport.suffix} />

      <DistanceYearChart years={years} suffix={sport.suffix} />

      <ElevationYearChart years={years} suffix={sport.suffix} />

      <CountYearChart years={years} suffix={sport.suffix} />

    </>
  );
}
