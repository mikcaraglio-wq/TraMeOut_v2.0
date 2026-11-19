import { describe, expect, it } from "vitest";
import { gpsPoints } from "./gps";

describe("gpsPoints", () => {
  it("pairs latitude and longitude", () => {
    const details = { latitude: [47.1, 47.2], longitude: [11.1, 11.2] };
    expect(gpsPoints(details)).toEqual([
      [47.1, 11.1],
      [47.2, 11.2],
    ]);
  });

  it("drops samples without a position", () => {
    const details = { latitude: [47.1, null, 47.3], longitude: [11.1, 11.2, null] };
    expect(gpsPoints(details)).toEqual([[47.1, 11.1]]);
  });

  it("drops (0, 0) points written while the watch looks for satellites", () => {
    const details = { latitude: [0, 47.1], longitude: [0, 11.1] };
    expect(gpsPoints(details)).toEqual([[47.1, 11.1]]);
  });

  it("returns an empty array for an indoor activity", () => {
    const details = { latitude: [null, null], longitude: [null, null] };
    expect(gpsPoints(details)).toEqual([]);
    expect(gpsPoints(null)).toEqual([]);
  });
});
