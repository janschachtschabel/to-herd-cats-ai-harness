// Connected calendars in a real browser (plan M10 task 17): with syncing switched on, a
// person connects a CalDAV account in three steps (the address is looked up, the
// server found is confirmed, only then user name and app password), links its
// calendar „Arbeit“ in both directions and sees its event in the calendar, filled by
// the worker's sync loop from the CalDAV stub of global-setup.mjs (public port + 9).
// When the event changes at the server and here before the next round, the server's
// version wins and hers shows in the conflict list, read-only, until she marks it done.
//
// Google (plan M10 task 22, acceptance (a), against the Google stub of global-setup.mjs
// at public port + 10 until Jan's real OAuth client is there, question J6): Anna and
// Ben each connect Google through its consent (the OAuth stub) and choose their
// calendar; a series Anna makes in hers with Ben invited stands in both their Google
// calendars (hers as the organiser's event, his as the copy of his invitation). A
// change at Google shows after „Jetzt abgleichen“; a change on both sides keeps hers
// in the conflict list, read-only.
import { expect, request as playwrightRequest, test } from "@playwright/test";
import { MEMBER, OWNER, call, signIn } from "./helpers.mjs";
import { person } from "./messaging-helpers.mjs";
import { OAUTH_STUB, resetOAuth } from "./mcp-helpers.mjs";
import { calendarSwitches } from "./calendar-helpers.mjs";

test.describe.configure({ mode: "serial" });

const port = Number(process.env.HERD_E2E_PORT || 18080);
const SERVER = `https://localhost:${port + 9}`;
const GOOGLE = `https://localhost:${port + 10}`;

let anna;

test.beforeAll(async ({ browser }) => {
  anna = await browser.newContext();
  await signIn(anna, OWNER);
  await calendarSwitches(anna, { sync_enabled: true });
});

test.afterAll(async () => {
  if (anna) {
    // Nothing of this spec stays for later specs: every account goes with its events
    // (its calendars archived), and syncing goes off again.
    const accounts = await call(anna, "GET", "/api/calendar/accounts?limit=100");
    for (const account of accounts.items) {
      await call(anna, "DELETE", `/api/calendar/accounts/${account.id}?keep_events=false`);
    }
    await calendarSwitches(anna, { sync_enabled: false });
  }
  await anna?.close();
});

/** The stub's event as another client of the CalDAV server changes it. */
async function retitleAtServer(title) {
  const stub = await playwrightRequest.newContext({ ignoreHTTPSErrors: true });
  const answer = await stub.post(`${SERVER}/_stub/retitle`, { data: { title } });
  expect(answer.ok()).toBeTruthy();
  await stub.dispose();
}

