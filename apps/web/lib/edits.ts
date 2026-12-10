import type { Flaw, Leaf, Mark } from "./types";

export interface Segment {
  text: string;
  tags: Mark[2][];
  /** Set when the segment lies inside the highlighted span. */
  inside: boolean;
}

/** Cut a leaf at every formatting boundary, and at the ends of one highlighted span. */
export function segments(leaf: Leaf, span?: [number, number]): Segment[] {
  const marks = leaf.marks ?? [];
  const cuts = new Set([0, leaf.text.length, ...(span ?? [])]);
  for (const [start, end] of marks) cuts.add(start).add(end);
  const points = [...cuts].filter((p) => p >= 0 && p <= leaf.text.length).sort((a, b) => a - b);
  return points.slice(1).map((end, i) => {
    const start = points[i];
    return {
      text: leaf.text.slice(start, end),
      tags: marks.filter(([s, e]) => s <= start && e >= end).map(([, , tag]) => tag),
      inside: span !== undefined && start >= span[0] && end <= span[1],
    };
  });
}

/** What the sentence said before the edit, limited to the words that changed. */
export function originalText(flaw: Pick<Flaw, "before" | "after" | "start" | "end">): string {
  const tail = flaw.after.length - flaw.end;
  return flaw.before.slice(flaw.start, flaw.before.length - tail);
}
