// Writes the slides of docs/deck/index.html to data/outputs/deck/rag-404-slides.pdf.
import { mkdirSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { chromium } from "@playwright/test";

const root = new URL("../../../", import.meta.url);
const folder = new URL("data/outputs/deck/", root);
const path = fileURLToPath(new URL("rag-404-slides.pdf", folder));

mkdirSync(folder, { recursive: true });
const browser = await chromium.launch();
try {
  const page = await browser.newPage();
  await page.goto(new URL("docs/deck/index.html", root).href);
  await page.pdf({ path, preferCSSPageSize: true, printBackground: true });
} finally {
  await browser.close();
}
console.log(`Wrote ${path}`);
