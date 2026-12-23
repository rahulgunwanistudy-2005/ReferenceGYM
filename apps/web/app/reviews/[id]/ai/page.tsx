"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useReview } from "@/components/review/review-context";
import styles from "@/components/review/review.module.css";
import { Verdict } from "@/components/review/verdict";
import { api } from "@/lib/api";
import type { Baseline, BaselineRun, Flaw, FlawGrade } from "@/lib/types";

const found = (g?: Pick<FlawGrade, "verdict" | "abstained">) => !!g && !g.abstained && g.verdict !== "missed";
const runName = (r: BaselineRun) => `${r.model}, ${r.prompt} prompt`;

function Comparison({ flaws, grades, runs }: { flaws: Flaw[]; grades: Map<string, FlawGrade>; runs: BaselineRun[] }) {
  const aiFound = (f: Flaw) => runs.some((r) => r.verdicts[f.id] && r.verdicts[f.id] !== "missed");
  // A verdict the grader left open is not a miss, so it can't count as one here.
  const aiMissed = (f: Flaw) => runs.every((r) => r.verdicts[f.id] === "missed");
  const onlyYou = flaws.filter((f) => found(grades.get(f.id)) && aiMissed(f));
  const onlyAi = flaws.filter((f) => !found(grades.get(f.id)) && aiFound(f));

  return (
    <>
      <p className="muted">
        Reviewed blind by {[...new Set(runs.map((r) => r.model))].join(" and ")}. Other models may find more or less: in
        the published test, the best single system caught 71 of 100 errors and the worst caught 30.
      </p>
      <section>
        <h2>What you caught that AI missed</h2>
        {onlyYou.length ? (
          <ul className={styles.plain}>
            {onlyYou.map((f) => (
              <li key={f.id}>
                <strong>{f.title}.</strong> {f.rationale}
              </li>
            ))}
          </ul>
        ) : (
          <p className="muted">Nothing we can be sure of this time.</p>
        )}
      </section>
      {onlyAi.length > 0 && (
        <section>
          <h2>What AI caught that you missed</h2>
          <ul className={styles.plain}>
            {onlyAi.map((f) => (
              <li key={f.id}>
                <strong>{f.title}.</strong> {f.coach}
              </li>
            ))}
          </ul>
        </section>
      )}
      <section>
        <h2>Every flaw, side by side</h2>
        <div className={styles.scroll} tabIndex={0} role="region" aria-label="Verdicts for you and each AI reviewer">
          <table className={styles.table}>
            <thead>
              <tr>
                <th scope="col">Flaw</th>
                <th scope="col">You</th>
                {runs.map((r) => (
                  <th scope="col" key={runName(r)}>
                    {runName(r)}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {flaws.map((f) => (
                <tr key={f.id} data-omission={f.omission || undefined}>
                  <th scope="row">
                    {f.title}
                    {f.omission && <span className="muted"> (something left out)</span>}
                  </th>
                  <td>{grades.get(f.id) && <Verdict grade={grades.get(f.id)!} />}</td>
                  {runs.map((r) => (
                    <td key={runName(r)}>
                      <Verdict grade={{ verdict: r.verdicts[f.id] ?? "missed", abstained: !(f.id in r.verdicts) }} />
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </>
  );
}

function omissionLine(total: number, caught: number): string {
  if (total === 1) return `This paper had one omission. You ${caught ? "caught it" : "missed it"}.`;
  const share = caught === total ? "all of them" : caught === 0 ? "none of them" : `${caught} of them`;
  return `This paper had ${total} omissions. You caught ${share}.`;
}

export default function YouAndAi() {
  const { card, flaws } = useReview().review;
  const [baseline, setBaseline] = useState<Baseline | "error" | null>(null);
  useEffect(() => {
    api.baseline(card.item_id).then(setBaseline, () => setBaseline("error"));
  }, [card.item_id]);

  const grades = new Map(card.grades.map((g) => [g.flaw_id, g]));
  const omissions = flaws.filter((f) => f.omission);
  const caughtOmissions = omissions.filter((f) => found(grades.get(f.id)));

  return (
    <div className={`page ${styles.card}`}>
      <section className={styles.lede}>
        <h1>You and the AI reviewers</h1>
        <p>
          In a published test with 100 planted errors, every error that no AI reviewer caught was an omission:
          something the paper should have said and didn’t (
          <a href="https://arxiv.org/abs/2611.12820">Litvak, arXiv 2611.12820</a>). That is the skill this gym
          trains hardest.
        </p>
        {omissions.length > 0 && <p>{omissionLine(omissions.length, caughtOmissions.length)}</p>}
      </section>

      {baseline === null && <p className="muted">Loading the AI reviewers’ results.</p>}
      {baseline === "error" && <p className="error">The AI results didn’t load. Refresh to try again.</p>}
      {baseline !== null && baseline !== "error" && baseline.status === "not_run" && (
        <section className="prose">
          <h2>AI reviewers haven’t read this paper yet</h2>
          <p>
            We only show AI results we have actually run and saved, graded by the same grader as you. This paper’s run
            hasn’t been done, so there is nothing to compare against. We won’t guess.
          </p>
          <p>
            <Link href="/proof">See which models have been run and how they did</Link>
          </p>
        </section>
      )}
      {baseline !== null && baseline !== "error" && baseline.status === "ready" && (
        <Comparison flaws={flaws} grades={grades} runs={baseline.runs} />
      )}
    </div>
  );
}
