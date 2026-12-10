import { useEffect, useState } from "react";
import type { Paper } from "@/lib/types";

/** The seeded paper, served as a static file so it never waits on the API. */
export function usePaper(id: string): Paper | null | "error" {
  const [paper, setPaper] = useState<Paper | null | "error">(null);
  useEffect(() => {
    fetch(`/papers/${id}.json`)
      .then((r) => (r.ok ? (r.json() as Promise<Paper>) : Promise.reject()))
      .then(setPaper, () => setPaper("error"));
  }, [id]);
  return paper;
}
