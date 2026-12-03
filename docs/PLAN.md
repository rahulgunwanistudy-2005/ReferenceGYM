# Plan

The single source of truth for what is built, what is left, and how the parts fit together.

Pitch: "Referee Gym seeds provable flaws into real papers and grades your peer review against them — so students learn to catch what AI reviewers miss."

Deadline: the Devpost header says **Dec 25, 2026, 5:00 pm EST**; the body text says Dec 7. Last checked Dec 3, 2026. Re-check at the start of every working day. The insurance submission ships by Dec 7.

## Milestones

| Date | Deliverable |
| --- | --- |
| Dec 3 | Scaffold, CI, ingestion, document model, all operators and oracles |
| Dec 4 | Builder, renderer, seeded catalogue |
| Dec 5 | Grader, live progress, scorecard API, reader and review desk |
| Dec 6 | Scorecard, ledger reveal, AI baseline, deploy, production E2E |
| Dec 7 | Insurance submission on Devpost, tag `v1.0-dec7` |
| Dec 8–12 | Labelling and agreement study, findability study, proof page |
| Dec 13–18 | Adaption custom matcher, design polish, accessibility |
| Dec 19–22 | Instructor mode, pilot, error analysis, video |
| Dec 23–24 | Freeze, full evaluation re-run, final edit |

## Architecture

```mermaid
flowchart LR
  EPMC[Europe PMC<br/>CC BY only] --> Doc[Document model]
  Doc --> Ops[Flaw operators]
  Ops --> Oracle{Oracle:<br/>proven by code?}
  Oracle -- no --> Drop[Discard]
  Oracle -- yes --> Item[Practice item + ledger]
  Item --> Static[Static reader pages<br/>Vercel]
  Item --> DB[(Postgres)]
  Review[Student review] --> API[FastAPI]
  API --> Queue[Postgres job queue]
  Queue --> Match[Stage 1: local matcher]
  Match -- sure --> Score[Score and coach]
  Match -- unsure --> Judge[Stage 2: LLM judge<br/>must quote or abstain]
  Judge --> Score
  Score --> DB
  DB -- server-sent events --> UI[Scorecard, ledger reveal, you vs AI]
```

## Data model

| Table | Purpose |
| --- | --- |
| `papers` | DOI, licence, source URL, JATS hash |
| `doc_nodes` | The document tree, one row per leaf with a stable id |
| `practice_items` | One seeded version of a paper |
| `flaws` | The ledger: operator, span, before, after, oracle evidence |
| `sessions` | Anonymous id, created at. No personal data |
| `reviews`, `review_comments` | Review text and optional anchors |
| `review_events` | Real grading progress, streamed to the browser |
| `matches` | Comment to flaw candidates with method and score |
| `grades` | Verdict per flaw, quote, abstention, human override |
| `skill_states` | Elo rating per session and flaw class |
| `ai_baseline_runs` | AI reviewer output and hits per item |
| `eval_runs` | Saved evaluation results |
| `human_labels` | Labels for the agreement study |
| `llm_cache` | Content-addressed model responses |
| `jobs` | The work queue |

## API

| Route | Purpose |
| --- | --- |
| `GET /health`, `GET /version` | Liveness; git sha and model ids |
| `GET /practice` | Catalogue without flaw counts |
| `GET /practice/{id}` | Seeded paper without the ledger |
| `POST /reviews` | Submit; grading is queued |
| `GET /reviews/{id}/events` | Live progress |
| `GET /reviews/{id}/grade` | Scorecard |
| `GET /practice/{id}/ledger` | 403 until this session has submitted |
| `GET /practice/{id}/ai-baseline` | AI reviewers' result, after submit only |
| `POST /reviews/{id}/flaws/{flaw}/override` | Human override of an abstention |
| `GET /skills`, `GET /next` | Skill ratings; recommended item |
| `GET /eval/latest` | Evaluation results |
| `GET/POST /admin/label`, `POST /admin/seed` | Token-protected |

## Decisions that differ from the brief

| Brief | What we do | Why |
| --- | --- | --- |
| Temperature 0 for judging | Cache every response by content hash | Gemini 4 ignores `temperature`; see `DEPENDENCIES.md` |
| LLM-assisted operators | All eight operators are rule-based | The ledger then never rests on a model's opinion |
| Separate worker service | The worker runs inside the API process by default | Render's free tier has no background workers; `python -m app.worker` still runs it alone |
| Wong 2017 shows training works | Cited as precedent only | Its primary outcome (knowledge score) did not improve |
