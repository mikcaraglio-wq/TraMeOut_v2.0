import { describe, expect, it } from "vitest";
import { flattenSummary, formatSummaryValue } from "./summary";

describe("flattenSummary", () => {
  it("joins nested keys with dots", () => {
    expect(flattenSummary({ a: 1, b: { c: 2, d: { e: 3 } } })).toEqual([
      ["a", 1],
      ["b.c", 2],
      ["b.d.e", 3],
    ]);
  });

  it("keeps arrays and nulls as values", () => {
    expect(flattenSummary({ list: [1, 2], nothing: null })).toEqual([
      ["list", [1, 2]],
      ["nothing", null],
    ]);
  });
});

describe("formatSummaryValue", () => {
  it("shows a dash for missing values", () => {
    expect(formatSummaryValue("x", null)).toBe("-");
  });

  it("shows booleans as yes/no", () => {
    expect(formatSummaryValue("x", true)).toBe("yes");
  });

  it("formats durations, distances and speeds", () => {
    expect(formatSummaryValue("duration", 4980)).toBe("1h 23m (4980 s)");
    expect(formatSummaryValue("distance", 10450)).toBe("10.45 km");
    expect(formatSummaryValue("averageSpeed", 3)).toBe("10.8 km/h");
  });

  it("rounds other numbers to two decimals", () => {
    expect(formatSummaryValue("anything", 1.23456)).toBe("1.23");
  });

  it("shows arrays as JSON", () => {
    expect(formatSummaryValue("x", [1, 2])).toBe("[1,2]");
  });
});