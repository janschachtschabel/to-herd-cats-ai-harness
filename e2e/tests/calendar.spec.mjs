// The calendar in real browsers (plan M10 task 22, acceptance (a) and (b) in the
// system itself): Anna makes a weekly series in the calendar of the team space
// „Kalenderteam“ and invites Ben, who is no member there; he sees it in his week and in
// his activity and accepts. Clara, in neither, sees nothing of it, not even at the
// event's address; Ada, an admin who is no member, does not have the team calendar in
// her list and reaches it only by naming the space. The month from the keyboard (the
// arrows, Home and End move the day, Enter opens it; calendar-keyboard.spec covers the
// focus coming back), an occurrence moved in the dialog, and a reminder that the due
// loop fires once the app's clock (`POST /clock`) has reached it.
import { expect, test } from "@playwright/test";
import { MEMBER, OWNER, call, signIn } from "./helpers.mjs";
import { CLARA, person } from "./messaging-helpers.mjs";
import { clockTo, resetClock } from "./automations-helpers.mjs";
import {
  addDays,
  clearSpaceCalendars,
  focused,
  monday,
  personalCalendar,
} from "./calendar-helpers.mjs";

test.describe.configure({ mode: "serial" });

// An address of this spec alone: another spec making it first as a member would leave
// her no admin (R22-5), so beforeAll also checks her role.
const ADA = { email: "ada.calendar@e2e.example", password: "e2e-password-321", name: "Ada" };
const SERIES = "Teamrunde";
const FIRST = monday();
const SECOND = addDays(FIRST, 7);

let anna;
let ben;
let clara;
let ada;
let space;
let teamCalendar;
let series;
const made = []; // [context, event id] to delete afterwards

const at = (context) => context.newPage();
const calendarList = (page) => page.getByRole("region", { name: "Kalender", exact: true });
const chip = (page, title) => page.getByRole("button", { name: new RegExp(title) });

test.beforeAll(async ({ browser }) => {
  const zone = { timezoneId: "Europe/Berlin" };
  anna = await browser.newContext(zone);
  await signIn(anna, OWNER);
  await person(anna, MEMBER);
  await person(anna, CLARA);
  const users = await call(anna, "GET", "/api/admin/users?limit=100");
  const found =
    users.items.find((u) => u.email === ADA.email) ??
    (await call(anna, "POST", "/api/admin/users", { ...ADA, system_role: "admin" }));
  expect(found.system_role).toBe("admin");
  ben = await browser.newContext(zone);
  await signIn(ben, MEMBER);
  clara = await browser.newContext(zone);
  await signIn(clara, CLARA);
  ada = await browser.newContext(zone);
  await signIn(ada, ADA);
  space = await call(anna, "POST", "/api/spaces", { name: "Kalenderteam", kind: "team" });
  teamCalendar = await call(anna, "POST", `/api/spaces/${space.id}/calendars`, {
    name: "Teamkalender",
    time_zone: "Europe/Berlin",
  });
});

test.afterAll(async () => {
  if (anna) {
    await resetClock(anna.request);
    for (const [context, id] of made) {
      const stored = await call(context, "GET", `/api/events/${id}`);
      await call(context, "DELETE", `/api/events/${id}?scope=all&version=${stored.version}`);
    }
    // The team calendar is archived (its events with it): nothing stays in lists.
    if (space) await clearSpaceCalendars(anna, space.id);
  }
  for (const context of [anna, ben, clara, ada]) await context?.close();
});

/** One own event of `context`'s person on `day` (so a view that shows it is loaded). */
async function ownEvent(context, title, day) {
  const calendar = await personalCalendar(context);
  const event = await call(context, "POST", `/api/calendars/${calendar.id}/events`, {
    title,
    starts_at: `${day}T15:00:00Z`,
    ends_at: `${day}T16:00:00Z`,
    time_zone: "Europe/Berlin",
  });
  made.push([context, event.id]);
  return event;
}

