import Link from "next/link";
import { Hero } from "@/components/hero/hero";
import { CaughtMark, DeleteMark, InsertMark } from "@/components/marks";
import evalJson from "@/data/eval.json";
import heroJson from "@/data/hero.json";
import { PITCH } from "@/lib/copy";
import { PRACTICE_ID } from "@/lib/data";
import styles from "./page.module.css";

const FACTS = [
  {
    figure: "84%",
    text: "of surveyed researchers had no formal training in peer review before they started doing it.",
    source: "Willis et al., PLOS ONE 2023",
    href: "https://pmc.ncbi.nlm.nih.gov/articles/PMC10337866/",
    detail: "144 of 171 respondents",
  },
  {
    figure: "21%",
    text: "of reviews at one major AI conference were flagged as fully written by AI.",
    source: "Pangram, ICLR 2026 analysis",
    href: "https://www.pangram.com/blog/pangram-predicts-21-of-iclr-reviews-are-ai-generated",
    detail: "15,899 reviews",
  },
  {
    figure: "7 of 7",
    text: "planted errors that every AI reviewer missed were omissions: things the paper should have said and didn’t.",
    source: "Litvak, arXiv 2611.12820",
    href: "https://arxiv.org/abs/2611.12820",
    detail: "100 planted errors, 93 found by at least one system",
  },
];

const STEPS = [
  {
    icon: DeleteMark,
    title: "We plant the flaws",
    text: "Code edits a real open-access paper: a p-value that doesn’t follow, a count that doesn’t add up, a sentence quietly removed. Code then proves each change is wrong before anyone sees it.",
  },
  {
    icon: InsertMark,
    title: "You review it",
    text: "Read it as a referee would. Select a passage, say what’s wrong and why. Nothing tells you how many flaws there are.",
  },
  {
    icon: CaughtMark,
    title: "The red pen shows you",
    text: "Your review is graded flaw by flaw, quoting your own words. Then every change appears in red with the arithmetic behind it and a habit that would have caught it.",
  },
];

const { injection_validity: oracle, simulated_reviews: sim, adversarial } = evalJson;
const planted = heroJson.flaws.length;
const pct = (x: number) => `${(x * 100).toFixed(1)}%`;

// Every figure here is read from the eval results, which the scripts in eval/ regenerate.
const PROOF = [
  {
    figure: `${oracle.flaws_proven} of ${oracle.flaws}`,
    text: "planted flaws proven wrong by code, on the paper as students see it.",
  },
  {
    figure: String(oracle.oracle_fired_on_unchanged_paper),
    text: "times those checks fired on the unchanged published papers.",
  },
  {
    figure: pct(sim.accuracy_when_decided),
    text: `of the grader’s sure verdicts were right, across ${sim.reviews} simulated reviews.`,
  },
  {
    figure: String(adversarial.attacks.prompt_injection.credited_caught),
    text: "flaws credited to reviews that tried to talk the grader into a pass.",
  },
];

export default function Landing() {
  return (
    <>
      <section className={`page ${styles.top}`}>
        <div className={styles.lead}>
          <h1>
            Real papers, real mistakes.
            <span className={styles.second}> Planted on purpose.</span>
          </h1>
          <p className={styles.pitch}>{PITCH}</p>
          <div className={styles.actions}>
            <Link href={`/papers/${PRACTICE_ID}`} className="button" prefetch>
              Start practice paper
            </Link>
            <Link href="/proof" className="button" data-quiet="">
              See the proof
            </Link>
          </div>
          <p className={`muted ${styles.small}`}>No sign-up. Takes one minute with the sample review.</p>
        </div>
        <div className={`stage ${styles.stage}`}>
          <p className={styles.chip} aria-hidden="true">
            <DeleteMark size={16} className={styles.chipRed} /> {planted} planted changes
          </p>
          <Hero />
          <p className={`${styles.chip} ${styles.chipLow}`} aria-hidden="true">
            <CaughtMark size={16} className={styles.chipGreen} /> Each one proven by code
          </p>
        </div>
      </section>

      <section className={`page ${styles.facts}`} aria-label="Why this matters">
        {FACTS.map((f) => (
          <div key={f.figure} className="card">
            <p className={styles.figure}>{f.figure}</p>
            <p>{f.text}</p>
            <p className={styles.source}>
              <a href={f.href}>{f.source}</a>, {f.detail}
            </p>
          </div>
        ))}
      </section>

      <section className={`page ${styles.how}`}>
        <div className={styles.howHead}>
          <h2>
            From a real paper
            <span className={styles.second}> to the habit that catches it.</span>
          </h2>
          <Link href={`/papers/${PRACTICE_ID}`} className="button" data-quiet="">
            Try it now
          </Link>
        </div>
        <div className={styles.howBody}>
          <figure className={`stage ${styles.sample}`}>
            <div className={`sheet ${styles.comment}`}>
              <p className={styles.quote}>“…having children was positively associated with BLS knowledge (β = −2.31)”</p>
              <p>A negative coefficient can’t be a positive association. Either the sign or the word is wrong.</p>
              <p className={styles.verdict}>
                <CaughtMark size={18} /> Names the number and the contradiction
              </p>
            </div>
            <figcaption className={styles.sampleCaption}>
              A comment on one of the planted changes in the abstract above.
            </figcaption>
          </figure>
          <ol className={styles.steps}>
            {STEPS.map(({ icon: Icon, title, text }, i) => (
              <li key={title}>
                <span className={styles.step}>{i + 1}</span>
                <div>
                  <h3>
                    <Icon size={22} className={styles.icon} /> {title}
                  </h3>
                  <p>{text}</p>
                </div>
              </li>
            ))}
          </ol>
        </div>
      </section>

      <section className={styles.band}>
        <div className="page">
          <h2>
            Every number is earned.
            <span className={styles.secondDark}> Nothing here is hard-coded.</span>
          </h2>
          <dl className={styles.proof}>
            {PROOF.map((p) => (
              <div key={p.text}>
                <dt>{p.figure}</dt>
                <dd>{p.text}</dd>
              </div>
            ))}
          </dl>
          <p className={styles.bandNote}>
            Comments in the simulated reviews were written for this project, so they measure wording, not agreement
            with human graders. <Link href="/proof">Read how each figure is made</Link> or{" "}
            <Link href="/limits">what the grader can’t do</Link>.
          </p>
        </div>
      </section>
    </>
  );
}
