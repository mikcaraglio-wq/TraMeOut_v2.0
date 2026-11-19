// Functions that prepare the GPS trace for the map. Pure functions, no React.

/**
 * The GPS points of an activity as [[lat, lon], ...], the format Leaflet
 * wants. Samples without a position are dropped, and so are (0, 0) points:
 * some devices write 0/0 while they are still looking for satellites, and
 * that would draw a line to the middle of the Atlantic Ocean.
 *
 * An empty array means "no GPS" (indoor activity, strength session...).
 */
export function gpsPoints(details) {
  const points = [];
  if (!details || !details.latitude || !details.longitude) return points;

  details.latitude.forEach((lat, i) => {
    const lon = details.longitude[i];
    if (!Number.isFinite(lat) || !Number.isFinite(lon)) return;
    if (lat === 0 && lon === 0) return;
    if (Math.abs(lat) > 90 || Math.abs(lon) > 180) return;
    points.push([lat, lon]);
  });
  return points;
}
