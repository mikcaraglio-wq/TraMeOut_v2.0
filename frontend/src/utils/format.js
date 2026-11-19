// Functions that turn raw data (seconds, meters, ISO dates) into text
// meant for humans. Pure functions: same input, same output, no React.
// The database stores raw units; formatting happens only at the last moment.

/** 4980 -> "1h 23m",  1500 -> "25 min" */
export function formatDuration(seconds) {
  const hours = Math.floor(seconds / 3600);
  // % is the remainder: seconds left after removing the full hours.
  const minutes = Math.floor((seconds % 3600) / 60);

  if (hours === 0) return `${minutes} min`;
  // padStart(2, "0") turns 5 into "05", so we get "1h 05m" and not "1h 5m".
  return `${hours}h ${String(minutes).padStart(2, "0")}m`;
}

/** 10450 -> "10.5 km",  null -> "-" */
export function formatDistance(meters) {
  // Not every activity has a distance (e.g. strength training).
  if (meters === null) return "-";
  return `${(meters / 1000).toFixed(1)} km`;
}

export function formatElevationGain(meters) {
  // Not every activity has a distance (e.g. strength training).
  if (meters === null) return "-";
  return `${(meters).toFixed(0)} m`;
}

/** "2025-03-14T07:30:00" -> "14 Mar 2025, 07:30" (depends on browser language) */
export function formatDateTime(isoString) {
  // The backend sends the time without timezone, and JavaScript reads it
  // as local time, which is exactly what we want here.
  return new Date(isoString).toLocaleString(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

/** "running" -> "Running" */
export function capitalize(text) {
  return text.charAt(0).toUpperCase() + text.slice(1);
}

/**
 * Average pace of a run, in minutes per km.
 * 1800 s over 6000 m -> "5:00 /km".   No distance -> "-".
 * Pace is the INVERSE of speed: how long one km takes.
 */
export function formatPace(durationSeconds, distanceMeters) {
  if (!distanceMeters) return "-"; // covers null and 0 (avoids dividing by zero)

  const secondsPerKm = durationSeconds / (distanceMeters / 1000);
  let minutes = Math.floor(secondsPerKm / 60);
  let seconds = Math.round(secondsPerKm % 60);

  // Rounding can give 60 seconds (e.g. 4:59.7 -> 4:60): carry it over.
  if (seconds === 60) {
    minutes += 1;
    seconds = 0;
  }
  return `${minutes}:${String(seconds).padStart(2, "0")} /km`;
}

/** 5.05 (minutes per km as a decimal number) -> "5:03" */
export function formatPaceValue(minutesPerKm) {
  let minutes = Math.floor(minutesPerKm);
  let seconds = Math.round((minutesPerKm - minutes) * 60);
  if (seconds === 60) {
    minutes += 1;
    seconds = 0;
  }
  return `${minutes}:${String(seconds).padStart(2, "0")}`;
}
/** 125 -> "2:05",  3725 -> "1:02:05"  (exact times, for small amounts of time) */
export function formatClock(seconds) {
  const total = Math.round(seconds);
  const hours = Math.floor(total / 3600);
  const minutes = Math.floor((total % 3600) / 60);
  const secs = String(total % 60).padStart(2, "0");

  if (hours === 0) return `${minutes}:${secs}`;
  return `${hours}:${String(minutes).padStart(2, "0")}:${secs}`;
}
