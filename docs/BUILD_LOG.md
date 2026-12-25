# Build log

What was built when, and what changed on the way. The commit history has the detail.

## Dec 3: the engine

- Plan, dependencies and licence. Checked the model ids and the Gemini 4 sampling behaviour against Google's documentation before writing any LLM code.
- Ingestion: Europe PMC search for CC BY articles, full-text JATS from NCBI, a document model with stable leaf ids.
- Statistics library: p-values recomputed from test statistics, GRIM, percentages.
- Ten flaw operators, each with an oracle. An early run planted flaws a careful reader could defend as correct, so operators now plant only clean, unmistakable changes, and caveat checks search the whole paper.
- Builder and renderer: every seeded paper rebuilds byte-identically from its seed, and every flaw is re-proved on the final paper.
- 34 CC BY papers pinned by hash and seed.
- Grader: a matcher trained on synthetic comments, a judge that must quote or abstain, and a separate confidence bar for each verdict.
- API: submit, grade with live progress, reveal, override, label. Tests for operators, grader, corpus and API.

## Dec 10: hardening, the site, the evidence

- Attacked the grader before anyone else could. Keyword stuffing earned 21 catches, and 109 when pinned on the flawed sentences; pasting the paper back earned 2. Fixed by grading only the reviewer's own words and treating a list of every flaw type as a checklist. Both attacks now earn nothing, and accuracy on genuine reviews is unchanged.
- Evaluation scripts for injection validity, simulated reviews, adversarial attacks and speed, all published to /proof from `eval/results`.
- The site, designed as a referee's desk: red pen only for planted flaws, green ink for catches, graphite for the student's own comments. Landing page with a live seeded abstract, reader and review desk, live grading, scorecard, the red pen reveal, you and the AI, progress radar, proof, limits, blind labelling.
- Fixed on the way in the browser: a tabular-numbers font setting that spread punctuation, a practice paper id that pointed at the wrong paper, an abstained flaw that also claimed “decided by the matcher”, “1 minutes”, and a coaching line that read badly.
- End-to-end test of the judge path on desktop and phone with axe; screenshots; CI that runs all of it plus dependency audits.
- AI baseline, agreement and Adaption export scripts, ready for keys and people.

## Dec 11: any free AI provider

- The judge became a chain of providers. A rate-limited one hands over to the next at once, so grading doesn't depend on one free tier. Groq, OpenRouter, Mistral, a local Ollama and custom servers share one adapter.

## Dec 23: the submission package

- Lighthouse on a production build: 100 for performance, accessibility and best practices on the four main pages. It also showed that the `noindex` rule for seeded papers was hiding the paper list; fixed, with a test.
- Reading the comparison page before its first real data turned up a dishonest default: a verdict the grader could not decide about an AI reviewer would have been shown as a miss. It now says so, and doesn't count.
- Rehearsed the deployment from a fresh clone against an empty database: 114 MB in memory, against a limit of 512. Render's free Postgres replaced a separate database account.
- Removed the scheduled ping meant to keep the API awake: GitHub ran it hours apart, not every ten minutes. Every page now wakes the API on opening instead.
- Checked every cited statistic against its source. Devpost text, video script and a GIF of the red pen.
- Ran the first blind AI reviewer, a 3-billion-parameter model on a laptop, over all 34 papers. Reading its credited verdicts one by one showed that all 6 "caught" were wrong. Four shared words counted as quoting the flawed sentence, and a comment about one passage could be credited for a flaw in another. A catch now has to be tied to its flaw, or it goes to the judge or a person. The AI's credited catches fell from 6 to 1, while the simulated reviews barely moved (87.4% to 87.0% decided, 97.3% accurate both times).
- Tried adding harder negatives to the training comments as well. They cost most of the correct partial verdicts and fixed nothing more, so they were left out.

## Dec 25: live, and a second look at the design

- Deployed: the API and its database on Render, the site on Vercel. The judge path passed against the live site on desktop and phone.
- The first design read as flat: one grey-green everywhere and little hierarchy. It now uses a cool off-white page, white cards and a forest-green stage that the live abstract and the proof figures sit on. Headings and interface text moved to the sans; papers keep their serif, so the document still reads as the real thing inside the tool. Red still means a planted flaw and nothing else.
- The new home page shows four proof figures, read from the eval results rather than typed in. Lighthouse: 99 to 100 on every category for the home and paper pages; the accessibility checks in the browser tests still pass.
