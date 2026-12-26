// The walk's tools: a watched page per person (console errors, page errors and failed
// requests become findings of the station it was at), a station's picture once a named
// element shows and nothing loads any more, and the list of findings.
import { mkdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { expect } from "@playwright/test";

export const SCREENS =
  process.env.HERD_WALK_SCREENS ||
  join(dirname(fileURLToPath(import.meta.url)), "..", "walk-screens");

/** The demo people's password: from the environment only, never in a file or picture. */
export function walkPassword() {
  const password = process.env.HERD_WALK_PASSWORD;
  if (!password) throw new Error("HERD_WALK_PASSWORD is not set (the demo people's password)");
  return password;
}

export class Findings {
  constructor() {
    this.items = [];
    this.shots = [];
  }

  add(station, kind, detail) {
    this.items.push({ station, kind, detail });
  }

  write() {
    mkdirSync(SCREENS, { recursive: true });
    const out = { shots: this.shots, findings: this.items };
    writeFileSync(join(SCREENS, "walk-findings.json"), `${JSON.stringify(out, null, 2)}\n`);
    return out;
  }
}

/**
 * Watches `page`: what goes wrong is written down under the station `state.station`.
 * Answers ≥ 400 count unless `state.allow` (a list of `[status, RegExp]`) expects them;
 * a 401 of `/api/auth/me` before the sign-in and a refused live stream on leaving a page
 * are always expected.
 */
export function watch(page, findings, who) {
  const state = { station: `${who}: (start)`, allow: [] };
  page.on("console", (message) => {
    // A failed load is written down with its status by the response handler below.
    if (message.text().startsWith("Failed to load resource")) return;
    if (message.type() === "error") findings.add(state.station, "console", message.text());
  });
  page.on("pageerror", (error) => findings.add(state.station, "pageerror", String(error)));
  page.on("requestfailed", (request) => {
    const failure = request.failure()?.errorText ?? "";
    if (failure.includes("ERR_ABORTED")) return; // left the page while it loaded
    findings.add(state.station, "requestfailed", `${request.method()} ${request.url()} ${failure}`);
  });
  page.on("response", (response) => {
    const status = response.status();
    if (status < 400) return;
    const url = new URL(response.url()).pathname;
    if (status === 401 && url === "/api/auth/me") return;
    if (state.allow.some(([s, pattern]) => s === status && pattern.test(url))) return;
    findings.add(state.station, "http", `${response.request().method()} ${url} ${status}`);
  });
  return state;
}

/** Waits until no loading placeholder shows (skeletons carry role=status
 *  „Wird geladen …“, a small box says it as text). */
export async function settled(page) {
  const loading = page.getByRole("status", { name: /^(Wird geladen …|Loading …)$/ });
  await expect(loading).toHaveCount(0, { timeout: 30_000 });
  const said = page.getByText(/^(Wird geladen …|Loading …)$/).filter({ visible: true });
  await expect(said).toHaveCount(0, { timeout: 30_000 });
  await page.evaluate(() => document.fonts.ready);
}

/**
 * One station: opens `url` (if given), waits for `ready(page)` (default: the page's
 * first heading), lets the loading end and takes the picture `<name>.png`.
 */
export async function station(
  page,
  state,
  findings,
  name,
  { url, ready, allow = [], full = true, hidden = false },
) {
  state.station = name;
  state.allow = allow;
  if (url) await page.goto(url);
  if (ready) await ready(page);
  else await expect(page.getByRole("heading", { level: 1 }).first()).toBeVisible();
  await settled(page);
  // A view the person may not open answers „Seite nicht gefunden“; only `hidden` stations should.
  if (!hidden) {
    await expect(
      page.getByRole("heading", { name: /^(Seite nicht gefunden|Page not found)$/ }),
    ).toHaveCount(0);
  }
  mkdirSync(SCREENS, { recursive: true });
  // The shell scrolls inside `main`, so a whole page is a taller window, not `fullPage`.
  const size = page.viewportSize();
  if (full && size) {
    const height = await page.evaluate(() => {
      const main = document.querySelector("main");
      if (!main || main.scrollHeight <= main.clientHeight + 4) return 0;
      return Math.ceil(main.getBoundingClientRect().top + main.scrollHeight);
    });
    if (height > size.height) {
      await page.setViewportSize({
        width: size.width,
        height: Math.min(Math.max(height, size.height), 4000),
      });
      // A view that scrolled to a message (a ticket's „Neu“) starts from the top again.
      await page.evaluate(() => {
        const main = document.querySelector("main");
        if (main) main.scrollTop = 0;
        window.scrollTo(0, 0);
      });
      await page.evaluate(
        () => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done))),
      );
    }
  }
  try {
    await page.screenshot({
      path: join(SCREENS, `${name}.png`),
      animations: "disabled",
      caret: "hide",
    });
  } finally {
    if (size) await page.setViewportSize(size);
  }
  findings.shots.push(name);
}
