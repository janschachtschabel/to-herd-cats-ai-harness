// Whiteboards in a real browser: Anna and Ben collect ideas on one board at the same time,
// connect them by mouse and keyboard and take things back; Clara may only look; what an AI
// member suggests is taken or declined.
import { mkdirSync } from "node:fs";
import { expect, test } from "@playwright/test";
import { finishedRun, levelAgent, member } from "./agents-helpers.mjs";
import { aiBasics, scriptStub } from "./ai-helpers.mjs";
import { MEMBER, OWNER, call, signIn, teamSpace } from "./helpers.mjs";
import { CLARA, closePages, openLive, person, send } from "./messaging-helpers.mjs";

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
let space;
let url;

test.beforeAll(async ({ browser }) => {
  [anna, ben, clara] = [
    await browser.newContext(),
    await browser.newContext(),
    await browser.newContext(),
  ];
  await signIn(anna, OWNER);
  space = await teamSpace(anna, "Sommerfest");
  const { id } = await person(anna, CLARA);
  await member(anna, space.id, { type: "user", id }, "viewer");
  await signIn(ben, MEMBER);
  await signIn(clara, CLARA);
  board = await call(anna, "POST", `/api/spaces/${space.id}/boards`, { title: "Ideen" });
  url = `/spaces/${space.id}/whiteboards/${board.id}`;
});

test.afterEach(() => closePages(anna, ben, clara));
test.afterAll(() => Promise.all([anna, ben, clara].map((context) => context?.close())));

const surface = (page) => page.getByRole("region", { name: "Whiteboard „Ideen“" });
const note = (page, text) => page.locator(".react-flow__node").filter({ hasText: text });
const items = async () =>
  (await call(anna, "GET", `/api/boards/${board.id}/items?live=true`)).items;
const item = async (text) => (await items()).find((i) => i.text === text);

test("two people write on it at the same time", async () => {
  const [hers, his] = [await openLive(anna, url), await openLive(ben, url)];
  await expect(surface(hers)).toBeVisible();
  await expect(his.getByText("Doppelklick auf die Fläche legt eine Notiz an.")).toBeVisible();

  const { x, y } = await surface(hers).boundingBox();
  await hers.mouse.dblclick(x + 260, y + 200);
  await hers.getByRole("textbox", { name: "Text der Notiz" }).fill("Wasserrutsche");
  await hers.keyboard.press("Escape");
  await expect(note(hers, "Wasserrutsche")).toBeFocused();
  await expect(note(his, "Wasserrutsche")).toBeVisible();

  await his.getByRole("button", { name: "Notiz", exact: true }).click();
  await expect(his.getByRole("textbox", { name: "Text der Notiz" })).toBeFocused();
  await his.keyboard.type("Eis für alle");
  await his.keyboard.press("Escape");
  await expect(note(hers, "Eis für alle")).toBeVisible();
  await shot(hers, "1-zwei-notizen");
});

test("a note is dragged, connected and coloured", async () => {
  const page = await openLive(anna, url);
  const [slide, ice] = [note(page, "Wasserrutsche"), note(page, "Eis für alle")];
  await expect(ice).toBeVisible();
  const before = await item("Eis für alle");
  const at = await ice.boundingBox();
  await page.mouse.move(at.x + at.width / 2, at.y + at.height / 2);
  await page.mouse.down();
  await page.mouse.move(at.x + 260, at.y + 160, { steps: 8 });
  await page.mouse.up();
  await expect.poll(async () => (await item("Eis für alle")).x).toBeGreaterThan(before.x + 50);

  await slide.hover();
  const from = await slide.locator(".board-handle").nth(1).boundingBox();
  const to = await ice.boundingBox();
  await page.mouse.move(from.x + from.width / 2, from.y + from.height / 2);
  await page.mouse.down();
  await page.mouse.move(to.x + to.width / 2, to.y + to.height / 2, { steps: 8 });
  await page.mouse.up();
  await expect(page.locator(".react-flow__edge")).toHaveCount(1);
  await expect
    .poll(async () => (await items()).filter((i) => i.kind === "connection").length)
    .toBe(1);

  await ice.click();
  await page.getByRole("button", { name: "Grün" }).click();
  await expect.poll(async () => (await item("Eis für alle")).color).toBe("green");
  await expect(page.getByRole("toolbar", { name: "Auswahl" })).toContainText("von Ben");
  await shot(page, "2-verbunden");
});

