import { formatPaceValue } from "../utils/format";
import { movingAverage, speedToPace } from "../utils/series";
import { ZONES, zoneOfHr } from "../utils/zones";
import SeriesChart from "./SeriesChart";

// A real reading: not missing, and a number.
const isReading = (v) => v !== null && v !== undefined && !Number.isNaN(v);

/**
 * True if the column has something worth drawing: at least one reading
 * that is not 0. A sensor that is absent can come through as nulls OR as
 * a series of zeros (e.g. cadence without a footpod), and in both cases
 * the chart would be an empty flat line, so it is not shown.
 */
const hasValues = (rows, key) => rows.some((r) => isReading(r[key]) && r[key] !== 0);

/**
 * Turns the API's COLUMNS ({time_s: [...], heart_rate: [...]}) into ROWS
 * ([{minutes, hr, ...}, ...]), which is the shape charts want.
 */
function buildRows(details, sport, limits) {
  // Light smoothing. The stored series already has few points (about
  // 2000 per activity), so small windows are enough. Speed is noisier
  // than heart rate, hence the bigger window.
  const heartRate = movingAverage(details.heart_rate, 3);
  const speed = movingAverage(details.speed_ms, 5);
  const cadence = movingAverage(details.cadence, 3);
  const power = movingAverage(details.power, 3);
  const vertical_speed = movingAverage(details.vertical_speed, 10);
  const respiration_rate = movingAverage(details.respiration_rate, 3);

  return details.time_s.map((seconds, i) => ({
    minutes: seconds / 60,
    hr: heartRate[i],
    // Heart-rate zone (0-5) at this instant, or null. It colors the areas.
    zone: zoneOfHr(heartRate[i], limits),
    pace: sport === "running" ? speedToPace(speed[i]) : null,
    speedKmh: speed[i] === null ? null : speed[i] * 3.6, // m/s -> km/h
    altitude: details.altitude_m[i],
    // Devices record running cadence per leg: x2 gives steps per minute.
    // A missing value must stay null (null * 2 would be 0).
    cadence: cadence[i] === null ? null : cadence[i] * 2,
    power: power[i],
    vertical_speed: vertical_speed[i] === null ? null : vertical_speed[i]*3600., // m/s -> m/h
    respiration_rate: respiration_rate[i],
  }));
}

/**
 * The three horizontal lines of the heart-rate chart, from the activity's
 * own zone limits (the values at the time of the activity, adjusted to
 * its sport): max HR is the top of zone 5, the anaerobic threshold is the
 * top of zone 3, the aerobic threshold the top of zone 2.
 * Colors match the zones: purple (Z5), red (Z4), orange (Z3).
 */
function heartRateLines(limits) {
  if (!limits) return [];
  return [
    { y: limits[5], color: ZONES[5].color, label: `Max HR ${limits[5]}` },
    { y: limits[3], color: ZONES[4].color, label: `Anaerobic threshold ${limits[3]}` },
    { y: limits[2], color: ZONES[3].color, label: `Aerobic threshold ${limits[2]}` },
  ];
}

/**
 * Y range of the heart-rate chart. It must contain the three lines, even
 * when the athlete never got near them (an easy run stays far below max
 * HR): a line outside the range would simply not be drawn.
 */
function heartRateDomain(rows, lines) {
  if (lines.length === 0) return ["dataMin - 5", "dataMax + 5"];
  const values = rows
    .map((r) => r.hr)
    .filter(isReading)
    .concat(lines.map((line) => line.y));
  // A bit more room on top: the labels of the lines are written there.
  return [Math.floor(Math.min(...values) - 5), Math.ceil(Math.max(...values) + 10)];
}

// Mean of the non-null values of one column, or null if there are none.
// (Samples are almost evenly spaced in time, so a plain mean is a good
// approximation of the time-weighted one.)
function mean(rows, key) {
  const values = rows.map((r) => r[key]).filter(isReading);
  if (values.length === 0) return null;
  return values.reduce((sum, v) => sum + v, 0) / values.length;
}

