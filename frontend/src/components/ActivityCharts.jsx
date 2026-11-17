import { getActivityDetails } from "../api/activities";
import { useFetch } from "../hooks/useFetch";
import { formatPaceValue } from "../utils/format";
import { movingAverage, speedToPace } from "../utils/series";
import SeriesChart from "./SeriesChart";

// True if at least one value is not null (so there is something to draw).
const hasValues = (rows, key) => rows.some((r) => r[key] !== null);

/**
 * Turns the API's COLUMNS ({time_s: [...], heart_rate: [...]}) into ROWS
 * ([{minutes, hr, ...}, ...]), which is the shape charts want.
 */
function buildRows(details, sport) {
  // Light smoothing. The stored series already has few points (about
  // 2000 per activity), so small windows are enough. Speed is noisier
  // than heart rate, hence the bigger window.
  const heartRate = movingAverage(details.heart_rate, 3);
  const speed = movingAverage(details.speed_ms, 5);
  const cadence = movingAverage(details.cadence, 3);
  const power = movingAverage(details.power, 3);
  const vertical_speed = movingAverage(details.vertical_speed, 10);

  return details.time_s.map((seconds, i) => ({
    minutes: seconds / 60,
    hr: heartRate[i],
    pace: sport === "running" ? speedToPace(speed[i]) : null,
    speedKmh: speed[i] === null ? null : speed[i] * 3.6, // m/s -> km/h
    altitude: details.altitude_m[i],
    cadence: cadence[i],
    power: power[i],
    vertical_speed: vertical_speed[i] === null ? null : vertical_speed[i]*3600., // m/s -> m/h
  }));
}

/**
 * Charts of one activity. It loads its own data (like the other
 * components) and shows only the charts that have data: a strength
 * session has no speed, an old watch has no power...
 *
 * GPS (latitude/longitude) is stored but not drawn: a map needs a map
 * library and an external tile server.
 */
export default function ActivityCharts({ activityId, sport }) {
  const { data, error, loading } = useFetch(
    () => getActivityDetails(activityId),
    [activityId]
  );

  if (error) return <p style={{ color: "red" }}>{error}</p>;
  if (loading) {
    return <p>Loading details... (if they were not downloaded yet, this can take a few seconds)</p>;
  }

  const rows = buildRows(data, sport);

  return (
    <>
      {hasValues(rows, "hr") && (
        <SeriesChart
          title="Heart rate"
          data={rows}
          dataKey="hr"
          label="Heart rate"
          color="#d9534f"
          format={(v) => `${Math.round(v)} bpm`}
          domain={["dataMin - 5", "dataMax + 5"]}
        />
      )}

      {/* Runners think in pace, everyone else in speed. */}
      {sport === "running" && hasValues(rows, "pace") && (
        <SeriesChart
          title="Pace"
          data={rows}
          dataKey="pace"
          label="Pace"
          color="#4a90d9"
          format={(v) => `${formatPaceValue(v)} /km`}
          reversed
          domain={["dataMin - 0.2", "dataMax + 0.2"]}
        />
      )}
      {sport !== "running" && hasValues(rows, "speedKmh") && (
        <SeriesChart
          title="Speed"
          data={rows}
          dataKey="speedKmh"
          label="Speed"
          color="#4a90d9"
          format={(v) => `${v.toFixed(1)} km/h`}
        />
      )}

      {hasValues(rows, "altitude") && (
        <SeriesChart
          title="Elevation"
          data={rows}
          dataKey="altitude"
          label="Elevation"
          color="#5cb85c"
          format={(v) => `${Math.round(v)} m`}
        />
      )}

      {hasValues(rows, "cadence") && (
        <SeriesChart
          title="Cadence"
          data={rows}
          dataKey="cadence"
          label="Cadence"
          color="#8e6bbf"
          // Check against Garmin Connect: for running, devices may record
          // per leg (half of the steps per minute you expect).
          format={(v) => `${Math.round(v)} ${sport === "running" ? "spm" : "rpm"}`}
        />
      )}

      {hasValues(rows, "power") && (
        <SeriesChart
          title="Power"
          data={rows}
          dataKey="power"
          label="Power"
          color="#e8a33d"
          format={(v) => `${Math.round(v)} W`}
        />
      )}

      {hasValues(rows, "vertical_speed") && (
        <SeriesChart
          title="Vertical speed"
          data={rows}
          dataKey="vertical_speed"
          label="Vertical speed"
          color="#3d81e8"
          format={(v) => `${Math.round(v)} m/h`}
          domain={["dataMin - 5", "dataMax + 5"]}
        />
      )}



      {!hasValues(rows, "hr") && !hasValues(rows, "speedKmh") && (
        <p style={{ color: "#888" }}>This activity has no recorded sensor data.</p>
      )}
    </>
  );
}