test("the keyboard alone moves, connects, names, deletes and brings back", async () => {
  const page = await openLive(anna, url);
  const slide = note(page, "Wasserrutsche");
  await slide.focus();
  const { x } = await item("Wasserrutsche");
  await page.keyboard.press("Shift+ArrowLeft");
  await expect.poll(async () => (await item("Wasserrutsche")).x).toBe(x - 50);

  await page.getByRole("button", { name: "Rahmen", exact: true }).press("Enter");
  await page.keyboard.type("Draußen");
  await page.keyboard.press("Enter");
  await expect.poll(async () => (await item("Draußen"))?.kind).toBe("frame");

  await page.getByRole("button", { name: "Verbinden", exact: true }).press("Enter");
  const dialog = page.getByRole("dialog", { name: "Zwei Elemente verbinden" });
  await dialog.getByLabel("Von").selectOption({ label: "Draußen" });
  await dialog.getByLabel("Zu").selectOption({ label: "Eis für alle" });
  await dialog.getByRole("button", { name: "Verbinden" }).press("Enter");
  await expect(page.locator(".react-flow__edge")).toHaveCount(2);
  await expect(page.locator(".react-flow__edge:focus")).toHaveCount(1); // the new one

  await slide.focus();
  await page.keyboard.press("Delete");
  await expect(slide).toHaveCount(0);
  await expect(page.locator(".react-flow__edge")).toHaveCount(1);
  await page.getByRole("button", { name: "Rückgängig" }).click();
  await expect(slide).toBeVisible();
  await expect(page.locator(".react-flow__edge")).toHaveCount(2);
  await shot(page, "3-tastatur");
});

test("a reader looks at it and changes nothing", async () => {
  const page = await openLive(clara, url);
  await expect(note(page, "Wasserrutsche")).toBeVisible();
  await expect(page.getByRole("button", { name: "Notiz", exact: true })).toHaveCount(0);
  await note(page, "Wasserrutsche").dblclick();
  await expect(page.getByRole("textbox", { name: "Text der Notiz" })).toHaveCount(0);
  await expect(page.getByRole("toolbar", { name: "Auswahl" })).toHaveText(/von anna/i);
  await shot(page, "4-leserin");
});

test("two people on one note: whoever is later sees both versions and chooses", async () => {
  const [hers, his] = [await openLive(anna, url), await openLive(ben, url)];
  await note(hers, "Eis für alle").dblclick();
  const words = hers.getByRole("textbox", { name: "Text der Notiz" });
  await words.fill("Eis nur für Kinder");
  await note(his, "Eis für alle").dblclick();
  await his.getByRole("textbox", { name: "Text der Notiz" }).fill("Eis und Kuchen für alle");
  await his.keyboard.press("Escape");
  await expect.poll(() => item("Eis und Kuchen für alle")).toBeTruthy();
  // What Ben wrote does not take Anna's words from under her hands.
  await expect(words).toHaveValue("Eis nur für Kinder");
  await words.press("Escape");
  const dialog = hers.getByRole("dialog", { name: "Jemand hat denselben Text geändert" });
  await expect(dialog).toContainText("Eis nur für Kinder");
  await expect(dialog).toContainText("Eis und Kuchen für alle");
  await shot(hers, "5-konflikt");
  await dialog.getByRole("button", { name: "Beides behalten" }).click();
  await expect(note(his, /Eis und Kuchen für alle\s+Eis nur für Kinder/)).toBeVisible();
});

