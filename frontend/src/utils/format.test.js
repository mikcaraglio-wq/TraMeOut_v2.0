import { describe, expect, it } from "vitest";
import {
  formatDistance,
  formatDuration,
  formatPace,
  formatPaceValue,
} from "./format";

// describe() groups related tests; it() is one test.
describe("formatDuration", () => {
  it("shows only minutes under one hour", () => {
    expect(formatDuration(1500)).toBe("25 min");
  });

  it("shows hours and minutes", () => {
    expect(formatDuration(4980)).toBe("1h 23m");
  });

  it("pads the minutes with a zero", () => {
    expect(formatDuration(3900)).toBe("1h 05m");
  });
});

describe("formatDistance", () => {
  it("converts meters to km with one decimal", () => {
    expect(formatDistance(10500)).toBe("10.5 km");
  });

  it("shows a dash when there is no distance", () => {
    expect(formatDistance(null)).toBe("-");
  });
});

describe("formatPace", () => {
  it("computes minutes per km", () => {
    expect(formatPace(1800, 6000)).toBe("5:00 /km");
  });

  it("carries rounded-up seconds into the minutes", () => {
    // 299.7 s/km would print "4:60" without the carry.
    expect(formatPace(299.7, 1000)).toBe("5:00 /km");
  });

  it("shows a dash without distance", () => {
    expect(formatPace(1800, null)).toBe("-");
    expect(formatPace(1800, 0)).toBe("-");
  });
});

describe("formatPaceValue", () => {
  it("formats a decimal pace as minutes:seconds", () => {
    expect(formatPaceValue(5.05)).toBe("5:03");
  });

  it("carries 60 seconds into the minutes", () => {
    expect(formatPaceValue(4.999)).toBe("5:00");
  });
});