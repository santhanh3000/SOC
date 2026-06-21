// Capture real OwlSOC screenshots for the docs set, from the running app in REPLAY_MODE with seeded
// demo data. Logs in as the seeded demo CLIENT and OPERATOR (the demo password/MFA are not secrets;
// they unlock only the seeded demo identities and only when AUTH_DEMO_MODE is on). No Anthropic API
// calls — this only drives the local UI. Output: docs/assets/{client,operator}/*.png
//
// Run with the dev server up:  node portal/scripts/capture-docs-screenshots.mjs
import { chromium } from "playwright";
import { fileURLToPath } from "node:url";
import { dirname, resolve } from "node:path";
import { mkdirSync } from "node:fs";

const BASE = process.env.PORTAL_URL || "http://127.0.0.1:3000";
const HERE = dirname(fileURLToPath(import.meta.url));
const ASSETS = resolve(HERE, "../../docs/assets");
const TENANT = "acme-corp";

const VIEWPORT = { width: 1440, height: 900 };

function outdir(sub) {
  const dir = resolve(ASSETS, sub);
  mkdirSync(dir, { recursive: true });
  return dir;
}

async function settle(page) {
  await page.waitForLoadState("networkidle").catch(() => {});
  await page.waitForTimeout(900); // let fonts + entrance transitions finish
}

async function shot(page, route, file, { full = true } = {}) {
  await page.goto(BASE + route, { waitUntil: "domcontentloaded" });
  await settle(page);
  await page.screenshot({ path: file, fullPage: full });
  console.log("  captured", file.replace(ASSETS + "/", ""));
}

async function submitForm(page) {
  // requestSubmit() invokes the React onSubmit handler directly — robust against the dev-server
  // hydration race where a plain button click can fire before React has attached its listeners.
  await page.locator("form").first().evaluate((f) => f.requestSubmit());
}

async function login(page, { email, password, mfa }) {
  await page.goto(BASE + "/login", { waitUntil: "networkidle" });
  await page.waitForSelector('input[type="email"]');
  await page.waitForTimeout(1500); // let Next dev hydration attach the React handlers
  await page.fill('input[type="email"]', email);
  await page.fill('input[type="password"]', password);
  await submitForm(page);
  if (mfa) {
    await page.waitForSelector('input[inputmode="numeric"]', { timeout: 15000 });
    await page.waitForTimeout(300);
    await page.fill('input[inputmode="numeric"]', mfa);
    await submitForm(page);
  }
  await page.waitForURL((u) => !u.pathname.endsWith("/login"), { timeout: 25000 });
  await settle(page);
}

async function firstCaseId(page, route) {
  await page.goto(BASE + route, { waitUntil: "domcontentloaded" });
  await settle(page);
  const href = await page.getAttribute('a[href^="/cases/"]', "href");
  if (!href) throw new Error("no case link found on " + route);
  return href.split("?")[0].replace("/cases/", "");
}

async function captureClient(browser) {
  console.log("CLIENT screens:");
  const ctx = await browser.newContext({ viewport: VIEWPORT, deviceScaleFactor: 2 });
  const page = await ctx.newPage();
  const dir = outdir("client");

  // Login screen (pre-auth) — capture before signing in.
  await page.goto(BASE + "/login", { waitUntil: "domcontentloaded" });
  await settle(page);
  await page.screenshot({ path: `${dir}/01-login.png`, fullPage: false });
  console.log("  captured client/01-login.png");

  await login(page, { email: "analyst@acme.demo", password: "owlsoc-demo" });

  await shot(page, "/overview", `${dir}/02-overview.png`);
  await shot(page, "/cases", `${dir}/03-cases.png`);
  const caseId = await firstCaseId(page, "/cases");
  await shot(page, `/cases/${caseId}`, `${dir}/04-case-detail.png`);
  await shot(page, `/cases/${caseId}/report`, `${dir}/05-report.png`);
  await shot(page, "/assets", `${dir}/06-attack-surface.png`);
  await shot(page, "/posture", `${dir}/07-posture.png`);
  await shot(page, "/sources", `${dir}/08-sources.png`);
  await shot(page, "/response-settings", `${dir}/09-settings.png`);

  await ctx.close();
  return caseId;
}

async function captureOperator(browser) {
  console.log("OPERATOR screens:");
  const ctx = await browser.newContext({ viewport: VIEWPORT, deviceScaleFactor: 2 });
  const page = await ctx.newPage();
  const dir = outdir("operator");

  await login(page, { email: "operator@owlsoc.demo", password: "owlsoc-demo", mfa: "424242" });

  await shot(page, "/overview", `${dir}/01-fleet.png`);
  await shot(page, "/tenants", `${dir}/02-tenants-onboarding.png`);
  await shot(page, `/cases?tenant=${TENANT}`, `${dir}/03-cases.png`);
  const caseId = await firstCaseId(page, `/cases?tenant=${TENANT}`);
  await shot(page, `/cases/${caseId}?tenant=${TENANT}`, `${dir}/04-case-approvals.png`);
  await shot(page, `/response-settings?tenant=${TENANT}`, `${dir}/05-response-email.png`);
  await shot(page, `/sources?tenant=${TENANT}`, `${dir}/06-sources.png`);
  await shot(page, "/audit", `${dir}/07-audit.png`);

  await ctx.close();
}

const browser = await chromium.launch();
try {
  await captureClient(browser);
  await captureOperator(browser);
  console.log("DONE — screenshots in docs/assets/");
} finally {
  await browser.close();
}
