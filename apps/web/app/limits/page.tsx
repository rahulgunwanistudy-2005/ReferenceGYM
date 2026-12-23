import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = {
  title: "Limits and responsible use",
  description: "What Referee Gym can and can’t do, what it stores, and how to use it fairly.",
};

export default function Limits() {
  return (
    <article className="page prose">
      <h1>Limits and responsible use</h1>
      <p>
        Referee Gym is a practice tool. It trains one narrow habit, checking a paper against itself, and it is honest
        about everything it does not do.
      </p>

      <h2>The papers</h2>
      <ul>
        <li>
          Every paper is a real open-access article published under a CC BY licence. The licence is checked in code
          before a paper is used.
        </li>
        <li>
          We deliberately changed each one. Every page says so, every paper names its authors and links to the
          published article, and none of these copies is indexed by search engines. Never cite them.
        </li>
        <li>The planted flaws are ours, not the authors’. Their published work does not contain them.</li>
      </ul>

      <h2>What it trains, and what it doesn’t</h2>
      <ul>
        <li>
          Ten kinds of flaw that code can prove: arithmetic, numbers that disagree, claims that outrun the design, and
          things a paper should have said and didn’t.
        </li>
        <li>
          Real peer review asks much more: whether the methods suit the question, whether the work is new, whether it
          is ethical. Referee Gym doesn’t test any of that, and a high score doesn’t mean someone is ready to referee.
        </li>
      </ul>

      <h2>The grader</h2>
      <ul>
        <li>
          A small trained model reads your comments first. When it isn’t sure, an AI model is asked for a second
          opinion, and must quote your words to give credit. When neither is sure, the flaw is marked “needs a human
          look”, left out of the score, and you settle it yourself.
        </li>
        <li>
          So far the grader has been checked against reviews we wrote, not against human markers. The{" "}
          <Link href="/proof">proof page</Link> gives the numbers and says what is not yet measured.
        </li>
        <li>
          It is weaker on writing unlike ours. The first time it graded reviews by an AI model, all six flaws it
          marked as caught were wrong. We fixed the cause, but haven’t tested the fix on fresh reviews.
        </li>
        <li>
          Don’t use a score from Referee Gym to grade a student without a person reading the review too.
        </li>
      </ul>

      <h2>What we store</h2>
      <ul>
        <li>
          No account and no name. A random identifier in a cookie links your reviews and progress to this browser.
        </li>
        <li>
          Your comments are stored so they can be graded and shown back to you. When a close call goes to the AI
          judge, your comments and the flaw they might match are sent to an AI provider: Google’s Gemini API first,
          then Groq or OpenRouter if Gemini is busy. These are free tiers, and their providers may keep or use what
          they receive.
        </li>
        <li>Don’t write personal information into a review.</li>
      </ul>

      <h2>Known weaknesses</h2>
      <ul>
        <li>
          The code and the seeds are public, so anyone determined can work out the answers. That only cheats the
          person practising.
        </li>
        <li>
          A vague comment pinned on exactly the right sentence earns partial credit, as the rubric defines it.
        </li>
        <li>
          Limits on how often reviews can be sent are per network address and can be got round. They protect the AI
          budget, not the scores.
        </li>
        <li>
          One kind of flaw, an impossible mean, is built and tested but didn’t fit any paper in the current set, so
          no student will meet it yet.
        </li>
      </ul>
    </article>
  );
}
