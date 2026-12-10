# Referee Gym

Referee Gym seeds provable flaws into real papers and grades your peer review against them — so students learn to catch what AI reviewers miss.

![The red pen: a planted causal claim struck through, the authors' words written back in, and the code's proof beside it](docs/screenshots/4-red-pen.png)

## Try it in a minute

1. Open the site and choose **Start practice paper**. No sign-up.
2. Select a sentence and press <kbd>C</kbd> to comment on it, or choose **Load a sample review**.
3. Choose **Submit review** and watch it being graded.
4. Read your scorecard, then choose **Show me every change**: the red pen walks through each planted flaw, writes the authors' original words back in, and shows how code proved the flaw is real.

## Why

Peer review is learned by doing it, and students rarely get to, because nobody knows what a paper's real problems are. So there is nothing to grade against. Referee Gym takes real open-access papers, plants flaws whose existence is proven by code, and grades a review against that answer key. Each flaw comes with an explanation and a “next time” habit.

## How it works

- **34 real papers**, all CC BY, from psychology, public health, medicine, education and nursing. Each page is watermarked, names the authors and links to the published article.
- **Ten kinds of planted flaw**, all rule-based: a p-value that doesn't follow from its test statistic, a percentage that doesn't match its count, a sample size that changes between abstract and body, an abstract that reverses a result, a promised outcome never reported, a causal claim in an observational study, and missing randomisation, sample-size justification or causal caveats. An edit is kept only if an oracle proves it in the final paper.
- **A grader that admits doubt.** A small local model decides most verdicts. Close calls go to an AI judge, which must quote the review word for word. The judge is a chain of free tiers: Gemini, then Groq, then OpenRouter, so one rate limit doesn't stop grading. When neither is sure, the flaw is marked “needs a human look”, left out of the score, and the student settles it.
- **A skill model** rates you per flaw class and picks the paper that trains your weakest one.

More in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## The numbers

Every number below comes from a script in [`eval/`](eval) and is published on the site's /proof page. The comments in the grader studies are synthetic; agreement with human markers has not been measured yet.

| Study | Result |
| --- | --- |
| Planted flaws re-proved on the final papers | 155 of 155; 0 false fires on the unchanged papers; 34 of 34 papers rebuilt byte-identically |
| Grader on 408 simulated reviews, no AI judge | Decided 87.4% of verdicts on its own, 97.3% accurate when it did |
| Prompt injection, keyword stuffing | 0 flaws credited |
| Grading time | 2.6 ms median per review on a laptop, before any AI judge call |

See [docs/MODEL_CARD.md](docs/MODEL_CARD.md) and [docs/LIMITATIONS.md](docs/LIMITATIONS.md) for what these do and don't show.

## Run it locally

Needs Python 3.12 with [uv](https://docs.astral.sh/uv/), Node 24 with pnpm, and Postgres.

```bash
createdb refgym_dev && createdb refgym_test
```

```bash
make setup
```

```bash
make dev
```

The site runs on http://localhost:3000 and the API on http://localhost:8000. Everything works without an AI key; close calls go to “needs a human look” instead of the judge. To turn the judge on, copy [`services/api/.env.example`](services/api/.env.example) to `services/api/.env` and add any free key (Gemini, Groq, OpenRouter or Mistral), or point `OLLAMA_URL` at a local Ollama for a judge with no limits at all.

| Command | What it does |
| --- | --- |
| `make check` | Lint, strict types, tests with the 85% coverage floor, site lint, types and unit tests |
| `make e2e` | The judge path in Chrome on desktop and phone, with axe |
| `make eval` | Re-runs every published study and refreshes /proof |
| `make baseline` | Blind AI reviewers on every paper (needs at least one AI key; waits out rate limits and resumes from its cache) |
| `make agreement LABELS=labels.json` | Cohen's kappa from the blind labelling page |
| `make adaption` | Exports comment–flaw pairs as JSONL for training a matcher with Adaption |

## Deploy

- **API:** Render, from [`render.yaml`](render.yaml). Set `DATABASE_URL`, `WEB_ORIGIN` and at least one of `GEMINI_API_KEY`, `GROQ_API_KEY` or `OPENROUTER_API_KEY` in the dashboard.
- **Site:** Vercel, root directory `apps/web`. Set `API_URL` to the Render URL and `NEXT_PUBLIC_SITE_URL` to the site's own URL.
- **Database:** any Postgres; migrations run on start-up.
- **Keep warm:** set the repository variable `API_URL` and [`.github/workflows/keep-warm.yml`](.github/workflows/keep-warm.yml) pings the API every ten minutes.

## Built with

- **Google Gemini** (`gemini-4-hydrogen`) is the first choice for the AI judge and the blind AI reviewer. When its free tier is rate limited, the judge moves on to Groq (`openai/gpt-oss-120b`) and OpenRouter's free models; any OpenAI-compatible server, a local Ollama included, can be added in `JUDGE_MODELS`. The grader works with none of them, and every call is cached and capped per day.
- **Adaption:** `make adaption` exports the grader's training pairs in JSONL for training a custom matcher there. That model has not been trained yet.

## Licence

Code: MIT, see [LICENSE](LICENSE). Papers: each is a modified copy of a CC BY article, credited on its page; the planted flaws are ours, not the authors'.
