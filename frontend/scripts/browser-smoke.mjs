import { chromium } from "@playwright/test";
import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const output = path.join(root, "reports", "verification");
await mkdir(output, { recursive: true });
const browser = await chromium.launch({ headless: true });
const page = await browser.newPage({ viewport: { width: 1440, height: 1000 }, deviceScaleFactor: 1 });
const pageErrors = [];
const consoleErrors = [];
page.on("pageerror", (error) => pageErrors.push(error.message));
page.on("console", (message) => {
  if (message.type() === "error") consoleErrors.push(message.text());
});

const checks = {};
try {
  await page.goto("http://localhost:3000", { waitUntil: "domcontentloaded", timeout: 60_000 });
  await page.getByText("Next-session research forecast", { exact: true }).waitFor({ timeout: 120_000 });
  checks.initialPrediction = true;
  checks.watchlistRows = await page.locator("aside button").count();
  if (checks.watchlistRows !== 15) throw new Error(`Expected 15 watchlist rows, got ${checks.watchlistRows}`);
  checks.modelRows = await page.locator("tbody tr").count();
  if (checks.modelRows !== 6) throw new Error(`Expected six model rows, got ${checks.modelRows}`);
  await page.screenshot({ path: path.join(output, "frontend-desktop.png"), fullPage: true, animations: "disabled" });

  await page.locator("aside button").filter({ hasText: "TCS" }).click();
  await page.waitForURL(/ticker=TCS\.NS/);
  await page.getByText("Tata Consultancy Services", { exact: true }).first().waitFor();
  await page.waitForFunction(() => document.querySelector("main")?.textContent?.includes("RBF Support Vector Regression"), null, { timeout: 120_000 });
  checks.stockSwitch = true;

  const weeklyResponse = page.waitForResponse((response) => response.url().includes("/data?") && response.url().includes("1wk") && response.status() === 200, { timeout: 120_000 });
  await page.getByRole("button", { name: "1W", exact: true }).click();
  await weeklyResponse;
  checks.intervalSwitch = true;

  await page.goto("http://localhost:3000/INFY", { waitUntil: "domcontentloaded" });
  await page.waitForURL(/ticker=INFY\.NS/);
  await page.getByText("Infosys", { exact: true }).first().waitFor({ timeout: 60_000 });
  checks.legacyDeepLink = true;

  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("http://localhost:3000/?ticker=RELIANCE.NS", { waitUntil: "domcontentloaded" });
  await page.getByText("Next-session research forecast", { exact: true }).waitFor({ timeout: 120_000 });
  checks.mobileOverflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  if (checks.mobileOverflow > 1) throw new Error(`Mobile page overflows by ${checks.mobileOverflow}px`);
  await page.screenshot({ path: path.join(output, "frontend-mobile.png"), fullPage: true, animations: "disabled" });
  checks.mobileLayout = true;
  checks.pageErrors = pageErrors;
  checks.consoleErrors = consoleErrors;
  if (pageErrors.length) throw new Error(`Browser JavaScript errors: ${pageErrors.join(" | ")}`);
  checks.passed = true;
} catch (error) {
  checks.passed = false;
  checks.failure = String(error);
  await page.screenshot({ path: path.join(output, "frontend-failure.png"), fullPage: true }).catch(() => {});
  throw error;
} finally {
  await writeFile(path.join(output, "frontend-browser.json"), JSON.stringify(checks, null, 2) + "\n");
  await browser.close();
}

console.log(JSON.stringify(checks, null, 2));
