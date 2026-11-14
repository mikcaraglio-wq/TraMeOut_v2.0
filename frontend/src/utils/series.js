// Functions that prepare time series for charts. Pure functions, no React.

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