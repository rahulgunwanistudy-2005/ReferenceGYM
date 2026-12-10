"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, type NextResponse } from "@/lib/api";
import { CLASS_NAMES } from "@/lib/copy";
import styles from "./review.module.css";

/** The unseen paper the skill model expects to stretch this reader most. */
export function NextPaper() {
  const [next, setNext] = useState<NextResponse | null>(null);
  useEffect(() => {
    api.next().then(setNext, () => setNext(null));
  }, []);
  if (!next?.item) return null;
  const weakest = next.weakest ? (CLASS_NAMES[next.weakest] ?? next.weakest).toLowerCase() : null;
  return (
    <section className={styles.next}>
      <h2>Your next paper</h2>
      <p>
        <Link href={`/papers/${next.item.id}`}>{next.item.title}</Link>
      </p>
      <p className="muted">
        Picked to stretch you without swamping you{weakest && `, with more practice at ${weakest}`}. About{" "}
        {next.item.minutes} minutes.
      </p>
    </section>
  );
}
