import { useState } from "react";
import { presetWindow, WEEKLY_PRESETS } from "../utils/report";
import WeeklyReport from "./WeeklyReport";
import MonthlyReport from "./MonthlyReport";
import QuadrimesterlyReport from "./QuadrimesterlyReport";
import YearlyReport from "./YearlyReport";

// The available reports.
const REPORTS = {
  weekly: { label: "Weekly report", Component: WeeklyReport },
  monthly: { label: "Monthly report", Component: MonthlyReport },
  quadrimesterly: { label: "Quadrimesterly report", Component: QuadrimesterlyReport },
  yearly: { label: "Yearly report", Component: YearlyReport },
};

/**
 * Choose which report to show and for which time window, then show it.
 * The weekly report defaults to the past 4 months.
 * The monthly report defaults to the past 18 months.
 * The quadrimesterly report defaults to the past 12 quadrimesters.
 * The yearly report defaults to the past 4 years.
 */
export default function ReportSection({ athleteId }) {
  const [reportType, setReportType] = useState("weekly");
  const [preset, setPreset] = useState("4m");
  // Only used when preset === "custom".
  const [customStart, setCustomStart] = useState("");
  const [customEnd, setCustomEnd] = useState("");

  const range =
    preset === "custom"
      ? { start: customStart, end: customEnd }
      : presetWindow(preset);
  const windowIsValid =
    range.start !== "" && range.end !== "" && range.start <= range.end;

  const { Component } = REPORTS[reportType];

  return (
    <>
      <p>
        Report:{" "}
        <select value={reportType} onChange={(e) => setReportType(e.target.value)}>
          {Object.entries(REPORTS).map(([id, report]) => (
            <option key={id} value={id}>
              {report.label}
            </option>
          ))}
        </select>{" "}
        Period:{" "}
        <select value={preset} onChange={(e) => setPreset(e.target.value)}>
          {WEEKLY_PRESETS.map((p) => (
            <option key={p.id} value={p.id}>
              {p.label}
            </option>
          ))}
        </select>
        {preset === "custom" && (
          <>
            {" "}
            <input
              type="date"
              value={customStart}
              max={customEnd || undefined}
              onChange={(e) => setCustomStart(e.target.value)}
            />{" "}
            &ndash;{" "}
            <input
              type="date"
              value={customEnd}
              min={customStart || undefined}
              onChange={(e) => setCustomEnd(e.target.value)}
            />
          </>
        )}
      </p>

      {windowIsValid ? (
        <Component athleteId={athleteId} start={range.start} end={range.end} />
      ) : (
        <p>Choose a start and an end date.</p>
      )}
    </>
  );
}
