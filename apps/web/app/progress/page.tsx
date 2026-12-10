"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { NextPaper } from "@/components/review/next-paper";
import { api, type SkillsResponse } from "@/lib/api";
import { CLASS_NAMES } from "@/lib/copy";
import styles from "./progress.module.css";

const LOW = 800;
const HIGH = 1600;
const START = 1200;
const SIZE = 320;
const CENTRE = SIZE / 2;
const RADIUS = 110;

const point = (i: number, n: number, rating: number) => {
  const share = Math.max(0, Math.min(1, (rating - LOW) / (HIGH - LOW)));
  const angle = -Math.PI / 2 + (2 * Math.PI * i) / n;
  return [CENTRE + Math.cos(angle) * RADIUS * share, CENTRE + Math.sin(angle) * RADIUS * share] as const;
};

/** One rating per kind of flaw. The dashed ring is where everyone starts. */
function Radar({ classes }: { classes: SkillsResponse["classes"] }) {
  const n = classes.length;
  const shape = (rating: (i: number) => number) =>
    classes.map((_, i) => point(i, n, rating(i)).join(",")).join(" ");
  return (
    <svg viewBox={`0 0 ${SIZE} ${SIZE}`} className={styles.radar} role="img" aria-labelledby="radar-title">
      <title id="radar-title">Your rating for each kind of flaw, from {LOW} to {HIGH}. Everyone starts at {START}.</title>
      {[0.25, 0.5, 0.75, 1].map((r) => (
        <polygon key={r} points={shape(() => LOW + r * (HIGH - LOW))} className={styles.grid} />
      ))}
      <polygon points={shape(() => START)} className={styles.start} />
      <polygon points={shape((i) => classes[i].rating)} className={styles.you} />
      {classes.map((c, i) => {
        const [x, y] = point(i, n, HIGH + 230);
        return (
          <text key={c.flaw_class} x={x} y={y} textAnchor="middle" dominantBaseline="middle" className={styles.axis}>
            {CLASS_NAMES[c.flaw_class] ?? c.flaw_class}
          </text>
        );
      })}
    </svg>
  );
}

export default function Progress() {
  const [skills, setSkills] = useState<SkillsResponse | "error" | null>(null);
  useEffect(() => {
    api.skills().then(setSkills, () => setSkills("error"));
  }, []);

  if (skills === null) return <p className="page muted">Loading your progress.</p>;
  if (skills === "error") {
    return <p className="page error">Your progress didn’t load. The grader may be waking up; refresh in a minute.</p>;
  }
  if (skills.history.length === 0) {
    return (
      <div className="page prose">
        <h1>Your progress</h1>
        <p>Nothing here yet. Review a paper and your ratings for each kind of flaw will start to move.</p>
        <p>
          <Link href="/papers" className="button">
            Pick a paper
          </Link>
        </p>
      </div>
    );
  }

  return (
    <div className={`page ${styles.layout}`}>
      <h1>Your progress</h1>
      <section className={styles.skills}>
        <Radar classes={skills.classes} />
        <div>
          <table className={styles.table}>
            <caption className="visually-hidden">Ratings by kind of flaw</caption>
            <thead>
              <tr>
                <th scope="col">Kind of flaw</th>
                <th scope="col">Rating</th>
                <th scope="col">Flaws seen</th>
              </tr>
            </thead>
            <tbody>
              {skills.classes.map((c) => (
                <tr key={c.flaw_class}>
                  <th scope="row">{CLASS_NAMES[c.flaw_class] ?? c.flaw_class}</th>
                  <td>{c.rating}</td>
                  <td>{c.attempts}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="muted">
            Ratings work like chess ratings. Catching a flaw that most reviewers miss moves you up more than catching
            an easy one. Everyone starts at {START}. Progress lives in this browser; there is no account.
          </p>
        </div>
      </section>

      <section className={styles.history}>
        <h2>Papers you have reviewed</h2>
        <ol>
          {skills.history.map((h) => (
            <li key={h.review_id}>
              <Link href={`/reviews/${h.review_id}`}>{h.title}</Link>
              <span>
                {h.score} out of 100, recall {Math.round(h.recall * 100)}%
              </span>
            </li>
          ))}
        </ol>
      </section>
      <NextPaper />
    </div>
  );
}
