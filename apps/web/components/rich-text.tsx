import { Fragment, type ReactNode } from "react";
import { segments } from "@/lib/edits";
import type { Leaf, Mark } from "@/lib/types";

const TAGS = { i: "em", b: "strong", sup: "sup", sub: "sub" } as const;

function wrapTag(tag: Mark[2], inner: ReactNode) {
  if (tag === "cite") return <span className="cite">{inner}</span>;
  const Tag = TAGS[tag];
  return <Tag>{inner}</Tag>;
}

/** A leaf's text with its inline formatting. `wrap` renders the highlighted span. */
export function RichText({
  leaf,
  span,
  wrap,
}: {
  leaf: Leaf;
  span?: [number, number];
  wrap?: (children: ReactNode) => ReactNode;
}) {
  const parts = segments(leaf, span).map((part, i) => {
    const node = part.tags.reduce<ReactNode>((inner, tag) => wrapTag(tag, inner), part.text);
    return { key: i, node, inside: part.inside };
  });
  const render = (from: typeof parts) => from.map((p) => <Fragment key={p.key}>{p.node}</Fragment>);
  if (!span || !wrap) return <>{render(parts)}</>;
  const first = parts.findIndex((p) => p.inside);
  if (first < 0) return <>{render(parts)}</>;
  const count = parts.filter((p) => p.inside).length;
  return (
    <>
      {render(parts.slice(0, first))}
      {wrap(render(parts.slice(first, first + count)))}
      {render(parts.slice(first + count))}
    </>
  );
}
