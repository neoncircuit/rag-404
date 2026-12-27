import type { Page } from "@playwright/test";
import { expect, test } from "./fixture";

const file = (name: string, text: string) => ({ name, mimeType: "text/plain", buffer: Buffer.from(text) });
const LONG_NAME = `${"Berufungsurteil_Az_12_O_345-26_".repeat(7)}.txt`;

async function choose(page: Page, ...files: ReturnType<typeof file>[]) {
  await page.getByLabel("Choose files").setInputFiles(files);
}

test.beforeEach(async ({ page }) => {
  for (const { document_id } of await (await page.request.get("/api/documents")).json()) {
    await page.request.delete(`/api/documents/${document_id}`);
  }
  await page.goto("/");
});

test("adds two documents, asks, and deletes one with the keyboard", async ({ page }) => {
  await expect(page.getByRole("button", { name: "Documents (0)" })).toHaveAttribute("aria-expanded", "true");
  await choose(page, file("Grüße 判決 100%.txt", "<b>First</b> file"), file("second.md", "Second file"));
  await page.getByRole("button", { name: "Preview of Grüße" }).click();
  await expect(page.getByRole("region", { name: "Start of Grüße" })).toHaveText("<b>First</b> file");
  await page.getByRole("button", { name: "Add", exact: true }).click();
  await expect(page.getByRole("button", { name: "Documents (2)" })).toBeVisible();
  const stored = page.getByRole("list", { name: "Stored documents" });
  await expect(stored).toContainText("Grüße 判決 100%.txt · txt · 3 chunks");
  await expect(stored).toContainText("second.md · md · 3 chunks");

  await page.getByLabel("Question", { exact: true }).fill("Why?");
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page.getByText("Answer to Why?")).toBeVisible();

  await page.getByLabel("Choose files").focus();
  const focused = () => page.evaluate(() => document.activeElement?.getAttribute("aria-label") ?? document.activeElement?.textContent ?? "");
  for (let step = 0; step < 12 && (await focused()) !== "Delete second.md"; step++) await page.keyboard.press("Tab");
  await page.keyboard.press("Enter");
  expect(await focused()).toBe("Cancel");
  await page.keyboard.press("Shift+Tab");
  await page.keyboard.press("Enter");
  await expect(page.getByRole("button", { name: "Documents (1)" })).toBeVisible();
  expect(await focused()).toBe("Stored documents");
  await expect(stored).not.toContainText("second.md");
  await expect(page.getByText("Answer to Why?")).toBeVisible();
});

test("names the section in the status line when nothing is stored", async ({ page }) => {
  // The fake server always reports chunks, so its reply is changed here
  await page.route("/api/status", async (route) => {
    const response = await route.fetch();
    await route.fulfill({ response, json: { ...(await response.json()), chunks: 0 } });
  });
  await page.reload();
  await expect(page.getByText("No documents yet. Add one under Documents.")).toBeVisible();
  await expect(page.getByRole("button", { name: "Documents (0)" })).toHaveAttribute("aria-expanded", "true");
});

test("a long name fits a 360 pixel wide page in all schemes", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 740 });
  await choose(page, file(LONG_NAME, "text"), file("wrong.exe", "text"));
  await page.getByRole("button", { name: "Preview of Berufung" }).click();
  await page.getByRole("button", { name: "Add", exact: true }).click();
  await page.getByRole("button", { name: `Delete ${LONG_NAME}`, exact: true }).click();
  for (const scheme of ["night", "case", "clinical", "terminal", "neon"]) {
    await page.evaluate((name) => (document.documentElement.dataset.scheme = name), scheme); // The choice is in the other half of the panel
    const problems = await page.evaluate(() => {
      const found = document.documentElement.scrollWidth > innerWidth ? ["page scrolls sideways"] : [];
      for (const element of document.querySelectorAll<HTMLElement>("header *, section[aria-label=Documents] *:not(.sr-only)")) {
        const { left, right } = element.getBoundingClientRect();
        if (left < 0 || right > innerWidth || element.scrollWidth > element.clientWidth + 1 && element.clientWidth > 0) {
          found.push(`${element.tagName} ${element.textContent?.slice(0, 30)}`);
        }
      }
      return found;
    });
    expect(problems, scheme).toEqual([]);
  }
});

test("adding a document does not move the reader in the conversation", async ({ page }) => {
  await choose(page, file("a.txt", "a"), file("b.txt", "b"));
  for (let number = 1; number <= 12; number++) {
    await page.getByLabel("Question", { exact: true }).fill(`question ${number}.`);
    await page.getByRole("button", { name: "Send" }).click();
    await expect(page.getByText(`Answer to question ${number}.`)).toBeVisible();
  }
  const answer = page.getByText("Answer to question 6.");
  await answer.evaluate((element) => element.scrollIntoView({ block: "center" }));
  const top = async () => Math.round((await answer.boundingBox())?.y ?? -1);
  const before = await top();
  await page.getByRole("button", { name: "Add", exact: true, includeHidden: true }).evaluate((button) => (button as HTMLElement).click());
  await expect(page.getByRole("button", { name: "Documents (2)" })).toBeAttached();
  expect(Math.abs((await top()) - before)).toBeLessThanOrEqual(1);
});

test("shows the suggested type and keeps a correction", async ({ page }) => {
  await choose(page, file("case.txt", "The court decided."));
  await page.getByRole("button", { name: "Add", exact: true }).click();
  const menu = page.getByRole("combobox", { name: "Type of case.txt" });
  await expect(menu).toHaveValue("judgment");
  await expect(page.getByText("Suggested by the model")).toBeVisible();
  await menu.selectOption("Patient record");
  await page.getByRole("button", { name: "Save type of case.txt" }).click();
  await expect(page.getByRole("button", { name: "Save type of case.txt" })).toBeHidden();
  await expect(menu).toBeFocused();
  await page.reload();
  await page.getByRole("button", { name: "Documents (1)" }).click();
  await expect(menu).toHaveValue("patient_record");
  await expect(page.getByText("Suggested by the model")).toBeHidden();
});
