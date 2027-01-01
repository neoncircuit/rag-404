import type { Page } from "@playwright/test";
import { expect, test } from "./fixture";

const LONG = `client-${"x".repeat(56)}`;
const file = (name: string) => ({ name, mimeType: "text/plain", buffer: Buffer.from(name) });
const focused = (page: Page) => page.evaluate(() => document.activeElement?.getAttribute("aria-label") ?? document.activeElement?.textContent ?? "");

async function add(page: Page, ...names: string[]) {
  await page.getByLabel("Choose files").setInputFiles(names.map(file));
  await page.getByRole("button", { name: "Add", exact: true }).click();
  await expect(page.getByRole("button", { name: `Documents (${names.length})` })).toBeVisible();
}

/** The server is shared by all browser tests, so nothing may stay behind. */
async function empty({ request }: Page) {
  await request.put("/api/collections/current", { data: { name: "default" } });
  await request.put("/api/models/current", { data: { name: "qwen2.5:7b" } });
  for (const name of (await (await request.get("/api/collections")).json()).collections) {
    if (name !== "default") await request.delete(`/api/collections/${name}`);
  }
  for (const { document_id } of await (await request.get("/api/documents")).json()) await request.delete(`/api/documents/${document_id}`);
}

test.beforeEach(async ({ page }) => {
  await empty(page);
  await page.goto("/");
});
test.afterEach(({ page }) => empty(page));

test("summarises a document and keeps collections apart", async ({ page }) => {
  await add(page, "case.txt");
  await page.getByRole("button", { name: "Summarise case.txt" }).click();
  await expect(page.getByText(/^The AI model qwen2.5:7b is reading section \d of 2…$/)).toBeVisible();
  await expect(page.getByText("The claim was dismissed.")).toBeVisible();

  await page.getByLabel("New collection").fill("client-a");
  await page.keyboard.press("Enter");
  await expect(page.getByText("Collection client-a was created and is open.")).toBeVisible();
  await expect(page.getByRole("button", { name: "Documents (0)" })).toBeVisible();
  await expect(page.getByText(/collection client-a$/)).toBeVisible();

  const chat = page.waitForRequest("**/api/chat");
  await page.getByLabel("Question", { exact: true }).fill("Why?");
  await page.keyboard.press("Enter");
  expect((await chat).postDataJSON().history).toEqual([]);
  await expect(page.getByText("Answer to Why?")).toBeVisible();

  await page.getByLabel("Collection", { exact: true }).selectOption("default");
  await page.getByRole("button", { name: "Open", exact: true }).click();
  await expect(page.getByRole("button", { name: "Documents (1)" })).toBeVisible();
  await page.getByLabel("Collection", { exact: true }).selectOption("client-a");
  await page.getByRole("button", { name: "Delete collection" }).press("Enter");
  expect(await focused(page)).toBe("Cancel");
  await page.keyboard.press("Shift+Tab");
  await page.keyboard.press("Enter");
  await expect(page.getByText("Collection client-a was deleted.")).toBeVisible();
});

test.describe("with another tab", () => {
  test.use({ refusal: 409 });
  test("does nothing in a collection that it opened", async ({ page }) => {
    await add(page, "case.txt");
    await expect(page.getByText(/· 4 chunks$/)).toBeVisible();
    await page.request.post("/api/collections", { data: { name: "client-b" } });
    await page.request.put("/api/collections/current", { data: { name: "client-b" } });
    await page.getByLabel("Choose files").setInputFiles([file("secret.txt")]);
    await page.getByRole("button", { name: "Add", exact: true }).click();
    await expect(page.getByText(/^Another collection was opened in the meantime/)).toBeVisible();
    expect(await (await page.request.get("/api/documents")).json()).toEqual([]);
    await expect(page.getByText(/collection client-b$/)).toBeVisible();
    await expect(page.getByRole("button", { name: "Documents (0)" })).toBeVisible();
    await page.getByRole("button", { name: "Add", exact: true }).click();
    await expect(page.getByRole("button", { name: "Documents (1)" })).toBeVisible();
  });
});

test("changes the model and a setting with the keyboard", async ({ page }) => {
  await page.getByRole("button", { name: "AI model: qwen2.5:7b" }).press("Enter");
  await page.keyboard.press("Tab"); // qwen2.5:7b, which is in use
  await page.keyboard.press("Tab");
  await page.keyboard.press("Enter");
  await expect(page.getByRole("button", { name: "AI model: llama3.2:3b" })).toBeFocused();
  await expect(page.getByText(/^llama3.2:3b was not tested/)).toBeVisible();
  await expect(page.getByText(/^llama3.2:3b · 4 chunks/)).toBeVisible();
  await page.getByRole("button", { name: "Settings" }).press("Enter");
  await page.getByLabel("Temperature").press("ArrowRight");
  await page.getByLabel("Text parts per question").press("ArrowRight"); // Already at its highest value
  const chat = page.waitForRequest("**/api/chat");
  await page.getByLabel("Question", { exact: true }).fill("Why?");
  await page.keyboard.press("Enter");
  expect((await chat).postDataJSON().settings).toEqual({ domain: "default", refuse_injection: false, temperature: 0.3 });
  await expect(page.getByText("Answer to Why?")).toBeVisible();
  await expect(page.getByText("Written by the AI model llama3.2:3b · 2.3 s")).toBeVisible();
});

test("menu, collections and settings fit a 360 pixel wide page in all schemes", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 740 });
  await add(page, "a.txt", "b.txt");
  await page.getByLabel("New collection").fill(LONG);
  await page.getByRole("button", { name: "Create" }).click();
  await expect(page.getByText(`Collection ${LONG} was created and is open.`)).toBeVisible();
  await add(page, "c.txt", "d.txt");
  await page.getByRole("button", { name: "Delete all" }).click();
  await page.getByLabel("Collection", { exact: true }).selectOption("default");
  await page.getByRole("button", { name: "Delete collection" }).click();
  await fitsInAllSchemes(page);
  await page.getByRole("button", { name: "Settings" }).click();
  await expect(page.getByLabel("Temperature")).toBeVisible();
  await fitsInAllSchemes(page);
  await page.getByRole("button", { name: "Settings" }).click();
  await page.getByRole("button", { name: "AI model: qwen2.5:7b" }).click();
  await expect(page.getByRole("group", { name: "Models" })).toBeInViewport({ ratio: 1 });
  await fitsInAllSchemes(page);
  await page.getByLabel("Question", { exact: true }).fill(LONG);
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page.getByText(`Answer to ${LONG}`)).toBeVisible();
  await fitsInAllSchemes(page);
  await page.getByRole("button", { name: "Menu" }).click();
  await page.getByRole("button", { name: /^Delete chat/ }).click();
  await fitsInAllSchemes(page);
});

async function fitsInAllSchemes(page: Page) {
  for (const scheme of ["night", "case", "clinical", "terminal", "neon"]) {
    await page.evaluate((name) => (document.documentElement.dataset.scheme = name), scheme);
    const problems = await page.evaluate(() => {
      const found = document.documentElement.scrollWidth > innerWidth ? ["page scrolls sideways"] : [];
      for (const element of document.querySelectorAll<HTMLElement>("header *, main *:not(.sr-only), section[aria-label=Documents] *:not(.sr-only, option), section[aria-label=Settings] *:not(option)")) {
        const { left, right } = element.getBoundingClientRect();
        if (left < 0 || right > innerWidth) found.push(`${element.tagName} ${element.textContent?.slice(0, 30)}`);
      }
      return found;
    });
    expect(problems, scheme).toEqual([]);
  }
}
