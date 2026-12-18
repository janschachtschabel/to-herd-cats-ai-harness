// The tour's pictures for the documents (plan 2026-12-18-zweisprachige-doku, Task 8):
// not a test of the suite (`npm test` never runs it), started with `npm run tour` once
// per language (HERD_WALK_LANG=en, the default, or de). The app runs as for the suite
// (`../global-setup.mjs`: role all, worker included, a fresh scratch database, the
// stubs) but with nobody in it (HERD_E2E_NO_OWNER=1), so the tour begins where a new
// installation begins: the setup wizard with the code from the app's log. Needs
// HERD_WALK_PASSWORD (the owner's and the demo people's password, never written
// anywhere); pictures go to HERD_WALK_SCREENS (default `tour-screens/<lang>/`), with
// `walk-findings.json` beside them.
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { defineConfig, devices } from "@playwright/test";

process.env.HERD_E2E_NO_OWNER = "1";
const lang = process.env.HERD_WALK_LANG === "de" ? "de" : "en";
process.env.HERD_WALK_LANG = lang;
process.env.HERD_WALK_SCREENS ||= join(
  dirname(fileURLToPath(import.meta.url)),
  "..",
  "tour-screens",
  lang,
);
const port = Number(process.env.HERD_E2E_PORT || 18080);
const executablePath = process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE || undefined;
const browserLocale = lang === "de" ? "de-DE" : "en-GB";

export default defineConfig({
  testDir: ".",
  testMatch: /tour\.mjs$/,
  globalSetup: "../global-setup.mjs",
  fullyParallel: false,
  workers: 1,
  timeout: 1_800_000,
  expect: { timeout: 20_000 },
  reporter: "list",
  use: {
    baseURL: `http://127.0.0.1:${port}`,
    locale: browserLocale,
    timezoneId: "Europe/Berlin",
    // The OAuth and Drive stubs answer over https with the run's own certificate.
    ignoreHTTPSErrors: true,
    actionTimeout: 20_000,
    navigationTimeout: 30_000,
    trace: "retain-on-failure",
  },
  projects: [
    {
      name: `tour-${lang}`,
      use: {
        ...devices["Desktop Chrome"],
        viewport: { width: 1440, height: 900 },
        launchOptions: {
          executablePath,
          args: [`--lang=${browserLocale}`],
          // Chromium on Linux takes its UI locale (date fields) from the environment.
          env: {
            ...process.env,
            LANG: lang === "de" ? "de_DE.UTF-8" : "en_GB.UTF-8",
            LANGUAGE: lang,
          },
        },
      },
    },
  ],
});
