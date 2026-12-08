import { describe, expect, it } from "vitest";
import { classSlices, presetWindow, sumWeeks, zoneBars } from "./report";
 
describe("sumWeeks", () => {
  it("adds every field over the weeks and ignores the date", () => {
    const totals = sumWeeks([
      { period: "2025-03-03", total_time: 100, z1_time: 10 },
      { period: "2025-03-10", total_time: 50, z1_time: null },
    ]);
    expect(totals).toEqual({ total_time: 150, z1_time: 10 });
  });
});
 
describe("classSlices", () => {
  it("makes a slice per class with time, leaving out the empty ones", () => {
    const slices = classSlices({
      total_time: 300,
      total_time_running: 200,
      total_time_bc: 100,
      total_time_cycling: 0,
    });
    expect(slices.map((s) => [s.key, s.value])).toEqual([
      ["running", 200],
      ["bc", 100],
    ]);
  });
});
 
describe("zoneBars", () => {
  it("converts to hours and keeps the time without zone data", () => {
    const [bar] = zoneBars(
      [{ period: "2025-03-10", total_time: 7200, z2_time: 3600, z3_time: 1800 }],
      null
    );
    expect(bar.z2).toBe(1);
    expect(bar.z3).toBe(0.5);
    expect(bar.nohr).toBe(0.5);
  });
 
  it("reads the columns of a sport", () => {
    const [bar] = zoneBars(
      [{ week: "x", total_time_bc: 3600, z4_time_bc: 3600, z4_time: 9999 }],
      "bc"
    );
    expect(bar.z4).toBe(1);
    expect(bar.nohr).toBe(0);
  });
});
 
describe("presetWindow", () => {
  const today = new Date(2025, 4, 31); // 31 May 2025
  it("goes back by months and by weeks", () => {
    expect(presetWindow("4m", today)).toEqual({ start: "2025-01-31", end: "2025-05-31" });
    expect(presetWindow("8w", today)).toEqual({ start: "2025-04-05", end: "2025-05-31" });
    expect(presetWindow("3y", today)).toEqual({ start: "2022-05-31", end: "2025-05-31" });
  });
});