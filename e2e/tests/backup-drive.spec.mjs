// Verwaltung → Sicherung, „Kopien in Google Drive“ in the real app, against the stubs of
// global-setup.mjs: the owner enters the Google app, gives consent, the worker copies a
// new backup by itself, encrypted; the recovery key is shown and confirmed; a copy comes
// back and stands among the archives; everything is let go again. On a phone nothing is
// cut off. Real Google is not asked here.
import { readdirSync, rmSync } from "node:fs";
import { join } from "node:path";
import { expect, request as playwrightRequest, test } from "@playwright/test";
import { call, OWNER, signIn } from "./helpers.mjs";
import { OAUTH_STUB, resetOAuth } from "./mcp-helpers.mjs";
import { openLive } from "./messaging-helpers.mjs";

const STUB = `https://localhost:${Number(process.env.HERD_E2E_PORT || 18080) + 15}`;

async function stub(origin, method, path, data) {
  const context = await playwrightRequest.newContext({ ignoreHTTPSErrors: true });
  const answer = await context.fetch(`${origin}${path}`, { method, data });
  expect(answer.ok(), `${method} ${path}: ${answer.status()}`).toBeTruthy();
  const body = await answer.json();
  await context.dispose();
  return body;
}

test.afterAll(async () => {
  await resetOAuth();
  await stub(STUB, "POST", "/_stub/reset");
});

/** The files share one backup directory: whatever this one left there goes again. */
let there;
test.beforeAll(() => {
  there = readdirSync(process.env.HERD_E2E_BACKUP_DIR);
});
test.afterAll(() => {
  for (const file of readdirSync(process.env.HERD_E2E_BACKUP_DIR)) {
    if (!there.includes(file)) rmSync(join(process.env.HERD_E2E_BACKUP_DIR, file));
  }
});

test.use({ ignoreHTTPSErrors: true });

test("a backup goes to Google Drive by itself, encrypted, and comes back", async ({ context }) => {
  test.setTimeout(240_000);
  await resetOAuth();
  await stub(OAUTH_STUB, "POST", "/_stub/script", { expires_in: null, offline_only: true });
  await signIn(context, OWNER);
  const page = await openLive(context, "/admin/backup");
  const drive = page.getByRole("region", { name: "Kopien in Google Drive" });

  await drive.getByRole("button", { name: "Google-App eintragen …" }).click();
  const app = page.getByRole("dialog", { name: "Google-App eintragen" });
  await app.getByLabel("Client-ID").fill("herd-client");
  await app.getByLabel("Client-Secret").fill("client-SECRET-value-42");
  await app.getByRole("button", { name: "Eintragen" }).click();
  await expect(app).toHaveCount(0);
  await drive.getByRole("button", { name: "Mit Google verbinden" }).click();
  await expect(drive.getByText("Google ist verbunden.", { exact: false })).toBeVisible();

  await page.getByRole("button", { name: "Jetzt sichern" }).click();
  const runs = page.getByRole("region", { name: "Sicherungen" });
  await expect(
    runs.getByRole("row").filter({ hasText: "Verwaltung" }).first(),
  ).toContainText("gelungen", { timeout: 120_000 });
  const { items } = await call(context, "GET", "/api/backups");
  const name = items.find((r) => r.trigger === "admin" && r.state === "ok").archive;
  await drive.getByRole("button", { name: "Jetzt kopieren" }).click();
  await expect(drive.getByText(`Zuletzt kopiert: ${name}`, { exact: false })).toBeVisible({
    timeout: 60_000,
  });
  const { copies } = await stub(STUB, "GET", "/_stub/log");
  expect(copies.find((c) => c.name === `${name}.enc`).begins).toBe("HERDBAK1");

  await drive.getByRole("button", { name: "Schlüssel ansehen …" }).click();
  await page.getByRole("button", { name: "Schlüssel anzeigen" }).click();
  await expect(page.getByText(/^[A-Z2-7]{4}(-[A-Z2-7]{4}){7}$/)).toBeVisible();
  await page.getByRole("button", { name: "Ich habe ihn aufbewahrt" }).click();
  await expect(drive.getByText("laut Bestätigung vom", { exact: false })).toBeVisible();

  // The archive lost here, its copy fetched back.
  rmSync(join(process.env.HERD_E2E_BACKUP_DIR, name));
  await drive.getByRole("button", { name: "Kopien anzeigen" }).click();
  await drive.getByRole("button", { name: `${name} zurückholen` }).click();
  await expect(drive.getByText("ist zurückgeholt und geprüft", { exact: false })).toBeVisible({
    timeout: 60_000,
  });
  const archives = page.getByRole("region", { name: "Archive" });
  await expect(archives.getByRole("row").filter({ hasText: /herd-|upload-/ }).first()).toBeVisible();

  await page.setViewportSize({ width: 390, height: 844 });
  // The shell closes its sidebar only once the browser told it of the new width.
  await expect(page.locator("#sidebar")).toBeHidden();
  const beyond = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  );
  expect(beyond).toBe(0);
  if (process.env.HERD_E2E_SHOTS) {
    await drive.screenshot({ path: join(process.env.HERD_E2E_SHOTS, "narrow.png") });
    await page.setViewportSize({ width: 1440, height: 900 });
    await drive.screenshot({ path: join(process.env.HERD_E2E_SHOTS, "wide.png") });
  }

  await drive.getByRole("button", { name: "Trennen …" }).click();
  await page.getByRole("button", { name: "Trennen", exact: true }).click();
  await expect(drive.getByText("Kein Google-Konto verbunden", { exact: false })).toBeVisible();
  await drive.getByRole("button", { name: "Google-App entfernen …" }).click();
  await page.getByRole("button", { name: "Entfernen", exact: true }).click();
  await expect(drive.getByRole("button", { name: "Google-App eintragen …" })).toBeVisible();
});
