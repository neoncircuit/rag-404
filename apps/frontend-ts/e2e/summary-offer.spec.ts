import type { Page } from "@playwright/test";
import { expect, test } from "./fixture";

/** The server is shared by all browser tests, so nothing may stay behind. */
async function empty({ request }: Page) {
  for (const { document_id } of await (await request.get("/api/documents")).json()) await request.delete(`/api/documents/${document_id}`);
}
test.beforeEach(({ page }) => empty(page));
test.afterEach(({ page }) => empty(page));

test("offers the summary with the keyboard on a 360 pixel wide page, and copies it", async ({ page, context }) => {
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await page.goto("/");
  await page.getByLabel("Choose files").setInputFiles([{ name: `${"long-".repeat(12)}case.txt`, mimeType: "text/plain", buffer: Buffer.from("case") }]);
  await page.getByRole("button", { name: "Add", exact: true }).click();
  await page.getByRole("button", { name: "Documents (1)" }).click();
  await page.setViewportSize({ width: 360, height: 740 });

  const box = page.getByLabel("Question", { exact: true });
  await box.fill("Summarise the case.");
  await page.keyboard.press("Enter");
  const offer = page.getByRole("group", { name: "Summary offer" });
  await expect(offer.getByRole("button", { name: /^Summarise long-/ })).toBeFocused();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  await offer.getByRole("button", { name: "Close" }).press("Enter");
  await expect(box).toBeFocused();
  await expect(page.getByText("No chats yet.")).toBeAttached();

  await box.fill("Summarise the case.");
  await page.keyboard.press("Enter");
  await page.keyboard.press("Enter");
  await expect(page.getByText("The claim was dismissed.")).toBeVisible();
  await page.getByRole("button", { name: "Copy" }).press("Enter");
  await expect(page.getByRole("button", { name: "Copied" })).toBeFocused();
  expect(await page.evaluate(() => navigator.clipboard.readText())).toContain("The claim was dismissed.");
});
