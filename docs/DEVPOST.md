# Devpost submission

Ready to paste. The images load from `docs/screenshots/devpost/` in this repo, so the page renders on Devpost with no uploads. Every number comes from `eval/results`.

## Project name

Referee Gym

## Elevator pitch

Referee Gym seeds provable flaws into real papers and grades your peer review against them — so students learn to catch what AI reviewers miss.

## Links

- Live demo: https://referee-gym.vercel.app (no sign-up: **Start practice paper**, **Load a sample review**, **Submit review**)
- Source code: https://github.com/rahulgunwanistudy-2005/ReferenceGYM
- Project brief (PDF upload): four pages, the same story with screenshots

## Built with

python, fastapi, sqlalchemy, postgresql, numpy, typescript, next.js, react, groq, gpt-oss-120b, server-sent-events, playwright, vercel, render, europe-pmc, ncbi-e-utilities

## About the project

**In 2024, my first year of college, I helped a professor with his hydraulics experiments, and he gave me published papers to review.** I knew nothing about reviewing. I asked ChatGPT and other AIs for help, and they were not very helpful.

**Referee Gym is peer review practice with a provable answer key.** It plants flaws into real open-access papers, code proves every one is there, and your review is graded flaw by flaw against them. Live now, no sign-up: https://referee-gym.vercel.app

