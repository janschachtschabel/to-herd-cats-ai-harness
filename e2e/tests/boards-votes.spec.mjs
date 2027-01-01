// Whiteboards as a team decides with them: pulled larger by the corner, voted on, with
// stickers and pictures, and frames shown one after another like a presentation.
import { mkdirSync } from "node:fs";
import { expect, test } from "@playwright/test";
import { member } from "./agents-helpers.mjs";
import { MEMBER, OWNER, call, signIn, teamSpace } from "./helpers.mjs";
import { CLARA, closePages, openLive, person } from "./messaging-helpers.mjs";

test.describe.configure({ mode: "serial" });

/** Pictures for a person to look at, only where a folder is named. */
const SHOTS = process.env.HERD_E2E_BOARD_SHOTS;
const shot = async (page, name) => {
  if (!SHOTS) return;
  mkdirSync(SHOTS, { recursive: true });
  await page.screenshot({ path: `${SHOTS}/${name}.png` });
};

let anna;
let ben;
let clara;
let board;
let url;
const A_NOTE = crypto.randomUUID();
const B_NOTE = crypto.randomUUID();

const note = (page, text) => page.locator(".react-flow__node").filter({ hasText: text });
const items = async () =>
  (await call(anna, "GET", `/api/boards/${board.id}/items?live=true`)).items;
const byId = async (id) => (await items()).find((i) => i.id === id);

test.beforeAll(async ({ browser }) => {
  [anna, ben, clara] = await Promise.all([1, 2, 3].map(() => browser.newContext()));
  await signIn(anna, OWNER);
  const space = await teamSpace(anna, "Ausflug");
  const { id } = await person(anna, CLARA);
  await member(anna, space.id, { type: "user", id }, "viewer");
  await signIn(ben, MEMBER);
  await signIn(clara, CLARA);
  board = await call(anna, "POST", `/api/spaces/${space.id}/boards`, { title: "Ziele" });
  const frame = (text, x) => ({
    id: crypto.randomUUID(),
    kind: "frame",
    text,
    x,
    y: 0,
    w: 640,
    h: 420,
    z: -1,
  });
  await call(anna, "POST", `/api/boards/${board.id}/changes`, {
    create: [
      frame("Wohin?", 0),
      frame("Womit?", 700),
      { id: A_NOTE, kind: "note", text: "An den See", x: 40, y: 60 },
      { id: B_NOTE, kind: "note", text: "In die Berge", x: 320, y: 60, color: "green" },
      { id: crypto.randomUUID(), kind: "note", text: "Mit dem Zug", x: 760, y: 60, color: "blue" },
    ],
  });
  url = `/spaces/${space.id}/whiteboards/${board.id}`;
});
test.afterEach(() => closePages(anna, ben, clara));
test.afterAll(() => Promise.all([anna, ben, clara].map((context) => context?.close())));

test("a note is pulled larger by its corner, taken hold of beside it", async () => {
  const page = await openLive(anna, url);
  await note(page, "An den See").click();
  const corner = page.locator(".react-flow__resize-control.handle.bottom.right");
  const at = await corner.boundingBox();
  expect(at.width).toBeGreaterThanOrEqual(13);
  await shot(page, "a1-ecken");
  const { w } = await byId(A_NOTE);
  // Ten pixels beside the corner one still has it.
  const from = { x: at.x + at.width + 10, y: at.y + at.height + 10 };
  await page.mouse.move(from.x, from.y);
  await page.mouse.down();
  await page.mouse.move(from.x + 40, from.y + 40, { steps: 6 });
  await page.mouse.up();
  await expect.poll(async () => (await byId(A_NOTE)).w).toBeGreaterThan(w + 20);
});

test("seen from afar a small thing is moved, not pulled larger", async () => {
  const id = crypto.randomUUID();
  const small = { id, kind: "sticker", text: "🎉", x: 300, y: 600, w: 96, h: 96 };
  await call(anna, "POST", `/api/boards/${url.split("/").at(-1)}/changes`, { create: [small] });
  const page = await openLive(anna, url);
  const sticker = page.locator(`.react-flow__node[data-id="${id}"]`);
  const out = page.getByRole("button", { name: "Verkleinern" });
  await expect(sticker).toBeVisible();
  const size = async () => (await sticker.boundingBox()).width;
  while ((await size()) > 30) {
    const before = await size();
    await out.click();
    await expect.poll(size).toBeLessThan(before);
  }
  await sticker.click();
  await expect(sticker).toHaveClass(/selected/);
  const { x, y, width } = await sticker.boundingBox();
  await page.mouse.move(x + width - 4, y + width - 4);
  await page.mouse.down();
  await page.mouse.move(x + width + 30, y + width + 20, { steps: 6 });
  await page.mouse.up();
  await expect.poll(async () => (await byId(id)).x).toBeGreaterThan(330);
  expect((await byId(id)).w).toBe(96);
  await call(anna, "POST", `/api/boards/${url.split("/").at(-1)}/changes`, {
    delete: [{ id, version: (await byId(id)).version }],
  });
});

