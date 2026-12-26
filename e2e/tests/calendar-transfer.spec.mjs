// Calendars beyond their events in real browsers (plan M10 task 12b): an admin switches
// feeds on in the administration; a moderator makes a calendar, imports a small `.ics`
// into it (the result names what was skipped) and exports it; a feed made in the UI
// shows its token once and serves the calendar to a client with HTTP Basic (a wrong
// password is 401); a subscription to an https address (the e2e server of
// global-setup.mjs) fills a read-only calendar through the worker's fetch loop, and
// shows only its host.
import { expect, request as playwrightRequest, test } from "@playwright/test";
import { OWNER, call, signIn } from "./helpers.mjs";
import { calendarSwitches, clearSpaceCalendars, icsAddress, icsFile } from "./calendar-helpers.mjs";

test.describe.configure({ mode: "serial" });

let anna;
let space;

test.beforeAll(async ({ browser }) => {
  anna = await browser.newContext();
  await signIn(anna, OWNER);
  await calendarSwitches(anna, { feeds_enabled: false });
  space = await call(anna, "POST", "/api/spaces", { name: "Kalenderei", kind: "team" });
});

test.afterAll(async () => {
  if (anna) {
    // Nothing of this spec stays in the owner's lists for later specs: the
    // subscription ends (archiving its calendar), the other calendars are archived,
    // and feeds go off (which ends every feed).
    if (space) await clearSpaceCalendars(anna, space.id);
    await calendarSwitches(anna, { feeds_enabled: false });
  }
  await anna?.close();
});

/** Opens „Kalender verwalten“ on the calendar page and picks `item`. */
async function manage(page, item) {
  await page.getByRole("button", { name: "Kalender verwalten" }).click();
  await page.getByRole("menuitem", { name: item }).click();
}

/** Opens a listed calendar's own menu and picks `item`. */
async function calendarAction(page, calendar, item) {
  await page.getByRole("button", { name: `Aktionen für ${calendar}` }).click();
  await page.getByRole("menuitem", { name: item }).click();
}

test("an .ics file imports into a new calendar, names what it skipped, and exports again", async () => {
  // The admin switches feeds on in the administration (used by the next test).
  const admin = await anna.newPage();
  await admin.goto("/admin/calendar");
  const settings = admin.getByRole("form", { name: "Abgleich und Feeds" });
  await settings.getByRole("checkbox", { name: /Feeds für andere Kalender-Apps/ }).check();
  const saved = admin.waitForResponse(
    (r) => r.url().endsWith("/api/admin/calendar-settings") && r.request().method() === "PUT",
  );
  await settings.getByRole("button", { name: "Speichern" }).click();
  expect((await saved).status()).toBe(200);
  await admin.close();

  const page = await anna.newPage();
  await page.goto("/calendar?date=2026-12-07");
  await manage(page, "Neuer Kalender …");
  const create = page.getByRole("dialog", { name: "Neuer Kalender" });
  await create.getByRole("combobox", { name: "Bereich" }).selectOption({ label: "Kalenderei" });
  await create.getByRole("textbox", { name: "Name" }).fill("Projektplan");
  // The tones are visually hidden radios inside their labels: one clicks the label.
  await create.getByRole("group", { name: "Farbe" }).getByText("Grün").click();
  await expect(create.getByRole("radio", { name: "Grün" })).toBeChecked();
  await create.getByRole("button", { name: "Kalender anlegen" }).click();
  await expect(create).toBeHidden();

  await calendarAction(page, "Projektplan", "Termine importieren …");
  const transfer = page.getByRole("dialog", { name: "Termine in „Projektplan“ importieren" });
  await transfer.getByLabel("iCalendar-Datei (.ics)").setInputFiles({
    name: "projekt.ics",
    mimeType: "text/calendar",
    buffer: icsFile([
      [
        "UID:abnahme@e2e.example",
        "DTSTAMP:20261101T000000Z",
        "DTSTART;TZID=Europe/Berlin:20261210T100000",
        "DTEND;TZID=Europe/Berlin:20261210T110000",
        "SUMMARY:Abnahme",
      ],
      [
        "UID:retro@e2e.example",
        "DTSTAMP:20261101T000000Z",
        "DTSTART;TZID=Europe/Berlin:20261211T140000",
        "DTEND;TZID=Europe/Berlin:20261211T150000",
        "SUMMARY:Retro",
      ],
      [
        "UID:ticker@e2e.example",
        "DTSTAMP:20261101T000000Z",
        "DTSTART:20261212T090000Z",
        "DTEND:20261212T090001Z",
        "RRULE:FREQ=SECONDLY",
        "SUMMARY:Ticker",
      ],
    ]),
  });
  await transfer.getByRole("button", { name: "Importieren" }).click();
  const result = transfer.getByRole("status");
  await expect(result).toContainText("2 Termine angelegt");
  await expect(
    result.getByRole("list", { name: "Nicht übernommen" }).getByRole("listitem"),
  ).toHaveText([
    "Termine mit einer Wiederholung, die der Kalender nicht kennt (etwa stündlich), wurden übergangen. (1)",
  ]);
  await transfer.getByRole("button", { name: "Schließen" }).first().click();
  await expect(transfer).toBeHidden();
  await expect(page.getByRole("button", { name: /Abnahme/ })).toBeVisible();

  // The export is a plain link to the calendar's .ics file.
  await page.getByRole("button", { name: "Aktionen für Projektplan" }).click();
  const href = await page
    .getByRole("menuitem", { name: "Als .ics-Datei exportieren" })
    .getAttribute("href");
  await page.keyboard.press("Escape");
  const exported = await anna.request.get(href);
  expect(exported.status()).toBe(200);
  const text = await exported.text();
  expect(text).toContain("SUMMARY:Abnahme");
  expect(text).toContain("SUMMARY:Retro");
  expect(text).not.toContain("Ticker");
  await page.close();
});

