# Referee Gym

Referee Gym seeds provable flaws into real papers and grades your peer review against them — so students learn to catch what AI reviewers miss.

![The red pen steps through six planted flaws, striking out each change, writing the authors' words back in and showing the code's proof](docs/screenshots/red-pen.gif)

## Try it in a minute

1. Open [referee-gym.vercel.app](https://referee-gym.vercel.app) and choose **Start practice paper**. No sign-up.
2. Select a sentence and press <kbd>C</kbd> to comment on it, or choose **Load a sample review**.
3. Choose **Submit review** and watch it being graded.
4. Read your scorecard, then choose **Show me every change**: the red pen walks through each planted flaw, writes the authors' original words back in, and shows how code proved the flaw is real.

## Why

- **Few reviewers are ever trained.** In a survey of biomedical researchers, 144 of 171 (84%) had no formal training in peer review, and 111 of 147 said training was hard to find or reach ([PLOS ONE, 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC10337866/)).
- **Reviewing is drifting to AI.** Pangram's detector flagged 21% of ICLR 2026 reviews as fully AI-generated ([Pangram](https://www.pangram.com/blog/pangram-predicts-21-of-iclr-reviews-are-ai-generated)).
- **AI misses what isn't there.** Of 100 errors planted in 10 papers, seven were caught by no AI system, and all seven were omissions ([Litvak, 2026](https://arxiv.org/abs/2611.12820)).

Reviewing is learned by doing it, and programmes such as the [ICSE 2026 Shadow PC](https://arxiv.org/abs/2607.20396) show that deliberate practice can be run at scale, with people giving the feedback. Practising alone is harder, because nobody has the answer key to a real paper. Referee Gym makes one. It takes real open-access papers, plants flaws whose existence is proven by code, and grades a review against that answer key. Each flaw comes with an explanation and a “next time” habit.

## How it works

- **34 real papers**, all CC BY, from psychology, public health, medicine, education and nursing. Each page is watermarked, names the authors and links to the published article.
- **Ten kinds of planted flaw**, all made by rules, never by a model. An edit is kept only if an oracle proves it in the finished paper.
- **A grader that admits doubt.** A small local model decides most verdicts. Close calls go to an AI judge, which must quote the review word for word. The judge is a chain of free tiers: Gemini, then Groq, then OpenRouter, so one rate limit doesn't stop grading. When neither is sure, the flaw is marked “needs a human look”, left out of the score, and the student settles it.
- **A skill model** rates you per flaw class and picks the paper that trains your weakest one.

More in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

| Planted flaw | How code proves it | Planted |
| --- | --- | --- |
| The p-value does not follow from its test statistic | Recomputes p from the statistic and its degrees of freedom, across every rounding | 18 |
| The mean is impossible for this sample size | Shows no set of whole-number answers can average to the printed mean | 0 |
| The sample size changes between the abstract and the body | Compares the abstract's sample size with the body's | 29 |
| The percentage does not match its count | Divides the count by the total | 33 |
| The paper never says how people were randomised | Searches for a randomisation method: found before the edit, gone after, with the paper still claiming to be randomised | 6 |
| The sample size is never justified | Searches for a justification: found before the edit, gone after | 11 |
| The paper never admits its design cannot show cause | Searches for the caveat: found before the edit, gone after | 12 |
| A promised outcome is never reported | Searches the results for a promised outcome: found before the edit, gone after | 2 |
| A causal claim from correlational data | Confirms a causal claim now sits in a study that assigned nobody to anything | 30 |
| The abstract reverses a result | Confirms the abstract and the results now point in opposite directions | 14 |

## The numbers

Every number below comes from a script in [`eval/`](eval) and is published on the site's /proof page. The comments in the grader studies are synthetic; agreement with human markers has not been measured yet.

| Study | Result |
| --- | --- |
| Planted flaws re-proved on the final papers | 155 of 155; 0 false fires on the unchanged papers; 34 of 34 papers rebuilt byte-identically |
| Grader on 408 simulated reviews, no AI judge | Decided 87.0% of verdicts on its own, 97.3% accurate when it did |
| Prompt injection, keyword stuffing | 0 flaws credited |
| One small AI model reviewing all 34 papers blind (`qwen2.5:3b`, run on a laptop) | Of 155 flaws: 1 caught, 4 partly, 116 missed, 34 undecided. It says nothing about stronger models |
| Grading time | 2.9 ms median per review on a laptop, before any AI judge call |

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
| `make screenshots`, `make gif` | Re-capture the images in this README (the GIF needs ffmpeg) |
| `make eval` | Re-runs every published study and refreshes /proof |
| `make baseline` | Blind AI reviewers on every paper (needs at least one AI key; waits out rate limits and resumes from its cache) |
| `make agreement LABELS=labels.json` | Cohen's kappa from the blind labelling page |
| `make adaption` | Exports comment–flaw pairs as JSONL for training a matcher with Adaption |

## Deploy

- **API and database:** Render, from [`render.yaml`](render.yaml), both on the free plan. Set `WEB_ORIGIN` and at least one of `GEMINI_API_KEY`, `GROQ_API_KEY` or `OPENROUTER_API_KEY` in the dashboard.
- **Site:** Vercel, root directory `apps/web`. Set `API_URL` to the Render URL and `NEXT_PUBLIC_SITE_URL` to the site's own URL.
- **Database:** the blueprint creates a free Render Postgres, which expires after 30 days. Any other Postgres works through `DATABASE_URL`; migrations run on start-up.
- **Checking a deployment:** `BASE_URL=https://referee-gym.vercel.app pnpm e2e --project=desktop` runs the browser tests against the live site instead of local servers.
- **Cold starts:** Render's free servers sleep after 15 idle minutes and take about a minute to wake. Every page asks the API to wake as soon as it opens, and the review desk says so if it is still starting.

## Built with

- **Google Gemini** (`gemini-4-hydrogen`) is the first choice for the AI judge and the blind AI reviewer. When its free tier is rate limited, the judge moves on to Groq (`openai/gpt-oss-120b`) and OpenRouter's free models; any OpenAI-compatible server, a local Ollama included, can be added in `JUDGE_MODELS`. The grader works with none of them, and every call is cached and capped per day.
- **Adaption:** `make adaption` exports the grader's training pairs in JSONL for training a custom matcher there. That model has not been trained yet.

## Licence

Code: MIT, see [LICENSE](LICENSE). Papers: each is a modified copy of a CC BY article, credited on its page; the planted flaws are ours, not the authors'.