![The red pen walking through planted flaws: each change struck out, the authors' words written back, and the code that proved it](https://raw.githubusercontent.com/rahulgunwanistudy-2005/ReferenceGYM/main/docs/screenshots/devpost/red-pen.gif)

## Inspiration: the problem and who it is for

Not knowing how to review is common: 144 of 171 biomedical researchers surveyed had no formal training in peer review ([PLOS ONE, 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC10337866/)). And AI is no safe stand-in: in a benchmark of 100 planted errors, 7 were caught by no AI system, all of them omissions ([Litvak, 2026](https://arxiv.org/abs/2611.12820)).

Practising is hard because a real paper has no answer key. Referee Gym makes one, and proves it.

**Who it is for:** students and early-career researchers learning to review, and the people who teach them.

## What it does: the user journey (design and UX)

**1. Open a paper, 2. write a review.** A real CC BY study on breakfast, gaming and grades. A note says errors were inserted on purpose; nothing says how many. You comment on the sentences you doubt, or press "Load a sample review".

![The review desk: the paper on the left with its "deliberately inserted errors" note, the review on the right with comments pinned to sentences](https://raw.githubusercontent.com/rahulgunwanistudy-2005/ReferenceGYM/main/docs/screenshots/devpost/review.png)

**3. Get graded flaw by flaw.** The built-in sample review scores 51 out of 100: 2 of 6 planted flaws caught, 1 partly. False alarms count against you.

![Scorecard: 51 out of 100, you caught 2 of 6 planted flaws and partly caught 1](https://raw.githubusercontent.com/rahulgunwanistudy-2005/ReferenceGYM/main/docs/screenshots/devpost/scorecard.png)

Each verdict says what was planted, what you wrote, who decided it and how sure.

![Flaw by flaw: a causal claim caught (decided by the matcher, 99% sure) and a changed sample size missed](https://raw.githubusercontent.com/rahulgunwanistudy-2005/ReferenceGYM/main/docs/screenshots/devpost/flaw-by-flaw.png)

**4. The payoff: the red pen** walks through every change, writes the authors' words back, shows "How code proved it" and gives one habit for next time.

![The red pen on change 1: "caused higher" struck out, "were associated with higher" written back, with the proof and a habit for next time](https://raw.githubusercontent.com/rahulgunwanistudy-2005/ReferenceGYM/main/docs/screenshots/devpost/red-pen.png)

**5. Keep going.** A rating in four skills picks your next paper from 34. On the live site, home to scorecard takes about 20 seconds once the API is awake.

## How it works: technical execution

![Diagram: papers, rule operators and code proofs build the answer key; your review goes to the matcher, the AI judge on close calls only, then the scorecard and red pen](https://raw.githubusercontent.com/rahulgunwanistudy-2005/ReferenceGYM/main/docs/screenshots/devpost/diagram.png)

- **Planting by rules, proving by code:** 34 CC BY papers (JATS XML, pinned by hash and seed). Each flaw type is a rule with an oracle that must prove the flaw in the finished paper, or the edit is dropped (`engine/builder.py`).
- **Grading, stage one:** a logistic regression matcher over 8 features decides most verdicts alone, in milliseconds, with no AI call.
- **Stack:** Next.js and React on Vercel; FastAPI, SQLAlchemy and Postgres on Render, with live progress over server-sent events.

### AI implementation and responsible use

- **AI judge, close calls only:** Groq running `openai/gpt-oss-120b` (the live judge). It must quote the review word for word, or its verdict becomes an abstention (`engine/grader/judge.py`). Gemini, OpenRouter, Mistral, Ollama and Claude are supported in code but have no key on the live API.

Here it is deciding a real close call on the live site. The sample review's vague doubt about a percentage left the matcher unsure, so the judge decided: partial credit, with its reason written down.

![A close call decided by the AI judge: "I am not sure about this percentage" earns partly caught, decided by the AI judge, with its written reason](https://raw.githubusercontent.com/rahulgunwanistudy-2005/ReferenceGYM/main/docs/screenshots/devpost/ai-judge.png)

- **Key design decision: AI never writes the answer key.** Flaws come from rules and are proven by code, so a grade never rests on a model's opinion of the paper.
- **Abstaining is allowed.** If nothing is sure, the flaw is marked "needs a human look" and left out of the score.
- **Anti-gaming and privacy:** copied paper text and checklist comments earn nothing, prompt text is defused, and sessions are anonymous (no name, email or IP). When the judge runs, your comment goes to Groq's free tier, which may keep or use what it receives (`docs/LIMITATIONS.md`).
- **Built with AI help:** I used an AI coding assistant during the build.

## Accomplishments: what I measured

From `eval/results/` (`make eval`), shown on the live /proof page.

| Question | Result |
| --- | --- |
| Are the planted flaws real? | **155 of 155** proven by code; the same checks fired **0** times on the original papers; 34 of 34 papers rebuild byte-identically |
| Can the grader be trusted? | On 408 simulated reviews (1,860 verdicts) the matcher decided **87.0%** alone and was right on **97.3%** of those (matcher only) |
| Can it be gamed? | Prompt injection and keyword stuffing earned **0** credit across 155 flaws each |
| Is it fast? | **2.9 ms** median to grade a review (matcher only, laptop) |
| What does a small AI reviewer catch? | `qwen2.5:3b`, run blind on all 34 papers, caught **1 of 155** and partly caught 4 |

![The live /proof page: every planted flaw proven wrong, with numbers read from the evaluation results](https://raw.githubusercontent.com/rahulgunwanistudy-2005/ReferenceGYM/main/docs/screenshots/devpost/proof.png)

191 Python tests, an 85% coverage floor in CI, CI green.

## Challenges

- **The first grader was easy to fool.** A comment listing every kind of flaw, pinned on the right sentences, earned credit. Now only the reviewer's own words count, and the attack is a permanent test.
- **Unarguable flaws.** Early operators planted changes a careful reader could defend. I cut them back to changes code can prove.

**What I learned:** proof has to come before AI. Once the answer key was certain, everything after it became measurable.

## Limitations and dependencies

- Tested on simulated reviews I wrote, not against human markers. No one else has used it yet, so I make no claim that it improves real reviews.
- The only AI reviewer I ran is a 3-billion-parameter local model; it says nothing about the strongest models.
- A vague doubt pinned on the right sentence can earn partial credit. Nine flaw types are planted; novelty and ethics are not tested. The custom matcher is not trained yet.
- Close calls go to Groq's free tier; if it rate-limits, they show "needs a human look".
- The Render free-tier API sleeps after 15 minutes idle: the first request can take about a minute.

Full list: [/limits](https://referee-gym.vercel.app/limits) and `docs/LIMITATIONS.md`.

## What's next (plans)

- An agreement study with two human markers, then a pilot with students.
- An instructor mode to assign papers and see where a class struggles.
- Train a custom matcher on the exported comment-flaw pairs (export exists; nothing trained yet).

## Try it

![The Referee Gym home page: real papers, real mistakes, planted on purpose](https://raw.githubusercontent.com/rahulgunwanistudy-2005/ReferenceGYM/main/docs/screenshots/devpost/home.png)

- Live: https://referee-gym.vercel.app. No sign-up. Press **Start practice paper**, then **Load a sample review**, then **Submit review**. If the first grade is slow, the API is waking up; wait about a minute.
- Code: https://github.com/rahulgunwanistudy-2005/ReferenceGYM (MIT; the repo is named ReferenceGYM), with a "For judges" map in the README. Papers are CC BY, credited on every page.
