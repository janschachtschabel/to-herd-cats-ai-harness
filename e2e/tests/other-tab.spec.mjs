import { expect, test } from "@playwright/test";
import { MEMBER, OWNER, call, signIn, teamSpace } from "./helpers.mjs";
import { openLive } from "./messaging-helpers.mjs";

// Two tabs of one browser share its session: what one person left unsaved in the first is
// never stored in the name of whoever signs in in the second.
let owner;
let space;

test.beforeAll(async ({ browser }) => {
  owner = await browser.newContext();
  await signIn(owner, OWNER);
  space = await teamSpace(owner, "Zwei Tabs");
});

test.afterAll(() => owner?.close());

test.describe.configure({ timeout: 60_000 });

test("signing out and in as somebody else in one tab reaches the other", async ({ browser }) => {
  const board = await call(owner, "POST", `/api/spaces/${space.id}/boards`, { title: "Tabs" });
  const id = crypto.randomUUID();
  await call(owner, "POST", `/api/boards/${board.id}/changes`, {
    create: [{ id, kind: "note", text: "Eins", x: 0, y: 0 }],
  });
  const shared = await browser.newContext();
  const ben = await signIn(shared, MEMBER);
  const form = await openLive(shared, `/spaces/${space.id}/board`);
  await form.getByRole("button", { name: "Neues Ticket" }).first().click();
  await form.getByRole("textbox", { name: "Titel" }).fill("Bens Entwurf");
  const first = await openLive(shared, `/spaces/${space.id}/whiteboards/${board.id}`);
  await first.locator(`.react-flow__node[data-id="${id}"]`).focus();
  await first.keyboard.press("Enter");
  await first.keyboard.type("Bens Worte");
  const writes = [];
  for (const page of [form, first]) {
    page.on("request", (r) => r.method() !== "GET" && writes.push(`${r.method()} ${r.url()}`));
  }

  const second = await openLive(shared, "/spaces");
  await second
    .getByRole("button", { name: /Konto|Profil|Menü/ })
    .last()
    .click();
  await second.getByRole("menuitem", { name: "Abmelden" }).click();
  for (const page of [second, form, first]) {
    await expect(page.getByLabel("E-Mail-Adresse")).toBeVisible();
  }

  await second.getByLabel("E-Mail-Adresse").fill(OWNER.email);
  await second.getByLabel("Passwort").fill(OWNER.password);
  await second.getByRole("button", { name: "Anmelden", exact: true }).click();
  // The other two are the next person's now, each where it was, with nothing of Ben's.
  await expect(form).toHaveURL(/\/board/);
  await expect(first).toHaveURL(new RegExp(board.id));
  await expect(first.locator(`.react-flow__node[data-id="${id}"]`)).toBeVisible();
  await expect(form.getByRole("textbox", { name: "Titel" })).toHaveCount(0);
  await first.reload();
  await expect(first.locator(`.react-flow__node[data-id="${id}"]`)).toBeVisible();
  const { items } = await call(owner, "GET", `/api/boards/${board.id}/items?live=true`);
  const eins = items.find((item) => item.id === id);
  // What Ben wrote is stored as his, or not at all.
  if (eins.text !== "Eins") expect(eins.author.id).toBe(ben.id);
  // Each tab may offer the browser's time zone to her who has none: that is her own.
  expect(writes.filter((w) => !/touch|activity|read|PATCH .*\/auth\/me$/.test(w))).toEqual([]);
  await shared.close();
});
