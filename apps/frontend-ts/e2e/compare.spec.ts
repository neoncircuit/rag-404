import { expect, test } from "./fixture";

test("compares both setups on a wide and on a 360 pixel wide page", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("qwen2.5:7b · 4 chunks")).toBeVisible();
  await expect(page.getByRole("button", { name: "Compare" })).toHaveCount(0);

  // The fake server has a copy for this collection only. It is shared by all tests, so go back at the end
  const open = (name: string) => page.request.put("/api/collections/current", { data: { name } });
  await page.request.post("/api/collections", { data: { name: "demo" } });
  expect((await open("demo")).ok()).toBe(true);
  try {
    await page.reload();
    await page.getByRole("button", { name: "Compare" }).click();
    const view = page.getByRole("region", { name: "Compare" });
    await view.getByLabel("Question", { exact: true }).fill("Why?");
    await view.getByRole("button", { name: "Send" }).click();
    await expect(view.getByText("Answer to Why?")).toHaveCount(2);
    await expect(view.getByRole("heading", { name: /^full · / })).toBeVisible();

    const [basic, full] = await view.getByRole("article").all();
    const boxes = async () => [await basic?.boundingBox(), await full?.boundingBox()];
    const [left, right] = await boxes();
    expect(left?.y).toBe(right?.y);
    expect((left?.x ?? 0) + (left?.width ?? 0)).toBeLessThan(right?.x ?? 0);

    await page.getByRole("button", { name: "Documents (0)" }).click(); // The panel would cover the answers on a narrow page
    await page.setViewportSize({ width: 360, height: 740 });
    const [first, second] = await boxes();
    expect((first?.y ?? 0) + (first?.height ?? 0)).toBeLessThan(second?.y ?? 0);
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  } finally {
    await open("default");
    await page.request.delete("/api/collections/demo");
  }
});
