// The page tree in a real browser: a page put elsewhere with the mouse and taken back, one
// that may not go where it was let go, a page made from a template of the space, and a
// watched page whose change shows in the activity of who watches it.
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
const pages = {};

test.beforeAll(async ({ browser }) => {
  anna = await browser.newContext();
  await signIn(anna, OWNER);
  space = await teamSpace(anna, "Werkstatt");
  for (const title of ["Anfang", "Geräte", "Material"]) {
    pages[title] = await publishedPage(anna, space.id, title, `Text zu ${title}.`);
  }
  const made = await call(anna, "POST", `/api/spaces/${space.id}/pages`, {
    title: "Drehbank",
    content_md: "Vorsicht.",
    parent_id: pages["Geräte"].id,
  });
  pages.Drehbank = await call(anna, "POST", `/api/pages/${made.id}/publish`, {
    version: made.version,
  });
  ben = await browser.newContext();
  await signIn(ben, MEMBER);
  await call(anna, "PUT", `/api/spaces/${space.id}/members`, {
    member_type: "user",
    member_id: (await call(ben, "GET", "/api/auth/me")).user.id,
    role: "viewer",
  });
});

test.afterEach(() => closePages(anna, ben));
test.afterAll(() => Promise.all([anna, ben].map((context) => context?.close())));

const tree = (page) => page.getByRole("tree", { name: "Seiten" });
const row = (page, name) => tree(page).getByRole("link", { name, exact: true });

/** Takes a page with the mouse and holds it over another: `part` 0 its top, 1 its end. */
async function hold(page, name, over, part) {
  const from = await row(page, name).boundingBox();
  await page.mouse.move(from.x + 10, from.y + from.height / 2);
  await page.mouse.down();
  await page.mouse.move(from.x + 20, from.y + from.height / 2 + 8, { steps: 3 });
  const to = await row(page, over).boundingBox();
  await page.mouse.move(to.x + 20, to.y + to.height * part, { steps: 5 });
}

const order = async () => {
  const { items } = await call(anna, "GET", `/api/spaces/${space.id}/pages/tree`);
  return items
    .filter((item) => !item.parent_id)
    .sort((a, b) => a.sort_order - b.sort_order)
    .map((item) => item.title);
};

test("a page goes below another or between two, and back", async () => {
  const page = await anna.newPage();
  await page.goto(pageUrl(space, pages.Material));
  await expect(row(page, "Drehbank")).toBeVisible();

  await hold(page, "Material", "Anfang", 0.5);
  await expect(tree(page).locator('[data-drop="into"]')).toHaveCount(1);
  await shot(page, "1-seite-ziehen");
  await page.mouse.up();
  await expect(
    page.getByText("„Material“ steht jetzt unter „Anfang“.", { exact: true }),
  ).toBeVisible();
  // The page one is on is still shown, at its new address.
  await expect(page).toHaveURL(/\/p\/anfang\/material$/);
  await expect(page.getByRole("heading", { name: "Material", level: 2 })).toBeVisible();
  expect(await order()).toEqual(["Anfang", "Geräte"]);

  await page.getByRole("button", { name: "Rückgängig" }).click();
  await expect(
    page.getByText("„Material“ steht wieder an der alten Stelle.", { exact: true }),
  ).toBeVisible();
  await expect(page).toHaveURL(/\/p\/material$/);
  expect(await order()).toEqual(["Anfang", "Geräte", "Material"]);

  await hold(page, "Material", "Anfang", 0.1);
  await expect(tree(page).locator('[data-drop="before"]')).toHaveCount(1);
  await shot(page, "2-seite-davor");
  await page.mouse.up();
  await expect(
    page.getByText("„Material“ steht jetzt an der neuen Stelle.", { exact: true }),
  ).toBeVisible();
  expect(await order()).toEqual(["Material", "Anfang", "Geräte"]);
});

test("a page does not go below itself, and a reader moves none", async () => {
  const page = await anna.newPage();
  await page.goto(pageUrl(space, pages.Drehbank));
  await hold(page, "Geräte", "Drehbank", 0.5);
  await expect(tree(page).locator("[data-drop]")).toHaveCount(0);
  await page.mouse.up();
  expect(await order()).toEqual(["Material", "Anfang", "Geräte"]);

  const reading = await ben.newPage();
  await reading.goto(pageUrl(space, pages.Drehbank));
  await hold(reading, "Anfang", "Geräte", 0.5);
  await expect(tree(reading).locator("[data-drop]")).toHaveCount(0);
  await reading.mouse.up();
  expect(await order()).toEqual(["Material", "Anfang", "Geräte"]);
});

test("a folded branch opens while a page is held over it", async () => {
  const page = await anna.newPage();
  await page.goto(pageUrl(space, pages.Material));
  const devices = tree(page).getByRole("treeitem", { name: "Geräte" });
  await devices.getByRole("button", { name: "Zuklappen" }).click();
  await expect(row(page, "Drehbank")).toBeHidden();
  await hold(page, "Anfang", "Geräte", 0.5);
  await expect(row(page, "Drehbank")).toBeVisible();
  await page.keyboard.press("Escape");
  await page.mouse.up();
  await expect(tree(page).locator("[data-drop]")).toHaveCount(0);
  expect(await order()).toEqual(["Material", "Anfang", "Geräte"]);
});

test("a page becomes a template, and a new page begins with it", async () => {
  const page = await anna.newPage();
  await page.goto(pageUrl(space, pages.Drehbank));
  await page.getByRole("button", { name: "Weitere Aktionen" }).click();
  await page.getByRole("menuitem", { name: "Als Vorlage verwenden" }).click();
  await expect(page.getByText(/steht jetzt unter „Neue Seite“/).first()).toBeVisible();
  await expect(tree(page).getByRole("img", { name: "Vorlage" })).toBeVisible();
  await page.getByRole("button", { name: "Neue Seite", exact: true }).click();
  const dialog = page.getByRole("dialog");
  await dialog.getByLabel("Titel").fill("Fräse");
  await dialog.getByLabel("Vorlage").selectOption("Drehbank");
  await shot(page, "3-neue-seite-vorlage");
  await dialog.getByRole("button", { name: "Anlegen" }).click();
  await expect(page).toHaveURL(/\/p\/fraese\?view=live|\/p\/fr.*view=live/);
  await expect(page.locator(".ProseMirror")).toContainText("Vorsicht.");
});

test("who watches a page hears of its change, and opens it from the activity", async () => {
  const page = await ben.newPage();
  await page.goto(pageUrl(space, pages["Geräte"]));
  await page.getByRole("button", { name: "Beobachten: aus" }).click();
  await shot(page, "4-beobachten");
  await page.getByRole("menuitemradio", { name: "Mit allen Seiten darunter" }).click();
  await expect(page.getByRole("button", { name: "Beobachten: an" })).toBeVisible();

  const now = await call(anna, "GET", `/api/pages/${pages.Drehbank.id}`);
  await call(anna, "PATCH", `/api/pages/${now.id}`, {
    content_md: "Vorsicht, sie läuft nach.",
    version: now.version,
  });
  await page.goto("/activity");
  const entry = page.getByRole("listitem").filter({ hasText: "„Drehbank“ im Bereich Werkstatt" });
  await expect(entry).toBeVisible({ timeout: 15_000 });
  await shot(page, "5-aktivitaet");
  await entry.getByRole("button", { name: "Öffnen" }).click();
  await expect(page.getByText("Vorsicht, sie läuft nach.")).toBeVisible();
});
