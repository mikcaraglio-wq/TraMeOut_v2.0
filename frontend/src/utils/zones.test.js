import { describe, expect, it } from "vitest";
import {
  getZoneLimits,
  timeInZones,
  zoneOfHr,
  zoneRangeLabel,
} from "./zones";

// Upper limits of zones 0 to 5, like a runner with aerobic 150,
// anaerobic 170 and max 190 (the "run" profile of the backend).
const LIMITS = [120, 140, 150, 170, 177, 190];

describe("getZoneLimits", () => {
  it("collects the six limits in order, z0 first", () => {
    const activity = {
      z0_threshold_hr: 120,
      z1_threshold_hr: 140,
      z2_threshold_hr: 150,
      z3_threshold_hr: 170,
      z4_threshold_hr: 177,
      z5_threshold_hr: 190,
    };
    expect(getZoneLimits(activity)).toEqual(LIMITS);
  });

  it("returns null when any limit is missing", () => {
    const activity = {
      z0_threshold_hr: null,
      z1_threshold_hr: null,
      z2_threshold_hr: null,
      z3_threshold_hr: null,
      z4_threshold_hr: null,
      z5_threshold_hr: null,
    };
    expect(getZoneLimits(activity)).toBeNull();
  });
});

describe("zoneOfHr", () => {
  it("finds the band of a heart rate", () => {
    expect(zoneOfHr(100, LIMITS)).toBe(0);
    expect(zoneOfHr(130, LIMITS)).toBe(1);
    expect(zoneOfHr(145, LIMITS)).toBe(2);
    expect(zoneOfHr(160, LIMITS)).toBe(3);
    expect(zoneOfHr(175, LIMITS)).toBe(4);
    expect(zoneOfHr(185, LIMITS)).toBe(5);
  });

  it("gives the lower limit to the zone above", () => {
    expect(zoneOfHr(150, LIMITS)).toBe(3);
    expect(zoneOfHr(170, LIMITS)).toBe(4);
  });

  it("counts anything above max HR as zone 5", () => {
    expect(zoneOfHr(195, LIMITS)).toBe(5);
  });

  it("returns null without a reading or without limits", () => {
    expect(zoneOfHr(null, LIMITS)).toBeNull();
    expect(zoneOfHr(150, null)).toBeNull();
  });
});

describe("zoneRangeLabel", () => {
  it("describes the bpm range of each zone", () => {
    expect(zoneRangeLabel(0, LIMITS)).toBe("< 120");
    expect(zoneRangeLabel(3, LIMITS)).toBe("150–170");
    expect(zoneRangeLabel(5, LIMITS)).toBe("177–190");
  });
});

describe("timeInZones", () => {
  it("adds up the time each sample owns, until the next one", () => {
    const time = [0, 10, 20, 30, 40];
    const hr = [100, 100, 160, 160, 160]; // z0, z0, z3, z3, (last sample owns nothing)
    expect(timeInZones(time, hr, LIMITS)).toEqual([20, 0, 0, 20, 0, 0]);
  });

  it("handles irregular spacing", () => {
    const time = [0, 2, 10];
    const hr = [130, 185, 185];
    // 2 s owned by the first sample (zone 1), 8 s by the second (zone 5)
    expect(timeInZones(time, hr, LIMITS)).toEqual([0, 2, 0, 0, 0, 8]);
  });

  it("skips samples without heart rate", () => {
    const time = [0, 10, 20, 30];
    const hr = [160, null, 160, 160];
    expect(timeInZones(time, hr, LIMITS)).toEqual([0, 0, 0, 20, 0, 0]);
  });

  it("does not count a pause as time in a zone", () => {
    // 1 s sampling, then the watch is paused for 10 minutes.
    const time = [0, 1, 2, 3, 603, 604, 605];
    const hr = [160, 160, 160, 160, 160, 160, 160];
    const seconds = timeInZones(time, hr, LIMITS);
    expect(seconds[3]).toBe(5); // 3 + 1 + 1, not 605
  });

  it("returns null when there is nothing to count", () => {
    expect(timeInZones([0, 10], [null, null], LIMITS)).toBeNull();
    expect(timeInZones([0, 10], [150, 150], null)).toBeNull();
    expect(timeInZones([0], [150], LIMITS)).toBeNull();
  });
});