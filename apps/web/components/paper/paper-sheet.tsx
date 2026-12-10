import { Fragment, type ReactNode } from "react";
import type { Block, Leaf, Paper } from "@/lib/types";
import { RichText } from "../rich-text";
import styles from "./paper.module.css";

export interface PaperProps {
  paper: Paper;
  /** How to show one leaf. Defaults to its text. */
  renderLeaf?: (leaf: Leaf) => ReactNode;
  /** Something to put in the margin beside a paragraph. */
  renderMargin?: (leaves: Leaf[]) => ReactNode;
}

const plain = (leaf: Leaf) => <RichText leaf={leaf} />;

export function PaperSheet({ paper, renderLeaf = plain, renderMargin }: PaperProps) {
  const a = paper.attribution;
  return (
    <article className={`sheet ${styles.sheet}`} lang="en">
      <p className={styles.watermark} role="note">
        {paper.watermark}
      </p>
      {paper.blocks.map((block, i) => (
        <BlockView key={i} block={block} renderLeaf={renderLeaf} renderMargin={renderMargin}>
          {block.type === "title" && (
            <p className={styles.byline}>
              Changed from {a.authors.slice(0, 3).join(", ")}
              {a.authors.length > 3 && " and others"}. {a.journal}, {a.year}.{" "}
              <a href={`https://doi.org/${a.doi}`}>Read the published article</a>.
            </p>
          )}
        </BlockView>
      ))}
      <footer className={styles.credit}>
        <p>
          Adapted from “{a.title}” by {a.authors.join(", ")}. {a.journal}, {a.year}.{" "}
          <a href={`https://doi.org/${a.doi}`}>doi.org/{a.doi}</a>. Licensed under{" "}
          <a href={a.license_url}>CC BY</a>. {a.changes}
        </p>
        <p className={styles.watermark}>{paper.watermark}</p>
      </footer>
    </article>
  );
}

type BlockProps = { block: Block; children?: ReactNode } & Required<Pick<PaperProps, "renderLeaf">> &
  Pick<PaperProps, "renderMargin">;

function BlockView({ block, children, renderLeaf, renderMargin }: BlockProps) {
  if (block.type === "title") {
    return (
      <>
        <h1 className={styles.title}>{renderLeaf(block)}</h1>
        {children}
      </>
    );
  }
  if (block.type === "heading") {
    const Tag = block.level <= 1 ? "h2" : "h3";
    return <Tag className={styles.heading}>{renderLeaf(block)}</Tag>;
  }
  if (block.type === "paragraph") {
    return (
      <div className={styles.row}>
        <p className={styles.paragraph}>
          {block.sentences.map((s) => (
            <Fragment key={s.id}>
              {renderLeaf(s)}
              {s.tail ?? " "}
            </Fragment>
          ))}
        </p>
        {renderMargin && <div className={styles.margin}>{renderMargin(block.sentences)}</div>}
      </div>
    );
  }
  return (
    <figure className={styles.figure}>
      <figcaption>{renderLeaf(block.caption)}</figcaption>
      {block.rows.length > 0 && (
        <div className={styles.scroll} tabIndex={0} role="region" aria-label={block.caption.text || "Table"}>
          <table>
            <tbody>
              {block.rows.map((row, r) => (
                <tr key={r}>
                  {row.map((cell) => {
                    const Tag = cell.header ? "th" : "td";
                    return (
                      <Tag key={cell.id} colSpan={cell.colspan} rowSpan={cell.rowspan}>
                        {renderLeaf(cell)}
                      </Tag>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </figure>
  );
}
