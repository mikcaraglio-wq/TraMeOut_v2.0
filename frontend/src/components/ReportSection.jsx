import { useState } from "react";
import {
  presetWindow,
  WEEKLY_PRESETS,
  MONTHLY_PRESETS,
  QUADRIMESTERLY_PRESETS,
  YEARLY_PRESETS,
} from "../utils/report";
import WeeklyReport from "./WeeklyReport";
import MonthlyReport from "./MonthlyReport";
import QuadrimesterlyReport from "./QuadrimesterlyReport";
import YearlyReport from "./YearlyReport";
 
// The available reports, each with its own preset windows and default one.
const REPORTS = {
  weekly: {
    label: "Weekly report",
    Component: WeeklyReport,
    presets: WEEKLY_PRESETS,
    defaultPreset: "4m",
  },
  monthly: {
    label: "Monthly report",
    Component: MonthlyReport,
    presets: MONTHLY_PRESETS,
    defaultPreset: "18m",
  },
  quadrimesterly: {
    label: "Quadrimesterly report",
    Component: QuadrimesterlyReport,
    presets: QUADRIMESTERLY_PRESETS,
    defaultPreset: "48m", // 12 quadrimesters
  },
  yearly: {
    label: "Yearly report",
    Component: YearlyReport,
    presets: YEARLY_PRESETS,
    defaultPreset: "4y",
  },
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
  const [preset, setPreset] = useState(REPORTS.weekly.defaultPreset);
  // Only used when preset === "custom".
  const [customStart, setCustomStart] = useState("");
  const [customEnd, setCustomEnd] = useState("");
 
  const range =
    preset === "custom"
      ? { start: customStart, end: customEnd }
      : presetWindow(preset);
  const windowIsValid =
    range.start !== "" && range.end !== "" && range.start <= range.end;
 
  const { Component, presets } = REPORTS[reportType];
 
  // Changing the report type switches to that report's own default window
  // (the previous preset may not even exist for the new type).
  function handleReportTypeChange(newType) {
    setReportType(newType);
    setPreset(REPORTS[newType].defaultPreset);
  }
 
  return (
    <>
      <p>
        Report:{" "}
        <select value={reportType} onChange={(e) => handleReportTypeChange(e.target.value)}>
          {Object.entries(REPORTS).map(([id, report]) => (
            <option key={id} value={id}>
              {report.label}
            </option>
          ))}
        </select>{" "}
        Period:{" "}
        <select value={preset} onChange={(e) => setPreset(e.target.value)}>
          {presets.map((p) => (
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