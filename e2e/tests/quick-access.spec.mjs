// The quick access at the top in a real browser: what one opened last, what one keeps with the
// star (on every device, for oneself alone), and making something new from anywhere, on a
// desktop and on a telephone.
import { mkdirSync } from "node:fs";
import { expect, test } from "@playwright/test";
import { MEMBER, OWNER, call, pageUrl, publishedPage, signIn, teamSpace } from "./helpers.mjs";
import { closePages } from "./messaging-helpers.mjs";

test.describe.configure({ mode: "serial" });

/** Pictures for a person to look at, only where a folder is named. */
const SHOTS = process.env.HERD_E2E_QUICK_SHOTS;
const shot = async (page, name) => {
  if (!SHOTS) return;
  mkdirSync(SHOTS, { recursive: true });
  await page.screenshot({ path: `${SHOTS}/${name}.png` });
};

let anna;
let ben;
let space;
let wikiPage;
let ticket;

test.beforeAll(async ({ browser }) => {
  anna = await browser.newContext();
  await signIn(anna, OWNER);
  space = await teamSpace(anna, "Schnellzugriff");
  wikiPage = await publishedPage(anna, space.id, "Anfahrt zum Hafen", "Mit dem Rad.");
  ticket = await call(anna, "POST", `/api/spaces/${space.id}/tickets`, {
    kind: "task",
    title: "Boote zählen",
  });
  ben = await browser.newContext();
  await signIn(ben, MEMBER);
});

test.afterEach(() => closePages(anna, ben));
test.afterAll(() => Promise.all([anna, ben].map((context) => context?.close())));

const top = (page) => page.getByRole("banner").first();

test("what one opened and kept is a click away from anywhere, for oneself alone", async () => {
  const page = await ben.newPage();
  await page.goto(pageUrl(space, wikiPage));
  const star = page.getByRole("button", { name: "Favorit", exact: true });
  await star.click();
  await expect(star).toHaveAttribute("aria-pressed", "true");
  await shot(page, "1-seite-mit-stern");
  await page.goto(`/tickets/${ticket.number}`);
  await expect(page.getByRole("heading", { level: 1, name: "Boote zählen" })).toBeVisible();
  await page.goto("/calendar");
  await top(page).getByRole("button", { name: "Merkliste" }).click();
  const menu = page.getByRole("menu");
  const kept = menu.getByRole("group", { name: "Favoriten" });
  const last = menu.getByRole("group", { name: "Zuletzt geöffnet" });
  await expect(kept.getByRole("menuitem")).toHaveText([/Anfahrt zum Hafen/]);
  await expect(last.getByRole("menuitem")).toHaveText([/Boote zählen/, /Anfahrt zum Hafen/]);
  await shot(page, "2-merkliste");
  await kept.getByRole("menuitem", { name: /Anfahrt zum Hafen/ }).click();
  await expect(page).toHaveURL(new RegExp(`/p/${wikiPage.path}$`));

  // The star is on the server, what was opened is not; and nobody else sees either.
  const mine = await call(ben, "GET", "/api/favorites");
  expect(mine.items.map((item) => item.title)).toEqual(["Anfahrt zum Hafen"]);
  expect((await call(anna, "GET", "/api/favorites")).items).toEqual([]);
});

test("the search offers what was opened last before one types", async () => {
  const page = await ben.newPage();
  await page.goto("/spaces");
  await top(page).getByRole("button", { name: /Suche/ }).click();
  const dialog = page.getByRole("dialog", { name: "Suche" });
  await expect(dialog.getByRole("option", { name: /Boote zählen/ })).toBeVisible();
  await shot(page, "3-suche");
  await page.keyboard.press("ArrowDown");
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/\/(tickets|spaces)\/.+/);
});

test("a page is made from the calendar, in the space one chooses", async () => {
  const page = await ben.newPage();
  await page.goto("/calendar");
  await top(page).getByRole("button", { name: "Neu", exact: true }).click();
  await shot(page, "4-neu");
  await page.getByRole("menuitem", { name: "Seite" }).click();
  const dialog = page.getByRole("dialog");
  await dialog.getByLabel("Bereich").selectOption({ label: "Schnellzugriff" });
  await dialog.getByLabel("Titel").fill("Rückweg");
  await shot(page, "5-neue-seite");
  await dialog.getByRole("button", { name: /anlegen/i }).click();
  await expect(page).toHaveURL(new RegExp(`/spaces/${space.id}/p/rueckweg`));
});

test("at 390 px the top keeps its buttons in sight, and its menus on the screen", async () => {
  const page = await ben.newPage();
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(`/tickets/${ticket.number}`);
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  for (const name of [/Suche/, "Neu", "Merkliste"])
    await expect(top(page).getByRole("button", { name })).toBeInViewport({ ratio: 1 });
  await shot(page, "6-telefon");
  await top(page).getByRole("button", { name: "Merkliste" }).click();
  await expect(page.getByRole("menu")).toBeInViewport({ ratio: 1 });
  await shot(page, "7-telefon-merkliste");
  const wide = await page.evaluate(() => document.documentElement.scrollWidth);
  expect(wide).toBeLessThanOrEqual(390);
});
