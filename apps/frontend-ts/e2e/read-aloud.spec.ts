import { expect, test } from "./fixture";

test("speaks an answer with the local voice only, with the keyboard, and stops", async ({ page }) => {
  // The test browser has no voices of its own
  await page.addInitScript(() => {
    const spoken: string[] = [];
    const voices = [["Online", false], ["Zira", true]].map(([name, localService]) => ({ name, lang: "en-US", localService, default: !localService }));
    let last: { onerror?: () => void } | null = null;
    const speech = Object.assign(new EventTarget(), {
      getVoices: () => voices,
      speak: (part: { text: string; voice: { name: string }; onerror?: () => void }) => {
        last = part;
        spoken.push(`${part.voice.name}: ${part.text}`);
      },
      cancel: () => last?.onerror?.(),
    });
    const Utterance = class { constructor(readonly text: string) {} };
    Object.defineProperty(window, "speechSynthesis", { value: speech });
    Object.defineProperty(window, "SpeechSynthesisUtterance", { value: Utterance });
    Object.assign(window, { spoken });
  });
  await page.setViewportSize({ width: 360, height: 740 });
  await page.goto("/");
  await page.getByRole("button", { name: "Documents (0)" }).click(); // It covers the chat on a narrow page
  await page.getByLabel("Question", { exact: true }).fill("Why?");
  await page.keyboard.press("Enter");
  await page.getByRole("button", { name: "Read aloud" }).press("Enter");
  await expect(page.getByRole("button", { name: "Stop reading" })).toBeFocused();
  expect(await page.evaluate(() => (window as unknown as { spoken: string[] }).spoken.join(" "))).toContain("Zira: Answer to Why?");
  if (process.env.SHOT) await page.screenshot({ path: process.env.SHOT });
  await page.keyboard.press("Enter");
  await expect(page.getByRole("button", { name: "Read aloud" })).toBeFocused();
});
