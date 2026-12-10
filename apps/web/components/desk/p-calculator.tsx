"use client";

import { useState } from "react";
import { formatP, pValue, type Test } from "@/lib/stats";
import styles from "./desk.module.css";

const TESTS: Record<Test, { label: string; dfs: string[] }> = {
  t: { label: "t", dfs: ["Degrees of freedom"] },
  F: { label: "F", dfs: ["First df", "Second df"] },
  chi2: { label: "χ²", dfs: ["Degrees of freedom"] },
  r: { label: "r", dfs: ["Degrees of freedom"] },
  z: { label: "z", dfs: [] },
};

export function PCalculator() {
  const [test, setTest] = useState<Test>("F");
  const [values, setValues] = useState<Record<string, string>>({});
  const { dfs } = TESTS[test];
  const fields = ["Statistic", ...dfs];
  const numbers = fields.map((f) => Number(values[f] || NaN));
  const valid = numbers.every(Number.isFinite) && numbers.slice(1).every((n) => n > 0);
  const result = valid ? formatP(pValue(test, numbers[0], numbers[1], numbers[2])) : null;

  return (
    <details className={styles.tool}>
      <summary>Recompute a p-value</summary>
      <div className={styles.calculator}>
        <label>
          Test
          <select value={test} onChange={(e) => setTest(e.target.value as Test)}>
            {Object.entries(TESTS).map(([key, t]) => (
              <option key={key} value={key}>
                {t.label}
              </option>
            ))}
          </select>
        </label>
        {fields.map((f) => (
          <label key={f}>
            {f}
            <input
              inputMode="decimal"
              value={values[f] ?? ""}
              onChange={(e) => setValues((v) => ({ ...v, [f]: e.target.value }))}
            />
          </label>
        ))}
        <output aria-live="polite">{result ? `${result} (two-tailed)` : "Fill in the numbers."}</output>
      </div>
    </details>
  );
}
