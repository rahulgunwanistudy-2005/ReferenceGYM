/** Proofreader's marks, drawn as a pen would. Decorative: always paired with words. */

const pen = {
  fill: "none",
  stroke: "currentColor",
  strokeWidth: 1.7,
  strokeLinecap: "round",
  strokeLinejoin: "round",
} as const;

type Props = { size?: number; className?: string };

function Mark({ size = 20, className, children }: Props & { children: React.ReactNode }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" className={className} aria-hidden="true" {...pen}>
      {children}
    </svg>
  );
}

/** Delete: a stroke that ends in a loop. */
export const DeleteMark = (p: Props) => (
  <Mark {...p}>
    <path d="M2.5 15.5c4-.8 7.4-2 10.4-4.2 3-2.2 5.3-4.9 6.2-7 .6-1.4-.8-2-1.7-.7-1.6 2.3-2.6 6.2-2.2 10.4.3 3 1.7 5 3.6 5.2 1.6.1 2.3-1.1 2.2-2.3" />
  </Mark>
);

/** Insert: a caret. */
export const InsertMark = (p: Props) => (
  <Mark {...p}>
    <path d="M4.5 19.5c2.6-4.6 5-9.4 7.2-14.6 2.3 4.9 5 9.8 7.9 14.2" />
  </Mark>
);

/** Stet, "let it stand": a tick. */
export const CaughtMark = (p: Props) => (
  <Mark {...p}>
    <path d="M3.8 13.2c1.8 1.5 3.3 3.2 4.6 5.4C11.4 12.4 15.2 7.6 20.4 4" />
  </Mark>
);

/** A query in the margin. */
export const QueryMark = (p: Props) => (
  <Mark {...p}>
    <path d="M7.4 8.2c.2-3 2.2-4.6 4.8-4.5 2.7.1 4.6 1.9 4.5 4.3-.1 2.1-1.4 3-2.8 4.1-1.3 1-1.9 2-1.8 3.9" />
    <path d="M12.1 20.1v.2" strokeWidth={2.4} />
  </Mark>
);
