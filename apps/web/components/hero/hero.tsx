"use client";

import { useState } from "react";
import heroJson from "@/data/hero.json";
import { originalText } from "@/lib/edits";
import type { Attribution, Flaw, Leaf } from "@/lib/types";
import { RichText } from "../rich-text";
import styles from "./hero.module.css";

type HeroFlaw = Pick<Flaw, "id" | "leaf_id" | "start" | "end" | "before" | "after" | "title" | "rationale">;
const hero = heroJson as { attribution: Attribution; sentences: Leaf[]; flaws: HeroFlaw[] };
const flawAt = (leafId: string) => hero.flaws.find((f) => f.leaf_id === leafId);

/** A real seeded paragraph. Click the sentence you doubt and the red pen answers. */
export function Hero() {
  const [picked, setPicked] = useState<string[]>([]);
  const [revealed, setRevealed] = useState(false);
  const found = hero.flaws.filter((f) => picked.includes(f.leaf_id));
  const done = revealed || found.length === hero.flaws.length;
  const last = picked.at(-1);
  const pick = (id: string) => !done && setPicked((p) => [...p.filter((x) => x !== id), id]);

  return (
    <figure className={`sheet ${styles.sheet}`}>
      <p className={styles.watermark}>Training material. Contains deliberately inserted errors.</p>
      <p className={styles.task}>
        This is a real abstract. We changed {hero.flaws.length} things in it. Click a sentence you don’t
        believe.
      </p>
      <p className={styles.passage}>
        {hero.sentences.map((s) => {
          const flaw = flawAt(s.id);
          const open = flaw && (done || picked.includes(s.id));
          const wrong = !flaw && picked.includes(s.id);
          return (
            <span key={s.id}>
              {open ? (
                <Corrected leaf={s} flaw={flaw} />
              ) : (
                <span
                  role="button"
                  tabIndex={done ? -1 : 0}
                  aria-disabled={done || undefined}
                  className={styles.sentence}
                  data-cleared={wrong || undefined}
                  onClick={() => pick(s.id)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" || e.key === " ") {
                      e.preventDefault();
                      pick(s.id);
                    }
                  }}
                >
                  {s.text}
                </span>
              )}{" "}
            </span>
          );
        })}
      </p>
      <div className={styles.answer} aria-live="polite">
        {done ? (
          <p>
            {found.length === hero.flaws.length ? "You caught both. " : "Here is what we changed. "}
            {hero.flaws.map((f) => f.rationale).join(" ")}
          </p>
        ) : last ? (
          <p>
            {flawAt(last)
              ? `Caught. ${flawAt(last)?.rationale} One more to find.`
              : "That sentence is as the authors wrote it. Try another."}
          </p>
        ) : (
          <p className="muted">Hint: check each sentence’s words against its own numbers.</p>
        )}
        {!done && (
          <button type="button" className="link" onClick={() => setRevealed(true)}>
            Show me the changes
          </button>
        )}
      </div>
      <figcaption className={styles.credit}>
        Changed from {hero.attribution.authors[0]} et al., “{hero.attribution.title}”,{" "}
        {hero.attribution.journal} {hero.attribution.year},{" "}
        <a href={`https://doi.org/${hero.attribution.doi}`}>original article</a>,{" "}
        <a href={hero.attribution.license_url}>CC BY 4.0</a>.
      </figcaption>
    </figure>
  );
}

function Corrected({ leaf, flaw }: { leaf: Leaf; flaw: HeroFlaw }) {
  return (
    <RichText
      leaf={leaf}
      span={[flaw.start, flaw.end]}
      wrap={(text) => (
        <>
          <del className={styles.struck}>{text}</del> <ins className={styles.inked}>{originalText(flaw)}</ins>
        </>
      )}
    />
  );
}
