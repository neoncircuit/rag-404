import { defineConfig } from "@playwright/test";

const ORIGIN = "http://127.0.0.1:8415"; // Port of tests/serve_fake_page.py

/** Browser tests on the built page and the real API, with a fake pipeline. */
export default defineConfig({
  testDir: "e2e",
  reporter: "list",
  workers: 1, // One server: it does one job at a time and has one store
  use: { baseURL: ORIGIN, browserName: "chromium" },
  webServer: {
    command: `"${process.env.PYTHON ?? "python"}" -m tests.serve_fake_page`,
    cwd: "../backend-py",
    url: `${ORIGIN}/api/health`,
    reuseExistingServer: false,
  },
});
