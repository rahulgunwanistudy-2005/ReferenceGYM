/** Two-tailed p-values in the browser. Checked against the server's values in stats.test.ts. */

export type Test = "t" | "F" | "chi2" | "r" | "z";

const LANCZOS = [
  676.5203681218851, -1259.1392167224028, 771.32342877765313, -176.61502916214059,
  12.507343278686905, -0.13857109526572012, 9.9843695780195716e-6, 1.5056327351493116e-7,
];

function logGamma(x: number): number {
  if (x < 0.5) return Math.log(Math.PI / Math.sin(Math.PI * x)) - logGamma(1 - x);
  const z = x - 1;
  const base = z + LANCZOS.length - 0.5;
  const sum = LANCZOS.reduce((acc, c, i) => acc + c / (z + i + 1), 0.99999999999980993);
  return 0.5 * Math.log(2 * Math.PI) + (z + 0.5) * Math.log(base) - base + Math.log(sum);
}

/** Continued fraction by the modified Lentz method. */
function lentz(term: (i: number) => [a: number, b: number], first: number): number {
  const tiny = 1e-300;
  let f = first || tiny;
  let c = f;
  let d = 0;
  for (let i = 1; i < 500; i++) {
    const [a, b] = term(i);
    d = 1 / (b + a * d || tiny);
    c = b + a / c || tiny;
    const step = c * d;
    f *= step;
    if (Math.abs(step - 1) < 1e-14) break;
  }
  return f;
}

/** Regularised incomplete beta function I_x(a, b). */
function incompleteBeta(x: number, a: number, b: number): number {
  if (x <= 0) return 0;
  if (x >= 1) return 1;
  if (x > (a + 1) / (a + b + 2)) return 1 - incompleteBeta(1 - x, b, a);
  const front = Math.exp(
    logGamma(a + b) - logGamma(a) - logGamma(b) + a * Math.log(x) + b * Math.log1p(-x),
  );
  const fraction = lentz((i) => {
    const m = Math.floor(i / 2);
    const top =
      i % 2 === 0
        ? (m * (b - m) * x) / ((a + 2 * m - 1) * (a + 2 * m))
        : -((a + m) * (a + b + m) * x) / ((a + 2 * m) * (a + 2 * m + 1));
    return [top, 1];
  }, 1);
  return front / (a * fraction);
}

/** Regularised upper incomplete gamma function Q(a, x). */
function upperGamma(a: number, x: number): number {
  if (x <= 0) return 1;
  const front = Math.exp(a * Math.log(x) - x - logGamma(a));
  if (x < a + 1) {
    let term = 1 / a;
    let sum = term;
    for (let n = 1; n < 1000 && term > sum * 1e-15; n++) {
      term *= x / (a + n);
      sum += term;
    }
    return 1 - front * sum;
  }
  return front / lentz((i) => [-i * (i - a), x + 2 * i + 1 - a], x + 1 - a);
}

export function pValue(test: Test, statistic: number, df1 = 0, df2 = 0): number {
  const s = Math.abs(statistic);
  switch (test) {
    case "t":
      return incompleteBeta(df1 / (df1 + s * s), df1 / 2, 0.5);
    case "F":
      return incompleteBeta(df2 / (df2 + df1 * s), df2 / 2, df1 / 2);
    case "chi2":
      return upperGamma(df1 / 2, s / 2);
    case "r":
      return s >= 1 ? 0 : pValue("t", s * Math.sqrt(df1 / (1 - s * s)), df1);
    case "z":
      return upperGamma(0.5, (s * s) / 2);
  }
}

export function formatP(p: number): string {
  return p < 0.001 ? "p < .001" : `p = ${p.toFixed(3).replace(/^0/, "")}`;
}
