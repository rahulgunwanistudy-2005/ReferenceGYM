import { useEffect, useRef } from "react";
import type { DraftComment } from "@/lib/types";
import styles from "./desk.module.css";

interface Props {
  comment: DraftComment;
  autoFocus: boolean;
  onEdit: (text: string) => void;
  onRemove: () => void;
  onShow: () => void;
}

export function CommentCard({ comment, autoFocus, onEdit, onRemove, onShow }: Props) {
  const box = useRef<HTMLTextAreaElement>(null);
  useEffect(() => {
    if (autoFocus) box.current?.focus();
  }, [autoFocus]);

  return (
    <li className={styles.comment}>
      {comment.quote ? (
        <button type="button" className={styles.quote} onClick={onShow} title="Show in the paper">
          {comment.quote}
        </button>
      ) : (
        <p className={styles.quote}>About the whole paper</p>
      )}
      <textarea
        ref={box}
        value={comment.text}
        rows={3}
        maxLength={4000}
        placeholder="What is wrong, and how do you know?"
        aria-label={comment.quote ? `Comment on “${comment.quote.slice(0, 60)}”` : "Comment on the whole paper"}
        onChange={(e) => onEdit(e.target.value)}
      />
      <button type="button" className="link" onClick={onRemove}>
        Remove
      </button>
    </li>
  );
}
