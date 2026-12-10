import type { FlawGrade } from "@/lib/types";
import { CaughtMark, DeleteMark, QueryMark } from "../marks";
import styles from "./review.module.css";

export function verdictLabel(g: Pick<FlawGrade, "verdict" | "abstained">): string {
  if (g.abstained) return "Needs a human look";
  return { caught: "Caught", partial: "Partly caught", missed: "Missed" }[g.verdict];
}

/** A proofreader's mark and a word, never colour alone. */
export function Verdict({ grade }: { grade: Pick<FlawGrade, "verdict" | "abstained"> }) {
  const kind = grade.abstained ? "query" : grade.verdict;
  const Icon = kind === "query" ? QueryMark : kind === "missed" ? DeleteMark : CaughtMark;
  return (
    <span className={styles.verdict} data-kind={kind}>
      <Icon size={18} />
      {verdictLabel(grade)}
    </span>
  );
}
