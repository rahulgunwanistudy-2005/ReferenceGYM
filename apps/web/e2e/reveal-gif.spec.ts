import { execFileSync } from "node:child_process";
import path from "node:path";
import { test } from "@playwright/test";

// pnpm gif: the red pen walking through the practice paper, for the README. Needs ffmpeg.
const OUT = path.resolve("../../docs/screenshots/red-pen.gif");
const SECONDS_PER_STEP = 2.5;

test.skip(!process.env.SCREENSHOTS, "Run with SCREENSHOTS=1");
test.skip(({ isMobile }) => isMobile, "Desktop only");
test.use({ viewport: { width: 1280, height: 760 } });

test("record the red pen", async ({ page }, info) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await page.getByRole("main").getByRole("link", { name: "Start practice paper" }).click();
  await page.getByRole("button", { name: "Load a sample review" }).click();
  await page.getByRole("button", { name: "Submit review" }).click();
  await page.getByRole("link", { name: "Show me every change" }).click({ timeout: 30_000 });
  await page.getByRole("button", { name: "Start the red pen" }).click();

  const status = page.getByText(/Change \d of \d/);
  const steps = Number((await status.textContent())?.match(/of (\d+)/)?.[1]);
  for (let i = 1; i <= steps; i++) {
    await page.getByText(`Change ${i} of ${steps}`).waitFor();
    await page.screenshot({ path: info.outputPath(`${i}.png`) });
    if (i < steps) await page.getByRole("button", { name: "Next change" }).click();
  }
  const palette = "scale=960:-1:flags=lanczos,split[a][b];[a]palettegen=stats_mode=full[p];[b][p]paletteuse=dither=none";
  execFileSync("ffmpeg", [
    "-y", "-loglevel", "error", "-framerate", String(1 / SECONDS_PER_STEP), "-i", info.outputPath("%d.png"),
    "-vf", palette, OUT,
  ]);
});
