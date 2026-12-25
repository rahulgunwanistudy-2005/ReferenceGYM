import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

/** No serious or critical WCAG 2.1 AA problems on the page as it stands. */
async function accessible(page: Page) {
  // Text that is still fading in has less contrast than it ends up with.
  await page.evaluate(() => Promise.allSettled(document.getAnimations().map((a) => a.finished)));
  const { violations } = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa"]).analyze();
  const serious = violations.filter((v) => v.impact === "serious" || v.impact === "critical");
  expect(serious.map((v) => `${v.id}: ${v.nodes[0]?.target}`)).toEqual([]);
}

test("a judge reaches the red pen in under a minute without signing up", async ({ page, isMobile }) => {
  await page.goto("/");
  await accessible(page);
  await page.getByRole("main").getByRole("link", { name: "Start practice paper" }).click();

  await expect(page.getByRole("note")).toContainText("DELIBERATELY INSERTED ERRORS");
  if (isMobile) await page.getByRole("button", { name: /Your review/ }).click();
  await page.getByRole("button", { name: "Load a sample review" }).click();
  await expect(page.getByRole("textbox")).not.toHaveCount(0);
  await accessible(page);
  await page.getByRole("button", { name: "Submit review" }).click();

  await expect(page.getByRole("heading", { level: 1 })).toContainText("You caught", { timeout: 30_000 });
  await expect(page.getByText("out of 100")).toBeVisible();
  await accessible(page);

  await page.getByRole("link", { name: "Show me every change" }).click();
  await page.getByRole("button", { name: "Start the red pen" }).click();
  await expect(page.getByText(/Change 1 of \d/)).toBeVisible();
  await expect(page.locator("del").first()).toBeVisible();
  await expect(page.getByRole("heading", { name: "How code proved it" })).toBeVisible();
  await accessible(page);
});

test("the proof and limits pages are accessible", async ({ page }) => {
  await page.goto("/proof");
  await expect(page.getByRole("heading", { name: "Every planted flaw is proven wrong" })).toBeVisible();
  await accessible(page);
  await page.goto("/limits");
  await accessible(page);
});

test("a review from another browser is not shown", async ({ page }) => {
  await page.goto("/reviews/00000000-0000-4000-8000-000000000000");
  await expect(page.getByRole("heading", { name: "This review isn’t here" })).toBeVisible();
});
