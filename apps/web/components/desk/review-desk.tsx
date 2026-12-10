"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useEffectEvent, useMemo, useRef, useState } from "react";
import { api, ApiError } from "@/lib/api";
import { clearDraft } from "@/lib/draft";
import type { DraftComment, Leaf, Paper } from "@/lib/types";
import { PaperSheet } from "../paper/paper-sheet";
import { RichText } from "../rich-text";
import { CommentCard } from "./comment-card";
import styles from "./desk.module.css";
import { PCalculator } from "./p-calculator";
import { useDraft } from "./use-draft";
import { useSelection } from "./use-selection";

const MAX_CHARS = 8000;
const SLOW_MS = 2500;

const isTyping = (target: EventTarget | null) =>
  target instanceof HTMLElement && target.matches("input, textarea, select");

/** True while the free server is still starting up. */
function useWaking(): boolean {
  const [waking, setWaking] = useState(false);
  useEffect(() => {
    const slow = setTimeout(() => setWaking(true), SLOW_MS);
    const done = () => {
      clearTimeout(slow);
      setWaking(false);
    };
    api.health().then(done, done);
    return () => clearTimeout(slow);
  }, []);
  return waking;
}

function Timer({ seconds }: { seconds: React.RefObject<number> }) {
  const [shown, setShown] = useState<number | null>(null);
  useEffect(() => {
    if (shown === null) return;
    const tick = setInterval(() => setShown(seconds.current), 1000);
    return () => clearInterval(tick);
  }, [shown, seconds]);
  if (shown === null) {
    return (
      <button type="button" className="link" onClick={() => setShown(seconds.current)}>
        Show timer
      </button>
    );
  }
  const minutes = Math.floor(shown / 60);
  return (
    <button type="button" className="link" onClick={() => setShown(null)}>
      {minutes}:{String(shown % 60).padStart(2, "0")} so far
    </button>
  );
}

