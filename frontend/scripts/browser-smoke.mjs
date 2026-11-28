import { chromium } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const output = path.join(root, "reports", "verification");
await mkdir(output, { recursive: true });
const browser = await chromium.launch({ headless: true });
const context = await browser.newContext({ viewport: { width: 1440, height: 1000 }, deviceScaleFactor: 1 });
const page = await context.newPage();
const pageErrors = [];
const consoleErrors = [];
page.on("pageerror", (error) => pageErrors.push(error.message));
page.on("console", (message) => {
  if (message.type() === "error") consoleErrors.push(message.text());
});

const checks = {};
const waitForForecast = async () => {
  await page.getByText("Next-session research forecast", { exact: true }).waitFor({ timeout: 120_000 });
  await page.getByText("Loading completed 1D bars…", { exact: true }).waitFor({ state: "hidden", timeout: 120_000 }).catch(() => {});
};
const checkThemeColors = async () => {
  const styles = await page.getByTestId("forecast-panel").evaluate((element) => ({
    border: getComputedStyle(element).borderTopColor,
    foreground: getComputedStyle(element).color,
    background: getComputedStyle(element).backgroundColor,
  }));
  checks.themeColors = styles;
  if (styles.border === styles.foreground) throw new Error("Theme regression: card border falls back to foreground color");
  if (styles.background === "rgba(0, 0, 0, 0)" || styles.background === "transparent") throw new Error("Theme regression: card background is transparent");
};
const checkAccessibility = async (name) => {
  const result = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]).analyze();
  const violations = result.violations.filter((violation) => violation.impact === "critical" || violation.impact === "serious");
  checks[name] = violations.map((violation) => ({ id: violation.id, impact: violation.impact, description: violation.description, targets: violation.nodes.map((node) => node.target) }));
  if (violations.length) throw new Error(`${name}: ${violations.map((violation) => violation.id).join(", ")}`);
};

