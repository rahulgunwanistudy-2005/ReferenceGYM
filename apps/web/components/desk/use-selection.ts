import { useEffect, useState, type RefObject } from "react";

export interface Passage {
  quote: string;
  leaf_ids: string[];
  /** Where to float the button, relative to the container. */
  top: number;
  left: number;
}

const MAX_QUOTE = 600;

function read(container: HTMLElement): Passage | null {
  const selection = document.getSelection();
  if (!selection || selection.isCollapsed || selection.rangeCount === 0) return null;
  const range = selection.getRangeAt(0);
  if (!container.contains(range.commonAncestorContainer)) return null;
  const quote = selection.toString().replace(/\s+/g, " ").trim().slice(0, MAX_QUOTE);
  if (!quote) return null;
  const leaves = [...container.querySelectorAll<HTMLElement>("[data-leaf]")];
  const leaf_ids = leaves.filter((el) => range.intersectsNode(el)).map((el) => el.dataset.leaf ?? "");
  if (leaf_ids.length === 0) return null;
  const box = range.getBoundingClientRect();
  const frame = container.getBoundingClientRect();
  return {
    quote,
    leaf_ids: leaf_ids.slice(0, 40),
    top: box.top - frame.top,
    left: Math.max(0, Math.min(box.left - frame.left + box.width / 2, frame.width)),
  };
}

/** The passage of the paper the reader has selected, if any. */
export function useSelection(container: RefObject<HTMLElement | null>): Passage | null {
  const [passage, setPassage] = useState<Passage | null>(null);
  useEffect(() => {
    const update = () => setPassage(container.current ? read(container.current) : null);
    document.addEventListener("selectionchange", update);
    return () => document.removeEventListener("selectionchange", update);
  }, [container]);
  return passage;
}
