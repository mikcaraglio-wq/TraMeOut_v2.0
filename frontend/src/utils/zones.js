// Heart-rate zones. Pure functions, no React.
//
// An activity stores the UPPER limit of each zone (see the backend,
// services/thresholds.py):
//
//   z0_threshold_hr, z1_threshold_hr ... z5_threshold_hr
//
// where z5 is the athlete's max HR. So zone k is the band that starts at
// the limit of zone k-1 and ends at the limit of zone k, and zone 0 is
// everything below z0_threshold_hr:
//
//   Z5  purple      z4 limit  ->  max HR (and above)
//   Z4  red         z3 limit  ->  z4 limit      (z3 limit = anaerobic threshold)
//   Z3  orange      z2 limit  ->  z3 limit      (z2 limit = aerobic threshold)
//   Z2  dark green  z1 limit  ->  z2 limit
//   Z1  light green z0 limit  ->  z1 limit
//   Z0  light grey  below z0 limit

export const ZONES = [
  { id: 0, label: "Z0", color: "#ced4da" }, // light grey
  { id: 1, label: "Z1", color: "#8ce99a" }, // light green
  { id: 2, label: "Z2", color: "#2b8a3e" }, // dark green
  { id: 3, label: "Z3", color: "#fd7e14" }, // orange
  { id: 4, label: "Z4", color: "#e03131" }, // red
  { id: 5, label: "Z5", color: "#9c36b5" }, // purple
];

/**
 * The six upper limits of an activity, as an array [z0, z1, z2, z3, z4, z5]
 * (so limits[k] is the upper limit of zone k), or null when the activity
 * has no zones. The backend leaves them all null when the athlete's max /
 * aerobic / anaerobic HR were not set at import time.
 */
export function getZoneLimits(activity) {
  const limits = [
    activity.z0_threshold_hr,
    activity.z1_threshold_hr,
    activity.z2_threshold_hr,
    activity.z3_threshold_hr,
    activity.z4_threshold_hr,
    activity.z5_threshold_hr,
  ];
  // `== null` is true for both null and undefined.
  if (limits.some((limit) => limit == null)) return null;
  return limits;
}

/**
 * Zone (0 to 5) of a heart rate, or null if there is no reading or no zones.
 * The lower limit of a zone belongs to that zone, and anything above the
 * max HR still counts as zone 5.
 */
export function zoneOfHr(hr, limits) {
  if (hr == null || !limits) return null;
  for (let zone = 0; zone < 5; zone++) {
    if (hr < limits[zone]) return zone;
  }
  return 5;
}

/** Text for the bpm range of a zone: 0 -> "< 120",  3 -> "150–172" */
export function zoneRangeLabel(zone, limits) {
  if (zone === 0) return `< ${limits[0]}`;
  return `${limits[zone - 1]}–${limits[zone]}`;
}

/**
 * Seconds spent in each zone: an array of 6 numbers [z0 ... z5], or null if
 * there is nothing to count (no zones, or no heart rate).
 *
 * Each sample "owns" the time until the NEXT sample, so irregular spacing
 * is handled correctly. A much longer interval than usual means the watch
 * was paused (no samples were recorded), and that time is not counted:
 * the heart rate before the pause says nothing about what happened during it.
 */
export function timeInZones(timeS, heartRate, limits) {
  if (!limits || timeS.length < 2) return null;

  const intervals = [];
  for (let i = 1; i < timeS.length; i++) intervals.push(timeS[i] - timeS[i - 1]);

  // The median is the "typical" spacing between samples.
  const sorted = [...intervals].sort((a, b) => a - b);
  const median = sorted[Math.floor(sorted.length / 2)];
  const maxInterval = Math.max(10, 5 * median);

  const seconds = [0, 0, 0, 0, 0, 0];
  intervals.forEach((interval, i) => {
    const zone = zoneOfHr(heartRate[i], limits);
    if (zone === null || interval < 0 || interval > maxInterval) return;
    seconds[zone] += interval;
  });

  const total = seconds.reduce((sum, s) => sum + s, 0);
  return total > 0 ? seconds : null;
}