test("an AI member suggests notes; one is taken, one declined", async () => {
  const { connection } = await aiBasics(anna);
  const agent = await levelAgent(anna, "Ida", connection, 2);
  await member(anna, space.id, { type: "agent", id: agent.id }, "editor");
  const dm = await call(anna, "POST", "/api/dms", { agent_id: agent.id });
  const { id: near } = (await items()).find((i) => i.text === "Wasserrutsche");
  const notes = [
    { text: "Handtücher", connect_to: near },
    { text: "Feuerwerk", color: "pink" },
  ];
  await scriptStub(anna.request, {
    replies: [
      { tool_calls: [{ name: "read_board", arguments: { board_id: board.id } }] },
      { tool_calls: [{ name: "suggest_board_notes", arguments: { board_id: board.id, notes } }] },
      { content: "Zwei Ideen liegen auf dem Whiteboard." },
    ],
  });
  const page = await openLive(anna, url);
  const chat = await openLive(anna, `/c/${dm.id}`);
  await send(chat, /^Nachricht an [^#]/, "Was fehlt uns noch?");
  await finishedRun(anna, agent.id);
  await scriptStub(anna.request);

  await page.getByRole("button", { name: "Alles zeigen" }).click();
  const [towels, fire] = [note(page, "Handtücher"), note(page, "Feuerwerk")];
  await expect(towels).toContainText("Vorschlag von Ida");
  await shot(page, "6-vorschlaege");
  await towels.getByRole("button", { name: "Übernehmen" }).click();
  await expect(towels).not.toContainText("Vorschlag von Ida");
  await fire.getByRole("button", { name: "Ablehnen" }).click();
  await expect(fire).toHaveCount(0);
  await expect.poll(async () => (await items()).filter((i) => i.suggested)).toEqual([]);
});

test("a phone and the dark theme show the whole board", async () => {
  const page = await openLive(anna, url);
  await page.emulateMedia({ colorScheme: "dark" });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.reload();
  await expect(note(page, "Wasserrutsche")).toBeInViewport();
  await note(page, "Wasserrutsche").click();
  await expect(page.getByRole("button", { name: "Notiz", exact: true })).toBeInViewport();
  const sideways = () => page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
  expect(await sideways()).toBeLessThanOrEqual(0);
  await shot(page, "7-telefon");
});

test("a full board opens and moves", async () => {
  const full = await call(anna, "POST", `/api/spaces/${space.id}/boards`, { title: "Voll" });
  for (let from = 0; from < 1000; from += 200) {
    const create = Array.from({ length: 200 }, (_, i) => from + i).map((n) => ({
      id: crypto.randomUUID(),
      kind: "note",
      text: `Idee ${n}`,
      x: (n % 40) * 220,
      y: Math.floor(n / 40) * 220,
    }));
    await call(anna, "POST", `/api/boards/${full.id}/changes`, { create });
  }
  const page = await anna.newPage();
  const began = Date.now();
  await page.goto(url.replace(board.id, full.id));
  await expect(page.locator(".react-flow__node")).toHaveCount(1000);
  const opened = Date.now() - began;
  const one = note(page, /^Idee 500$/);
  const at = await one.boundingBox();
  await page.mouse.move(at.x + at.width / 2, at.y + at.height / 2);
  await page.mouse.down();
  const started = Date.now();
  await page.mouse.move(at.x + 100, at.y + 100, { steps: 20 });
  const moved = Date.now() - started;
  await page.mouse.up();
  test.info().annotations.push({ type: "ms", description: `open ${opened}, 20 steps ${moved}` });
  if (SHOTS) console.log(`1,000 notes: open ${opened} ms, 20 steps of a drag ${moved} ms`);
  await shot(page, "8-voll");
  expect(opened).toBeLessThan(10_000);
  expect(moved).toBeLessThan(4_000);
});
