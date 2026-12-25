import Link from "next/link";
import { PRACTICE_ID } from "@/lib/data";
import styles from "./site.module.css";
import { DeleteMark } from "./marks";

const NAV = [
  { href: "/papers", label: "Papers" },
  { href: "/progress", label: "Your progress" },
  { href: "/proof", label: "Proof" },
];

export function SiteHeader() {
  return (
    <header className={`page ${styles.header}`}>
      <Link href="/" className={styles.brand}>
        <DeleteMark size={26} className={styles.mark} />
        Referee Gym
      </Link>
      <nav aria-label="Main" className={styles.nav}>
        {NAV.map((n) => (
          <Link key={n.href} href={n.href}>
            {n.label}
          </Link>
        ))}
      </nav>
      <Link href={`/papers/${PRACTICE_ID}`} className={`button ${styles.cta}`}>
        Start practice paper
      </Link>
    </header>
  );
}

export function SiteFooter() {
  return (
    <footer className={`page ${styles.footer}`}>
      <p>
        Papers are real, published under CC BY, and deliberately altered for training. Each one names its
        authors and links to the original.
      </p>
      <nav aria-label="Footer" className={styles.nav}>
        <Link href="/limits">Limits and responsible use</Link>
        <a href="https://github.com/rahulgunwanistudy-2005/ReferenceGYM">Source code</a>
      </nav>
    </footer>
  );
}
