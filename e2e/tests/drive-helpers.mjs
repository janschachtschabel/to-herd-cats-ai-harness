// Google Drive against the Drive stub of global-setup.mjs (plan M11 task 22; public port
// + 11, `tests.support.google_drive_stub_process`: every token opens every file, the
// folder „Projekt Kranich“ with „Angebot Kranich“ and „Notizen Kranich.txt“ seeded): the
// integration switches, a Drive app of the spec's whose consent the OAuth stub gives at
// once, and letting everything go again.
import { expect, request as playwrightRequest } from "@playwright/test";
import { call } from "./helpers.mjs";
import { OAUTH_STUB, resetOAuth } from "./mcp-helpers.mjs";

const port = Number(process.env.HERD_E2E_PORT || 18080);
const DRIVE = `https://localhost:${port + 11}`;

/** A request to a control route of the Drive stub (never part of the API). */
export async function driveStub(method, path, data) {
  const stub = await playwrightRequest.newContext({ ignoreHTTPSErrors: true });
  const answer = await stub.fetch(`${DRIVE}${path}`, { method, data });
  expect(answer.ok(), `${method} ${path}: ${answer.status()}`).toBeTruthy();
  const body = await answer.json();
  await stub.dispose();
  return body;
}

/** Sets the organisation's integration switches (`drive_enabled`, `mail_enabled`). */
export async function integrations(admin, switches) {
  const stored = await call(admin, "GET", "/api/admin/integration-settings");
  return call(admin, "PUT", "/api/admin/integration-settings", {
    ...switches,
    version: stored.version,
  });
}

/** A Drive app from Google's template, its endpoints then moved to the OAuth stub (an
 *  administration may change them; the template names Google's). Tokens without
 *  expiry, a refresh token only for offline access, as Google gives them. */
export async function driveApp(admin) {
  await resetOAuth();
  const oauth = await playwrightRequest.newContext({ ignoreHTTPSErrors: true });
  await oauth.post(`${OAUTH_STUB}/_stub/script`, {
    data: { expires_in: null, offline_only: true },
  });
  await oauth.dispose();
  const made = await call(admin, "POST", "/api/admin/drive/oauth-clients/google", {
    name: "Google Drive (Stub)",
    client_id: "herd-client",
    client_secret: { value: "client-SECRET-value-42" },
  });
  return call(admin, "PATCH", `/api/admin/drive/oauth-clients/${made.id}`, {
    version: made.version,
    authorization_endpoint: `${OAUTH_STUB}/authorize`,
    token_endpoint: `${OAUTH_STUB}/token`,
    revocation_endpoint: `${OAUTH_STUB}/revoke`,
    token_auth: "client_secret_post",
  });
}

/** Every Drive connection disconnected, the app removed, the stubs as they started. */
export async function clearDrive(admin, app) {
  const all = await call(admin, "GET", "/api/admin/drive-accounts?limit=100");
  for (const account of all.items) {
    await call(admin, "POST", `/api/admin/drive-accounts/${account.id}/disconnect`);
  }
  if (app) {
    const stored = await call(admin, "GET", `/api/admin/drive/oauth-clients/${app.id}`);
    await call(
      admin,
      "DELETE",
      `/api/admin/drive/oauth-clients/${app.id}?version=${stored.version}`,
    );
  }
  await resetOAuth();
  await driveStub("POST", "/_stub/reset");
}

/** Connects Drive through its consent from `page` (a profile or a space page showing
 *  the button `button`): the OAuth stub answers at once and sends the browser back to
 *  `/drive/connected`, which says so and leads back. */
export async function connectDrive(page, button) {
  await page.getByRole("button", { name: button }).click();
  await expect(page.getByText("Google Drive ist verbunden.")).toBeVisible();
}

/** The section of Drive files in a page (a ticket's, a page's or a space's) and one
 *  linked file's row in it. */
export const driveFiles = (page) => page.getByRole("region", { name: /^Drive-Dateien/ }).first();
export const linkRow = (page, title) => page.getByRole("listitem", { name: title, exact: true });

/** Attaches the file `name` inside the folder „Projekt Kranich“ through the source whose
 *  option names `source`, from the attach dialog of the section `section`. */
export async function attachFromFolder(page, section, source, name) {
  await section.getByRole("button", { name: "Drive-Datei anhängen" }).click();
  const dialog = page.getByRole("dialog", { name: "Drive-Datei anhängen" });
  const over = dialog.getByRole("combobox", { name: "Über" });
  const option = over.getByRole("option", { name: source });
  await over.selectOption(await option.getAttribute("value"));
  await dialog.getByRole("button", { name: "Projekt Kranich" }).click();
  const item = dialog.getByRole("listitem").filter({ hasText: name });
  await item.getByRole("button", { name: "Anhängen" }).click();
  await expect(dialog).toHaveCount(0);
  await expect(linkRow(section, name)).toBeVisible();
}
