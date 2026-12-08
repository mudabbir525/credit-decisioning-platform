import { describe, expect, it } from "vitest";
import { psiStatus, scoreFraction, toPayload, percent } from "./lib.js";

describe("toPayload", () => {
  it("turns utilisation from a percentage into a fraction", () => {
    const p = toPayload({ currency: "GBP", credit_utilisation: "25", annual_income: "30000", home_ownership: "rent" });
    expect(p.credit_utilisation).toBeCloseTo(0.25);
    expect(p.annual_income).toBe(30000);
  });
  it("sends blanks as null so optional answers use the missing band", () => {
    const p = toPayload({ currency: "GBP", credit_utilisation: "", employment_years: "" });
    expect(p.credit_utilisation).toBeNull();
    expect(p.employment_years).toBeNull();
  });
});

describe("scoreFraction", () => {
  it("stays between 0 and 1", () => {
    expect(scoreFraction(100)).toBe(0);
    expect(scoreFraction(900)).toBe(1);
    expect(scoreFraction(560)).toBeCloseTo(0.5);
  });
});

describe("psiStatus", () => {
  it("uses the 0.10 and 0.25 thresholds", () => {
    expect(psiStatus(0.05)).toBe("stable");
    expect(psiStatus(0.1)).toBe("watch");
    expect(psiStatus(0.25)).toBe("alert");
  });
});

describe("percent", () => {
  it("formats a fraction", () => expect(percent(0.0325)).toBe("3.3%"));
});