test("readers and authors vote; the result counts both and can be reset", async () => {
  const [hers, his] = [await openLive(clara, url), await openLive(ben, url)];
  await note(hers, "In die Berge").click();
  await hers.getByRole("button", { name: "Daumen hoch", exact: true }).click();
  await expect(note(his, "In die Berge").getByRole("button", { name: /Daumen hoch/ })).toHaveText(
    "👍1",
  );
  await note(his, "In die Berge")
    .getByRole("button", { name: /Daumen hoch/ })
    .click();
  await expect(note(hers, "In die Berge").getByRole("button", { name: /Daumen hoch/ })).toHaveText(
    "👍2",
  );
  await note(his, "An den See").click();
  await his.getByRole("button", { name: "Daumen hoch", exact: true }).click();
  await his.getByRole("button", { name: "Weitere Reaktionen" }).click();
  await shot(his, "a2-abstimmen");
  await his.getByRole("menuitemcheckbox", { name: "Herz" }).click();
  await expect(note(his, "An den See")).toContainText("❤️");

  await his.getByRole("button", { name: "Ergebnis der Abstimmung" }).click();
  const result = his.getByRole("dialog", { name: "Ergebnis" });
  await expect(result.getByRole("listitem")).toHaveText([
    /In die Berge.*2 Stimmen/,
    /An den See.*1 Stimme/,
  ]);
  await shot(his, "a3-ergebnis");
  await his.keyboard.press("Escape");
});

test("a sticker and a picture are put on the board; everybody sees them", async () => {
  const [hers, his] = [await openLive(anna, url), await openLive(clara, url)];
  await hers.getByRole("button", { name: "Aufkleber" }).click();
  await shot(hers, "a4-aufkleber");
  await hers.getByRole("menuitem", { name: "🎉" }).click();
  await expect(note(his, "🎉")).toBeVisible();

  // A picture of the page itself, as large as a screen.
  const buffer = await hers.screenshot();
  const [chooser] = await Promise.all([
    hers.waitForEvent("filechooser"),
    hers.getByRole("button", { name: "Bild", exact: true }).click(),
  ]);
  await chooser.setFiles({ name: "karte.png", mimeType: "image/png", buffer });
  const picture = his.locator(".react-flow__node-image img");
  await expect(picture).toHaveCount(1);
  await expect.poll(() => picture.evaluate((img) => img.naturalWidth)).toBeGreaterThan(300);
  await hers.getByRole("button", { name: "Alles zeigen" }).click();
  await shot(hers, "a5-bild");

  // The same by dropping it.
  const dropped = await hers.evaluateHandle(async () => {
    const canvas = Object.assign(document.createElement("canvas"), { width: 300, height: 200 });
    canvas.getContext("2d").fillRect(0, 0, 150, 200);
    const blob = await new Promise((done) => canvas.toBlob(done));
    const data = new DataTransfer();
    data.items.add(new File([blob], "skizze.png", { type: "image/png" }));
    return data;
  });
  await hers
    .locator(".react-flow__pane")
    .dispatchEvent("drop", { dataTransfer: dropped, clientX: 500, clientY: 300 });
  await expect(picture).toHaveCount(2);
});

test("the frames are played one after another; one votes meanwhile", async () => {
  const page = await openLive(clara, url);
  await page.getByRole("button", { name: "Rahmen abspielen" }).click();
  const show = page.getByRole("dialog", { name: "Rahmen nacheinander zeigen" });
  await expect(show).toContainText("1 von 2 Wohin?");
  const shown = show.locator(".react-flow__node-frame");
  await expect.poll(async () => (await shown.boundingBox()).width).toBeGreaterThan(600);
  await shot(page, "a6-abspielen");
  await page.keyboard.press("ArrowRight");
  await expect(show).toContainText("2 von 2 Womit?");
  await note(show, "Mit dem Zug").click();
  await show.getByRole("button", { name: "Stern", exact: true }).click();
  await expect(note(show, "Mit dem Zug")).toContainText("⭐");
  await shot(page, "a7-abspielen-abstimmen");
  await show.getByRole("button", { name: "Beenden" }).click();
  await expect(show).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Rahmen abspielen" })).toBeFocused();
});

test("the votes of a round are reset for the next", async () => {
  const page = await openLive(anna, url);
  await page.getByRole("button", { name: "Ergebnis der Abstimmung" }).click();
  await page.getByRole("button", { name: "Stimmen zurücksetzen …" }).click();
  await page.getByRole("button", { name: "Stimmen löschen" }).click();
  await expect.poll(async () => (await items()).flatMap((i) => i.votes)).toEqual([]);
  await expect(page.getByRole("button", { name: "Ergebnis der Abstimmung" })).toHaveCount(0);
});

test("a phone and the dark theme hold all tools", async () => {
  const page = await openLive(anna, url);
  await page.emulateMedia({ colorScheme: "dark" });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.reload();
  await note(page, "An den See").click();
  for (const name of ["Notiz", "Aufkleber", "Bild", "Verbinden", "Rahmen abspielen"])
    await expect(page.getByRole("button", { name, exact: true })).toBeInViewport({ ratio: 1 });
  await expect(page.getByRole("button", { name: "Daumen hoch", exact: true })).toBeInViewport({
    ratio: 1,
  });
  await shot(page, "a8-telefon");
  await page.getByRole("button", { name: "Rahmen abspielen" }).click();
  await expect(page.getByRole("dialog")).toContainText("1 von 2");
  await shot(page, "a9-telefon-abspielen");
});
