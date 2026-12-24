import { expect, test as base } from "@playwright/test";

/** Test that fails on a request to any other address, an error in the page, or a policy violation. */
export const test = base.extend<{ guard: void; refusal: number | null }>({
  /** HTTP status that a test expects. Chromium reports every failed reply as a console error. */
  refusal: [null, { option: true }],
  guard: [
    async ({ page, baseURL, refusal }, use) => {
      const problems: string[] = [];
      page.on("request", (request) => {
        const { protocol, origin } = new URL(request.url());
        if (protocol !== "data:" && origin !== baseURL) problems.push(`outside request: ${request.url()}`);
      });
      // Chromium reports policy violations as console errors
      page.on("console", (message) => {
        const isExpected = refusal !== null && message.text().includes(`status of ${refusal} `);
        if (message.type() === "error" && !isExpected) problems.push(`console: ${message.text()}`);
      });
      page.on("pageerror", (error) => problems.push(`page error: ${error.message}`));
      await use();
      expect(problems).toEqual([]);
    },
    { auto: true },
  ],
});

export { expect };