test("a feed shows its token once and serves the calendar to a client with HTTP Basic", async () => {
  const page = await anna.newPage();
  await page.goto("/calendar?date=2026-12-07");
  await manage(page, "Feeds …");
  const dialog = page.getByRole("dialog", { name: "Feeds für andere Kalender-Apps" });
  await expect(dialog.getByText("Noch keine Feeds.")).toBeVisible();
  await dialog.getByRole("button", { name: "Neuer Feed" }).click();
  await dialog.getByRole("combobox", { name: "Kalender" }).selectOption({ label: "Projektplan" });
  await dialog.getByRole("button", { name: "Feed anlegen" }).click();
  const access = dialog.getByRole("region", { name: "Zugang zum neuen Feed" });
  await expect(access.getByText(/nur dieses eine Mal/)).toBeVisible();
  const address = await access.getByRole("textbox", { name: "Adresse", exact: true }).inputValue();
  const user = await access
    .getByRole("textbox", { name: "Benutzername", exact: true })
    .inputValue();
  const password = await access
    .getByRole("textbox", { name: "Passwort (Token)", exact: true })
    .inputValue();
  expect(address).toMatch(/\/api\/calendar\/feeds\/[0-9a-f-]+\.ics$/);
  expect(password).toMatch(/^herd_cal_/);
  await access.getByRole("button", { name: "Fertig" }).click();
  await expect(dialog.locator(`input[value="${password}"]`)).toHaveCount(0);
  const row = dialog.getByRole("article", { name: "Projektplan" });
  await expect(row.getByText("noch nie")).toBeVisible();

  // A calendar client: no session, the token as the Basic password.
  const client = await playwrightRequest.newContext();
  const basic = (secret) => ({
    Authorization: `Basic ${Buffer.from(`${user}:${secret}`).toString("base64")}`,
  });
  const served = await client.get(address, { headers: basic(password) });
  expect(served.status()).toBe(200);
  expect(await served.text()).toContain("SUMMARY:Abnahme");
  const refused = await client.get(address, { headers: basic(`${password}x`) });
  expect(refused.status()).toBe(401);
  expect(refused.headers()["www-authenticate"]).toMatch(/^Basic/);
  await client.dispose();

  // The list says it was used; revoking ends it for the client.
  await page.reload();
  await manage(page, "Feeds …");
  const used = page
    .getByRole("dialog", { name: "Feeds für andere Kalender-Apps" })
    .getByRole("article", { name: "Projektplan" });
  await expect(used.getByText("noch nie")).toHaveCount(0);
  await used.getByRole("button", { name: "Feed „Projektplan“ widerrufen" }).click();
  await page
    .getByRole("alertdialog", { name: "Feed widerrufen?" })
    .getByRole("button", { name: "Widerrufen" })
    .click();
  await expect(used.getByText(/^Widerrufen am/)).toBeVisible();
  const after = await playwrightRequest.newContext();
  expect((await after.get(address, { headers: basic(password) })).status()).toBe(401);
  await after.dispose();
  await page.close();
});

test("a subscription fills a read-only calendar from an https address and shows only its host", async () => {
  const page = await anna.newPage();
  await page.goto("/calendar?date=2026-12-24");
  await manage(page, "Kalender abonnieren …");
  const subscribe = page.getByRole("dialog", { name: "Kalender abonnieren" });
  await subscribe.getByRole("textbox", { name: "Adresse" }).fill(icsAddress("feiertage.ics"));
  await subscribe.getByRole("combobox", { name: "Bereich" }).selectOption({ label: "Kalenderei" });
  await subscribe.getByRole("textbox", { name: "Name" }).fill("Feiertage");
  await subscribe.getByRole("button", { name: "Abonnieren" }).click();
  await expect(subscribe).toBeHidden();
  await expect(page.getByRole("checkbox", { name: "Feiertage Abo" })).toBeVisible();

  await calendarAction(page, "Feiertage", "Abo verwalten …");
  const dialog = page.getByRole("dialog", { name: "Abo „Feiertage“" });
  await expect(dialog.getByText("localhost", { exact: true })).toBeVisible();
  // The worker fetches it (its loop looks every 15 s; the dialog asks while it is due).
  await expect(dialog.getByText("noch keiner")).toHaveCount(0, { timeout: 60_000 });
  await expect(dialog.getByText("Aktiv", { exact: true })).toBeVisible();
  await expect(page.getByText(/feiertage\.ics/)).toHaveCount(0);
  await page.keyboard.press("Escape");

  // Its event shows; it cannot be edited, and no new event goes into it.
  await page.reload();
  await page
    .getByRole("button", { name: /Heiligabend/ })
    .first()
    .click();
  const event = page.getByRole("dialog", { name: "Heiligabend" });
  await expect(event.getByRole("region", { name: "Erinnerungen" })).toBeVisible();
  await expect(event.getByRole("button", { name: "Bearbeiten" })).toHaveCount(0);
  await page.keyboard.press("Escape");
  await page.getByRole("button", { name: "Neuer Termin" }).click();
  const options = page
    .getByRole("dialog", { name: "Neuer Termin" })
    .getByRole("combobox", { name: "Kalender" })
    .getByRole("option");
  await expect(options.filter({ hasText: "Feiertage" })).toHaveCount(0);
  await page.close();
});
