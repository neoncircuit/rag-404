import type { Page } from "@playwright/test";
import { expect, test } from "./fixture";

async function ask(page: Page, question: string) {
  await page.getByLabel("Question", { exact: true }).fill(question);
  await page.getByRole("button", { name: "Send" }).click();
}
const list = (page: Page) => page.getByRole("list", { name: "Chats" });
const conversation = (page: Page) => page.getByRole("region", { name: "Conversation" });

test.beforeEach(async ({ page }) => {
  await page.goto("/");
});

test("goes back and forth between two chats, and a reload removes both", async ({ page }) => {
  await ask(page, "first question.");
  await expect(conversation(page)).toContainText("Answer to first question.");
  await page.getByRole("button", { name: "New chat" }).click();
  await expect(page.getByLabel("Question", { exact: true })).toBeFocused();
  await ask(page, "second question.");
  await expect(conversation(page)).toContainText("Answer to second question.");

  await list(page).getByRole("button", { name: /^first/ }).click();
  await expect(conversation(page)).toContainText("Answer to first question.");
  await expect(conversation(page)).not.toContainText("second");
  const chat = page.waitForRequest("**/api/chat");
  await ask(page, "third question.");
  expect((await chat).postDataJSON().history[0].content).toBe("first question.");

  expect(await page.evaluate(() => [Object.keys(localStorage), Object.keys(sessionStorage), document.cookie])).toEqual([[], [], ""]);
  await page.reload();
  await expect(page.getByText("No chats yet.")).toBeVisible();
});

test("keeps writing while another chat is open, and can be stopped there", async ({ page }) => {
  await ask(page, "endless");
  await expect(page.getByText(/word word/)).toBeVisible();
  await page.getByRole("button", { name: "New chat" }).click();
  await expect(list(page).getByText("Writing…")).toBeVisible();
  await page.getByLabel("Question", { exact: true }).fill("next");
  await expect(page.getByRole("button", { name: "Send" })).toBeDisabled();
  await list(page).getByRole("button", { name: /^endless/ }).click();
  await page.getByRole("button", { name: "Stop" }).click();
  await expect(page.getByText("Stopped. This answer is incomplete.")).toBeVisible();
});

test("renames and deletes a chat with the keyboard", async ({ page }) => {
  await ask(page, "first question.");
  await expect(conversation(page)).toContainText("Answer to first question.");
  await page.getByRole("button", { name: "Rename" }).press("Enter");
  await page.keyboard.type("Duty of care");
  await page.keyboard.press("Enter");
  await expect(list(page).getByRole("button", { name: /^Duty of care/ })).toBeVisible();
  await page.getByRole("button", { name: "Delete chat" }).press("Enter");
  await expect(page.getByRole("button", { name: "Cancel" })).toBeFocused();
  await page.keyboard.press("Shift+Tab");
  await page.keyboard.press("Enter");
  await expect(page.getByText("No chats yet.")).toBeVisible();
  await expect(page.getByLabel("Question", { exact: true })).toBeFocused();
});

test("has a menu on a 360 pixel wide page, also far down in a chat", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 740 });
  await page.getByRole("button", { name: "Documents (0)" }).click(); // Open in front of the chat, because nothing is stored
  for (let number = 1; number <= 6; number++) {
    await ask(page, `question ${number}.`);
    await expect(conversation(page)).toContainText(`Answer to question ${number}.`);
  }
  await expect(page.getByRole("button", { name: "New chat" })).toBeHidden();
  await page.getByRole("button", { name: "Menu" }).click();
  await expect(page.getByRole("button", { name: "New chat" })).toBeInViewport();
  await page.getByRole("button", { name: "New chat" }).click();
  await expect(page.getByRole("button", { name: "New chat" })).toBeHidden();
  await expect(page.getByLabel("Question", { exact: true })).toBeInViewport();
});
