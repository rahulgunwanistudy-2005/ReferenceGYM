# Plan

What is built, what is left, and the decisions behind it. How the parts fit together is in [ARCHITECTURE.md](ARCHITECTURE.md).

Pitch: "Referee Gym seeds provable flaws into real papers and grades your peer review against them — so students learn to catch what AI reviewers miss."

Deadline: the Devpost header says **Dec 25, 2026, 5:00 pm EST**; the body text says Dec 7. Re-check at the start of every working day.

## Status on Dec 10

| Part | State |
| --- | --- |
| Engine: ingestion, ten operators with oracles, builder, renderer | Done. 155 flaws in 34 papers, all proven |
| Grader: matcher, judge, abstention, override, anti-gaming | Done. The judge needs any one free key (Gemini, Groq, OpenRouter, Mistral) or a local Ollama |
| API, worker, Postgres queue, live progress | Done |
| Site: landing, papers, desk, scorecard, red pen, you and the AI, progress, proof, limits, labelling | Done |
| Tests and gates: ruff, mypy strict, pytest (96% engine coverage), eslint, tsc, vitest, Playwright with axe, audits | Done, in CI |
| Evaluation: injection validity, simulated reviews, adversarial, performance | Done, published on /proof |
| AI baseline on every paper | Script ready; needs any free key, waits out rate limits |
| Agreement study (kappa) | Labelling page and script ready; needs two people |
| Adaption matcher | Dataset export ready; needs an Adaption account |
| Deploy | Blueprint and config ready; needs Render, Vercel and a database |
| Pilot with students, video, Devpost | Not started |

## Remaining milestones

| By | Deliverable |
| --- | --- |
| Dec 12 | Deploy; AI baseline run and published; tag `v1.0-dec7` submitted on Devpost |
| Dec 16 | Two labellers through 30 reviews; kappa published |
| Dec 19 | Adaption matcher trained on the export and compared with stage 1 on the held-out split |
| Dec 22 | Pilot with students; video recorded |
| Dec 24 | Freeze, full evaluation re-run, final Devpost edit |

## Decisions that differ from the brief

| Brief | What we do | Why |
| --- | --- | --- |
| Temperature 0 for judging | Cache every response by content hash | Gemini 4 ignores `temperature`; see [DEPENDENCIES.md](DEPENDENCIES.md) |
| LLM-assisted operators | All ten operators are rule-based | The ledger never rests on a model's opinion |
| Database tables for papers and flaws | Versioned files in `data/`, rebuilt at start-up | Byte-identical rebuilds from a seed are easier to prove than rows |
| Separate worker service | The worker runs inside the API process by default | Render's free tier has no background workers; `python -m app.worker` still runs it alone |
| One LLM provider for the judge | A chain of free tiers with immediate hand-over on rate limits | Gemini's free tier alone is too rate limited for a demo with several judges at once |
| Wong 2017 shows training works | Cited as precedent only | Its primary outcome (knowledge score) did not improve |
| GRIM operator planted | Implemented and tested, but planted in no paper yet | Its extractor finds no mean printed next to its sample size in the current 34 papers, so it has nowhere safe to act |
