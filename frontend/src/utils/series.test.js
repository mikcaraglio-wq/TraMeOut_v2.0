import { describe, expect, it } from "vitest";
import { movingAverage, speedToPace } from "./series";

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