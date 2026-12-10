"use client";

import { useCallback, useEffect, useMemo, useState, type ReactNode } from "react";
import { originalText } from "@/lib/edits";
import type { Flaw, FlawGrade, Leaf, Paper } from "@/lib/types";
import { InsertMark } from "../marks";
import { PaperSheet } from "../paper/paper-sheet";
import { RichText } from "../rich-text";
import styles from "./red-pen.module.css";
import { Verdict } from "./verdict";

const label = (key: string) => (key.charAt(0).toUpperCase() + key.slice(1)).replaceAll("_", " ");

function show(value: unknown): string {
  if (Array.isArray(value)) return value.map(show).join(", ");
  if (value && typeof value === "object") return JSON.stringify(value);
  return String(value);
}

/** The oracle's working, exactly as the engine recorded it. */
function Evidence({ evidence }: { evidence: Record<string, unknown> }) {
  return (
    <dl className={styles.evidence}>
      {Object.entries(evidence).map(([key, value]) => (
        <div key={key}>
          <dt>{label(key)}</dt>
          <dd>{show(value)}</dd>
        </div>
      ))}
    </dl>
  );
}

function scrollTo(id: string) {
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  document.getElementById(id)?.scrollIntoView({ block: "center", behavior: reduce ? "auto" : "smooth" });
}

interface Props {
  paper: Paper;
  flaws: Flaw[];
  grades: Map<string, FlawGrade>;
  intro: ReactNode;
}

/** Every planted change, struck out in red with the authors' words written back in. */
export function RedPen({ paper, flaws, grades, intro }: Props) {
  // -1 is the cover note; flaws.length means everything is showing.
  const [step, setStep] = useState(-1);
  const all = step >= flaws.length;
  const shown = useMemo(() => new Set(flaws.slice(0, all ? flaws.length : step + 1).map((f) => f.id)), [flaws, step, all]);
  const current = !all && step >= 0 ? flaws[step] : null;

  const go = useCallback(
    (to: number) => {
      const next = Math.max(-1, Math.min(to, flaws.length));
      setStep(next);
      const flaw = flaws[next];
      if (flaw) requestAnimationFrame(() => scrollTo(`flaw-${flaw.id}`));
    },
    [flaws],
  );

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.target instanceof HTMLElement && e.target.matches("input, textarea, select")) return;
      if (e.key === "ArrowRight" || e.key === "j") go(step + 1);
      if (e.key === "ArrowLeft" || e.key === "k") go(step - 1);
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [go, step]);

  const edits = useMemo(() => new Map(flaws.filter((f) => !f.omission).map((f) => [f.leaf_id, f])), [flaws]);
  const gaps = useMemo(() => {
    const out = new Map<string, { flaw: Flaw; text: string }[]>();
    for (const flaw of flaws) {
      for (const [anchor, text] of flaw.gaps) out.set(anchor, [...(out.get(anchor) ?? []), { flaw, text }]);
    }
    return out;
  }, [flaws]);

  const number = (flaw: Flaw) => (
    <button
      type="button"
      className={styles.number}
      data-active={flaw === current || undefined}
      onClick={() => go(flaws.indexOf(flaw))}
      aria-label={`Change ${flaws.indexOf(flaw) + 1}: ${flaw.title}`}
    >
      {flaws.indexOf(flaw) + 1}
    </button>
  );

  const renderLeaf = (leaf: Leaf) => {
    const edit = edits.get(leaf.id);
    const restored = (gaps.get(leaf.id) ?? []).filter((g) => shown.has(g.flaw.id));
    const body =
      edit && shown.has(edit.id) ? (
        <span id={`flaw-${edit.id}`} className={styles.edit} data-active={edit === current || undefined}>
          <RichText
            leaf={leaf}
            span={[edit.start, edit.end]}
            wrap={(text) => (
              <>
                <del className={styles.struck}>
                  <span className="visually-hidden">Planted text: </span>
                  {text}
                </del>
                <ins className={styles.inked}>
                  <span className="visually-hidden">The authors wrote: </span>
                  {originalText(edit)}
                </ins>
              </>
            )}
          />
          {number(edit)}
        </span>
      ) : (
        <RichText leaf={leaf} />
      );
    return (
      <>
        {body}
        {restored.map(({ flaw, text }) => (
          <span key={flaw.id} id={`flaw-${flaw.id}`} className={styles.edit} data-active={flaw === current || undefined}>
            {" "}
            <InsertMark size={16} className={styles.caret} />
            <ins className={styles.restored}>
              <span className="visually-hidden">Removed from the paper: </span>
              {text}
            </ins>
            {number(flaw)}
          </span>
        ))}
      </>
    );
  };

  const grade = current ? grades.get(current.id) : undefined;
  return (
    <div className={styles.layout}>
      <div className={styles.reading}>
        <PaperSheet paper={paper} renderLeaf={renderLeaf} />
      </div>
      <aside className={styles.ledger} aria-label="The ledger" aria-live="polite">
        {current ? (
          <div className={styles.entry} key={current.id}>
            <p className={styles.count}>
              Change {step + 1} of {flaws.length}
            </p>
            <h2>{current.title}</h2>
            {grade && <Verdict grade={grade} />}
            <p>{current.rationale}</p>
            {current.omission && (
              <p className="muted">
                This sentence was taken out. Its absence is the flaw, which is why it is the hardest kind to see.
              </p>
            )}
            <h3>How code proved it</h3>
            <Evidence evidence={current.evidence} />
            <h3>Next time</h3>
            <p>{current.coach}</p>
          </div>
        ) : all ? (
          <div className={styles.entry}>
            <h2>All {flaws.length} changes</h2>
            <ol className={styles.index}>
              {flaws.map((f, i) => (
                <li key={f.id}>
                  <button type="button" className="link" onClick={() => go(i)}>
                    {f.title}
                  </button>{" "}
                  {grades.get(f.id) && <Verdict grade={grades.get(f.id)!} />}
                </li>
              ))}
            </ol>
          </div>
        ) : (
          <div className={styles.entry}>{intro}</div>
        )}
        <div className={styles.controls}>
          {step < 0 ? (
            <>
              <button type="button" className="button" onClick={() => go(0)}>
                Start the red pen
              </button>
              <button type="button" className="link" onClick={() => go(flaws.length)}>
                Show all at once
              </button>
            </>
          ) : (
            <>
              <button type="button" className="button" data-quiet onClick={() => go(step - 1)}>
                Previous
              </button>
              <button type="button" className="button" onClick={() => go(step + 1)} disabled={all}>
                {step === flaws.length - 1 ? "Finish" : "Next change"}
              </button>
            </>
          )}
        </div>
        <p className={styles.keys}>Arrow keys move between changes.</p>
      </aside>
    </div>
  );
}
