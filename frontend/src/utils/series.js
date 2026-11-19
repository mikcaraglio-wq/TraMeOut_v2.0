// Functions that prepare time series for charts. Pure functions, no React.

import { ZONES } from "./zones";

/**
 * Moving average: each value is replaced by the average of itself and its
 * neighbours. Raw speed jumps around a lot; smoothing makes a readable
 * curve. A bigger `windowSize` means a smoother (but less detailed) curve.
 *
 * null means "no reading". Nulls are ignored in the average, and a null
 * position stays null (we don't invent data where there was none).
 *
 *   movingAverage([10, 20, 30], 3)  ->  [15, 20, 25]
 */
export function movingAverage(values, windowSize) {
  const half = Math.floor(windowSize / 2);
  return values.map((value, i) => {
    if (value === null) return null;
    // slice(from, to) takes the neighbours; `to` is excluded, hence + 1.
    const neighbours = values
      .slice(Math.max(0, i - half), i + half + 1)
      .filter((v) => v !== null);
    const sum = neighbours.reduce((total, v) => total + v, 0);
    return sum / neighbours.length;
  });
}

/**
 * Speed in m/s -> pace in minutes per km (a decimal number).
 * Below 1 m/s (3.6 km/h) the athlete is standing still or walking, and
 * the pace would be huge and squash the whole chart: we return null.
 */
export function speedToPace(speedMs) {
  if (speedMs === null || speedMs < 1) return null;
  return 1000 / speedMs / 60;
}
/** Name of the column that holds the values of one zone (see below). */
export const zoneKey = (zone) => `zone${zone}`;

/**
 * Adds one column per heart-rate zone (zone0 ... zone5) to every row, so
 * that the area under a curve can be painted with ONE color per zone.
 *
 * `row[dataKey]` is the value being drawn and `row.zone` is the HR zone of
 * that instant (or null). Column `zoneK` copies the value where the zone is
 * K and is null elsewhere, so each zone gets its own area.
 *
 * The stretch between two samples takes the color of the FIRST one. That
 * is why a zone's column also keeps the value of the sample right after its
 * last one: the area needs both ends of the stretch, and without this
 * there would be a small hole at every change of zone.
 */
export function withZoneColumns(rows, dataKey) {
  const isNumber = (v) => v !== null && v !== undefined;

  return rows.map((row, i) => {
    const previous = i > 0 ? rows[i - 1] : null;
    const value = row[dataKey];

    const columns = {};
    for (const { id } of ZONES) {
      // The sample is in this zone, or it closes a stretch that started
      // in this zone (and that stretch had a value at its start too).
      const inZone = row.zone === id;
      const closesStretch =
        previous !== null && previous.zone === id && isNumber(previous[dataKey]);
      columns[zoneKey(id)] = isNumber(value) && (inZone || closesStretch) ? value : null;
    }
    return { ...row, ...columns };
  });
}