export function ReviewDesk({ paper, sample }: { paper: Paper; sample: boolean }) {
  const router = useRouter();
  const sheet = useRef<HTMLDivElement>(null);
  const passage = useSelection(sheet);
  const { comments, dispatch, seconds } = useDraft(paper.id);
  const [open, setOpen] = useState(false);
  const [focusId, setFocusId] = useState<string | null>(null);
  const [status, setStatus] = useState<"idle" | "sending">("idle");
  const [error, setError] = useState<string | null>(null);
  const waking = useWaking();

  const written = comments.filter((c) => c.text.trim());
  const length = written.reduce((n, c) => n + c.text.length, 0);
  const noted = useMemo(() => new Set(comments.flatMap((c) => c.leaf_ids)), [comments]);

  const add = useCallback(
    (quote: string, leaf_ids: string[]) => {
      const comment: DraftComment = { id: crypto.randomUUID(), text: "", quote, leaf_ids };
      dispatch({ type: "add", comment });
      setFocusId(comment.id);
      setOpen(true);
      document.getSelection()?.removeAllRanges();
    },
    [dispatch],
  );

  const submit = async () => {
    if (status === "sending") return;
    if (written.length === 0) {
      setError("Write at least one comment first.");
      return;
    }
    setStatus("sending");
    setError(null);
    try {
      const { review_id } = await api.submit({
        practice_id: paper.id,
        seconds_spent: seconds.current,
        comments: written.map(({ text, quote, leaf_ids }) => ({ text, quote, leaf_ids })),
      });
      clearDraft(paper.id);
      router.push(`/reviews/${review_id}`);
    } catch (e) {
      setStatus("idle");
      setError(e instanceof ApiError ? e.message : "Something went wrong. Your draft is safe.");
    }
  };

  const onKey = useEffectEvent((e: KeyboardEvent) => {
    if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) void submit();
    if (isTyping(e.target) || e.metaKey || e.ctrlKey || e.altKey) return;
    if (e.key === "c" && passage) {
      e.preventDefault();
      add(passage.quote, passage.leaf_ids);
    }
    if (e.key === "n") {
      e.preventDefault();
      add("", []);
    }
  });

  useEffect(() => {
    const listener = (e: KeyboardEvent) => onKey(e);
    document.addEventListener("keydown", listener);
    return () => document.removeEventListener("keydown", listener);
  }, []);

  const loadSample = async () => {
    const response = await fetch(`/samples/${paper.id}.json`);
    const loaded = (await response.json()) as Omit<DraftComment, "id">[];
    dispatch({ type: "replace", comments: loaded.map((c) => ({ ...c, id: crypto.randomUUID() })) });
    setFocusId(null);
    setOpen(true);
  };

  const show = (leafId: string) => {
    setOpen(false);
    document.getElementById(`leaf-${leafId}`)?.scrollIntoView({ block: "center", behavior: "smooth" });
  };

  return (
    <div className={styles.layout}>
      <div className={styles.reading} ref={sheet}>
        <PaperSheet
          paper={paper}
          renderLeaf={(leaf: Leaf) => (
            <span
              id={`leaf-${leaf.id}`}
              data-leaf={leaf.id}
              className={noted.has(leaf.id) ? styles.noted : undefined}
            >
              <RichText leaf={leaf} />
            </span>
          )}
          renderMargin={(leaves) => (
            <button
              type="button"
              className={styles.add}
              onClick={() => add(leaves[0].text.slice(0, 120), leaves.map((l) => l.id).slice(0, 40))}
            >
              Comment<span className="visually-hidden"> on the paragraph starting {leaves[0].text.slice(0, 40)}</span>
            </button>
          )}
        />
        {passage && (
          <button
            type="button"
            className={`button ${styles.float}`}
            style={{ top: passage.top, left: passage.left }}
            onMouseDown={(e) => e.preventDefault()}
            onClick={() => add(passage.quote, passage.leaf_ids)}
          >
            Comment on this
          </button>
        )}
      </div>

      <button
        type="button"
        className={`button ${styles.toggle}`}
        aria-expanded={open}
        aria-controls="desk"
        onClick={() => setOpen((o) => !o)}
      >
        {open ? "Back to the paper" : `Your review (${comments.length})`}
      </button>

      <aside id="desk" className={styles.desk} data-open={open} aria-label="Your review">
        <div className={styles.deskHead}>
          <h2>Your review</h2>
          <Timer seconds={seconds} />
        </div>

        {comments.length === 0 && (
          <div className={styles.empty}>
            <p>
              Select any passage and press <kbd>C</kbd> to comment on it. Press <kbd>N</kbd> for a note about the
              whole paper. Say what is wrong and how you know.
            </p>
            {sample && (
              <p>
                Short on time?{" "}
                <button type="button" className="link" onClick={loadSample}>
                  Load a sample review
                </button>{" "}
                written by a fairly careful student.
              </p>
            )}
          </div>
        )}

        <ol className={styles.comments}>
          {comments.map((c) => (
            <CommentCard
              key={c.id}
              comment={c}
              autoFocus={c.id === focusId}
              onEdit={(text) => dispatch({ type: "edit", id: c.id, text })}
              onRemove={() => dispatch({ type: "remove", id: c.id })}
              onShow={() => show(c.leaf_ids[0])}
            />
          ))}
        </ol>

        <button type="button" className="link" onClick={() => add("", [])}>
          Add a note about the whole paper
        </button>
        <PCalculator />

        <div className={styles.submit}>
          {length > MAX_CHARS && (
            <p className="error">
              A review can be at most {MAX_CHARS.toLocaleString("en")} characters. This one is{" "}
              {length.toLocaleString("en")}.
            </p>
          )}
          {error && (
            <p className="error" role="alert">
              {error}
            </p>
          )}
          {(waking || status === "sending") && (
            <p className="muted" role="status">
              {waking ? "Waking the grader. Free servers sleep, so this can take a minute." : "Sending your review."}
            </p>
          )}
          <button
            type="button"
            className="button"
            onClick={submit}
            disabled={status === "sending" || length > MAX_CHARS}
          >
            Submit review
          </button>
          <p className="muted">
            Saved in this browser as you type. No account, no name. Close calls are checked by Google’s Gemini;{" "}
            <Link href="/limits">what that means</Link>.
          </p>
        </div>
      </aside>
    </div>
  );
}
