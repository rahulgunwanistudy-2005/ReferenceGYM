"use client";

import Link from "next/link";
import { useState } from "react";
import { useReview } from "@/components/review/review-context";
import styles from "@/components/review/review.module.css";
import { Verdict } from "@/components/review/verdict";
import { NextPaper } from "@/components/review/next-paper";
import { api, ApiError } from "@/lib/api";
import { CLASS_NAMES } from "@/lib/copy";
import type { FlawGrade, Verdict as V } from "@/lib/types";

const EXTRA_NAMES: Record<string, string> = {
  valid_extra: "A fair point beyond the planted flaws",
  incorrect: "A false alarm",
  style_only: "About wording, not substance",
  unassessed: "Not one of the planted flaws",
};

const METHOD: Record<FlawGrade["method"], string> = {
  matcher: "Decided by the matcher",
  judge: "Decided by the AI judge",
  human: "Settled by you",
  none: "No comment touched it",
};

function spent(seconds: number): string {
  const minutes = Math.round(seconds / 60);
  return minutes < 2 ? "You spent about a minute." : `You spent ${minutes} minutes.`;
}

const percent = (x: number) => `${Math.round(x * 100)}%`;

function summary(grades: FlawGrade[]): string {
  const count = (v: V) => grades.filter((g) => !g.abstained && g.verdict === v).length;
  const open = grades.filter((g) => g.abstained).length;
  const partial = count("partial");
  let sentence = `You caught ${count("caught")} of ${grades.length} planted flaws`;
  sentence += partial ? ` and partly caught ${partial}.` : ".";
  if (!open) return sentence;
  const verb = open === 1 ? "One needs a human look and is" : `${open} need a human look and are`;
  return `${sentence} ${verb} left out of the score.`;
}

function Override({ reviewId, flawId }: { reviewId: string; flawId: string }) {
  const { update } = useReview();
  const [error, setError] = useState<string | null>(null);
  const settle = async (verdict: V) => {
    try {
      update(await api.override(reviewId, flawId, verdict));
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "That didn’t save. Try again.");
    }
  };
  return (
    <div className={styles.override}>
      <p>The grader wasn’t sure. Look at the change on the red pen page, then settle it honestly.</p>
      <div>
        <button type="button" className="button" data-quiet onClick={() => settle("caught")}>
          I caught it
        </button>
        <button type="button" className="button" data-quiet onClick={() => settle("partial")}>
          I partly caught it
        </button>
        <button type="button" className="button" data-quiet onClick={() => settle("missed")}>
          I missed it
        </button>
      </div>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
    </div>
  );
}

function HowScored() {
  const { card } = useReview().review;
  const s = card.stats;
  const judged = s.judge_model
    ? `${s.sent_to_judge ?? 0} close calls went to ${s.judge_model}, which took ${s.llm_calls ?? 0} calls (${s.cached_calls ?? 0} from cache, US$${(s.cost_usd ?? 0).toFixed(4)}).`
    : "No AI judge was connected, so close calls were left for a person to settle.";
  return (
    <details className={styles.how}>
      <summary>How you were scored</summary>
      <p>{card.formula}</p>
      <p>
        A trained matcher read your comments first and decided every flaw it was sure about. {judged}{" "}
        <Link href="/proof">How accurate is the grader?</Link>
      </p>
    </details>
  );
}

export default function ScorecardPage() {
  const { card, flaws } = useReview().review;
  const grades = new Map(card.grades.map((g) => [g.flaw_id, g]));
  const comments = new Map(card.comments.map((c) => [c.id, c]));

  return (
    <div className={`page ${styles.card}`}>
      <section className={styles.top}>
        <p className={styles.score}>
          <span>{card.score}</span> out of 100
        </p>
        <div className={styles.headline}>
          <h1>{summary(card.grades)}</h1>
          <p className="muted">
            Recall {percent(card.recall)}, weighted by how serious each flaw is.
            {card.seconds_spent ? ` ${spent(card.seconds_spent)}` : ""}
          </p>
          <Link href={`/reviews/${card.review_id}/reveal`} className="button">
            Show me every change
          </Link>
        </div>
      </section>

      <section>
        <h2>Flaw by flaw</h2>
        <ol className={styles.flaws}>
          {flaws.map((f, i) => {
            const g = grades.get(f.id);
            if (!g) return null;
            const anchor = g.comment_id ? comments.get(g.comment_id)?.quote : "";
            return (
              <li key={f.id}>
                <Verdict grade={g} />
                <div>
                  <h3>
                    <span className={styles.number} aria-label={`Change ${i + 1}:`}>
                      {i + 1}
                    </span>
                    {f.title}
                  </h3>
                  {g.quote && g.verdict !== "missed" && (
                    <blockquote className={styles.yours}>
                      <p>{g.quote}</p>
                      {anchor && <footer>Your comment on “{anchor.length > 90 ? `${anchor.slice(0, 90)}…` : anchor}”</footer>}
                    </blockquote>
                  )}
                  <p>{g.reasoning}</p>
                  {!g.abstained && (
                    <p className={styles.method}>
                      {METHOD[g.method]}
                      {(g.method === "matcher" || g.method === "judge") && `, ${percent(g.confidence)} sure`}.
                    </p>
                  )}
                  {g.abstained && <Override reviewId={card.review_id} flawId={f.id} />}
                </div>
              </li>
            );
          })}
        </ol>
      </section>

      <section>
        <h2>By kind of flaw</h2>
        <dl className={styles.classes}>
          {card.by_class.map((c) => (
            <div key={c.flaw_class}>
              <dt>{CLASS_NAMES[c.flaw_class] ?? c.flaw_class}</dt>
              <dd>
                <span className={styles.bar} style={{ "--share": c.recall } as React.CSSProperties} />
                {c.caught} caught{c.partial ? `, ${c.partial} partly` : ""} of {c.total}
              </dd>
            </div>
          ))}
        </dl>
      </section>

      {card.extras.length > 0 && (
        <section>
          <h2>Your other comments</h2>
          <ul className={styles.extras}>
            {card.extras.map((e) => (
              <li key={e.comment_id} data-kind={e.kind}>
                <p className={styles.extraKind}>{EXTRA_NAMES[e.kind] ?? e.kind}</p>
                <p className={styles.yours}>{comments.get(e.comment_id)?.text}</p>
                <p className="muted">{e.reason}</p>
              </li>
            ))}
          </ul>
        </section>
      )}

      <HowScored />
      <NextPaper />
    </div>
  );
}
