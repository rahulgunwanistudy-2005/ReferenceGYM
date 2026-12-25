import type { Metadata } from "next";
import Link from "next/link";
import { catalogue, PRACTICE_ID } from "@/lib/data";
import styles from "./papers.module.css";

export const metadata: Metadata = {
  title: "Papers",
  description: "Real open-access papers with provable flaws planted in them.",
};

const fields = [...new Set(catalogue.map((p) => p.field))].sort();

export default function Papers() {
  return (
    <div className="page">
      <h1 className={styles.title}>Papers to review</h1>
      <p className={styles.intro}>
        {catalogue.length} real papers, each altered for training. Each hides planted flaws, and we don’t say how many.
        Start with the practice paper if this is your first time.
      </p>
      {fields.map((field) => (
        <section key={field} className={styles.field}>
          <h2>{field}</h2>
          <ul>
            {catalogue
              .filter((p) => p.field === field)
              .map((p) => (
                <li key={p.id} data-practice={p.id === PRACTICE_ID || undefined}>
                  {p.id === PRACTICE_ID && <p className={styles.badge}>Practice paper, with a sample review</p>}
                  <Link href={`/papers/${p.id}`} prefetch={false}>
                    {p.title}
                  </Link>
                  <p>
                    {p.journal} {p.year}. About {p.minutes} minutes.
                  </p>
                </li>
              ))}
          </ul>
        </section>
      ))}
    </div>
  );
}