try {
  // Cold start: the free-tier host answers with its spin-up page before it is ready.
  const coldContext = await browser.newContext({ viewport: { width: 1440, height: 1000 }, deviceScaleFactor: 1 });
  const coldPage = await coldContext.newPage();
  const coldPageErrors = [];
  coldPage.on("pageerror", (error) => coldPageErrors.push(error.message));
  const coldAttempts = new Map();
  const failFirstAttempt = async (route) => {
    const key = route.request().url();
    const seen = coldAttempts.get(key) ?? 0;
    coldAttempts.set(key, seen + 1);
    if (seen === 0) {
      await route.fulfill({ status: 503, contentType: "text/html", body: "<html><body>Service spinning up</body></html>" });
      return;
    }
    await route.continue();
  };
  await coldPage.route("**/health", failFirstAttempt);
  await coldPage.route("**/api/v1/stocks", failFirstAttempt);
  await coldPage.goto("http://localhost:3000", { waitUntil: "domcontentloaded", timeout: 60_000 });
  const waitPanel = coldPage.getByTestId("backend-wait");
  await waitPanel.waitFor({ timeout: 30_000 });
  checks.coldStartPanel = true;
  await coldPage.getByText("Waking up the research backend", { exact: true }).waitFor({ timeout: 30_000 });
  checks.coldStartWarming = true;
  const waitText = await waitPanel.innerText();
  checks.coldStartMessage = waitText;
  if (!/please wait/i.test(waitText)) throw new Error("Cold-start panel is missing the please-wait message");
  if (!/free tier/i.test(waitText)) throw new Error("Cold-start panel does not explain the free-tier sleep");
  if (!/\d{2}:\d{2}/.test(waitText)) throw new Error("Cold-start panel is missing the elapsed timer");
  const animations = await coldPage.getByTestId("backend-wait-animation").evaluate((element) => [
    ...element.querySelectorAll("*"),
  ].map((child) => getComputedStyle(child).animationName));
  checks.coldStartAnimations = animations;
  if (!animations.some((name) => name.includes("backend-pulse"))) throw new Error("Cold-start pulse animation is not applied");
  if (!animations.some((name) => name.includes("backend-spin"))) throw new Error("Cold-start spinner animation is not applied");
  await coldPage.screenshot({ path: path.join(output, "frontend-cold-start.png"), fullPage: true, animations: "disabled" });
  await waitPanel.waitFor({ state: "hidden", timeout: 60_000 });
  checks.coldStartRecovery = true;
  if (coldPageErrors.length) throw new Error(`Cold-start browser JavaScript errors: ${coldPageErrors.join(" | ")}`);
  await coldContext.close();

  // Blocked: an extension stops the request before it reaches the network, so
  // there is no HTTP status to classify. The panel must name the real cause.
  const blockedContext = await browser.newContext({ viewport: { width: 1440, height: 1000 }, deviceScaleFactor: 1 });
  const blockedPage = await blockedContext.newPage();
  const blockedPageErrors = [];
  blockedPage.on("pageerror", (error) => blockedPageErrors.push(error.message));
  await blockedPage.route("**/health", (route) => route.abort());
  await blockedPage.route("**/api/v1/stocks", (route) => route.abort());
  await blockedPage.goto("http://localhost:3000", { waitUntil: "domcontentloaded", timeout: 60_000 });
  const blockedPanel = blockedPage.getByTestId("backend-wait");
  await blockedPanel.waitFor({ timeout: 30_000 });
  checks.blockedPanel = true;
  await blockedPage.getByText("A browser extension is blocking the API", { exact: true }).waitFor({ timeout: 30_000 });
  checks.blockedMessage = true;
  const blockedText = await blockedPanel.innerText();
  checks.blockedCopy = blockedText;
  if (!/ad blocker/i.test(blockedText)) throw new Error("Blocked panel does not mention the ad blocker");
  if (!/allowlist/i.test(blockedText)) throw new Error("Blocked panel does not explain the fix");
  if (!/localhost:8000/.test(blockedText)) throw new Error("Blocked panel does not name the API host");
  await blockedPage.screenshot({ path: path.join(output, "frontend-blocked.png"), fullPage: true, animations: "disabled" });
  if (blockedPageErrors.length) throw new Error(`Blocked browser JavaScript errors: ${blockedPageErrors.join(" | ")}`);
  await blockedContext.close();

  await page.goto("http://localhost:3000", { waitUntil: "domcontentloaded", timeout: 60_000 });
  await waitForForecast();
  checks.initialPrediction = true;
  await checkThemeColors();
  await checkAccessibility("desktopAccessibility");
  checks.watchlistRows = await page.locator("[data-stock-ticker]").count();
  if (checks.watchlistRows !== 15) throw new Error(`Expected 15 watchlist rows, got ${checks.watchlistRows}`);
  checks.watchlistClipping = await page.getByTestId("watchlist").evaluate((aside) => {
    const asideRight = aside.getBoundingClientRect().right;
    return [...aside.querySelectorAll("[data-stock-ticker]")].flatMap((row) => {
      const rowRight = row.getBoundingClientRect().right;
      const childrenOutside = [...row.querySelectorAll("*")].some((child) => child.getBoundingClientRect().right > rowRight + 1);
      return rowRight > asideRight + 1 || childrenOutside ? [row.getAttribute("data-stock-ticker")] : [];
    });
  });
  if (checks.watchlistClipping.length) throw new Error(`Watchlist content is clipped: ${checks.watchlistClipping.join(", ")}`);
  await page.screenshot({ path: path.join(output, "frontend-desktop.png"), fullPage: true, animations: "disabled" });

  await page.getByRole("tab", { name: "Models", exact: true }).click();
  await page.getByTestId("model-table").waitFor({ timeout: 120_000 });
  checks.modelRows = await page.locator("[data-model-family]").count();
  if (checks.modelRows !== 6) throw new Error(`Expected six model rows, got ${checks.modelRows}`);
  await checkAccessibility("modelsAccessibility");
  await page.screenshot({ path: path.join(output, "frontend-models.png"), fullPage: true, animations: "disabled" });

  await page.getByRole("tab", { name: "Overview", exact: true }).click();
  await page.locator('[data-stock-ticker="TCS.NS"]').click();
  await page.waitForURL(/ticker=TCS\.NS/);
  await page.getByText("Tata Consultancy Services", { exact: true }).first().waitFor();
  await page.waitForFunction(() => document.querySelector("main")?.textContent?.includes("RBF Support Vector Regression"), null, { timeout: 120_000 });
  checks.stockSwitch = true;

  const weeklyResponse = page.waitForResponse((response) => response.url().includes("/data?") && response.url().includes("1wk") && response.status() === 200, { timeout: 120_000 });
  await page.getByRole("radio", { name: "1W", exact: true }).click();
  await weeklyResponse;
  checks.intervalSwitch = true;

  await page.keyboard.press("Control+k");
  await page.getByPlaceholder("Search stocks and commands…").fill("HDFC Bank");
  await page.locator("[cmdk-item]").filter({ hasText: "HDFCBANK" }).click();
  await page.waitForURL(/ticker=HDFCBANK\.NS/);
  await page.getByText("HDFC Bank", { exact: true }).first().waitFor();
  checks.commandMenu = true;

  await page.getByRole("tab", { name: "Methodology", exact: true }).click();
  await page.getByText("Active registry", { exact: true }).waitFor();
  await page.getByText("20261123T161855497495Z", { exact: true }).waitFor();
  checks.methodology = true;

  await page.goto("http://localhost:3000/INFY", { waitUntil: "domcontentloaded" });
  await page.waitForURL(/ticker=INFY\.NS/);
  await page.getByText("Infosys", { exact: true }).first().waitFor({ timeout: 60_000 });
  checks.legacyDeepLink = true;

  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("http://localhost:3000/?ticker=RELIANCE.NS", { waitUntil: "domcontentloaded" });
  await waitForForecast();
  await checkAccessibility("mobileAccessibility");
  checks.mobileOverflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  if (checks.mobileOverflow > 1) throw new Error(`Mobile page overflows by ${checks.mobileOverflow}px`);
  await page.screenshot({ path: path.join(output, "frontend-mobile.png"), fullPage: true, animations: "disabled" });

  await page.getByRole("button", { name: "Browse stocks", exact: true }).click();
  const dialog = page.getByRole("dialog");
  await dialog.waitFor();
  await dialog.locator('[data-stock-ticker="TCS.NS"]').click();
  await page.waitForURL(/ticker=TCS\.NS/);
  await dialog.waitFor({ state: "hidden" });
  checks.mobileWatchlist = true;
  checks.mobileLayout = true;
  checks.pageErrors = pageErrors;
  checks.consoleErrors = consoleErrors;
  if (pageErrors.length) throw new Error(`Browser JavaScript errors: ${pageErrors.join(" | ")}`);
  if (consoleErrors.length) throw new Error(`Browser console errors: ${consoleErrors.join(" | ")}`);
  checks.passed = true;
} catch (error) {
  checks.passed = false;
  checks.failure = String(error);
  checks.pageErrors = pageErrors;
  checks.consoleErrors = consoleErrors;
  await page.screenshot({ path: path.join(output, "frontend-failure.png"), fullPage: true }).catch(() => {});
  throw error;
} finally {
  await writeFile(path.join(output, "frontend-browser.json"), JSON.stringify(checks, null, 2) + "\n");
  await browser.close();
}

console.log(JSON.stringify(checks, null, 2));
