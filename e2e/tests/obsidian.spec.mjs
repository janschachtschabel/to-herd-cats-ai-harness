// A vault and a space in step (spec 2026-12-25-obsidian): the plugin as it is built and
// delivered, against the real app. What Anna writes in Obsidian is a page of the app,
// what the app changes lies in her vault, a change on both sides loses nothing, and a
// second vault gets the same.
import { expect, test } from "@playwright/test";
import { OWNER, call, signIn } from "./helpers.mjs";
import { Vault, obsidianSwitch } from "./obsidian-helpers.mjs";

test.describe.configure({ mode: "serial" });

const PLAN = `---
stand: offen
tags: [projekt/kranich]
---
# Ziel

Siehe [[Ideen|die Ideen]] und ![[skizze.png|120]].

> [!tip] Merke
> Erst messen.
`;
const PNG = Buffer.from(
  "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==",
  "base64",
);

let anna;
let space;
let laptop;
let phone;
let address;

const tree = async () => (await call(anna, "GET", `/api/spaces/${space.id}/pages/tree`)).items;
const page = async (title) =>
  call(anna, "GET", `/api/pages/${(await tree()).find((p) => p.title === title).id}`);

async function key(name) {
  const made = await call(anna, "POST", "/api/obsidian/connections", { space_id: space.id, name });
  return made.secret;
}

test.beforeAll(async ({ browser }, info) => {
  address = info.project.use.baseURL;
  anna = await browser.newContext();
  await signIn(anna, OWNER);
  await obsidianSwitch(anna, true);
  space = await call(anna, "POST", "/api/spaces", { name: "Vault Nord", kind: "team" });
});

test.afterAll(async () => {
  laptop?.close();
  phone?.close();
  if (anna) await obsidianSwitch(anna, false);
  await anna?.close();
});

test("the app hands out the plugin it was built with", async () => {
  const answer = await anna.request.get("/api/obsidian/plugin");
  expect(answer.status()).toBe(200);
  expect((await answer.body()).subarray(0, 2).toString()).toBe("PK");
});

test("a folder of the vault becomes pages, with files and properties", async () => {
  laptop = new Vault();
  const { vault } = laptop.app;
  await vault.createFolder("Vault Nord/Projekt/Bilder");
  await laptop.write("Vault Nord/Projekt/Plan.md", PLAN);
  await laptop.write("Vault Nord/Projekt/Ideen.md", "Viele.");
  await vault.createBinary("Vault Nord/Projekt/Bilder/skizze.png", new Uint8Array(PNG).buffer);
  await laptop.write("Privat.md", "bleibt hier");
  await laptop.connect(address, await key("Laptop"), "");
  const titles = (await tree()).map((p) => p.title);
  expect(titles).toEqual(expect.arrayContaining(["Projekt", "Plan", "Ideen"]));
  expect(titles).not.toContain("Privat");
  const plan = await page("Plan");
  expect(plan.content_md).toContain("> [!tip] Merke");
  expect(plan.properties).toContain("stand: offen");
  expect(await laptop.text("Vault Nord/Projekt/Plan.md")).toBe(PLAN);
  const again = await laptop.sync();
  expect(again).toMatchObject({ uploaded: 0, downloaded: 0, conflicts: [], refused: [] });
});

test("the page shows what Obsidian shows", async () => {
  const plan = await page("Plan");
  const tab = await anna.newPage();
  await tab.goto(`/spaces/${space.id}/p/${plan.path}#ziel`);
  const box = tab.locator(".wiki-prose .callout");
  await expect(box).toContainText("Merke");
  await expect(box).toHaveCSS("border-left-width", "3px");
  await expect(box.locator(".callout-title")).toHaveCSS("margin-top", "0px");
  await expect(tab.locator("#ziel")).toBeInViewport();
  // Only the page's own column scrolled there, never the frame around it.
  expect(await tab.evaluate(() => document.documentElement.scrollTop)).toBe(0);
  await expect(tab.getByRole("group", { name: "Eigenschaften" })).toContainText("offen");
  await expect(tab.locator(".wiki-prose img")).toHaveAttribute("width", "120");
  if (process.env.HERD_E2E_SHOTS)
    await tab.screenshot({ path: `${process.env.HERD_E2E_SHOTS}/page.png` });
  await tab.getByRole("link", { name: "die Ideen" }).click();
  await expect(tab.getByRole("heading", { name: "Ideen", level: 2 })).toBeVisible();
  await tab.close();
});

