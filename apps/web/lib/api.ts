import type { Baseline, Flaw, GradeResponse, PaperSummary, Scorecard, Verdict } from "./types";

export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
  ) {
    super(message);
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api${path}`, { credentials: "same-origin", ...init });
  } catch {
    throw new ApiError(0, "Could not reach the grader. Check your connection and try again.");
  }
  if (response.status === 204) return undefined as T;
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = typeof body?.detail === "string" ? body.detail : null;
    throw new ApiError(response.status, detail ?? "The grader is not answering. Try again in a minute.");
  }
  return body as T;
}

const json = (body: unknown, headers: Record<string, string> = {}): RequestInit => ({
  method: "POST",
  headers: { "Content-Type": "application/json", ...headers },
  body: JSON.stringify(body),
});

export interface ReviewBody {
  practice_id: string;
  comments: { text: string; quote: string; leaf_ids: string[] }[];
  seconds_spent: number;
}

export interface SkillsResponse {
  classes: { flaw_class: string; rating: number; attempts: number }[];
  history: { review_id: string; item_id: string; title: string; recall: number; score: number }[];
}

export interface NextResponse {
  item: PaperSummary | null;
  expected_recall?: number;
  weakest?: string;
}

export interface LabelTask {
  done: number;
  remaining: number;
  task: {
    review_id: string;
    flaw_id: string;
    flaw: { title: string; rationale: string; before: string; after: string };
    comments: { text: string; quote: string }[];
  } | null;
}

export const api = {
  health: () => request<{ status: string }>("/health"),
  submit: (body: ReviewBody) => request<{ review_id: string }>("/reviews", json(body)),
  grade: (reviewId: string) => request<GradeResponse>(`/reviews/${reviewId}/grade`),
  eventsUrl: (reviewId: string) => `/api/reviews/${reviewId}/events`,
  ledger: (itemId: string) => request<Flaw[]>(`/practice/${itemId}/ledger`),
  baseline: (itemId: string) => request<Baseline>(`/practice/${itemId}/ai-baseline`),
  override: (reviewId: string, flawId: string, verdict: Verdict) =>
    request<Scorecard>(`/reviews/${reviewId}/flaws/${flawId}/override`, json({ verdict })),
  skills: () => request<SkillsResponse>("/skills"),
  next: () => request<NextResponse>("/next"),
  labelTask: (labeller: string, token: string) =>
    request<LabelTask>(`/admin/label?labeller=${encodeURIComponent(labeller)}`, {
      headers: { "X-Admin-Token": token },
    }),
  saveLabel: (
    label: { review_id: string; flaw_id: string; labeller: string; verdict: Verdict },
    token: string,
  ) => request<void>("/admin/label", json(label, { "X-Admin-Token": token })),
};
