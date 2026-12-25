import path from "node:path";
import { test } from "@playwright/test";

// pnpm screenshots: the six screens for the README and Devpost, at 1440 wide.
const OUT = path.resolve("../../docs/screenshots");

test.skip(!process.env.SCREENSHOTS, "Run with SCREENSHOTS=1");
test.skip(({ isMobile }) => isMobile, "Desktop only");

test("capture the judge path", async ({ page }) => {
  const shot = (name: string) => page.screenshot({ path: path.join(OUT, `${name}.png`) });
  await page.emulateMedia({ reducedMotion: "reduce" });

  await page.goto("/");
  await shot("1-landing");

  await page.getByRole("main").getByRole("link", { name: "Start practice paper" }).click();
  await page.getByRole("button", { name: "Load a sample review" }).click();
  await shot("2-review-desk");

  await page.getByRole("button", { name: "Submit review" }).click();
  await page.getByText("out of 100").waitFor({ timeout: 30_000 });
  await shot("3-scorecard");

  await page.getByRole("link", { name: "Show me every change" }).click();
  await page.getByRole("button", { name: "Start the red pen" }).click();
  await page.getByText(/Change 1 of/).waitFor();
  await shot("4-red-pen");

  await page.getByRole("link", { name: "You and the AI" }).click();
  await page.getByRole("heading", { name: "You and the AI reviewers" }).waitFor();
  await shot("5-you-and-ai");

  await page.goto("/proof");
  await shot("6-proof");
});
