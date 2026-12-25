# Architecture

```mermaid
flowchart LR
  PMC[Europe PMC search<br/>PMC full text, CC BY only] --> Doc[Document model]
  Doc --> Ops[Ten flaw operators]
  Ops --> Oracle{Oracle:<br/>proven by code?}
  Oracle -- no --> Drop[Discard the edit]
  Oracle -- yes --> Item[Practice item + ledger]
  Item --> Static[Static reader pages<br/>Next.js on Vercel]
  Review[Student review] --> API[FastAPI on Render]
  API --> Queue[Postgres job queue]
  Queue --> Match[Stage 1: local matcher]
  Match -- sure --> Score[Score and coach]
  Match -- unsure --> Judge[Stage 2: AI judge<br/>chain in JUDGE_MODELS; live: Groq<br/>must quote or abstain]
  Judge -- decided --> Score
  Judge -- unsure --> Human[Needs a human look]
  Score --> DB[(Postgres)]
  DB -- server-sent events --> UI[Scorecard, red pen, you and the AI]
```

## Repository

| Path | What lives there |
| --- | --- |
| `services/api/engine` | Pure Python, no web or database code: document model, operators and oracles, builder, renderer, grader, skill model, LLM layer |
| `services/api/app` | FastAPI routes, SQLAlchemy models, Alembic migrations, the in-process worker |
| `services/api/tools` | `export_web.py` writes the catalogue and papers the site serves statically |
| `apps/web` | Next.js 16 App Router site |
| `eval` | Every script that produces a public number; results land in `eval/results` |
| `data` | The corpus manifest (PMCID, seed, licence, hash), compressed JATS, sample reviews, the trained matcher's inputs |
| `docs` | This file, the plan, model card, limitations, Devpost text, video script |

## The engine

1. **Ingest.** `engine/corpus.py` finds CC BY articles through Europe PMC, fetches their JATS XML from PubMed Central and pins each file by SHA-256. `engine/extract.py` turns it into a `Doc`: blocks (title, headings, paragraphs, tables) made of leaves (sentences, cells), each with a stable id.
2. **Seed.** Each operator in `engine/operators` proposes an edit to a leaf. Its oracle then checks the *final* paper with code: recomputing a p-value from its test statistic, a percentage from its count, comparing the abstract's sample size with the body's, confirming that a causal verb now sits in a study with no assignment, or that a passage the paper needs is gone. An edit the oracle cannot prove is dropped. The seed in `data/corpus.json` makes every build byte-identical.
3. **Render.** `engine/render.py` produces the reader JSON with the watermark on every page and the ledger kept apart.
4. **Grade.** `engine/grader/pipeline.py` keeps only the reviewer's own words (runs of six or more words copied from the paper are set aside), treats a comment that names seven or more kinds of flaw as a checklist, and scores every flaw–comment pair with a logistic-regression matcher (`matcher.json`). Each verdict has its own confidence bar. Below the bar, the AI judge reads the flaw and the comments as JSON, must quote the review word for word, and may abstain. A quote that is not in the review counts as an abstention. The judge is a chain (`JUDGE_MODELS`): a provider that is rate limited hands over to the next at once, one that errors is retried with backoff first, and when all fail the flaw goes to a person. `engine/llm/providers.py` has adapters for Gemini, Claude and any OpenAI-compatible API (Groq, OpenRouter, Mistral, Ollama or a custom URL). Abstentions are left out of the score and shown as “Needs a human look”, which the student can settle.
5. **Score.** `engine/grader/scoring.py`: 80 × severity-weighted recall + 20 × explanation − 5 per false alarm.
6. **Skill.** `engine/skill.py` keeps an Elo rating per flaw class (statistics, reporting, design, inference) and picks the next paper that targets the weakest one.

## The API

| Route | Purpose |
| --- | --- |
| `GET /health`, `GET /version` | Liveness; git sha and model ids |
| `GET /practice`, `GET /practice/{id}` | Catalogue without flaw counts; a seeded paper without its ledger |
| `POST /reviews` | Submit a review; grading is queued. Rate-limited per address |
| `GET /reviews/{id}/events` | Live grading progress as server-sent events |
| `GET /reviews/{id}/grade` | The scorecard |
| `POST /reviews/{id}/flaws/{flaw}/override` | Settle a flaw the grader abstained on |
| `GET /practice/{id}/ledger` | 403 until this browser has submitted a review of the paper |
| `GET /practice/{id}/ai-baseline` | The AI reviewers' result on this paper, after submission only |
| `GET /skills`, `GET /next` | Skill ratings and the recommended next paper |
| `GET /eval/latest` | The published evaluation results |
| `GET /admin/label`, `POST /admin/label`, `GET /admin/labels` | Blind labelling for the agreement study; needs `X-Admin-Token` |

A review belongs to the anonymous `rg_session` cookie that created it; nobody else can read it.

## Data

Papers, seeds, flaws and AI baselines are versioned files in `data/`, rebuilt deterministically at start-up. Postgres holds only what people create:

| Table | Purpose |
| --- | --- |
| `sessions` | Anonymous id and creation time. No personal data |
| `reviews`, `review_comments` | Review text and the passages it is pinned to |
| `review_events` | Real grading progress, streamed to the browser |
| `grades` | Verdict per flaw, quote, method, confidence, abstention, override |
| `skill_states` | Elo rating per session and flaw class |
| `human_labels` | Labels for the agreement study |
| `llm_cache` | Content-addressed model responses; also the daily call budget |
| `jobs` | The work queue (`SELECT … FOR UPDATE SKIP LOCKED`) |

## The site

Reader pages for all 34 papers are prerendered at build time from `apps/web/public/papers`. Browser requests to `/api/*` are rewritten to the API, so the session cookie is first-party. Review pages are client-rendered because they depend on the cookie. Progress arrives over server-sent events with a three-second poll as a fallback.
