import { describe, expect, it } from "vitest";
import { originalText, segments } from "./edits";

describe("segments", () => {
  it("keeps every character and nests formatting with the span", () => {
    const leaf = { id: "a", text: "t(28) = 1.2, p = .01", marks: [[0, 1, "i"]] as [[number, number, "i"]] };
    const parts = segments(leaf, [8, 11]);
    expect(parts.map((p) => p.text).join("")).toBe(leaf.text);
    expect(parts[0]).toEqual({ text: "t", tags: ["i"], inside: false });
    expect(parts.find((p) => p.inside)?.text).toBe("1.2");
  });

  it("handles an empty leaf", () => {
    expect(segments({ id: "a", text: "" })).toEqual([]);
  });
});

describe("originalText", () => {
  it("recovers only what changed", () => {
    const before = "We saw 12.50 errors.";
    const after = "We saw 3 errors.";
    expect(originalText({ before, after, start: 7, end: 8 })).toBe("12.50");
  });
});
