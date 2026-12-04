// Google Calendar against the Google stub of global-setup.mjs (plan M10 task 22; public
// port + 10, `tests.support.google_calendar_stub_process`, one Google account per
// person): its control routes, a calendar app of the spec's whose consent the OAuth stub
// gives at once, and connecting a person through that consent.
import { expect, request as playwrightRequest } from "@playwright/test";
import { call } from "./helpers.mjs";
import { OAUTH_STUB, resetOAuth } from "./mcp-helpers.mjs";

const port = Number(process.env.HERD_E2E_PORT || 18080);
const GOOGLE = `https://localhost:${port + 10}`;

/** A request to a control route of the Google stub (never part of the API). */
export async function google(method, path, data) {
  const stub = await playwrightRequest.newContext({ ignoreHTTPSErrors: true });
  const answer = await stub.fetch(`${GOOGLE}${path}`, { method, data });
  expect(answer.ok(), `${method} ${path}: ${answer.status()}`).toBeTruthy();
  const body = await answer.json();
  await stub.dispose();
  return body;
}

/** The events of `subject`'s Google calendars that are titled `title` and live. */
export async function atGoogle(subject, title) {
  const { items } = await google("GET", `/_stub/events?subject=${encodeURIComponent(subject)}`);
  return items.filter((e) => e.summary === title && e.status !== "cancelled");
}

/** A calendar app on the OAuth stub with Google's two scopes. As Google: tokens without
 *  expiry here (the stub process binds a token to its account when it first sees it), a
 *  refresh token only for offline access. */
export async function googleApp(admin) {
  await google("POST", "/_stub/reset");
  await resetOAuth();
  const oauth = await playwrightRequest.newContext({ ignoreHTTPSErrors: true });
  await oauth.post(`${OAUTH_STUB}/_stub/script`, {
    data: { expires_in: null, offline_only: true },
  });
  await oauth.dispose();
  return call(admin, "POST", "/api/admin/calendar/oauth-clients", {
    name: "Google (Stub)",
    authorization_endpoint: `${OAUTH_STUB}/authorize`,
    token_endpoint: `${OAUTH_STUB}/token`,
    revocation_endpoint: `${OAUTH_STUB}/revoke`,
    client_id: "herd-client",
    client_secret: { value: "client-SECRET-value-42" },
    token_auth: "client_secret_post",
    scopes:
      "https://www.googleapis.com/auth/calendar.events " +
      "https://www.googleapis.com/auth/calendar.calendarlist.readonly",
  });
}

/** Removes the people's Google accounts with their events, the app and the stubs' state. */
export async function clearGoogle(admin, app, contexts) {
  for (const context of contexts) {
    if (!context) continue;
    const accounts = await call(context, "GET", "/api/calendar/accounts?limit=100");
    for (const account of accounts.items.filter((a) => a.provider === "google")) {
      await call(context, "DELETE", `/api/calendar/accounts/${account.id}?keep_events=false`);
    }
  }
  if (app) {
    const stored = await call(admin, "GET", `/api/admin/calendar/oauth-clients/${app.id}`);
    await call(
      admin,
      "DELETE",
      `/api/admin/calendar/oauth-clients/${app.id}?version=${stored.version}`,
    );
  }
  await resetOAuth();
  await google("POST", "/_stub/reset");
}

/** Connects Google for the person of `context` through its consent (the OAuth stub
 *  answers at once and sends the browser back), then links her Google calendar
 *  `summary` in both directions. Returns her account, the linked calendar's id and the
 *  link's id. */
export async function connectGoogle(context, subject, summary) {
  await google("POST", "/_stub/expect", { subject, summary });
  const page = await context.newPage();
  await page.goto("/calendar/accounts");
  await page.getByRole("button", { name: "Konto verbinden" }).click();
  const dialog = page.getByRole("dialog", { name: "Kalenderkonto verbinden" });
  await dialog.getByRole("radio", { name: /Google Kalender/ }).check();
  await dialog.getByRole("button", { name: "Weiter zu Google" }).click();
  // Google's consent (the stub) and back to the accounts page.
  await expect(page.getByText(/Dein Google-Kalender ist verbunden/)).toBeVisible();
  const account = page.getByRole("region", { name: "Google", exact: true });
  await account.getByRole("button", { name: "Kalender wählen …" }).click();
  const picker = page.getByRole("dialog", { name: "Kalender wählen" });
  const remote = picker.getByRole("listitem", { name: summary });
  await remote.getByRole("combobox", { name: `Abgleich für ${summary}` }).selectOption("two_way");
  await remote.getByRole("button", { name: "Verknüpfen" }).click();
  await expect(remote.getByText("Verknüpft")).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(account.getByRole("listitem", { name: summary })).toBeVisible();
  // The account's token is hers at the stub (its first request was a Google call).
  await expect.poll(async () => (await google("GET", "/_stub/subjects"))[subject]).toBe(1);
  await page.close();
  const accounts = await call(context, "GET", "/api/calendar/accounts?limit=100");
  const mine = accounts.items.find((a) => a.provider === "google");
  const links = await call(context, "GET", `/api/calendar/accounts/${mine.id}/links?limit=100`);
  return { account: mine, calendarId: links.items[0].calendar_id, linkId: links.items[0].id };
}
