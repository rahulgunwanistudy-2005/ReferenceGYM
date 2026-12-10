"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { CaughtMark } from "../marks";
import { ReviewProvider, STAGES, useReviewState, type Stage } from "./review-context";
import styles from "./review.module.css";

const STAGE_TEXT: Record<Stage, string> = {
  matching: "Matching your comments to the planted flaws",
  judging: "Getting a second opinion on the close calls",
  scoring: "Working out your score",
  coaching: "Writing your coaching notes",
};

function stageNote(stage: Stage, detail: Record<string, number>): string | null {
  if (stage === "matching" && detail.comments !== undefined) return `${detail.comments} comments to read.`;
  if (stage === "judging" && detail.unsure === 0) return "The matcher was sure about every flaw.";
  if (stage === "judging" && detail.done !== undefined) return `${detail.done} of ${detail.unsure} close calls settled.`;
  if (stage === "judging" && detail.unsure !== undefined) return `${detail.unsure} close calls.`;
  return null;
}

function Progress({ stage, detail }: { stage: Stage | null; detail: Record<string, number> }) {
  const current = stage ? STAGES.indexOf(stage) : -1;
  return (
    <div className={`page ${styles.progress}`}>
      <h1>Grading your review</h1>
      <p className="muted">
        This usually takes a few seconds. If the server was asleep, give it up to a minute.
      </p>
      <ol aria-live="polite">
        {STAGES.map((s, i) => {
          const state = i < current ? "done" : i === current ? "now" : "later";
          const note = i === current ? stageNote(s, detail) : null;
          return (
            <li key={s} data-state={state} aria-current={state === "now" ? "step" : undefined}>
              <span className={styles.tick}>{state === "done" && <CaughtMark size={18} />}</span>
              <span>
                {STAGE_TEXT[s]}
                {note && <span className={styles.note}> {note}</span>}
              </span>
            </li>
          );
        })}
      </ol>
    </div>
  );
}

function Message({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className={`page prose ${styles.message}`}>
      <h1>{title}</h1>
      {children}
    </div>
  );
}

const TABS = [
  { href: "", label: "Scorecard" },
  { href: "/reveal", label: "The red pen" },
  { href: "/ai", label: "You and the AI" },
];

export function ReviewShell({ id, children }: { id: string; children: ReactNode }) {
  const [state, update] = useReviewState(id);
  const path = usePathname();

  if (state.phase === "loading") return <Progress stage={null} detail={{}} />;
  if (state.phase === "grading") return <Progress stage={state.stage} detail={state.detail} />;
  if (state.phase === "missing") {
    return (
      <Message title="This review isn’t here">
        <p>
          Reviews belong to the browser that wrote them, and this one wasn’t written here, or it has been
          deleted.
        </p>
        <p>
          <Link href="/papers">Pick a paper to review</Link>
        </p>
      </Message>
    );
  }
  if (state.phase === "failed") {
    return (
      <Message title="Grading stopped partway">
        <p>Your review is saved. The grader hit an error and will retry it; check back in a few minutes.</p>
        <p>
          <button type="button" className="button" onClick={() => location.reload()}>
            Check again
          </button>
        </p>
      </Message>
    );
  }

  const base = `/reviews/${id}`;
  return (
    <ReviewProvider review={state} update={update}>
      <nav className={`page ${styles.tabs}`} aria-label="This review">
        {TABS.map((t) => (
          <Link key={t.href} href={base + t.href} aria-current={path === base + t.href ? "page" : undefined}>
            {t.label}
          </Link>
        ))}
      </nav>
      {children}
    </ReviewProvider>
  );
}
