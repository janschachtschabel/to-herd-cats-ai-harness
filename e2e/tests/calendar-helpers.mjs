// Setting up calendar scenarios (plan M10 task 12b): the organisation's calendar
// switches through the API, and the https server global-setup.mjs runs for
// subscriptions (public port + 8, `fixtures/ics/<name>.ics` by name; the app trusts its
// certificate and may reach `localhost`).
import { expect } from "@playwright/test";
import { call } from "./helpers.mjs";

const port = Number(process.env.HERD_E2E_PORT || 18080);
/** The address a subscription names for `fixtures/ics/<name>`, as a calendar app would
 *  give it (webcal; the app fetches it over https). */
export const icsAddress = (name) => `webcal://localhost:${port + 8}/${name}`;

/** Sets the calendar switches named (`sync_enabled`, `feeds_enabled`) at the current
 *  version. */
export async function calendarSwitches(context, values) {
  const { version } = await call(context, "GET", "/api/admin/calendar-settings");
  return call(context, "PUT", "/api/admin/calendar-settings", { ...values, version });
}

/** A day's `.ics` lines without folding: enough for a small file to import. */
export function icsFile(events) {
  const lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//e2e//Import//DE"];
  for (const event of events) lines.push("BEGIN:VEVENT", ...event, "END:VEVENT");
  lines.push("END:VCALENDAR", "");
  return Buffer.from(lines.join("\r\n"));
}

/** Ends every subscription of a space and archives its other calendars (cleanup). */
export async function clearSpaceCalendars(context, spaceId) {
  const subscriptions = await call(
    context,
    "GET",
    `/api/spaces/${spaceId}/calendar-subscriptions?limit=100`,
  );
  for (const subscription of subscriptions.items) {
    await call(
      context,
      "DELETE",
      `/api/calendar-subscriptions/${subscription.id}?version=${subscription.version}`,
    );
  }
  const calendars = await call(context, "GET", `/api/spaces/${spaceId}/calendars?limit=100`);
  for (const calendar of calendars.items.filter((c) => !c.is_default)) {
    await call(context, "DELETE", `/api/calendars/${calendar.id}?version=${calendar.version}`);
  }
}

/** A Monday (`YYYY-MM-DD`) at least `atLeast` days from today, and the day `days` after
 *  a day. */
export function monday(atLeast = 2) {
  const day = new Date();
  day.setUTCHours(12, 0, 0, 0);
  day.setUTCDate(day.getUTCDate() + atLeast);
  while (day.getUTCDay() !== 1) day.setUTCDate(day.getUTCDate() + 1);
  return day.toISOString().slice(0, 10);
}

export function addDays(day, days) {
  const at = new Date(`${day}T12:00:00Z`);
  at.setUTCDate(at.getUTCDate() + days);
  return at.toISOString().slice(0, 10);
}

const BERLIN_OFFSET = new Intl.DateTimeFormat("en-US", {
  timeZone: "Europe/Berlin",
  timeZoneName: "longOffset",
});

/** Berlin's offset from UTC at an instant (milliseconds), in minutes east of UTC. */
function berlinOffsetAt(ms) {
  const name = BERLIN_OFFSET.formatToParts(new Date(ms)).find((p) => p.type === "timeZoneName");
  const found = /GMT([+-])(\d\d):(\d\d)/.exec(name.value);
  return found ? (found[1] === "-" ? -1 : 1) * (Number(found[2]) * 60 + Number(found[3])) : 0;
}

/** The wall time `clock` (`HH:MM`) on `day` in Berlin as a UTC instant (`…Z`), with the
 *  offset that day has: winter or summer time, so a spec's days hold all year (R22-1). */
export function inBerlin(day, clock) {
  const wall = Date.parse(`${day}T${clock}:00Z`);
  const guess = wall - berlinOffsetAt(wall) * 60_000;
  return new Date(wall - berlinOffsetAt(guess) * 60_000).toISOString().replace(".000Z", "Z");
}

/** The default calendar of the person's own personal space (made by her first list). */
export async function personalCalendar(context) {
  const calendars = await call(context, "GET", "/api/calendars?limit=100");
  const spaces = await call(context, "GET", "/api/spaces?limit=100&include_others_personal=false");
  const personal = spaces.items.find((space) => space.kind === "personal");
  return calendars.items.find((c) => c.space_id === personal.id && c.is_default);
}

/** The text of the element that has the focus (`body` when none). */
export const focused = (page) =>
  page.evaluate(() => {
    const at = document.activeElement;
    return at === document.body ? "body" : `${at.tagName.toLowerCase()}: ${at.textContent}`;
  });

/** Pauses (`paused` true) or resumes her account from its card on the accounts page,
 *  waiting for the answer. A paused account runs no round, so two changes made while it
 *  is held meet in the next one (resuming makes it due at once). */
export async function holdAccount(page, account, paused) {
  const answered = page.waitForResponse(
    (r) =>
      /\/api\/calendar\/accounts\/[^/]+$/.test(new URL(r.url()).pathname) &&
      r.request().method() === "PUT",
  );
  await account.getByRole("button", { name: paused ? "Anhalten" : "Fortsetzen" }).click();
  expect((await answered).ok()).toBeTruthy();
  await expect(
    account.getByRole("button", { name: paused ? "Fortsetzen" : "Anhalten" }),
  ).toBeVisible();
}

/** „Jetzt abgleichen“ on her account's card, waiting for the API's answer. */
export async function syncNow(page, account) {
  const asked = page.waitForResponse(
    (r) =>
      /\/api\/calendar\/accounts\/[^/]+\/sync$/.test(new URL(r.url()).pathname) &&
      r.request().method() === "POST",
  );
  await account.getByRole("button", { name: "Jetzt abgleichen" }).click();
  expect((await asked).ok()).toBeTruthy();
}

/** A conflict card keeps her version read-only: no field, and no control but „Erledigt“
 *  and the link to the event (review M10 Task 22, R22-4). */
export async function expectReadOnlyConflict(card) {
  for (const role of ["textbox", "combobox", "checkbox", "radio", "spinbutton"]) {
    await expect(card.getByRole(role)).toHaveCount(0);
  }
  await expect(card.getByRole("button")).toHaveText(["Erledigt"]);
  await expect(card.getByRole("link")).toHaveText(["Termin öffnen"]);
}
