"use client";

import { RedPen } from "@/components/review/red-pen";
import { useReview } from "@/components/review/review-context";
import { usePaper } from "@/components/review/use-paper";

export default function RevealPage() {
  const { card, flaws } = useReview().review;
  const paper = usePaper(card.item_id);
  const grades = new Map(card.grades.map((g) => [g.flaw_id, g]));
  const caught = card.grades.filter((g) => !g.abstained && g.verdict !== "missed").length;

  if (paper === "error") return <p className="page error">The paper didn’t load. Refresh to try again.</p>;
  if (!paper) return <p className="page muted">Opening the paper.</p>;
  return (
    <RedPen
      paper={paper}
      flaws={flaws}
      grades={grades}
      intro={
        <>
          <h2>
            We made {flaws.length} changes to this paper. You found {caught}.
          </h2>
          <p>
            The red pen goes through them in reading order. Each one is struck out, the authors’ own words are
            written back in, and beside it is the working code used to prove the change is wrong.
          </p>
        </>
      }
    />
  );
}
