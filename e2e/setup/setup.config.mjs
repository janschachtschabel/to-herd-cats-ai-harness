// The setup wizard on a fresh installation (plan Einrichtungsassistent, Task 6): not a
// file of the suite (`npm test` never runs it; the suite's installation has its owner
// from the environment), started with `npm run setup-wizard`. The app runs as for the
// suite (`../global-setup.mjs`: role all, a scratch database, the stubs), but with
// nobody in it: HERD_E2E_NO_OWNER=1 leaves out HERD_BOOTSTRAP_ADMIN_*, and the app's
// stdout, where the start writes the setup code, goes to HERD_E2E_APP_LOG.
// HERD_E2E_PORT moves the ports as for the suite.
import { defineConfig, devices } from "@playwright/test";

process.env.HERD_E2E_NO_OWNER = "1";
const port = Number(process.env.HERD_E2E_PORT || 18080);
const executablePath = process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE || undefined;

export default defineConfig({
  testDir: ".",
  testMatch: /setup-wizard\.spec\.mjs$/,
  globalSetup: "../global-setup.mjs",
  fullyParallel: false,
  workers: 1,
  timeout: 120_000,
  expect: { timeout: 15_000 },
  forbidOnly: !!process.env.CI,
  reporter: "list",
  use: {
    baseURL: `http://127.0.0.1:${port}`,
    locale: "de-DE",
    timezoneId: "Europe/Berlin",
    trace: "retain-on-failure",
  },
  projects: [
    {
      name: "setup",
      use: { ...devices["Desktop Chrome"], launchOptions: { executablePath } },
    },
  ],
});
