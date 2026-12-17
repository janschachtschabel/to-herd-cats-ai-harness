// The walk through the whole app with the demo data (plan Schlusspaket Task 12): not a
// test of the suite (`npm test` never runs it), started with `npm run walk`. The app
// runs as for the suite (`../global-setup.mjs`: role all, worker included, a fresh
// scratch database, the OpenAI stub). Needs HERD_WALK_PASSWORD (the demo people's
// password, never written anywhere); pictures go to HERD_WALK_SCREENS (default
// /mnt/project-files/konzept/final-screens/), with `walk-findings.json` beside them.
import { defineConfig, devices } from "@playwright/test";

const port = Number(process.env.HERD_E2E_PORT || 18080);
const executablePath = process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE || undefined;

export default defineConfig({
  testDir: ".",
  testMatch: /final-walk\.mjs$/,
  globalSetup: "../global-setup.mjs",
  fullyParallel: false,
  workers: 1,
  timeout: 1_800_000,
  expect: { timeout: 20_000 },
  reporter: "list",
  use: {
    baseURL: `http://127.0.0.1:${port}`,
    locale: "de-DE",
    timezoneId: "Europe/Berlin",
    // A station that cannot act fails within seconds, not at the test's timeout.
    actionTimeout: 20_000,
    navigationTimeout: 30_000,
    trace: "retain-on-failure",
  },
  projects: [
    {
      name: "walk",
      use: {
        ...devices["Desktop Chrome"],
        viewport: { width: 1440, height: 900 },
        // German date fields, as a German browser shows them.
        launchOptions: {
          executablePath,
          args: ["--lang=de-DE"],
          // Chromium on Linux takes its UI locale (date fields) from the environment.
          env: { ...process.env, LANG: "de_DE.UTF-8", LANGUAGE: "de" },
        },
      },
    },
  ],
});
