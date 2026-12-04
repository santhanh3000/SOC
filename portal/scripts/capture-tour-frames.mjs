// Capture real OwlSOC screens as backdrops for the guided-cursor tour video, plus the exact
// on-screen coordinates of the elements the cursor will move to. Drives the local app in
// REPLAY_MODE with seeded demo data, signed in as the seeded CLIENT APPROVER (so the case page
// shows the real Approve / Reject controls). The demo password + MFA are not secrets — they
// unlock only the seeded demo identity, and only while AUTH_DEMO_MODE is on. No Anthropic API
// calls; this only screenshots the local UI.
//
// Output:
//   video/public/frames/*.png        full-page screenshots (1920 CSS px wide)
//   video/public/frames/targets.json per-page page height + element rects (CSS px)
//
// Run with the dev server up:  node portal/scripts/capture-tour-frames.mjs
import { chromium } from "playwright";
import { fileURLToPath } from "node:url";
import { dirname, resolve } from "node:path";
import { mkdirSync, writeFileSync } from "node:fs";

const BASE = process.env.PORTAL_URL || "http://127.0.0.1:3000";
const HERE = dirname(fileURLToPath(import.meta.url));
const FRAMES = resolve(HERE, "../../video/public/frames");
mkdirSync(FRAMES, { recursive: true });

// 1920-wide layout so backdrops fill a 1920x1080 video frame 1:1. deviceScaleFactor 2 keeps text
// crisp when the (2x) PNG is displayed back down at 1920 — coordinates below stay in CSS px.
const VIEWPORT = { width: 1920, height: 1080 };

async function settle(page) {
  await page.waitForLoadState("networkidle").catch(() => {});
  await page.waitForTimeout(1000); // fonts + entrance transitions
}

async function submitForm(page) {
  await page.locator("form").first().evaluate((f) => f.requestSubmit());
}

async function login(page, { email, password, mfa }) {
  await page.goto(BASE + "/login", { waitUntil: "networkidle" });
  await page.waitForSelector('input[type="email"]');
  await page.waitForTimeout(1500); // let Next dev hydration attach handlers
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

// Pull the on-screen geometry we need to aim the cursor: page height + labelled rects for links,
// nav, headings, buttons and toggles. All in CSS px, relative to the top-left of the full page.
async function extractTargets(page) {
  return page.evaluate(() => {
    const rect = (el) => {
      const r = el.getBoundingClientRect();
      const sx = window.scrollX,
        sy = window.scrollY;
      return {
        x: Math.round(r.left + sx),
        y: Math.round(r.top + sy),
        w: Math.round(r.width),
        h: Math.round(r.height),
        cx: Math.round(r.left + sx + r.width / 2),
        cy: Math.round(r.top + sy + r.height / 2),
      };
    };
    const txt = (el) => (el.innerText || el.textContent || "").trim().replace(/\s+/g, " ").slice(0, 90);
    const visible = (el) => {
      const r = el.getBoundingClientRect();
      return r.width > 4 && r.height > 4;
    };
    const map = (sel, extra = () => ({})) =>
      [...document.querySelectorAll(sel)].filter(visible).map((el) => ({ text: txt(el), rect: rect(el), ...extra(el) }));

    return {
      pageHeight: Math.max(document.documentElement.scrollHeight, document.body.scrollHeight),
      caseLinks: map('a[href^="/cases/"]', (el) => ({ href: el.getAttribute("href") })),
      navLinks: map("nav a, header a", (el) => ({ href: el.getAttribute("href") })),
      headings: map("h1, h2, h3, h4"),
      buttons: map('button, [role="button"]'),
      toggles: map('[role="switch"], input[type="checkbox"]', (el) => ({
        checked: el.getAttribute("aria-checked") || el.checked || null,
        aria: el.getAttribute("aria-label") || "",
      })),
    };
  });
}

async function capture(page, route, name, targets) {
  await page.goto(BASE + route, { waitUntil: "domcontentloaded" });
  await settle(page);
  await page.screenshot({ path: `${FRAMES}/${name}.png`, fullPage: true });
  const t = await extractTargets(page);
  targets[name] = { route, ...t };
  console.log(`  captured ${name}.png  (page ${t.pageHeight}px, ${t.caseLinks.length} case links, ${t.buttons.length} buttons)`);
}

async function firstCaseId(page, route) {
  await page.goto(BASE + route, { waitUntil: "domcontentloaded" });
  await settle(page);
  const href = await page.getAttribute('a[href^="/cases/"]', "href");
  if (!href) throw new Error("no case link on " + route);
  return href.split("?")[0].replace("/cases/", "");
}

const browser = await chromium.launch();
const targets = {};
try {
  const ctx = await browser.newContext({ viewport: VIEWPORT, deviceScaleFactor: 2 });
  const page = await ctx.newPage();

  // Client approver: can see the case investigation AND the human-approval controls.
  await login(page, { email: "approver@acme.demo", password: "owlsoc-demo", mfa: "424242" });

  await capture(page, "/overview", "overview", targets);
  await capture(page, "/cases", "cases", targets);
  const caseId = await firstCaseId(page, "/cases");
  await capture(page, `/cases/${caseId}`, "case", targets);
  await capture(page, "/sources", "sources", targets);
  await capture(page, "/response-settings", "settings", targets);

  writeFileSync(`${FRAMES}/targets.json`, JSON.stringify(targets, null, 2));
  console.log("DONE — frames + targets.json in video/public/frames/");
  await ctx.close();
} finally {
  await browser.close();
}
