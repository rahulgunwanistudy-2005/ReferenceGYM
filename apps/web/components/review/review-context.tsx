"use client";

import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { api, ApiError } from "@/lib/api";
import type { Flaw, Scorecard } from "@/lib/types";

export const STAGES = ["matching", "judging", "scoring", "coaching"] as const;
export type Stage = (typeof STAGES)[number];

export type ReviewState =
  | { phase: "loading" }
  | { phase: "missing" }
  | { phase: "failed" }
  | { phase: "grading"; stage: Stage | null; detail: Record<string, number> }
  | { phase: "graded"; card: Scorecard; flaws: Flaw[] };

type Graded = Extract<ReviewState, { phase: "graded" }>;

const POLL_MS = 3000;
const Context = createContext<{ review: Graded; update: (card: Scorecard) => void } | null>(null);

/** Grading state for one review: streamed while it runs, then the scorecard and the ledger. */
export function useReviewState(id: string): [ReviewState, (card: Scorecard) => void] {
  const [state, setState] = useState<ReviewState>({ phase: "loading" });

  useEffect(() => {
    let finished = false;
    let source: EventSource | null = null;
    let timer: ReturnType<typeof setInterval> | undefined;
    const stop = () => {
      finished = true;
      source?.close();
      clearInterval(timer);
    };

    /** True once there is nothing more to wait for. */
    const check = async (): Promise<boolean> => {
      try {
        const grade = await api.grade(id);
        if (grade.status === "graded") {
          const flaws = await api.ledger(grade.item_id);
          if (!finished) setState({ phase: "graded", card: grade, flaws });
          return true;
        }
        if (grade.status === "failed") {
          setState({ phase: "failed" });
          return true;
        }
        return false;
      } catch (e) {
        if (e instanceof ApiError && (e.status === 404 || e.status === 403)) {
          setState({ phase: "missing" });
          return true;
        }
        return false;
      }
    };

    void check().then((over) => {
      if (over || finished) return stop();
      setState({ phase: "grading", stage: null, detail: {} });
      source = new EventSource(api.eventsUrl(id));
      for (const stage of STAGES) {
        source.addEventListener(stage, (event) => {
          const detail = JSON.parse((event as MessageEvent<string>).data) as Record<string, number>;
          setState((s) => (s.phase === "grading" ? { phase: "grading", stage, detail } : s));
        });
      }
      const settle = () => void check().then((over) => over && stop());
      source.addEventListener("done", settle);
      source.addEventListener("failed", settle);
      // Streams can be cut by proxies and sleeping servers; polling is the safety net.
      timer = setInterval(settle, POLL_MS);
    });
    return stop;
  }, [id]);

  const update = (card: Scorecard) =>
    setState((s) => (s.phase === "graded" ? { ...s, card } : s));
  return [state, update];
}

export function ReviewProvider({ review, update, children }: { review: Graded; update: (card: Scorecard) => void; children: ReactNode }) {
  return <Context.Provider value={{ review, update }}>{children}</Context.Provider>;
}

export function useReview() {
  const value = useContext(Context);
  if (!value) throw new Error("useReview must be used inside a graded review");
  return value;
}
