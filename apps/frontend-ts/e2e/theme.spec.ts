import { expect, test } from "./fixture";

test("remembers Case file in Light mode after reloading", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Settings" }).click();
  await page.getByLabel("Colours").selectOption("case");
  await page.getByLabel("Mode", { exact: true }).selectOption("light");
  await expect.poll(() => page.evaluate(() => document.documentElement.dataset.scheme)).toBe("case");
  await expect.poll(() => page.evaluate(() => document.documentElement.dataset.mode)).toBe("light");

  await page.reload();
  await expect.poll(() => page.evaluate(() => document.documentElement.dataset.scheme)).toBe("case");
  await expect.poll(() => page.evaluate(() => document.documentElement.dataset.mode)).toBe("light");
  await page.getByRole("button", { name: "Settings" }).click();
  await expect(page.getByLabel("Colours")).toHaveValue("case");
  await expect(page.getByLabel("Mode", { exact: true })).toHaveValue("light");
  const colours = await page.evaluate(() => ({
    stored: localStorage.getItem("rag-404-look"),
    background: getComputedStyle(document.body).backgroundColor,
    colour: getComputedStyle(document.body).color,
  }));
  expect(colours).toEqual({
    stored: '{"scheme":"case","mode":"light"}',
    background: "rgb(250, 247, 240)",
    colour: "rgb(35, 33, 28)",
  });
});

test("System mode follows the system light and dark setting", async ({ page }) => {
  await page.emulateMedia({ colorScheme: "dark" });
  await page.goto("/");
  await page.getByRole("button", { name: "Settings" }).click();
  await page.getByLabel("Mode", { exact: true }).selectOption("system");
  await expect.poll(() => page.evaluate(() => document.documentElement.dataset.mode)).toBe("system");
  await expect.poll(() => page.evaluate(() => getComputedStyle(document.body).backgroundColor)).toBe("rgb(18, 19, 28)");

  await page.emulateMedia({ colorScheme: "light" });
  await expect.poll(() => page.evaluate(() => getComputedStyle(document.body).backgroundColor)).toBe("rgb(245, 246, 251)");
  await page.emulateMedia({ colorScheme: "dark" });
  await expect.poll(() => page.evaluate(() => getComputedStyle(document.body).backgroundColor)).toBe("rgb(18, 19, 28)");
});