// The black horizontal line with the average of a chart. Returned as a
// list (empty if there is no value) so it can be spread into referenceLines.
function averageLine(value, format) {
  if (value === null) return [];
  return [
    {
      y: value,
      color: "#000",
      solid: false,
      label: `Avg ${format(value)}`,
      position: "insideBottomLeft", // the other lines write above theirs
    },
  ];
}

/**
 * Y range of the vertical speed chart. It always contains 0, because the
 * zero line is drawn and the colored band starts there, even for a climb
 * where every value is positive.
 */
/**
 * Range of the right axis of the heart-rate chart, where the elevation is
 * drawn in the background. Rounded to tens of meters, with some room
 * above so the grey profile stays in the lower part of the chart, under
 * the heart-rate curve.
 */
function elevationBackgroundDomain(rows) {
  const values = rows.map((r) => r.altitude).filter(isReading);
  const low = Math.min(...values);
  const high = Math.max(...values);
  const span = Math.max(high - low, 20);
  return [Math.floor(low / 10) * 10, Math.ceil((high + span * 0.6) / 10) * 10];
}

function verticalSpeedDomain(rows) {
  const values = rows.map((r) => r.vertical_speed).filter(isReading);
  const low = Math.min(0, ...values);
  const high = Math.max(0, ...values);
  const margin = (high - low) * 0.05 || 1;
  return [Math.floor(low - margin), Math.ceil(high + margin)];
}

// Every column that can get its own chart.
const CHART_KEYS = [
  "hr",
  "pace",
  "speedKmh",
  "altitude",
  "vertical_speed",
  "cadence",
  "power",
  "respiration_rate",
];

/**
 * Charts of one activity. The data is loaded by the page (the same
 * download also feeds the map and the time-in-zones pie), so this
 * component only draws. It shows only the charts that have data: a
 * strength session has no speed, an old watch has no power...
 *
 * Props:
 *  - details: the time series, as sent by the API
 *  - sport:   to choose pace (running) or speed (the rest)
 *  - limits:  the six HR zone limits, or null if the activity has no zones
 */
