# Plan

What is built, what is left, and the decisions behind it. How the parts fit together is in [ARCHITECTURE.md](ARCHITECTURE.md).

Pitch: "Referee Gym seeds provable flaws into real papers and grades your peer review against them — so students learn to catch what AI reviewers miss."

Deadline: the Devpost header says **Dec 25, 2026, 5:00 pm EST**; the body text says Dec 7. Checked again on Dec 23: the header still says Dec 25, and the page says the date shown there governs.

## Status on Dec 23

| Part | State |
| --- | --- |
| Engine: ingestion, ten operators with oracles, builder, renderer | Done. 155 flaws in 34 papers, all proven |
| Grader: matcher, judge chain, abstention, override, anti-gaming | Done. The judge needs any one free key (Gemini, Groq, OpenRouter, Mistral) or a local Ollama |
| API, worker, Postgres queue, live progress | Done |
| Site: landing, papers, desk, scorecard, red pen, you and the AI, progress, proof, limits, labelling | Done |
| Tests and gates: ruff, mypy strict, pytest (96% engine coverage), eslint, tsc, vitest, Playwright with axe, audits | Done, in CI |
| Lighthouse, mobile, on a local production build | 100 for performance, accessibility and best practices on the landing page, paper list, reader and proof page |
| Evaluation: injection validity, simulated reviews, adversarial, performance | Done, published on /proof |
| Devpost text, video script, screenshots, GIF | Written; links and recording to add |
| Blind AI reviewer | One small local model (`qwen2.5:3b`) on all 34 papers, published on /proof. Stronger models need an API key |
| Deploy | Blueprint and config ready; rehearsed from a fresh clone; needs a Render and a Vercel account |
| Agreement study (kappa) | Labelling page and script ready; needs two people |
| Adaption matcher | Dataset export ready; no model trained |
| Pilot with students, instructor mode | Not started; after the submission |

## Before Dec 25, 5:00 pm EST

1. ~~Deploy, then run the judge path against the live site.~~ Done Dec 25: https://referee-gym.vercel.app, judge path 3 of 3 passed.
2. Record the video from [VIDEO_SCRIPT.md](VIDEO_SCRIPT.md).
3. Fill in the video link in [DEVPOST.md](DEVPOST.md) and submit.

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
