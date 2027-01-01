// A ticket beside the board and cards put in order by hand, in a real browser: a click
// opens the ticket next to the columns and Back closes it; a card dragged with the mouse or
// moved with the keyboard keeps its place for everybody; the order by urgency comes back on
// request; in a small window the ticket takes the whole page.
import { expect, test } from "@playwright/test";
import { MEMBER, OWNER, signIn, teamSpace } from "./helpers.mjs";
import { closePages, openLive } from "./messaging-helpers.mjs";
import { card, column, ticket } from "./tickets-helpers.mjs";

const SHOTS = process.env.HERD_E2E_QUICK_SHOTS;
const shot = (page, name) => SHOTS && page.screenshot({ path: `${SHOTS}-${name}.png` });

let anna;
let ben;
let board;
const made = [];

test.beforeAll(async ({ browser }) => {
  anna = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  ben = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  await signIn(anna, OWNER);
  const space = await teamSpace(anna, "Projekt Birne");
  await signIn(ben, MEMBER);
  board = `/spaces/${space.id}/board`;
  for (const title of ["Angebot schreiben", "Rechnung prüfen", "Kunden anrufen"]) {
    made.push(await ticket(anna, space.id, title));
  }
});

test.afterEach(async () => closePages(anna, ben));

test.afterAll(async () => {
  await anna?.close();
  await ben?.close();
});

/** The keys of a column's cards, from the top. */
const order = (page, name = "Neu") =>
  column(page, name)
    .getByRole("article")
    .evaluateAll((cards) => cards.map((c) => c.getAttribute("aria-label").split(" ")[0]));
const keys = (...at) => at.map((i) => made[i].key);

/** Drags a card by its grip onto a point of another card (`part` of its height). */
async function drag(page, from, to, part) {
  const grip = card(page, from).getByRole("button", { name: `${from} verschieben` });
  const a = await grip.boundingBox();
  const b = await card(page, to).boundingBox();
  await page.mouse.move(a.x + a.width / 2, a.y + a.height / 2);
  await page.mouse.down();
  await page.mouse.move(a.x + 20, a.y + 20, { steps: 3 });
  await page.mouse.move(b.x + b.width / 2, b.y + b.height * part, { steps: 8 });
}

test("a ticket opens beside the board, and Back closes it", async () => {
  const a = await openLive(anna, board);
  const key = made[1].key;
  await card(a, key).getByRole("link", { name: /Rechnung prüfen/ }).click();
  const panel = a.getByRole("complementary", { name: `Ticket ${key}` });
  await expect(panel.getByRole("heading", { name: "Rechnung prüfen" })).toBeVisible();
  await expect(card(a, made[0].key)).toBeVisible();
  await shot(a, "beside");
  // It reaches the window's right half only, and nothing scrolls sideways.
  const box = await panel.boundingBox();
  expect(box.x).toBeGreaterThan(720);
  expect(box.x + box.width).toBeLessThanOrEqual(1440);
  await panel.getByRole("button", { name: "Titel ändern" }).click();
  await panel.getByRole("textbox", { name: "Titel" }).fill("Rechnung zahlen");
  await panel.getByRole("button", { name: "Speichern" }).click();
  await expect(card(a, key).getByRole("link", { name: /Rechnung zahlen/ })).toBeVisible();
  await a.goBack();
  await expect(panel).toHaveCount(0);
  await expect(card(a, key).getByRole("link")).toBeFocused();
  // A shared address opens it again; in a smaller window it takes the board's place.
  await a.goto(`${board}?ticket=${made[1].number}`);
  await expect(panel.getByRole("heading", { name: "Rechnung zahlen" })).toBeVisible();
  await a.setViewportSize({ width: 800, height: 900 });
  await expect(panel).toBeVisible();
  await expect(a.getByRole("heading", { name: "Board", exact: true })).toBeHidden();
  await shot(a, "narrow");
});

test("a card dragged within its column stays there for everybody", async () => {
  const a = await openLive(anna, board);
  const b = await openLive(ben, board);
  await expect.poll(() => order(a)).toEqual(keys(0, 1, 2));
  await drag(a, made[2].key, made[0].key, 0.2);
  await shot(a, "drag");
  await a.mouse.up();
  await expect.poll(() => order(a)).toEqual(keys(2, 0, 1));
  await expect.poll(() => order(b)).toEqual(keys(2, 0, 1)); // live at Ben's
  await a.reload();
  await expect.poll(() => order(a)).toEqual(keys(2, 0, 1));
});

test("the keyboard puts a card in order too, and the menu", async () => {
  const b = await openLive(ben, board);
  const key = made[2].key;
  const grip = card(b, key).getByRole("button", { name: `${key} verschieben` });
  const told = b.getByRole("status").filter({ hasText: key });
  await grip.focus();
  await b.keyboard.press("Space");
  await expect(told).toHaveText(`${key} an seinem Platz.`);
  await b.evaluate(() => new Promise((resolve) => setTimeout(resolve)));
  await b.keyboard.press("ArrowDown");
  await expect(told).toHaveText(`${key} am Platz neben ${made[0].key} in Neu.`);
  await b.keyboard.press("ArrowDown");
  await expect(told).toHaveText(`${key} am Platz neben ${made[1].key} in Neu.`);
  await b.keyboard.press("Space");
  await expect.poll(() => order(b)).toEqual(keys(0, 1, 2));
  await expect(grip).toBeFocused();

  const menu = card(b, key).getByRole("button", { name: `Weitere Aktionen für ${key}` });
  await menu.click();
  await b.getByRole("menuitem", { name: "Nach oben" }).click();
  await expect.poll(() => order(b)).toEqual(keys(0, 2, 1));
  await expect(menu).toBeFocused();
});

test("into another column beside a card, and back to the order by urgency", async () => {
  const a = await openLive(anna, board);
  const key = made[0].key;
  await card(a, key).getByRole("button", { name: `Weitere Aktionen für ${key}` }).click();
  await a.getByRole("menuitemradio", { name: "In Arbeit" }).click();
  await expect.poll(() => order(a, "In Arbeit")).toEqual([key]);
  await drag(a, made[2].key, key, 0.8);
  await a.mouse.up();
  await expect.poll(() => order(a, "In Arbeit")).toEqual(keys(0, 2));
  await drag(a, made[1].key, key, 0.2);
  await a.mouse.up();
  await expect.poll(() => order(a, "In Arbeit")).toEqual(keys(1, 0, 2));

  const more = { name: "Weitere Aktionen für Spalte In Arbeit" };
  await a.getByRole("button", more).click();
  await a.getByRole("menuitem", { name: "Nach Dringlichkeit ordnen …" }).click();
  await shot(a, "reset");
  await a.getByRole("alertdialog").getByRole("button", { name: "Ordnen" }).click();
  await expect.poll(() => order(a, "In Arbeit")).toEqual(keys(0, 1, 2));
  await expect(a.getByRole("button", more)).toHaveCount(0);
});
