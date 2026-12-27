import { expect, test } from "./fixture";

test("shows results and comes back to the same chat", async ({ page }) => {
  await page.goto("/");
  await page.getByLabel("Question", { exact: true }).fill("Why?");
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page.getByText("Answer to Why?")).toBeVisible();

  await page.getByRole("button", { name: "Results" }).click();
  await expect(page.getByRole("row", { name: /^Faithfulness/ })).toContainText("4.50");
  await expect(page.getByText("Answer to Why?")).toBeHidden();
  await page.getByLabel("Run", { exact: true }).selectOption({ index: 1 });
  await expect(page.getByText("The model judged its own answers.")).toBeVisible();

  await page.getByRole("button", { name: "Chat", exact: true }).click();
  await expect(page.getByText("Answer to Why?")).toBeVisible();
});

test("results fit a 360 pixel wide page in all schemes", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 740 });
  await page.goto("/");
  await page.getByRole("button", { name: "Menu" }).click();
  await page.getByRole("button", { name: "Results" }).click();
  await expect(page.getByRole("table")).toBeVisible();
  for (const scheme of ["night", "case", "clinical", "terminal", "neon"]) {
    await page.evaluate((name) => (document.documentElement.dataset.scheme = name), scheme);
    const problems = await page.evaluate(() => {
      const found = document.documentElement.scrollWidth > innerWidth ? ["page scrolls sideways"] : [];
      for (const element of document.querySelectorAll<HTMLElement>("header *, section[aria-label='Evaluation results'] *:not(.sr-only)")) {
        const { left, right } = element.getBoundingClientRect();
        if (left < 0 || right > innerWidth) found.push(`${element.tagName} ${element.textContent?.slice(0, 30)}`);
        if (element.matches("th, td") && element.scrollWidth > element.clientWidth + 1) found.push(`cut: ${element.textContent}`);
      }
      return found;
    });
    expect(problems, scheme).toEqual([]);
  }
});
