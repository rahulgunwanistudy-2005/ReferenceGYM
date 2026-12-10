import { describe, expect, it } from "vitest";
import fixtures from "@/data/p-values.json";
import { formatP, pValue, type Test } from "./stats";

describe("pValue", () => {
  it.each(fixtures)("matches the server for $test($df1, $df2) = $statistic", (f) => {
    const p = pValue(f.test as Test, Number(f.statistic), Number(f.df1), Number(f.df2));
    expect(Math.abs(p - f.p)).toBeLessThan(1e-6);
  });

  it("handles the edges", () => {
    expect(pValue("t", 0, 10)).toBeCloseTo(1);
    expect(pValue("chi2", 0, 3)).toBe(1);
    expect(pValue("r", 1, 10)).toBe(0);
  });
});

describe("formatP", () => {
  it("follows APA style", () => {
    expect(formatP(0.00004)).toBe("p < .001");
    expect(formatP(0.0512)).toBe("p = .051");
  });
});
