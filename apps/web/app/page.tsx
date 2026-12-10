import Link from "next/link";
import { Hero } from "@/components/hero/hero";
import { CaughtMark, DeleteMark, InsertMark } from "@/components/marks";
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

export default function Landing() {
  return (
    <>
      <section className={`page ${styles.top}`}>
        <div className={styles.lead}>
          <h1>Real papers, real mistakes, planted on purpose.</h1>
          <p className={styles.pitch}>{PITCH}</p>
          <div className={styles.actions}>
            <Link href={`/papers/${PRACTICE_ID}`} className="button" prefetch>
              Start practice paper
            </Link>
            <p className="muted">No sign-up. Takes one minute with the sample review.</p>
          </div>
        </div>
        <Hero />
      </section>

      <section className={`page ${styles.facts}`} aria-label="Why this matters">
        {FACTS.map((f) => (
          <div key={f.figure}>
            <p className={styles.figure}>{f.figure}</p>
            <p>{f.text}</p>
            <p className={styles.source}>
              <a href={f.href}>{f.source}</a>, {f.detail}
            </p>
          </div>
        ))}
      </section>

      <section className={`page ${styles.how}`}>
        <h2>How it works</h2>
        <ol>
          {STEPS.map(({ icon: Icon, title, text }) => (
            <li key={title}>
              <Icon size={34} className={styles.icon} />
              <div>
                <h3>{title}</h3>
                <p>{text}</p>
              </div>
            </li>
          ))}
        </ol>
      </section>
    </>
  );
}
