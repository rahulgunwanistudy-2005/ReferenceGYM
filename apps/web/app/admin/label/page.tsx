import type { Metadata } from "next";
import { LabelDesk } from "./label-desk";

export const metadata: Metadata = { title: "Label reviews", robots: { index: false } };

export default function LabelPage() {
  return (
    <div className="page prose">
      <h1>Label reviews</h1>
      <p>
        For the agreement study. You see one planted flaw and one student’s whole review, and decide whether the
        review found it. The grader’s own verdict is hidden so it can’t sway you.
      </p>
      <LabelDesk />
    </div>
  );
}
