import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { calculateAge } from "./dates";

describe("calculateAge", () => {
  // The result depends on TODAY, so we freeze the clock: a test that
  // changes with the date would start failing for no reason.
  beforeEach(() => {
    vi.useFakeTimers();
    vi.setSystemTime(new Date(2026, 5, 15)); // 15 June 2026 (months start at 0)
  });
  afterEach(() => vi.useRealTimers());

  it("counts the birthday if it is today", () => {
    expect(calculateAge("1990-06-15")).toBe(36);
  });

  it("does not count the birthday if it is tomorrow", () => {
    expect(calculateAge("1990-06-16")).toBe(35);
  });

  it("counts the birthday if it was yesterday", () => {
    expect(calculateAge("1990-06-14")).toBe(36);
  });
});