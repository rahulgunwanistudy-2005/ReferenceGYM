import { useEffect, useReducer, useRef } from "react";
import { loadDraft, saveDraft } from "@/lib/draft";
import type { DraftComment } from "@/lib/types";

type Action =
  | { type: "replace"; comments: DraftComment[] }
  | { type: "add"; comment: DraftComment }
  | { type: "edit"; id: string; text: string }
  | { type: "remove"; id: string };

function reduce(comments: DraftComment[], action: Action): DraftComment[] {
  switch (action.type) {
    case "replace":
      return action.comments;
    case "add":
      return [...comments, action.comment];
    case "edit":
      return comments.map((c) => (c.id === action.id ? { ...c, text: action.text } : c));
    case "remove":
      return comments.filter((c) => c.id !== action.id);
  }
}

/** Comments and time spent, saved in this browser as you go. */
export function useDraft(paperId: string) {
  const [comments, dispatch] = useReducer(reduce, []);
  const seconds = useRef(0);
  const ready = useRef(false);

  useEffect(() => {
    const saved = loadDraft(paperId);
    if (saved) {
      seconds.current = saved.seconds;
      dispatch({ type: "replace", comments: saved.comments });
    }
    ready.current = true;
    const tick = setInterval(() => {
      if (!document.hidden) seconds.current += 1;
    }, 1000);
    return () => clearInterval(tick);
  }, [paperId]);

  useEffect(() => {
    if (ready.current) saveDraft(paperId, { comments, seconds: seconds.current });
  }, [paperId, comments]);

  return { comments, dispatch, seconds };
}
