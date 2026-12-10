import Link from "next/link";

export default function NotFound() {
  return (
    <div className="page prose" style={{ paddingBlock: "var(--space-8)" }}>
      <h1>Nothing on this page</h1>
      <p>The address may be mistyped, or the paper may have been retired from the set.</p>
      <p>
        <Link href="/papers" className="button">
          Pick a paper to review
        </Link>
      </p>
    </div>
  );
}
