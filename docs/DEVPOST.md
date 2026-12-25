# Devpost submission

Ready to paste, one heading per field. Replace every **[ADD …]** before submitting. Every number comes from `eval/results`; re-check them against /proof on the day.

## Project name

Referee Gym

## Elevator pitch

Referee Gym seeds provable flaws into real papers and grades your peer review against them — so students learn to catch what AI reviewers miss.

## Links

- Live demo: **https://referee-gym.vercel.app**. No sign-up. Choose **Start practice paper**, then **Load a sample review** to see the whole loop in a minute.
- Source code: https://github.com/rahulgunwanistudy-2005/ReferenceGYM
- Video: **[ADD video URL]**

## The problem, and who has it

In a survey of biomedical researchers, 144 of 171 (84%) had never been trained in peer review, and 111 of 147 said training was hard to find or reach ([PLOS ONE, 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC10337866/)). Meanwhile reviewing is being handed to AI: Pangram's detector flagged 21% of ICLR 2026 reviews as fully AI-generated ([Pangram](https://www.pangram.com/blog/pangram-predicts-21-of-iclr-reviews-are-ai-generated)).

AI reviewers have a blind spot. In a benchmark of 100 errors planted in 10 papers, seven were caught by no system, and all seven were omissions: things deleted from the paper ([Litvak, 2026](https://arxiv.org/abs/2611.12820)). Noticing what isn't there is still a human skill, and few people get to practise it.

Referee Gym is for students and early-career researchers learning to review, and for whoever teaches them.

## The solution

Practising is hard because there is normally no answer key. We make one.

1. Code takes a real open-access paper and plants flaws in it: a p-value that doesn't follow from its test, a percentage that doesn't match its count, a causal claim in an observational study, a missing sample-size justification.
2. A second piece of code, the oracle, has to prove each flaw exists in the finished paper. If it can't, the edit is thrown away.
3. You read the paper and write a review. Nothing tells you how many flaws there are.
4. Your review is graded flaw by flaw, with false alarms counted against you.
5. The red pen walks through every change, writes the authors' words back in, shows the proof, and gives you one habit to use next time.
6. Your rating in four skills picks the next paper.

## How we use AI

- **A trained matcher** (logistic regression on eight features) decides whether a comment names a planted flaw. It runs in milliseconds, costs nothing, and handles most verdicts alone.
- **An AI judge** gets only the close calls. It must quote the student's own words to give credit, and a quote that isn't in the review counts as no answer. It is a chain of free tiers: Google Gemini (`gemini-4-hydrogen`), then Groq (`openai/gpt-oss-120b`), then OpenRouter (`google/gemma-4-31b-it:free`), or a local model through Ollama. One rate limit doesn't stop grading.
- **Abstaining is a feature.** When neither is sure, the flaw is marked "needs a human look", left out of the score, and settled by the student.
- **AI never writes the answer key.** All ten flaw types are made by rules and proven by code.

## How we built it

Next.js 16 and React 19 for the site, with all 34 papers prerendered. FastAPI, SQLAlchemy and Postgres for the API, with a job queue in Postgres and live progress over server-sent events. A pure-Python engine for parsing, seeding, proving and grading.

The checks run in CI on every push: strict typing, 191 Python tests with 96% coverage of the engine, unit tests for the site, and the whole judge path in a real browser on desktop and phone with accessibility checks.

## What we measured

| Question | Result |
| --- | --- |
| Are the planted flaws real? | 155 of 155 proven by code; the same checks fired 0 times on the original papers |
| Can the grader be trusted? | On 408 simulated reviews it decided 87.0% of verdicts without an AI judge, and was right on 97.3% of those |
| Can it be gamed? | Prompt injection and naming every flaw type at once earned nothing |
| Is it fast? | 2.9 ms median to grade a review on a laptop, before any AI judge call |

The simulated reviews were written by us, so they test wording, not agreement with human markers.

## Challenges

- **Our first grader was easy to fool.** We attacked it before anyone else could. A comment listing every kind of flaw, pinned on the right sentences, was credited with 109 catches. Now only the reviewer's own words count, a list of everything counts as nothing, and the attack is a permanent test.
- **Then it was too kind to fluent nonsense.** We ran a small AI model over all 34 papers and read every flaw it was credited with. All 6 "catches" were wrong: the comments used the right words about the wrong thing. A catch now has to point at the flaw, cite its numbers, or say what is missing. After the fix the model has 1 catch in 155 flaws, and that one is debatable.
- **Planting flaws that are unarguable.** Early versions planted changes a careful reader could defend. We cut every operator back to changes that code can prove.

## What we learned

Proof has to come before AI. Once the answer key was certain, everything after it became measurable, including how often the grader is wrong.

## Limits

- The grader has not yet been compared with human markers, and the fix above has not been tested on fresh reviews.
- The only AI reviewer we ran is a 3-billion-parameter model on a laptop. It says nothing about the strongest ones.
- We have not yet tested whether practice here improves real reviews.
- A vague doubt pinned on exactly the right sentence earns partial credit.
- It trains ten kinds of flaw. Novelty, ethics and fit of method are not tested, and a score here should not grade a student without a person reading the review.
- Review text sent to the AI judge goes to a third-party free tier. There are no accounts and we ask for no personal data.

The full list is in `docs/LIMITATIONS.md` and on the site.

## What's next

An agreement study with two human markers, a pilot with students, and a mode where instructors assign papers and see where a class struggles.

## Built with

python, fastapi, postgresql, sqlalchemy, numpy, typescript, next.js, react, playwright, google-gemini, groq, openrouter, ollama, render, vercel

Trim this list to the services the deployed version really uses.

## Sponsor tools

None of the sponsors' products is used in the submitted build. `make adaption` exports our labelled comment–flaw pairs in JSONL, ready to train a custom matcher with Adaption, but no such model has been trained.

## Screenshots, in order

1. `docs/screenshots/red-pen.gif` or `4-red-pen.png`: a planted causal claim struck out, with the proof beside it
2. `docs/screenshots/1-landing.png`: try it on the landing page
3. `docs/screenshots/2-review-desk.png`: reviewing a paper
4. `docs/screenshots/3-scorecard.png`: graded flaw by flaw
5. `docs/screenshots/5-you-and-ai.png`: you and the AI reviewers
6. `docs/screenshots/6-proof.png`: the evidence

## Before you press submit

- [ ] Live link opens in a private window and the judge path works from start to finish
- [ ] Video is public or unlisted, and 2 to 4 minutes long
- [ ] Numbers above match /proof
- [ ] Team members are listed, and contributions and tools are described accurately (rules 4, 5 and 11)
- [ ] Submitted before Dec 25, 5:00 pm EST
