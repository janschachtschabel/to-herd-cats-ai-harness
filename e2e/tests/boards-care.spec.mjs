import { expect, test } from "@playwright/test";
import { MEMBER, OWNER, call, signIn, teamSpace } from "./helpers.mjs";
import { openLive } from "./messaging-helpers.mjs";

// What the review of the whiteboards found in a real browser: work and focus that got lost.
let anna;
let ben;
let space;

test.beforeAll(async ({ browser }) => {
  anna = await browser.newContext();
  ben = await browser.newContext();
  await signIn(anna, OWNER);
  space = await teamSpace(anna, "Sorgfalt");
  await signIn(ben, MEMBER);
});

test.afterAll(() => Promise.all([anna, ben].map((context) => context?.close())));

async function make(title, ...texts) {
  const board = await call(anna, "POST", `/api/spaces/${space.id}/boards`, { title });
  const create = texts.map((text, i) => ({
    id: crypto.randomUUID(),
    kind: "note",
    text,
    x: i * 300,
    y: 0,
  }));
  await call(anna, "POST", `/api/boards/${board.id}/changes`, { create });
  return {
    ...board,
    ids: create.map((note) => note.id),
    url: `/spaces/${space.id}/whiteboards/${board.id}`,
  };
}

const note = (page, id) => page.locator(`.react-flow__node[data-id="${id}"]`);
const stored = async (board) =>
  (await call(anna, "GET", `/api/boards/${board.id}/items?live=true`)).items.map((i) => i.text);

test.describe.configure({ timeout: 40_000 });

test("signing out stores what was written a moment ago", async ({ browser }) => {
  const board = await make("Feierabend", "Eins", "Zwei");
  const context = await browser.newContext();
  await signIn(context, OWNER);
  const page = await openLive(context, board.url);
  await note(page, board.ids[0]).focus();
  await page.keyboard.press("ArrowDown"); // goes out at once; the words wait their second
  await page.keyboard.press("Enter");
  await page.keyboard.type("Meine Idee");
  await page.keyboard.press("Escape");
  await page.getByRole("button", { name: /Konto|Profil|Menü/ }).last().click();
  await page.getByRole("menuitem", { name: "Abmelden" }).click();
  await expect(page).toHaveURL(/login/);
  expect(await stored(board)).toContain("Meine Idee");
  await context.close();
});

test("the words for a board somebody deleted can be copied", async () => {
  const board = await make("Bald weg", "Eins");
  const page = await openLive(anna, board.url);
  await note(page, board.ids[0]).focus();
  await page.keyboard.press("Enter");
  await page.keyboard.type("Noch nicht gespeichert");
  await call(anna, "DELETE", `/api/boards/${board.id}?version=${board.version}`);
  await expect(page.getByText("Dieses Whiteboard gibt es nicht (mehr)")).toBeVisible();
  await expect(page.getByRole("textbox", { name: /nicht gespeichert/ })).toHaveValue(
    "Noch nicht gespeichert",
  );
  await page.close();
});

test("the focus goes to the new connection, and stays with the note after a conflict", async () => {
  const board = await make("Fokus", "Eins", "Zwei");
  const page = await openLive(anna, board.url);
  await note(page, board.ids[0]).focus();
  await page.keyboard.press("Alt+F10");
  await page.getByRole("button", { name: "Verbinden …" }).press("Enter");
  const dialog = page.getByRole("dialog");
  await dialog.getByLabel("Zu").selectOption({ label: "Zwei" });
  await dialog.getByRole("button", { name: "Verbinden" }).press("Enter");
  await expect(page.locator(".react-flow__edge")).toBeFocused();

  await note(page, board.ids[0]).focus();
  await page.keyboard.press("Enter");
  await page.keyboard.type("Annas Text");
  await call(ben, "POST", `/api/boards/${board.id}/changes`, {
    update: [{ id: board.ids[0], version: 1, text: "Bens Text" }],
  });
  await page.keyboard.press("Escape");
  await expect(dialog).toBeFocused(); // no button that the next key would press
  await dialog.getByRole("button", { name: "Meinen behalten" }).press("Enter");
  await expect(note(page, board.ids[0])).toBeFocused();
  await expect.poll(() => stored(board)).toContain("Annas Text");
  await page.close();
});

test("on a phone the bar leaves the note in sight", async ({ browser }) => {
  const board = await make("Telefon", "Eins");
  const context = await browser.newContext({
    viewport: { width: 390, height: 700 },
    hasTouch: true,
    isMobile: true,
  });
  await signIn(context, OWNER);
  const page = await openLive(context, board.url);
  await note(page, board.ids[0]).tap();
  const bar = page.getByRole("toolbar", { name: "Auswahl" });
  await expect(bar).toBeVisible();
  expect((await bar.boundingBox()).height).toBeLessThan(110);
  if (process.env.HERD_E2E_BOARD_SHOTS)
    await page.screenshot({ path: `${process.env.HERD_E2E_BOARD_SHOTS}/phone-bar.png` });
  await context.close();
});
