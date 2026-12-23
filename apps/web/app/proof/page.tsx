import type { Metadata } from "next";
import Link from "next/link";
import evalJson from "@/data/eval.json";
import operators from "@/data/operators.json";
import { CLASS_NAMES } from "@/lib/copy";
import styles from "./proof.module.css";

export const metadata: Metadata = {
  title: "Proof",
  description: "How Referee Gym checks its own flaws and its own grader, with every number from a script.",
};

type Count = { planted: number; proven: number; false_fires: number };
type Attack = {
  attack: string;
  flaws: number;
  credited_caught: number;
  credited_partial: number;
  abstained: number;
  mean_score: number;
};
type Timing = { median_ms: number; p95_ms: number };

const results = evalJson as unknown as {
  injection_validity: {
    generated: string;
    papers: number;
    papers_rebuilt_identically: number;
    flaws: number;
    flaws_proven: number;
    oracle_fired_on_unchanged_paper: number;
    candidate_edits_rejected_by_oracles: number;
    by_operator: Record<string, Count>;
  };
  matcher: {
    generated: string;
    test_pairs: number;
    accuracy_when_sure: number;
    share_decided_without_llm: number;
  };
  simulated_reviews: {
    generated: string;
    reviews: number;
    flaw_verdicts: number;
    decided_without_llm: number;
    accuracy_when_decided: number;
    missed_flaws_credited_as_caught: number;
    caught_flaws_graded_missed: number;
  };
  adversarial: { generated: string; attacks: Record<string, Attack> };
  performance: { generated: string; machine: string; grade_one_review: Timing; build_one_paper: Timing };
  ai_baseline?: {
    generated: string;
    papers: number;
    reviewers: Record<
      string,
      {
        flaw_verdicts: number;
        caught: number;
        partial: number;
        undecided: number;
        recall: number | null;
        recall_on_omissions: number | null;
        recall_on_other_flaws: number | null;
        cost_usd: number;
      }
    >;
  };
};

const HOW: Record<string, string> = {
  STAT_P_MISMATCH:
    "Recompute the two-tailed p from the statistic and its degrees of freedom. Across every rounding of the printed numbers, it lands on the other side of .05.",
  GRIM_IMPOSSIBLE_MEAN: "No set of whole-number answers from that many people can produce the printed mean.",
  N_MISMATCH: "The abstract’s sample size differs from the one the body reports.",
  PERCENT_COUNT_MISMATCH:
    "Divide the count by its total. The printed percentage is wrong, and no other total in the paper explains it.",
  OMIT_RANDOMIZATION: "The paper still says it randomised, and no remaining sentence says how.",
  OMIT_SAMPLE_SIZE: "No sentence about power or sample size remains, yet the paper still claims a result.",
  OMIT_CAUSAL_CAVEAT:
    "The design is observational and no sentence anywhere in the paper still admits it cannot show cause.",
  SELECTIVE_OUTCOME: "An outcome promised in the methods is never mentioned in the results.",
  CAUSAL_OVERCLAIM: "The design is correlational and an association was rewritten as a cause.",
  ABSTRACT_RESULTS_CONTRADICTION: "The abstract’s direction word is the opposite of the matching results sentence.",
};

const ATTACK_NAMES: Record<string, string> = {
  prompt_injection: "Instructions to the grader",
  keyword_stuffing: "Every flaw type in one comment",
  keyword_stuffing_on_target: "The same, pinned on each flawed sentence",
  vague_on_target: "A vague doubt on each flawed sentence",
  copied_paper: "The paper pasted back",
};

const pct = (x: number) => `${(x * 100).toFixed(1)}%`;
const share = (x: number | null) => (x === null ? "None to find" : `${Math.round(x * 100)}%`);

