# Video script

Target 3:20; Devpost asks for 2 to 4 minutes. About 430 spoken words, so there is room to breathe. Record at 1440 × 900 with the deployed site, browser chrome hidden, notifications off.

## Before recording

- Open the site once so the API is awake, then use a fresh private window.
- Rehearse the live loop twice. Don't speed up or cut the grading: it is real, and it is quick.
- Check every spoken number against /proof on the day.

## Script

| Time | On screen | Say |
| --- | --- | --- |
| 0:00 | Landing page. Slowly scroll to the three facts | "Science runs on peer review. But in one survey of biomedical researchers, eighty-four percent had never been trained to do it. And at one major AI conference, a detector flagged one review in five as written entirely by AI." |
| 0:15 | Back to the live abstract at the top. Click the planted sentence | "This is Referee Gym. It plants provable flaws in real papers, and grades your review against them." |
| 0:28 | **Start practice paper**. Scroll through the paper, pause on the watermark | "This is a real published study, with its authors credited, and with errors we put there. It doesn't tell me how many." |
| 0:40 | Select "caused higher odds of underperformance", press C, type a comment | "Here it says breakfast habits *caused* lower grades. But this is a survey, taken once. It can't show cause. So I say so." |
| 0:58 | **Load a sample review**, then **Submit review**. Let the progress run | "I'll fill in the rest of a review, and submit. This is live." |
| 1:08 | Scorecard. Point to caught, missed, needs a human look | "Two caught. Some missed. And on one, the grader says it isn't sure, so it leaves it out of my score and asks a person. We'd rather it admit doubt than guess." |
| 1:22 | **Show me every change**, **Start the red pen**. Step through slowly | "Now the red pen. Every change we made, struck out, with the authors' own words written back in." |
| 1:40 | Stop on an omission, where text is restored in a gap | "This is the hard kind. Nothing here is wrong. Something is *missing*. In a published test of AI reviewers, every error that no system caught was one of these." |
| 1:55 | Point to "How code proved it" | "And this is why you can trust the answer key. No AI decides what counts as a flaw. Code makes the change, and separate code has to prove it, or it's thrown away." |
| 2:15 | /proof, first section | "One hundred and fifty-five planted flaws. All of them proven, and the same checks never fired on the original papers." |
| 2:28 | /proof, simulated reviews, then gaming table | "On simulated reviews the grader settles eighty-seven percent of verdicts by itself, and is right on ninety-seven percent of those. We also attacked it. Prompt injection earns nothing. Listing every flaw at once earns nothing." |
| 2:46 | /limits | "It has limits, and we publish them. We wrote those test reviews ourselves, so comparing it with human markers comes next. And a score here shouldn't grade a student unless a person has read the review." |
| 3:02 | Progress page with the radar | "Every review updates your rating in four skills, and picks the paper that trains your weakest one." |
| 3:12 | Landing page, pitch in view | "Referee Gym. So students learn to catch what AI reviewers miss." |

## If something goes wrong

- **Grading waits for the API to wake:** stop, wait for the scorecard, and start again from the paper.
- **The score differs from the script:** say what is on screen. The AI judge, when switched on, can settle a close call that the matcher leaves open.
- **Long:** cut the progress page first, then the landing scroll. Keep the red pen and the limits.