test("Anna makes a weekly series in the team calendar and invites Ben", async () => {
  const page = await at(anna);
  await page.goto(`/calendar?view=week&date=${FIRST}`);
  await page.getByRole("button", { name: "Neuer Termin" }).click();
  const dialog = page.getByRole("dialog", { name: "Neuer Termin" });
  await dialog.getByRole("combobox", { name: "Kalender" }).selectOption({ label: "Teamkalender" });
  await dialog.getByRole("textbox", { name: "Titel" }).fill(SERIES);
  await dialog.getByLabel("Beginnt am").fill(FIRST);
  await dialog.getByLabel("Beginnt um").fill("10:00");
  await dialog.getByLabel("Endet am").fill(FIRST);
  await dialog.getByLabel("Endet um").fill("11:00");
  await dialog
    .getByRole("combobox", { name: "Wiederholung" })
    .selectOption({ label: "Wöchentlich" });
  await dialog.getByRole("combobox", { name: "Person oder Agent einladen" }).fill("Ben");
  await page.getByRole("option", { name: /Ben/ }).click();
  await expect(dialog.getByRole("list", { name: "Eingeladene" })).toContainText("Ben");
  const created = page.waitForResponse(
    (r) => r.url().endsWith(`/api/calendars/${teamCalendar.id}/events`) && r.status() === 201,
  );
  const invited = page.waitForResponse(
    (r) => /\/api\/events\/[^/]+\/attendees$/.test(r.url()) && r.request().method() === "PUT",
  );
  await dialog.getByRole("button", { name: "Termin anlegen" }).click();
  series = await (await created).json();
  expect((await invited).ok()).toBeTruthy();
  await expect(dialog).toBeHidden();
  expect(series.rrule).toContain("FREQ=WEEKLY");
  await expect(chip(page, SERIES)).toBeVisible();
  await page.goto(`/calendar?view=week&date=${SECOND}`);
  await expect(chip(page, SERIES)).toBeVisible();
  await page.close();
});

test("Ben sees the series in his week and in his activity, and accepts there", async () => {
  const page = await at(ben);
  await page.goto(`/calendar?view=week&date=${FIRST}`);
  await expect(chip(page, SERIES)).toBeVisible();
  // Invited, he sees this event and nothing else of the team's calendar.
  await expect(calendarList(page)).not.toContainText("Teamkalender");

  await page.goto("/activity");
  const entry = page
    .getByRole("listitem")
    .filter({ hasText: `Du bist zu „${SERIES}“ eingeladen.` });
  await expect(entry).toBeVisible();
  const answered = page.waitForResponse(
    (r) => r.url().includes(`/api/events/${series.id}/response`) && r.request().method() === "POST",
  );
  await entry
    .getByRole("group", { name: "Deine Antwort" })
    .getByRole("button", { name: "Zusagen" })
    .click();
  expect((await answered).ok()).toBeTruthy();
  await expect(entry.getByRole("button", { name: "Zusagen" })).toHaveAttribute(
    "aria-pressed",
    "true",
  );
  const attendees = await call(anna, "GET", `/api/events/${series.id}/attendees?limit=100`);
  expect(attendees.items.find((a) => a.name === MEMBER.name)?.response).toBe("accepted");
  await page.close();
});

test("Clara, outside the team and not invited, sees nothing of it, not even at its address", async () => {
  await ownEvent(clara, "Claras Zahnarzt", FIRST);
  const page = await at(clara);
  await page.goto(`/calendar?view=week&date=${FIRST}`);
  await expect(chip(page, "Claras Zahnarzt")).toBeVisible(); // the week has loaded
  await expect(chip(page, SERIES)).toHaveCount(0);
  await expect(page.getByText("Belegt")).toHaveCount(0);

  await page.goto(`/calendar?event=${series.id}`);
  await expect(page.getByRole("alert")).toContainText("Diesen Termin gibt es so nicht mehr.");
  await expect(page.getByText(SERIES)).toHaveCount(0);
  // The API answers like an unknown id.
  const direct = await clara.request.get(`/api/events/${series.id}`);
  expect(direct.status()).toBe(404);
  expect((await direct.json()).error.code).toBe("event.not_found");
  await page.close();
});

test("Ada, an admin outside the team, has its calendar only by naming the space", async () => {
  await ownEvent(ada, "Adas Abstimmung", FIRST);
  const page = await at(ada);
  await page.goto(`/calendar?view=week&date=${FIRST}`);
  await expect(chip(page, "Adas Abstimmung")).toBeVisible();
  await expect(chip(page, SERIES)).toHaveCount(0);
  await expect(calendarList(page)).not.toContainText("Teamkalender");

  // An older address leads to the space, whose tabs stay beside its calendar.
  await page.goto(`/calendar?space=${space.id}&view=week&date=${FIRST}`);
  await expect(page).toHaveURL(new RegExp(`/spaces/${space.id}/calendar`));
  await expect(page.getByRole("heading", { level: 1, name: "Kalenderteam" })).toBeVisible();
  await expect(calendarList(page)).toContainText("Teamkalender");
  await expect(chip(page, SERIES)).toBeVisible();
  const tabs = page.getByRole("main").getByRole("navigation").first();
  await tabs.getByRole("link", { name: "Dateien" }).click();
  await expect(page).toHaveURL(new RegExp(`/spaces/${space.id}/files`));
  await tabs.getByRole("link", { name: "Kalender" }).click();
  await expect(tabs.getByRole("link", { name: "Kalender" })).toHaveAttribute("aria-current", "page");
  await expect(calendarList(page)).toContainText("Teamkalender");
  await page.close();
});

