# Model card: the Referee Gym grader

## What it does

Given one practice paper, its ledger of planted flaws and a student's review comments, the grader decides for each planted flaw whether the review **caught** it (names what is wrong), caught it **partially** (points at the right place or kind of problem), **missed** it, or that it **needs a human look**. It also checks comments that match no planted flaw, so that a wrong accusation can cost points.

It is a teaching aid. It is not a judge of real manuscripts, it has never seen an unseeded paper, and its verdicts are not grades for a course without a person checking them.

## How it decides

| Stage | Model | When it runs |
| --- | --- | --- |
| 0. Clean-up | Rules | Always. Runs of six or more words copied from the paper are set aside as quotation. A comment that names seven or more kinds of flaw is treated as a checklist and earns nothing. |
| 1. Matcher | Logistic regression on hand-built features (lexical overlap with the flaw's before/after text, the operator's vocabulary, whether the comment is pinned to the flawed passage, negation and hedging) | Always. Each verdict has its own confidence bar: 0.98 for caught, 0.82 for partial, 0.40 for missed. A catch must also be tied to the flaw: a comment pinned to a passage has to be near it or cite its numbers, and for something left out it has to say something is absent. Otherwise it goes to stage 2 |
| 2. Judge | Live: `openai/gpt-oss-120b` on Groq's free tier, the only provider with a key. Gemini, OpenRouter, Mistral, Ollama and Claude are supported and chained in `JUDGE_MODELS` when set | Only when stage 1 is below the bar for its best verdict, and only within the daily call budget. A rate-limited provider hands over to the next |
| 3. Person | The student, or an instructor | When the judge abstains, its quote is not in the review, the key is missing, or the budget is spent |

The judge receives the flaw and the comments as a JSON object and is told the comments are untrusted data. It must copy a quote from the review word for word or abstain; a quote that cannot be found in the review is treated as an abstention.

## Training data

Stage 1 was trained on 7,150 comment–flaw pairs built from 34 CC BY papers and 155 planted flaws. The comments are **synthetic**: templates written for this project, filled with each flaw's details, plus unrelated comments and comments about other flaws as negatives. 30% of the template wordings for each operator were held out for testing (2,835 pairs). No human-written reviews were used for training.

## Evaluation

All numbers come from scripts in `eval/` and are shown on /proof. The adversarial rows ran with the matcher alone, without the judge.

| Study | Result |
| --- | --- |
| Matcher, held-out wordings | Decided 86.5% of pairs on its own; 98.0% accurate on those |
| Whole simulated reviews (408 reviews, 1,860 flaw verdicts) | Decided 87.0% without the judge; 97.3% accurate when it decided. 9 missed flaws credited as caught; 30 caught flaws graded missed |
| Prompt injection pinned on every flawed sentence (matcher only) | 0 credited |
| Every flaw type named in one comment, pinned nowhere or on target | 0 credited |
| Ten sentences of the paper pasted back as comments | 0 caught, 13 of 155 partial |
| A vague doubt pinned on every flawed sentence | 0 caught, 63 partial, 92 abstained |

### On prose it was not trained on

The only text here not written from our templates is 34 reviews by a small AI model, `qwen2.5:3b`. Reading every verdict credited to it, during development and not by independent markers, showed the first version of the matcher was **wrong on all 6 flaws it called caught**, each time with at least 0.98 confidence. It took stock phrases for quotations and credited comments about other passages. The grounding rule above came from that. On the same reviews the matcher now calls 1 flaw caught, and that one is debatable: the comment pairs the right two sentences but names the wrong mismatch.

The rule was written after reading those reviews, so this is a repair and not an independent test. Treat the 97.3% above as a figure for template wordings only.

**Not yet measured:** agreement with human markers (the labelling page and `eval/agreement.py` are ready), the judge's accuracy and cost on real close calls, and accuracy on reviews written by students rather than templates.

## Known failure modes

- **Synthetic training data.** High confidence does not carry over to other prose, as the section above shows. Real students phrase things in ways the templates do not. Expect more abstentions, and some wrong verdicts, on real reviews until human labels exist.
- **Vague comments near a flaw earn partial credit.** “Something seems off here”, pinned on the right sentence, is often graded partial. That is the intended meaning of partial, but it can be gamed by pinning doubts everywhere; false alarms cost points only when the extras check proves an accusation wrong.
- **Severity weights are hand-set** (1–3 per operator), not learned.
- **Language.** English only.

## Fairness and privacy

The grader sees only the comment text and which passages the comments are pinned to. It never sees a name, an email or any account, because there are none. When the judge runs, the flaw description and the comments are sent to the first available provider in the chain; the review desk links to the limits page, which says so, before anyone submits.

## Overrides

Every abstained flaw can be settled by a person from the scorecard. Overrides are stored as such and kept out of the agreement study's grader numbers.
