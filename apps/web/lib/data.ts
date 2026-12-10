import { readFile } from "node:fs/promises";
import path from "node:path";
import catalogueJson from "@/data/catalogue.json";
import type { Paper, PaperSummary } from "./types";

export const catalogue: PaperSummary[] = catalogueJson;

export async function readPaper(id: string): Promise<Paper | null> {
  if (!catalogue.some((p) => p.id === id)) return null;
  const file = path.join(process.cwd(), "public", "papers", `${id}.json`);
  return JSON.parse(await readFile(file, "utf8")) as Paper;
}

/** The paper a first-time visitor starts on. It has a sample review to load. */
export const PRACTICE_ID = catalogue[0].id;