export default function ActivityCharts({ details, sport, limits }) {
  const rows = buildRows(details, sport, limits);

  // Zones need heart-rate readings AND limits.
  const zoned = limits !== null && hasValues(rows, "hr");
  const hrLines = heartRateLines(limits);

  // One format per chart, shared by its axis, tooltip and average label.
  const formatHr = (v) => `${Math.round(v)} bpm`;
  const formatPace = (v) => `${formatPaceValue(v)} /km`;
  const formatSpeed = (v) => `${v.toFixed(1)} km/h`;
  const formatAltitude = (v) => `${Math.round(v)} m`;
  const formatCadence = (v) => `${Math.round(v)} ${sport === "running" ? "spm" : "rpm"}`;
  const formatVertSpeed = (v) => `${Math.round(v)} m/h`;
  const formatPower = (v) => `${Math.round(v)} W`;
  const formatRespRate = (v) => `${Math.round(v)} rpm`;

  // Average pace = the pace of the average speed (while moving). The mean
  // of the paces themselves would be too slow: 1/x is not linear.
  const movingSpeedKmh = mean(
    rows.filter((r) => r.pace !== null),
    "speedKmh"
  );
  const averagePace = movingSpeedKmh === null ? null : speedToPace(movingSpeedKmh / 3.6);

  return (
    <>
      {zoned && (
        <p style={{ margin: "0 0 16px", fontSize: 13, textAlign: "left" }}>
          Colored areas show the heart-rate zone:{" "}
          {ZONES.map((zone) => (
            <span key={zone.id} style={{ marginRight: 12, whiteSpace: "nowrap" }}>
              <span
                style={{
                  display: "inline-block",
                  width: 10,
                  height: 10,
                  marginRight: 4,
                  background: zone.color,
                }}
              />
              {zone.label}
            </span>
          ))}
        </p>
      )}
      {!zoned && hasValues(rows, "hr") && (
        <p style={{ margin: "0 0 16px", fontSize: 13, color: "#888" }}>
          No heart-rate zones for this activity: the athlete's max, aerobic and
          anaerobic heart rates were not set when it was imported.
        </p>
      )}

      {hasValues(rows, "hr") && (
        <SeriesChart
          title="Heart rate"
          data={rows}
          dataKey="hr"
          label="Heart rate"
          color="#d9534f"
          format={formatHr}
          // Zone colors under the curve, light so the elevation profile
          // behind them stays visible.
          colorZones={zoned}
          fillOpacity={0.3}
          background={
            hasValues(rows, "altitude")
              ? {
                  dataKey: "altitude",
                  label: "Elevation",
                  color: "#868e96",
                  format: formatAltitude,
                  domain: elevationBackgroundDomain(rows),
                }
              : null
          }
          domain={heartRateDomain(rows, hrLines)}
          referenceLines={[...hrLines, ...averageLine(mean(rows, "hr"), formatHr)]}
        />
      )}

      {/* Runners think in pace, everyone else in speed. */}
      {sport === "running" && hasValues(rows, "pace") && (
        <SeriesChart
          title="Pace"
          data={rows}
          dataKey="pace"
          colorZones={zoned}
          label="Pace"
          color="#4a90d9"
          format={formatPace}
          referenceLines={averageLine(averagePace, formatPace)}
          reversed
          domain={["dataMin - 0.2", "dataMax + 0.2"]}
        />
      )}
      {sport !== "running" && hasValues(rows, "speedKmh") && (
        <SeriesChart
          title="Speed"
          data={rows}
          dataKey="speedKmh"
          colorZones={zoned}
          label="Speed"
          color="#4a90d9"
          format={formatSpeed}
          referenceLines={averageLine(mean(rows, "speedKmh"), formatSpeed)}
        />
      )}

      {hasValues(rows, "altitude") && (
        <SeriesChart
          title="Elevation"
          data={rows}
          dataKey="altitude"
          colorZones={zoned}
          label="Elevation"
          color="#5cb85c"
          format={formatAltitude}
          referenceLines={averageLine(mean(rows, "altitude"), formatAltitude)}
        />
      )}

      {hasValues(rows, "vertical_speed") && (
        <SeriesChart
          title="Vertical speed"
          data={rows}
          dataKey="vertical_speed"
          colorZones={zoned}
          label="Vertical speed"
          color="#3d81e8"
          format={formatVertSpeed}
          domain={verticalSpeedDomain(rows)}
          // Zero line, and the colors fill the band between it and the curve.
          referenceLines={[{ y: 0, color: "#868e96", solid: true }]}
          baseline={0}
        />
      )}

      {hasValues(rows, "cadence") && (
        <SeriesChart
          title="Cadence"
          data={rows}
          dataKey="cadence"
          colorZones={zoned}
          label="Cadence"
          color="#8e6bbf"
          // Check against Garmin Connect: for running, devices may record
          // per leg (half of the steps per minute you expect).
          format={formatCadence}
          referenceLines={averageLine(mean(rows, "cadence"), formatCadence)}
        />
      )}

      {hasValues(rows, "power") && (
        <SeriesChart
          title="Power"
          data={rows}
          dataKey="power"
          colorZones={zoned}
          label="Power"
          color="#e8a33d"
          format={formatPower}
          referenceLines={averageLine(mean(rows, "power"), formatPower)}
        />
      )}

      {hasValues(rows, "respiration_rate") && (
        <SeriesChart
          title="Respiration Rate"
          data={rows}
          dataKey="respiration_rate"
          colorZones={zoned}
          label="Respiration Rate"
          color="#b52dc1"
          format={formatRespRate}
          referenceLines={averageLine(mean(rows, "respiration_rate"), formatRespRate)}
        />
      )}



      {CHART_KEYS.every((key) => !hasValues(rows, key)) && (
        <p style={{ color: "#6c757d" }}>This activity has no recorded sensor data.</p>
      )}
    </>
  );
}