test("a CalDAV account is connected after confirming its server, and its calendar fills", async () => {
  const page = await anna.newPage();
  await page.goto("/calendar/accounts");
  await page.getByRole("button", { name: "Konto verbinden" }).click();
  const dialog = page.getByRole("dialog", { name: "Kalenderkonto verbinden" });
  await expect(dialog.getByText(/Admin kann deinen persönlichen Bereich/)).toBeVisible();
  await dialog.getByRole("radio", { name: /CalDAV-Server/ }).check();
  await dialog.getByRole("textbox", { name: "Adresse des Servers" }).fill(SERVER);
  await dialog.getByRole("button", { name: "Server suchen" }).click();
  // The server found is shown before any password is asked.
  await expect(dialog.getByText(SERVER, { exact: true })).toBeVisible();
  await expect(dialog.getByLabel("App-Passwort", { exact: true })).toHaveCount(0);
  await dialog.getByRole("button", { name: "Ja, diesen Server verwenden" }).click();
  await dialog.getByRole("textbox", { name: "Benutzername" }).fill("user");
  await dialog.getByLabel("App-Passwort", { exact: true }).fill("app-password");
  await dialog.getByRole("button", { name: "Verbinden" }).click();
  await expect(dialog).toBeHidden();

  const account = page.getByRole("region", { name: new RegExp(`CalDAV · localhost:${port + 9}`) });
  await expect(account.getByText("Wird abgeglichen")).toBeVisible();
  await account.getByRole("button", { name: "Kalender wählen …" }).click();
  const picker = page.getByRole("dialog", { name: "Kalender wählen" });
  const work = picker.getByRole("listitem", { name: "Arbeit" });
  await work.getByRole("combobox", { name: "Abgleich für Arbeit" }).selectOption("two_way");
  await work.getByRole("button", { name: "Verknüpfen" }).click();
  await expect(work.getByText("Verknüpft")).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(account.getByRole("listitem", { name: "Arbeit" })).toBeVisible();

  // The two-way calendar can take the copies of her invitations; the choice is stored.
  const target = account.getByRole("combobox", { name: "Ziel für Einladungen" });
  await target.selectOption({ label: "Arbeit" });
  await account.getByRole("button", { name: "Übernehmen" }).click();
  await expect(account.getByRole("button", { name: "Übernehmen" })).toHaveCount(0);
  await page.reload();
  await expect(target.locator("option:checked")).toHaveText("Arbeit");
  await target.selectOption({ label: "keins" });
  await account.getByRole("button", { name: "Übernehmen" }).click();
  await expect(account.getByRole("button", { name: "Übernehmen" })).toHaveCount(0);

  // The worker's round brings the server's event into the linked calendar.
  await page.goto("/calendar?view=agenda");
  await expect(page.getByRole("button", { name: / Planung Arbeit$/ })).toBeVisible({
    timeout: 60_000,
  });
  await page.close();
});

test("a change that lost against the server's is kept in the conflict list", async () => {
  const from = new Date();
  const to = new Date(from.getTime() + 3 * 86_400_000);
  const found = await call(
    anna,
    "GET",
    `/api/calendar/events?from=${from.toISOString()}&to=${to.toISOString()}&q=Planung&limit=10`,
  );
  const [occurrence] = found.items;
  expect(occurrence).toBeTruthy();
  const event = await call(anna, "GET", `/api/events/${occurrence.event_id}`);
  // Changed at the server first, then here before the next round: the server wins.
  await retitleAtServer("Planung (verschoben)");
  await call(anna, "PATCH", `/api/events/${event.id}`, {
    title: "Planung mit Tagesordnung",
    version: event.version,
  });

  const page = await anna.newPage();
  await page.goto("/calendar/accounts");
  const account = page.getByRole("region", { name: /CalDAV · localhost/ });
  const asked = page.waitForResponse(
    (r) =>
      /\/api\/calendar\/accounts\/[^/]+\/sync$/.test(r.url()) && r.request().method() === "POST",
  );
  await account.getByRole("button", { name: "Jetzt abgleichen" }).click();
  expect((await asked).ok()).toBeTruthy();

  await expect(async () => {
    await page.goto("/calendar/conflicts");
    await expect(page.getByRole("article", { name: "Planung mit Tagesordnung" })).toBeVisible({
      timeout: 2_000,
    });
  }).toPass({ timeout: 60_000 });
  const kept = page.getByRole("article", { name: "Planung mit Tagesordnung" });
  await expect(kept.getByRole("textbox")).toHaveCount(0);
  await expect(kept.getByRole("link", { name: "Termin öffnen" })).toBeVisible();
  await kept.getByRole("button", { name: "Erledigt" }).click();
  await expect(page.getByText("Keine Konflikte.")).toBeVisible();

  // The server's version holds here.
  await page.goto("/calendar?view=agenda");
  await expect(page.getByRole("button", { name: / Planung \(verschoben\) Arbeit$/ })).toBeVisible({
    timeout: 30_000,
  });
  await page.close();
});

// --- Google ---------------------------------------------------------------------------