test("the key made in the dialog connects a vault", async () => {
  const tab = await anna.newPage();
  await tab.setViewportSize({ width: 390, height: 844 });
  await tab.goto(`/spaces/${space.id}`);
  await tab.getByRole("button", { name: "Aktionen für diesen Bereich" }).click();
  await tab.getByRole("menuitem", { name: "Mit Obsidian verbinden …" }).click();
  const dialog = tab.getByRole("dialog", { name: "Mit Obsidian verbinden" });
  await dialog.getByLabel("Name der Verbindung").fill("Tablet");
  if (process.env.HERD_E2E_SHOTS)
    await tab.screenshot({ path: `${process.env.HERD_E2E_SHOTS}/dialog.png` });
  await dialog.getByRole("button", { name: "Schlüssel anlegen" }).click();
  const typed = await dialog.getByLabel("Schlüssel", { exact: true }).inputValue();
  const tablet = new Vault();
  try {
    await tablet.connect(await dialog.getByLabel("Adresse der App").inputValue(), typed, "");
    expect(tablet.paths()).toContain("Vault Nord/Projekt/Plan.md");
  } finally {
    tablet.close();
  }
  await dialog.getByRole("button", { name: "Fertig" }).click();
  await dialog.getByRole("button", { name: "„Tablet“ beenden" }).click();
  const asked = tab.getByRole("alertdialog", { name: "Verbindung beenden?" });
  await asked.getByRole("button", { name: "Beenden" }).click();
  await expect(dialog.getByRole("article", { name: "Tablet" })).toContainText("beendet");
  expect(await tab.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  await tab.close();
});

test("a second vault gets the same notes, files and properties", async () => {
  phone = new Vault();
  await phone.connect(address, await key("Telefon"), "Arbeit/Nord");
  const mine = laptop.paths().filter((path) => path.startsWith("Vault Nord/"));
  expect(phone.paths()).toEqual(mine.map((p) => p.replace("Vault Nord", "Arbeit/Nord")).sort());
  // The tags are the page's tags in the app, which writes them first; all else as typed.
  expect(await phone.text("Arbeit/Nord/Projekt/Plan.md")).toBe(
    PLAN.replace("stand: offen\ntags: [projekt/kranich]", "tags:\n  - projekt/kranich\nstand: offen"),
  );
});

test("an edit in the app arrives, a move here moves the page", async () => {
  const ideas = await page("Ideen");
  await call(anna, "PATCH", `/api/pages/${ideas.id}`, {
    content_md: "Aus der App.",
    version: ideas.version,
  });
  await laptop.sync();
  expect(await laptop.text("Vault Nord/Projekt/Ideen.md")).toBe("Aus der App.");
  const { vault, fileManager } = laptop.app;
  await fileManager.renameFile(vault.getFolderByPath("Vault Nord/Projekt"), "Vault Nord/Kranich");
  await laptop.sync();
  expect((await page("Ideen")).id).toBe(ideas.id);
  await phone.sync();
  expect(await phone.text("Arbeit/Nord/Kranich/Ideen.md")).toBe("Aus der App.");
  expect(phone.app.vault.getFolderByPath("Arbeit/Nord/Projekt")).toBeNull();
});

test("changed in two vaults, both texts remain", async () => {
  await laptop.write("Vault Nord/Kranich/Ideen.md", "vom Laptop");
  await phone.write("Arbeit/Nord/Kranich/Ideen.md", "vom Telefon");
  await laptop.sync();
  const report = await phone.sync();
  expect(report.conflicts).toHaveLength(1);
  expect(await phone.text("Arbeit/Nord/Kranich/Ideen.md")).toBe("vom Laptop");
  expect(await phone.text(`Arbeit/Nord/${report.conflicts[0]}`)).toBe("vom Telefon");
  expect((await page("Ideen")).content_md).toBe("vom Laptop");
});

test("deleted here, it lies in the app's trash and goes from the other vault", async () => {
  const { vault, fileManager } = laptop.app;
  await fileManager.trashFile(vault.getFileByPath("Vault Nord/Kranich/Ideen.md"));
  await laptop.sync();
  expect((await tree()).map((p) => p.title)).not.toContain("Ideen");
  await phone.sync();
  expect(phone.app.vault.trashed).toContain("Arbeit/Nord/Kranich/Ideen.md");
});

test("an ended key ends the sync and deletes nothing", async () => {
  const before = phone.paths();
  const { items } = await call(anna, "GET", "/api/obsidian/connections");
  await call(anna, "DELETE", `/api/obsidian/connections/${items.find((c) => c.name === "Telefon").id}`);
  await expect(phone.sync()).rejects.toThrow("obsidian.key_invalid");
  expect(phone.paths()).toEqual(before);
});
