// The setup wizard's browser test: the code from the app's log, and a page watched for
// console errors and failed requests (as the walk's findings, `walk/walk-helpers.mjs`).
import { readFileSync } from "node:fs";

export const HEADERS = { "X-Requested-With": "herd" };
const CODE = /setup code: ([A-Z2-7]{5}(?:-[A-Z2-7]{5}){3})/g;

/** The last setup code the app's starts wrote to HERD_E2E_APP_LOG; never printed. */
export function codeFromLog(path = process.env.HERD_E2E_APP_LOG) {
  if (!path) throw new Error("HERD_E2E_APP_LOG is not set: run `npm run setup-wizard`");
  const codes = [...readFileSync(path, "utf8").matchAll(CODE)].map((match) => match[1]);
  if (codes.length === 0) throw new Error("the app's log holds no setup code");
  return codes.at(-1);
}

/** Every line of the app's log that names the wizard (the address line, the code's). */
export function setupLines(path = process.env.HERD_E2E_APP_LOG) {
  return readFileSync(path, "utf8")
    .split("\n")
    .filter((line) => line.startsWith("setup: "));
}

/**
 * Notes what goes wrong on `page`: console errors, page errors, failed requests and
 * answers ≥ 400 that `expected` (a list of `[status, method, path]`, the path a string
 * or a RegExp; the list may grow while the test runs) does not name. A 401 of
 * `/api/auth/me` while nobody is signed in is always expected.
 */
export function watch(page, expected) {
  const found = [];
  page.on("console", (message) => {
    if (message.text().startsWith("Failed to load resource")) return; // noted below
    if (message.type() === "error") found.push(`console: ${message.text()}`);
  });
  page.on("pageerror", (error) => found.push(`pageerror: ${error}`));
  page.on("requestfailed", (request) => {
    const failure = request.failure()?.errorText ?? "";
    if (failure.includes("ERR_ABORTED")) return; // left the page while it loaded
    found.push(`requestfailed: ${request.method()} ${request.url()} ${failure}`);
  });
  page.on("response", (response) => {
    const status = response.status();
    if (status < 400) return;
    const method = response.request().method();
    const path = new URL(response.url()).pathname;
    if (status === 401 && path === "/api/auth/me") return;
    const named = (p) => (p instanceof RegExp ? p.test(path) : p === path);
    if (expected.some(([s, m, p]) => s === status && m === method && named(p))) return;
    found.push(`http: ${method} ${path} ${status}`);
  });
  return found;
}
