// Connected calendars in a real browser (plan M10 task 17): with syncing switched on, a
// person connects a CalDAV account in three steps (the address is looked up, the
// server found is confirmed, only then user name and app password), links its
// calendar „Arbeit“ in both directions and sees its event in the calendar, filled by
// the worker's sync loop from the CalDAV stub of global-setup.mjs (public port + 9).
// When the event changes at the server and here before the next round, the server's
// version wins and hers shows in the conflict list, read-only, until she marks it done.
import { expect, request as playwrightRequest, test } from "@playwright/test";
import { OWNER, call, signIn } from "./helpers.mjs";
import { calendarSwitches } from "./calendar-helpers.mjs";

test.describe.configure({ mode: "serial" });

const port = Number(process.env.HERD_E2E_PORT || 18080);
const SERVER = `https://localhost:${port + 9}`;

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
