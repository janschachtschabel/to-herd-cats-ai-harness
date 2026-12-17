// An agent finds a meeting for three in a real browser (plan M10 task 22, acceptance
// (c)): in her direct message Anna asks Kalla (level 2) for an hour with Ben and Clara;
// the run asks `find_free_time` (the OpenAI stub scripts the calls, as in
// agents-work.spec), which hands the model busy times and free slots and nothing of
// the three private events that make them busy (its result holds the free slot; the
// answer shown is the stub's script); Kalla's proposal (`propose_event`) stands above
// Anna's week until she accepts it, which makes the event with Ben and Clara invited.
// Its instants are Berlin wall times on its day (`inBerlin`), in winter or summer time.
import { expect, test } from "@playwright/test";
import { MEMBER, OWNER, call, signIn } from "./helpers.mjs";
import { CLARA, closePages, openLive, person, send } from "./messaging-helpers.mjs";
import { aiBasics, scriptStub, stubLog } from "./ai-helpers.mjs";
import { chatRequests, finishedRun, levelAgent } from "./agents-helpers.mjs";
import { addDays, inBerlin, monday, personalCalendar } from "./calendar-helpers.mjs";

test.describe.configure({ mode: "serial" });

/** A direct message's composer is named after its people (the agent). */
const DM_COMPOSER = /^Nachricht an [^#]/;
// A Wednesday (no Monday series of the other specs), 09:00 to 17:00 the working hours.
const DAY = addDays(monday(9), 2);
const SECRETS = {
  anna: "Vorsorge beim Hausarzt",
  ben: "Bewerbungsgespräch bei der Konkurrenz",
  clara: "Termin beim Anwalt",
};
const TITLE = "Abstimmung zu dritt";

let anna;
let ben;
let clara;
let people;
let kalla;
let dm;
const made = []; // [context, event id]

/** A private event of the context's person on DAY, `from`–`to` (Berlin wall times). */
async function privateEvent(context, title, from, to) {
  const calendar = await personalCalendar(context);
  const event = await call(context, "POST", `/api/calendars/${calendar.id}/events`, {
    title,
    starts_at: inBerlin(DAY, from),
    ends_at: inBerlin(DAY, to),
    time_zone: "Europe/Berlin",
    visibility: "private",
  });
  made.push([context, event.id]);
}

test.beforeAll(async ({ browser }) => {
  anna = await browser.newContext({ timezoneId: "Europe/Berlin" });
  await signIn(anna, OWNER);
  people = { ben: await person(anna, MEMBER), clara: await person(anna, CLARA) };
  ben = await browser.newContext();
  await signIn(ben, MEMBER);
  clara = await browser.newContext();
  await signIn(clara, CLARA);
  const { connection } = await aiBasics(anna);
  kalla = await levelAgent(anna, "Kalla", connection, 2);
  dm = await call(anna, "POST", "/api/dms", { agent_id: kalla.id });
  // Busy 09–10 (Anna), 10–12 (Ben), 13–14 (Clara): the first free hour is 12–13.
  await privateEvent(anna, SECRETS.anna, "09:00", "10:00");
  await privateEvent(ben, SECRETS.ben, "10:00", "12:00");
  await privateEvent(clara, SECRETS.clara, "13:00", "14:00");
});

test.afterEach(async () => closePages(anna));

test.afterAll(async () => {
  for (const [context, id] of made) {
    const stored = await call(context, "GET", `/api/events/${id}`);
    await call(context, "DELETE", `/api/events/${id}?scope=all&version=${stored.version}`);
  }
  if (anna) await scriptStub(anna.request);
  for (const context of [anna, ben, clara]) await context?.close();
});

test("asked in her DM, the agent names a free hour for three and no private title", async () => {
  const calendar = await personalCalendar(anna);
  const slot = `${DAY} 12:00–13:00`;
  await scriptStub(anna.request, {
    replies: [
      {
        tool_calls: [
          {
            name: "find_free_time",
            arguments: {
              people: [people.ben.id, people.clara.id],
              start: inBerlin(DAY, "00:00"),
              end: inBerlin(addDays(DAY, 1), "00:00"),
              duration_minutes: 60,
              time_zone: "Europe/Berlin",
              slots: 3,
            },
          },
        ],
      },
      {
        tool_calls: [
          {
            name: "propose_event",
            arguments: {
              calendar_id: calendar.id,
              title: TITLE,
              starts_at: inBerlin(DAY, "12:00"),
              ends_at: inBerlin(DAY, "13:00"),
              time_zone: "Europe/Berlin",
              attendees: [
                { type: "user", id: people.ben.id },
                { type: "user", id: people.clara.id },
              ],
            },
          },
        ],
      },
      { content: `Ihr drei seid am ${slot} frei. Ich habe dir den Termin vorgeschlagen.` },
    ],
  });
  const page = await openLive(anna, `/c/${dm.id}`);
  await send(page, DM_COMPOSER, `Finde bitte eine Stunde am ${DAY} für Ben, Clara und mich.`);
  // The answer on the page is the stub's scripted text, so it proves only that the run
  // ended and was shown; what the agent found is the tool result checked below.
  const answer = page
    .getByRole("article", { name: "Nachricht von Kalla" })
    .filter({ hasText: `am ${slot} frei` });
  await expect(answer).toBeVisible({ timeout: 60_000 });
  await finishedRun(anna, kalla.id);

  // What the model was given (the tool's result): the free hour and busy times, never a
  // private title.
  const log = JSON.parse(await stubLog(anna.request));
  const asked = chatRequests(log);
  expect(asked).toHaveLength(3);
  const given = JSON.stringify(asked[1].body.messages.at(-1));
  expect(given).toContain("free slots:");
  expect(given).toContain(`- ${slot}`);
  expect(given).toContain(`busy ${DAY} 10:00–12:00`);
  const everything = JSON.stringify(log);
  for (const secret of Object.values(SECRETS)) {
    expect(everything).not.toContain(secret);
    await expect(page.getByText(secret)).toHaveCount(0);
  }
});

test("Anna accepts the agent's proposal, and the event invites Ben and Clara", async () => {
  const page = await anna.newPage();
  await page.goto(`/calendar?view=week&date=${DAY}`);
  const card = page.getByRole("article", { name: `Vorschlag: ${TITLE}` });
  await expect(card).toBeVisible();
  const accepted = page.waitForResponse(
    (r) =>
      /\/api\/calendar\/proposals\/[^/]+\/accept/.test(r.url()) && r.request().method() === "POST",
  );
  await card.getByRole("button", { name: "Annehmen" }).click();
  const response = await accepted;
  expect(response.ok()).toBeTruthy();
  const { id } = await response.json();
  made.push([anna, id]);
  await expect(card).toHaveCount(0);
  const event = page.getByRole("button", { name: new RegExp(TITLE) });
  await expect(event).toBeVisible();
  await event.click();
  const view = page.getByRole("dialog", { name: TITLE });
  await expect(view.getByText("Von einem Agenten angelegt")).toBeVisible();
  const attendees = await call(anna, "GET", `/api/events/${id}/attendees?limit=100`);
  expect(attendees.items.map((a) => a.name).sort()).toEqual([CLARA.name, MEMBER.name].sort());
  // Ben is invited: he finds it in his activity.
  const his = await ben.newPage();
  await his.goto("/activity");
  await expect(his.getByText(`Du bist zu „${TITLE}“ eingeladen.`)).toBeVisible();
  await his.close();
});