/** A request to a control route of the Google stub (never part of the API). */
async function google(method, path, data) {
  const stub = await playwrightRequest.newContext({ ignoreHTTPSErrors: true });
  const answer = await stub.fetch(`${GOOGLE}${path}`, { method, data });
  expect(answer.ok(), `${method} ${path}: ${answer.status()}`).toBeTruthy();
  const body = await answer.json();
  await stub.dispose();
  return body;
}

/** The events of `subject`'s Google calendars that are titled `title` and live. */
async function atGoogle(subject, title) {
  const { items } = await google("GET", `/_stub/events?subject=${encodeURIComponent(subject)}`);
  return items.filter((e) => e.summary === title && e.status !== "cancelled");
}

/** Connects Google for the person of `context` through its consent (the OAuth stub
 *  answers at once and sends the browser back), then links her Google calendar
 *  `summary` in both directions. Returns the linked calendar's id. */
async function connectGoogle(context, subject, summary) {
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

test.describe("Google Calendar (against the stub until J6)", () => {
  const SERIES = "Wochenplanung Google";
  let ben;
  let benUser;
  let app;
  let annaGoogle;
  let series;

  test.beforeAll(async ({ browser }) => {
    benUser = await person(anna, MEMBER);
    ben = await browser.newContext({ ignoreHTTPSErrors: true });
    await signIn(ben, MEMBER);
    await google("POST", "/_stub/reset");
    // As Google: tokens without expiry here (the stub process binds a token to its
    // account when it first sees it), a refresh token only for offline access.
    await resetOAuth();
    const oauth = await playwrightRequest.newContext({ ignoreHTTPSErrors: true });
    await oauth.post(`${OAUTH_STUB}/_stub/script`, {
      data: { expires_in: null, offline_only: true },
    });
    await oauth.dispose();
    app = await call(anna, "POST", "/api/admin/calendar/oauth-clients", {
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
  });

  test.afterAll(async () => {
    for (const context of [ben, anna]) {
      if (!context) continue;
      const accounts = await call(context, "GET", "/api/calendar/accounts?limit=100");
      for (const account of accounts.items.filter((a) => a.provider === "google")) {
        await call(context, "DELETE", `/api/calendar/accounts/${account.id}?keep_events=false`);
      }
    }
    if (app) {
      const stored = await call(anna, "GET", `/api/admin/calendar/oauth-clients/${app.id}`);
      await call(
        anna,
        "DELETE",
        `/api/admin/calendar/oauth-clients/${app.id}?version=${stored.version}`,
      );
    }
    await resetOAuth();
    await google("POST", "/_stub/reset");
    await ben?.close();
  });

  test("Anna and Ben connect Google through its consent and choose their calendar", async () => {
    // Anna's context must accept the stubs' certificate for the consent's redirect.
    const annaTls = await anna.browser().newContext({ ignoreHTTPSErrors: true });
    await signIn(annaTls, OWNER);
    annaGoogle = await connectGoogle(annaTls, OWNER.email, "Anna bei Google");
    await annaTls.close();
    const benGoogle = await connectGoogle(ben, MEMBER.email, "Ben bei Google");
    // Ben's invitations go to his Google calendar as copies.
    await call(ben, "PUT", `/api/calendar/accounts/${benGoogle.account.id}/copy-target`, {
      link_id: benGoogle.linkId,
      version: benGoogle.account.version,
    });
  });

  test("a series with an invitation stands in the Google calendars of organiser and invitee", async () => {
    const monday = new Date();
    monday.setUTCDate(monday.getUTCDate() + ((8 - monday.getUTCDay()) % 7 || 7));
    const day = monday.toISOString().slice(0, 10);
    series = await call(anna, "POST", `/api/calendars/${annaGoogle.calendarId}/events`, {
      title: SERIES,
      starts_at: `${day}T08:00:00Z`,
      ends_at: `${day}T09:00:00Z`,
      time_zone: "Europe/Berlin",
      rrule: "FREQ=WEEKLY;COUNT=6",
    });
    await call(anna, "PUT", `/api/events/${series.id}/attendees`, {
      version: series.version,
      attendees: [{ type: "user", id: benUser.id }],
    });
    // Anna's round sends the series; Ben's invitation wakes his account, which sends
    // his copy (people of the system get copies, never a Google invitation: only
    // addresses go out as Google attendees). Both are one recurring event at Google.
    await expect
      .poll(async () => (await atGoogle(OWNER.email, SERIES)).length, { timeout: 60_000 })
      .toBe(1);
    const [organisers] = await atGoogle(OWNER.email, SERIES);
    expect(organisers.recurrence.join("\n")).toContain("FREQ=WEEKLY");
    await expect
      .poll(async () => (await atGoogle(MEMBER.email, SERIES)).length, { timeout: 60_000 })
      .toBe(1);
    const [copy] = await atGoogle(MEMBER.email, SERIES);
    expect(copy.recurrence.join("\n")).toContain("FREQ=WEEKLY");
  });

  test("a change made at Google shows after „Jetzt abgleichen“", async () => {
    await google("POST", "/_stub/edit", {
      subject: OWNER.email,
      summary: SERIES,
      set: { summary: "Wochenplanung (bei Google geändert)" },
    });
    const page = await anna.newPage();
    await page.goto("/calendar/accounts");
    const account = page.getByRole("region", { name: "Google", exact: true });
    const asked = page.waitForResponse(
      (r) =>
        r.url().endsWith(`/api/calendar/accounts/${annaGoogle.account.id}/sync`) &&
        r.request().method() === "POST",
    );
    await account.getByRole("button", { name: "Jetzt abgleichen" }).click();
    expect((await asked).ok()).toBeTruthy();
    await page.goto(`/calendar?view=agenda&date=${series.starts_at.slice(0, 10)}`);
    await expect(
      page.getByRole("button", { name: /Wochenplanung \(bei Google geändert\)/ }).first(),
    ).toBeVisible({ timeout: 60_000 });
    await page.close();
  });

  test("a change on both sides keeps hers as the conflict's read-only version", async () => {
    await expect
      .poll(async () => (await call(anna, "GET", `/api/events/${series.id}`)).title, {
        timeout: 30_000,
      })
      .toBe("Wochenplanung (bei Google geändert)");
    const event = await call(anna, "GET", `/api/events/${series.id}`);
    // Changed at Google first, then here before the next round: Google's wins.
    await google("POST", "/_stub/edit", {
      subject: OWNER.email,
      summary: "Wochenplanung (bei Google geändert)",
      set: { summary: "Wochenplanung (bei Google verschoben)" },
    });
    await call(anna, "PATCH", `/api/events/${event.id}?scope=all`, {
      title: "Wochenplanung mit Tagesordnung",
      version: event.version,
    });

    const page = await anna.newPage();
    await page.goto("/calendar/accounts");
    const account = page.getByRole("region", { name: "Google", exact: true });
    await account.getByRole("button", { name: "Jetzt abgleichen" }).click();
    await expect(async () => {
      await page.goto("/calendar/conflicts");
      await expect(
        page.getByRole("article", { name: "Wochenplanung mit Tagesordnung" }),
      ).toBeVisible({ timeout: 2_000 });
    }).toPass({ timeout: 60_000 });
    const kept = page.getByRole("article", { name: "Wochenplanung mit Tagesordnung" });
    await expect(kept.getByRole("textbox")).toHaveCount(0);
    await expect(kept.getByRole("link", { name: "Termin öffnen" })).toBeVisible();
    await expect
      .poll(async () => (await call(anna, "GET", `/api/events/${series.id}`)).title)
      .toBe("Wochenplanung (bei Google verschoben)");
    await kept.getByRole("button", { name: "Erledigt" }).click();
    await expect(page.getByRole("article", { name: "Wochenplanung mit Tagesordnung" })).toHaveCount(
      0,
    );
    await page.close();
  });
});
