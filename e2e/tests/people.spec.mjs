// Profiles and one's own space in a real browser: Anna presents herself (position,
// introduction, a picture her browser cuts to a small JPEG), Ben finds her in the team
// and starts a message from her profile; he puts files down in his own space, where
// Clara, a member like him, finds nothing.
import { readFileSync } from "node:fs";
import { expect, test } from "@playwright/test";
import { MEMBER, OWNER, call, signIn } from "./helpers.mjs";
import { CLARA, closePages, person } from "./messaging-helpers.mjs";

test.describe.configure({ mode: "serial" });

/** Any picture the browser can read; a wide one, so the middle is cut out. */
const PICTURE = {
  name: "ich.webp",
  mimeType: "image/webp",
  buffer: readFileSync(new URL("../../docs/images/tour/de/29-profile.webp", import.meta.url)),
};
const text = (name) => ({ name, mimeType: "text/plain", buffer: Buffer.from("Ein Zettel.\n") });

let anna;
let ben;
let clara;
let annaId;

test.beforeAll(async ({ browser }) => {
  anna = await browser.newContext();
  await signIn(anna, OWNER);
  await person(anna, MEMBER);
  await person(anna, CLARA);
  [ben, clara] = [await browser.newContext(), await browser.newContext()];
  await signIn(ben, MEMBER);
  await signIn(clara, CLARA);
  annaId = (await call(anna, "GET", "/api/auth/me")).user.id;
});

test.afterEach(() => closePages(anna, ben, clara));
test.afterAll(() => Promise.all([anna, ben, clara].map((context) => context?.close())));

test("a person presents herself; a colleague finds her and writes to her", async () => {
  const page = await anna.newPage();
  await page.goto("/profile");
  const own = page.getByRole("region", { name: "Dein Profil" });
  await own.getByRole("button", { name: "Profil bearbeiten" }).click();
  await page.getByLabel("Position").fill("Redaktion Kranichpost");
  await page.getByLabel("Vorstellung").fill("Ich betreue die Texte.\nFrag mich einfach.");
  await page.getByRole("button", { name: "Speichern" }).click();
  await expect(page.getByRole("dialog")).toBeHidden();
  await expect(own.getByText("Redaktion Kranichpost")).toBeVisible();
  await own.locator("input[type=file]").setInputFiles(PICTURE);
  await expect(own.getByRole("button", { name: "Bild entfernen" })).toBeVisible();

  const his = await ben.newPage();
  await his.goto("/spaces");
  await his.getByRole("link", { name: "Personen", exact: true }).click();
  await his.getByLabel("Nach Name oder Position suchen").fill("kranichpost");
  const cards = his.getByRole("main").getByRole("listitem");
  await expect(cards).toHaveCount(1);
  await cards.getByRole("link").click();
  await expect(his).toHaveURL(new RegExp(`/team/${annaId}$`));
  await expect(his.getByText("Frag mich einfach.")).toBeVisible();
  const picture = his.getByRole("main").locator("img");
  await expect(picture).toBeVisible();
  expect(await picture.evaluate((img) => [img.naturalWidth, img.naturalHeight])).toEqual([
    256, 256,
  ]);
  await his.getByRole("button", { name: "Nachricht schreiben" }).click();
  await expect(his).toHaveURL(/\/c\//);
});

test("his own space keeps his files, and only he finds them", async () => {
  const page = await ben.newPage();
  await page.goto("/spaces");
  const spaces = await call(ben, "GET", "/api/spaces?limit=100");
  const own = spaces.items.find((space) => space.kind === "personal");
  await page.locator(`aside a[href="/spaces/${own.id}"], nav a[href="/spaces/${own.id}"]`).click();
  await expect(page.getByText(/Dein eigener Platz für Notizen/)).toBeVisible();
  await page.getByRole("main").getByRole("link", { name: "Dateien", exact: true }).click();
  await page
    .getByRole("main")
    .locator("input[type=file]")
    .setInputFiles([text("zettel-eins.txt"), text("zettel-zwei.txt")]);
  await expect(page.getByText("2 Dateien liegen jetzt auf der Seite „Ablage“.")).toBeVisible();
  await expect(page.getByRole("link", { name: "zettel-eins.txt" })).toBeVisible();
  await page.getByLabel("Dateien nach Namen suchen").fill("zwei");
  await expect(page.getByRole("link", { name: "zettel-eins.txt" })).toBeHidden();
  await page.getByRole("main").getByRole("link", { name: "Ablage", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Ablage" }).first()).toBeVisible();

  const files = await clara.request.get(`/api/spaces/${own.id}/files`);
  expect(files.status()).toBe(404);
  const hits = await call(clara, "GET", "/api/search?q=zettel-eins");
  expect(hits.items).toEqual([]);
});
