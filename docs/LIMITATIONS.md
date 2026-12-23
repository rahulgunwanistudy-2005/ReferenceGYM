# Limitations

The same points, in plainer words, are on the site at /limits. Numbers are on /proof.

## Scope

- Referee Gym trains one habit: checking a paper against itself. It plants ten kinds of flaw that code can prove (statistics that do not follow, numbers that disagree, claims that outrun the design, things a paper should say and does not). Real peer review also judges whether the methods suit the question, novelty, ethics and much else. None of that is tested, and a high score does not mean someone is ready to referee.
- Thirty-four papers, all English, all from five fields (psychology, public health, medicine, education, nursing). The skill model has little room to adapt with so few.
- One operator, GRIM (an impossible mean), is implemented and tested but planted in no paper: the extractor finds no mean printed next to its sample size in this set.

## The grader

- **Trained and tested on synthetic comments.** The matcher's training and test comments were written for this project from templates. Agreement with human markers has not been measured yet. Expect more abstentions, and some wrong verdicts, on real reviews: on the first prose it had not been trained on, reviews by a small AI model, the matcher wrongly credited all 6 flaws it called caught. That fault is fixed, but the fix has not been tested on fresh reviews.
- **Abstentions leave the score provisional.** A flaw that needs a human look is left out of recall until someone settles it. A review with many abstentions has a score computed over few flaws.
- **Vague comments on the right sentence earn partial credit.** That is what partial means in the rubric, and the adversarial study shows it: a vague doubt pinned on every flawed sentence averages 42.6 out of 100. It can only be reached by someone who already knows where the flaws are.
- **The checklist rule is a threshold.** A comment that names seven or more kinds of flaw earns nothing. A shorter list is not caught by the rule and is graded like any other comment.
- **Severity weights (1–3) are set by hand**, not learned.
- **The AI judge is only as available as its free tiers.** It tries each configured provider in turn. With no key set, when every provider is rate limited, or after `LLM_DAILY_CALLS` uncached calls in a day, close calls go straight to “needs a human look”.
- **Different judges can disagree.** Which model answers a close call depends on which free tier has room at that moment. The response cache makes each answer repeatable, but a fallback model may judge differently from Gemini, and a small local model is weaker: in a spot check, `qwen2.5:3b` through Ollama graded a clear catch as partial.

## Security and abuse

- **The seeds and code are public.** Anyone determined can rebuild the ledgers. That only cheats the person practising.
- **Rate limits are per address and spoofable.** The limiter keys on the first `X-Forwarded-For` value, which a client can set to anything. It protects the AI budget, not the scores.
- **Prompt injection.** Comments reach the judge as JSON data with an instruction to ignore instructions inside them, and the judge must quote the review. The adversarial study ran without the judge (injected text earned nothing from the matcher); how the judge itself resists injection has not been measured.

## Data and privacy

- No accounts, names or emails. A random id in the `rg_session` cookie links reviews to a browser. Clearing cookies loses progress.
- Review text is stored in Postgres. When the judge runs, the flaw description and the comments go to the first available provider in `JUDGE_MODELS` (by default Google Gemini, then Groq, then OpenRouter). These are free tiers, and their providers may keep or use what they receive. A local Ollama keeps everything on the server.
- Students are told not to put personal information in reviews, but nothing stops them.

## The papers

- Every paper is a real CC BY article, deliberately changed. Every page carries a watermark, names the authors and links to the published article. Reader pages and raw paper files are marked `noindex`. The planted flaws are ours, not the authors'.
- The licence check reads the licence in the article's metadata. A wrongly labelled article upstream would pass.

## Not yet measured

Agreement with human markers (kappa), strong AI reviewers on the same papers (only a 3-billion-parameter model has been run), whether practising improves real reviews, and the judge's cost per review in production. Each has a script or page ready; see [PLAN.md](PLAN.md).
