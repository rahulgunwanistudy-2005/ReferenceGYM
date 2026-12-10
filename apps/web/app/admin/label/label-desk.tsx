"use client";

import { useCallback, useState } from "react";
import { api, ApiError, type LabelTask } from "@/lib/api";
import type { Verdict } from "@/lib/types";
import styles from "./label.module.css";

/** Blind labelling for the agreement study: the grader's verdict is never shown here. */
export function LabelDesk() {
  const [token, setToken] = useState("");
  const [labeller, setLabeller] = useState("");
  const [signedIn, setSignedIn] = useState(false);
  const [task, setTask] = useState<LabelTask | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      setTask(await api.labelTask(labeller, token));
      setError(null);
    } catch (e) {
      setSignedIn(false);
      setError(e instanceof ApiError ? e.message : "Could not load the next review.");
    }
  }, [labeller, token]);

  const start = (e: React.FormEvent) => {
    e.preventDefault();
    setSignedIn(true);
    void load();
  };

  const label = async (verdict: Verdict) => {
    if (!task?.task) return;
    try {
      await api.saveLabel({ review_id: task.task.review_id, flaw_id: task.task.flaw_id, labeller, verdict }, token);
      await load();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "That label didn’t save.");
    }
  };

  if (!signedIn) {
    return (
      <form className={styles.form} onSubmit={start}>
        <label>
          Your labeller name
          <input value={labeller} onChange={(e) => setLabeller(e.target.value)} pattern="[A-Za-z0-9_-]{1,20}" required />
        </label>
        <label>
          Admin token
          <input type="password" value={token} onChange={(e) => setToken(e.target.value)} required autoComplete="off" />
        </label>
        <button type="submit" className="button">
          Start labelling
        </button>
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
      </form>
    );
  }

  if (!task) return <p className="muted">Loading.</p>;
  if (!task.task) return <p>Nothing left to label. You have labelled {task.done}. Thank you.</p>;

  const t = task.task;
  return (
    <div className={styles.desk}>
      <p className="muted">
        {task.done} labelled, {task.remaining} to go.
      </p>
      <section className={styles.flaw}>
        <h2>{t.flaw.title}</h2>
        <p>{t.flaw.rationale}</p>
        <dl>
          <dt>What the authors wrote</dt>
          <dd>{t.flaw.before}</dd>
          <dt>What the student saw</dt>
          <dd>{t.flaw.after || "(the sentence was removed)"}</dd>
        </dl>
      </section>
      <section>
        <h2>The student’s review</h2>
        <ol className={styles.comments}>
          {t.comments.map((c, i) => (
            <li key={i}>
              {c.quote && <p className="muted">On “{c.quote}”</p>}
              <p>{c.text}</p>
            </li>
          ))}
        </ol>
      </section>
      <section className={styles.verdicts}>
        <h2>Did this review find that flaw?</h2>
        <p className="muted">
          Caught: says what is wrong. Partly: right place or right kind of problem, but not what is wrong. Missed:
          neither.
        </p>
        <div>
          <button type="button" className="button" onClick={() => label("caught")}>
            Caught
          </button>
          <button type="button" className="button" onClick={() => label("partial")}>
            Partly caught
          </button>
          <button type="button" className="button" onClick={() => label("missed")}>
            Missed
          </button>
        </div>
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
      </section>
    </div>
  );
}
