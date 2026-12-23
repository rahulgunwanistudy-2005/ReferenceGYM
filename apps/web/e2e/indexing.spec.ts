import { expect, test } from "@playwright/test";

test("seeded papers stay out of search results and the paper list does not", async ({ request }) => {
  const robots = async (path: string) => (await request.get(path)).headers()["x-robots-tag"];
  expect(await robots("/papers/pmc13612416")).toBe("noindex");
  expect(await robots("/papers/pmc13612416.json")).toBe("noindex");
  expect(await robots("/papers")).toBeUndefined();
});