test("the month moves from day to day with the keyboard and Enter opens the day", async () => {
  const page = await at(anna);
  await page.goto(`/calendar?view=month&date=${FIRST}`);
  await expect(chip(page, SERIES).first()).toBeVisible();
  // A cell's name begins with its day in words („Montag, 7. Dezember 2026“).
  const words = new Intl.DateTimeFormat("de-DE", {
    weekday: "long",
    day: "numeric",
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  });
  const day = (iso) => words.format(new Date(`${iso}T12:00:00Z`));
  // The roving tab stop sits on today; a click on the day (or the tab stop) focuses it.
  await page
    .getByRole("gridcell")
    .filter({ hasText: day(FIRST) })
    .focus();
  await expect.poll(() => focused(page)).toContain(day(FIRST));
  await expect(page.locator('[role=gridcell][tabindex="0"]')).toContainText(day(FIRST));
  await page.keyboard.press("ArrowRight");
  await expect.poll(() => focused(page)).toContain(day(addDays(FIRST, 1)));
  await page.keyboard.press("ArrowDown");
  await expect.poll(() => focused(page)).toContain(day(addDays(FIRST, 8)));
  await page.keyboard.press("End"); // the week's last day: Sunday
  await expect.poll(() => focused(page)).toContain(day(addDays(FIRST, 13)));
  await page.keyboard.press("Home"); // its first: Monday, the series' second occurrence
  await expect.poll(() => focused(page)).toContain(day(SECOND));
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(new RegExp(`view=day.*date=${SECOND}|date=${SECOND}.*view=day`));
  await expect(chip(page, SERIES)).toBeVisible();
  await page.close();
});

test("an occurrence moved in the dialog moves alone", async () => {
  const page = await at(anna);
  await page.goto(`/calendar?view=week&date=${SECOND}`);
  await chip(page, SERIES).click();
  const view = page.getByRole("dialog", { name: SERIES });
  await view.getByRole("button", { name: "Bearbeiten", exact: true }).click();
  const edit = page.getByRole("dialog", { name: "Termin bearbeiten" });
  await edit.getByLabel("Beginnt um").fill("14:00");
  await expect(edit.getByLabel("Endet um")).toHaveValue("15:00"); // the length is kept
  await edit.getByRole("button", { name: "Speichern" }).click();
  const scope = page.getByRole("dialog", { name: "Serientermin ändern" });
  await scope.getByRole("radio", { name: "Nur dieser Termin" }).check();
  const saved = page.waitForResponse(
    (r) => r.url().includes(`/api/events/${series.id}?`) && r.request().method() === "PATCH",
  );
  await scope.getByRole("button", { name: "Speichern" }).click();
  expect((await saved).ok()).toBeTruthy();
  await expect(scope).toBeHidden();
  await page.keyboard.press("Escape");
  await expect(chip(page, `${SERIES}.*14:00`)).toBeVisible();
  // The week before keeps its time; Ben's week shows the moved one.
  await page.goto(`/calendar?view=week&date=${FIRST}`);
  await expect(chip(page, `${SERIES}.*10:00`)).toBeVisible();
  const his = await at(ben);
  await his.goto(`/calendar?view=week&date=${SECOND}`);
  await expect(chip(his, `${SERIES}.*14:00`)).toBeVisible();
  await his.close();
  await page.close();
});

test("a reminder appears in the activity once the app's clock reaches it", async () => {
  await resetClock(anna.request);
  const start = new Date(Date.now() + 3 * 3_600_000);
  start.setUTCMinutes(Math.ceil(start.getUTCMinutes() / 5) * 5, 0, 0);
  const calendar = await personalCalendar(anna);
  const event = await call(anna, "POST", `/api/calendars/${calendar.id}/events`, {
    title: "Erinnerungsprobe",
    starts_at: start.toISOString(),
    ends_at: new Date(start.getTime() + 1_800_000).toISOString(),
    time_zone: "Europe/Berlin",
  });
  made.push([anna, event.id]);
  // A new event reminds its organiser 10 minutes before by default.
  const reminders = await call(anna, "GET", `/api/events/${event.id}/reminders`);
  expect(reminders.minutes).toEqual([10]);

  const page = await at(anna);
  await page.goto("/activity");
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  await expect(page.getByText("„Erinnerungsprobe“ beginnt bald.")).toHaveCount(0);
  await clockTo(anna.request, new Date(start.getTime() - 9 * 60_000));
  await expect(async () => {
    await page.reload();
    await expect(page.getByText("„Erinnerungsprobe“ beginnt bald.")).toBeVisible({
      timeout: 2_000,
    });
  }).toPass({ timeout: 60_000 });
  await resetClock(anna.request);
  await page.close();
});
