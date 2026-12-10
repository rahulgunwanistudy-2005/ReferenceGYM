import type { DraftComment } from "./types";

const key = (id: string) => `rg:draft:${id}`;

export interface Draft {
  comments: DraftComment[];
  seconds: number;
}

/** Drafts live in this browser only. Storage can be blocked, so failing is fine. */
export function loadDraft(id: string): Draft | null {
  try {
    const raw = localStorage.getItem(key(id));
    return raw ? (JSON.parse(raw) as Draft) : null;
  } catch {
    return null;
  }
}

export function saveDraft(id: string, draft: Draft): void {
  try {
    localStorage.setItem(key(id), JSON.stringify(draft));
  } catch {}
}

export function clearDraft(id: string): void {
  try {
    localStorage.removeItem(key(id));
  } catch {}
}
