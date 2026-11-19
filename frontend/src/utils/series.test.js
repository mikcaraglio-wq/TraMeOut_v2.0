import { describe, expect, it } from "vitest";
import { movingAverage, speedToPace, withZoneColumns } from "./series";

describe("movingAverage", () => {
  it("averages each value with its neighbours", () => {
    expect(movingAverage([10, 20, 30], 3)).toEqual([15, 20, 25]);
  });

  it("keeps null where there was no reading", () => {
    expect(movingAverage([10, null, 30], 3)).toEqual([10, null, 30]);
  });

  it("ignores nulls when averaging the neighbours", () => {
    expect(movingAverage([10, null, 30, 50], 3)).toEqual([10, null, 40, 40]);
  });
});

describe("speedToPace", () => {
  it("converts m/s to minutes per km", () => {
    // 1000 m / 4 m/s = 250 s = 4.1666 min
    expect(speedToPace(4)).toBeCloseTo(4.1667, 3);
  });

  it("returns null when almost stopped or without reading", () => {
    expect(speedToPace(0.5)).toBeNull();
    expect(speedToPace(null)).toBeNull();
  });
});
describe("withZoneColumns", () => {
  const rows = [
    { v: 10, zone: 2 },
    { v: 11, zone: 2 },
    { v: 12, zone: 3 },
    { v: 13, zone: 3 },
  ];

  it("copies each value into the column of its zone", () => {
    const out = withZoneColumns(rows, "v");
    expect(out.map((r) => r.zone2)).toEqual([10, 11, 12, null]);
    expect(out.map((r) => r.zone3)).toEqual([null, null, 12, 13]);
    expect(out[0].zone5).toBeNull();
  });

  it("keeps the original fields", () => {
    expect(withZoneColumns(rows, "v")[0]).toMatchObject({ v: 10, zone: 2 });
  });

  it("leaves a gap where the value or the zone is missing", () => {
    const gaps = [
      { v: 10, zone: 2 },
      { v: null, zone: 2 },
      { v: 12, zone: null },
    ];
    const out = withZoneColumns(gaps, "v");
    expect(out.map((r) => r.zone2)).toEqual([10, null, null]);
  });
});
