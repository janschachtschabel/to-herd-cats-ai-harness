// Google Calendar in a real browser (plan M10 task 22, acceptance (a), against the Google
// stub of global-setup.mjs at public port + 10 until Jan's real OAuth client is there,
// question J6): Anna and Ben each connect Google through its consent (the OAuth stub) and
// choose their calendar; a series Anna makes in hers with Ben invited stands in both
// their Google calendars (hers as the organiser's event, his as the copy of his
// invitation). A change at Google shows after „Jetzt abgleichen“; a change on both sides,
// made while her account is held so that one round meets both, keeps hers in the
// conflict list, read-only. The CalDAV side is calendar-sync.spec.mjs.
import { expect, test } from "@playwright/test";
import { MEMBER, OWNER, call, signIn } from "./helpers.mjs";
import { person } from "./messaging-helpers.mjs";
import {
  calendarSwitches,
  expectReadOnlyConflict,
  holdAccount,
  inBerlin,
  monday,
  syncNow,
} from "./calendar-helpers.mjs";
import {
  atGoogle,
  clearGoogle,
  connectGoogle,
  google,
  googleApp,
} from "./calendar-google-helpers.mjs";

test.describe.configure({ mode: "serial" });

const SERIES = "Wochenplanung Google";
const CHANGED = "Wochenplanung (bei Google geändert)";
const MOVED = "Wochenplanung (bei Google verschoben)";
const HERS = "Wochenplanung mit Tagesordnung";

let anna;
let ben;
let benUser;
let app;
let annaGoogle;
let series;

test.beforeAll(async ({ browser }) => {
  // Both contexts accept the stubs' certificate for the consent's redirect.
  anna = await browser.newContext({ ignoreHTTPSErrors: true });
  await signIn(anna, OWNER);
  await calendarSwitches(anna, { sync_enabled: true });
  benUser = await person(anna, MEMBER);
  ben = await browser.newContext({ ignoreHTTPSErrors: true });
  await signIn(ben, MEMBER);
  app = await googleApp(anna);
});

test.afterAll(async () => {
  if (anna) {
    await clearGoogle(anna, app, [ben, anna]);
    await calendarSwitches(anna, { sync_enabled: false });
  }
  for (const context of [ben, anna]) await context?.close();
});

const googleCard = (page) => page.getByRole("region", { name: "Google", exact: true });

test("Anna and Ben connect Google through its consent and choose their calendar", async () => {
  annaGoogle = await connectGoogle(anna, OWNER.email, "Anna bei Google");
  const benGoogle = await connectGoogle(ben, MEMBER.email, "Ben bei Google");
  // Ben's invitations go to his Google calendar as copies.
  await call(ben, "PUT", `/api/calendar/accounts/${benGoogle.account.id}/copy-target`, {
    link_id: benGoogle.linkId,
    version: benGoogle.account.version,
  });
});

test("a series with an invitation stands in the Google calendars of organiser and invitee", async () => {
  const day = monday(1);
  series = await call(anna, "POST", `/api/calendars/${annaGoogle.calendarId}/events`, {
    title: SERIES,
    starts_at: inBerlin(day, "09:00"),
    ends_at: inBerlin(day, "10:00"),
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
    set: { summary: CHANGED },
  });
  const page = await anna.newPage();
  await page.goto("/calendar/accounts");
  await syncNow(page, googleCard(page));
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
    .toBe(CHANGED);
  const page = await anna.newPage();
  await page.goto("/calendar/accounts");
  const account = googleCard(page);
  // Held while both sides change, so no round takes one change before the other.
  await holdAccount(page, account, true);
  const event = await call(anna, "GET", `/api/events/${series.id}`);
  await google("POST", "/_stub/edit", {
    subject: OWNER.email,
    summary: CHANGED,
    set: { summary: MOVED },
  });
  await call(anna, "PATCH", `/api/events/${event.id}?scope=all`, {
    title: HERS,
    version: event.version,
  });
  // Resumed, the next round meets both changes: Google's wins, hers is kept.
  await holdAccount(page, account, false);
  await syncNow(page, account);

  await expect(async () => {
    await page.goto("/calendar/conflicts");
    await expect(page.getByRole("article", { name: HERS })).toBeVisible({ timeout: 2_000 });
  }).toPass({ timeout: 60_000 });
  const kept = page.getByRole("article", { name: HERS });
  await expectReadOnlyConflict(kept);
  await expect
    .poll(async () => (await call(anna, "GET", `/api/events/${series.id}`)).title)
    .toBe(MOVED);
  await kept.getByRole("button", { name: "Erledigt" }).click();
  await expect(page.getByRole("article", { name: HERS })).toHaveCount(0);
  await page.close();
});