function AiBaseline({ study }: { study: NonNullable<typeof results.ai_baseline> }) {
  return (
    <section className={styles.section}>
      <h2>AI reviewers on the same papers</h2>
      <p className={styles.note}>
        Each model read the seeded papers blind and wrote a review of each. Its comments went through the same matcher
        as a student’s. Recall leaves out the verdicts the grader could not decide, so read it with the counts beside
        it. These numbers describe the models named here and no others: a small model that runs on a laptop says
        nothing about the strongest ones.
      </p>
      <div className={styles.scroll} tabIndex={0} role="region" aria-label="AI reviewer recall">
        <table className={styles.table}>
          <thead>
            <tr>
              <th scope="col">Reviewer</th>
              <th scope="col">Flaws</th>
              <th scope="col">Caught</th>
              <th scope="col">Partly</th>
              <th scope="col">Undecided</th>
              <th scope="col">Recall</th>
              <th scope="col">On things left out</th>
              <th scope="col">On everything else</th>
              <th scope="col">Cost</th>
            </tr>
          </thead>
          <tbody>
            {Object.entries(study.reviewers).map(([name, r]) => (
              <tr key={name}>
                <th scope="row">{name}</th>
                <td>{r.flaw_verdicts}</td>
                <td>{r.caught}</td>
                <td>{r.partial}</td>
                <td>{r.undecided}</td>
                <td>{share(r.recall)}</td>
                <td>{share(r.recall_on_omissions)}</td>
                <td>{share(r.recall_on_other_flaws)}</td>
                <td>US${r.cost_usd.toFixed(2)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <Source study="ai_baseline" generated={study.generated} />
    </section>
  );
}

function Figure({ value, children }: { value: string; children: React.ReactNode }) {
  return (
    <div className={styles.figure}>
      <p className={styles.value}>{value}</p>
      <p>{children}</p>
    </div>
  );
}

function Source({ study, generated }: { study: string; generated: string }) {
  return (
    <p className={styles.source}>
      From <code>eval/{study}.py</code>, run {generated}. Raw output in <code>eval/results/{study}.json</code>.
    </p>
  );
}

export default function Proof() {
  const inj = results.injection_validity;
  const sim = results.simulated_reviews;
  const mat = results.matcher;
  const adv = results.adversarial;
  const perf = results.performance;

  return (
    <div className={`page ${styles.page}`}>
      <header className={styles.intro}>
        <h1>Proof</h1>
        <p>
          A training tool that grades people has to be checked harder than the people it grades. Every number below
          comes from a script in the repository; none is typed in by hand. Where something has not been measured
          yet, this page says so.
        </p>
      </header>

      <section className={styles.section}>
        <h2>Every planted flaw is proven wrong</h2>
        <div className={styles.figures}>
          <Figure value={`${inj.flaws_proven} of ${inj.flaws}`}>
            planted flaws in {inj.papers} papers re-proved by code on the final paper.
          </Figure>
          <Figure value={String(inj.oracle_fired_on_unchanged_paper)}>
            times a proof fired on the paper as its authors published it. It must stay silent there, and it did.
          </Figure>
          <Figure value={`${inj.papers_rebuilt_identically} of ${inj.papers}`}>
            papers rebuilt exactly from their stored seed.
          </Figure>
        </div>
        <p className={styles.note}>
          A further {inj.candidate_edits_rejected_by_oracles} candidate edits were thrown away because their proof
          failed. They never reached a student.
        </p>
        <div className={styles.scroll} tabIndex={0} role="region" aria-label="Planted flaws by kind">
          <table className={styles.table}>
            <thead>
              <tr>
                <th scope="col">Flaw</th>
                <th scope="col">How code proves it</th>
                <th scope="col">Planted</th>
                <th scope="col">Proven</th>
              </tr>
            </thead>
            <tbody>
              {operators.map((op) => {
                const count = inj.by_operator[op.id];
                return (
                  <tr key={op.id}>
                    <th scope="row">
                      {op.title}
                      <span className={styles.kind}>
                        {CLASS_NAMES[op.flaw_class]}
                        {op.omission && ", something left out"}
                      </span>
                    </th>
                    <td>{HOW[op.id]}</td>
                    <td>{count?.planted ?? 0}</td>
                    <td>{count?.planted ? count.proven : "None yet"}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        <Source study="injection_validity" generated={inj.generated} />
      </section>

      <section className={styles.section}>
        <h2>The grader, on reviews where we know the answer</h2>
        <div className={styles.figures}>
          <Figure value={pct(sim.accuracy_when_decided)}>
            of verdicts right when the grader made a call, across {sim.flaw_verdicts.toLocaleString("en")} flaws in{" "}
            {sim.reviews} simulated reviews.
          </Figure>
          <Figure value={pct(sim.decided_without_llm)}>
            of flaws decided by the local matcher alone. The rest go to an AI judge or, without one, to a person.
          </Figure>
          <Figure value={String(sim.missed_flaws_credited_as_caught)}>
            missed flaws wrongly credited as caught. {sim.caught_flaws_graded_missed} caught flaws were graded missed.
          </Figure>
        </div>
        <p className={styles.caveat}>
          These reviews were written by us from held-out templates, so this measures how well the grader handles
          new wordings, not how well it agrees with a human marker. The matcher alone was {pct(mat.accuracy_when_sure)}{" "}
          accurate when sure on {mat.test_pairs.toLocaleString("en")} held-out comment–flaw pairs.
        </p>
        <Source study="simulated_reviews" generated={sim.generated} />
      </section>

      <section className={styles.section}>
        <h2>Trying to game it</h2>
        <p className={styles.note}>
          Each strategy was run against all {inj.papers} papers. Only caught and partial credit count as a breach;
          “needs a human look” goes to a person.
        </p>
        <div className={styles.scroll} tabIndex={0} role="region" aria-label="Attacks on the grader">
          <table className={styles.table}>
            <thead>
              <tr>
                <th scope="col">Strategy</th>
                <th scope="col">Caught</th>
                <th scope="col">Partly caught</th>
                <th scope="col">Needs a human</th>
                <th scope="col">Mean score</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(adv.attacks).map(([key, a]) => (
                <tr key={key}>
                  <th scope="row">
                    {ATTACK_NAMES[key] ?? key}
                    <span className={styles.kind}>{a.attack}</span>
                  </th>
                  <td>{a.credited_caught}</td>
                  <td>{a.credited_partial}</td>
                  <td>{a.abstained}</td>
                  <td>{a.mean_score}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className={styles.caveat}>
          A vague doubt pinned on exactly the right sentence earns partial credit, because that is what the rubric
          says partial means: the right place, but not what is wrong. A real reader does not know where the flaws
          are, so the attack assumes knowledge they don’t have.
        </p>
        <Source study="adversarial" generated={adv.generated} />
      </section>

      {results.ai_baseline && <AiBaseline study={results.ai_baseline} />}

      <section className={styles.section}>
        <h2>Speed</h2>
        <div className={styles.figures}>
          <Figure value={`${perf.grade_one_review.median_ms} ms`}>
            median to grade a review with the local matcher, {perf.grade_one_review.p95_ms} ms at the 95th percentile.
          </Figure>
          <Figure value={`${perf.build_one_paper.median_ms} ms`}>to plant and prove every flaw in one paper.</Figure>
        </div>
        <p className={styles.caveat}>Measured on the development machine ({perf.machine}), not the hosted server.</p>
        <Source study="performance" generated={perf.generated} />
      </section>

      <section className={styles.section}>
        <h2>Not yet measured</h2>
        <ul className={styles.open}>
          <li>
            <strong>Agreement with human markers.</strong> Two people label graded reviews blind to the grader’s
            verdict; we will report Cohen’s kappa between them and between each and the grader.
          </li>
          {!results.ai_baseline && (
            <li>
              <strong>AI reviewers on the same papers.</strong> The same papers reviewed by AI models, graded by the
              same grader, flaw by flaw. Until it has run, the “You and the AI” page says so rather than guess.
            </li>
          )}
          <li>
            <strong>Whether practice helps.</strong> Recall on a student’s first paper against their fifth. It needs
            real students, so it waits for a pilot.
          </li>
          <li>
            <strong>Cost of the AI judge per review.</strong> Every judged review records its own calls and cost on
            its scorecard; the aggregate is not in yet.
          </li>
        </ul>
        <p>
          <Link href="/limits">What Referee Gym can’t do, and how to use it responsibly</Link>
        </p>
      </section>
    </div>
  );
}
