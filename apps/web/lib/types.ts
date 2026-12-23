export type Mark = [start: number, end: number, tag: "i" | "b" | "sup" | "sub" | "cite"];

export interface Leaf {
  id: string;
  text: string;
  marks?: Mark[];
  tail?: string;
}

export interface Cell extends Leaf {
  header?: boolean;
  colspan?: number;
  rowspan?: number;
}

export type Block =
  | ({ type: "title"; level: number } & Leaf)
  | ({ type: "heading"; level: number } & Leaf)
  | { type: "paragraph"; role: string; sentences: Leaf[] }
  | { type: "table"; caption: Leaf; rows: Cell[][] };

export interface Attribution {
  title: string;
  authors: string[];
  journal: string;
  year: string;
  doi: string;
  license_url: string;
  source_url: string;
  changes: string;
}

export interface PaperSummary {
  id: string;
  title: string;
  journal: string;
  year: string;
  field: string;
  minutes: number;
}

export interface Paper extends PaperSummary {
  watermark: string;
  attribution: Attribution;
  content_sha: string;
  blocks: Block[];
}

export interface DraftComment {
  id: string;
  text: string;
  quote: string;
  leaf_ids: string[];
}

export type Verdict = "caught" | "partial" | "missed";

export interface FlawGrade {
  flaw_id: string;
  verdict: Verdict;
  quote: string;
  comment_id: string;
  explanation: number;
  reasoning: string;
  method: "matcher" | "judge" | "none" | "human";
  confidence: number;
  abstained: boolean;
  overridden: boolean;
}

export interface ClassScore {
  flaw_class: string;
  recall: number;
  caught: number;
  partial: number;
  total: number;
}

export interface Scorecard {
  status: "graded";
  review_id: string;
  item_id: string;
  recall: number;
  precision: number | null;
  explanation: number;
  score: number;
  by_class: ClassScore[];
  grades: FlawGrade[];
  extras: { comment_id: string; kind: string; reason: string }[];
  stats: {
    judge_model?: string | null;
    sent_to_judge?: number;
    llm_calls?: number;
    cached_calls?: number;
    cost_usd?: number;
  };
  formula: string;
  seconds_spent: number | null;
  comments: DraftComment[];
}

export type GradeResponse = Scorecard | { status: "queued" | "running" | "failed" };

export interface Flaw {
  id: string;
  operator: string;
  title: string;
  flaw_class: string;
  severity: number;
  omission: boolean;
  leaf_id: string;
  start: number;
  end: number;
  before: string;
  after: string;
  rationale: string;
  coach: string;
  evidence: Record<string, unknown>;
  gaps: [anchor: string, text: string][];
}

export interface BaselineRun {
  model: string;
  prompt: string;
  recall: number | null;
  /** Flaws the grader could not decide for this review are left out. */
  verdicts: Record<string, Verdict>;
}

export type Baseline = { status: "not_run" } | { status: "ready"; runs: BaselineRun[] };
