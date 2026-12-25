// Files turned into Markdown in a real browser (plan M5 rest Task 7, acceptance (a)):
// Anna uploads a CSV table and an HTML note to a page; each starts queued, the worker
// (role all) converts it within a round, the preview shows the table and the note's
// text (nothing of its script or style runs or shows), and „Als Seite anlegen“ makes
// a draft from the table. Clara, who only reads the space, sees the preview but
// neither „Neu umwandeln“ on a failed file nor the space as a target; the search finds
// a word of a converted text file for Anna and nothing for Ben, who is no member.
// Every page is watched: no console error and no failed request but the expected.
import { expect, test } from "@playwright/test";
import {
  MEMBER,
  OWNER,
  attachmentRow,
  call,
  pageUrl,
  publishedPage,
  signIn,
  uploadFixture,
} from "./helpers.mjs";
import { CLARA, closePages, person } from "./messaging-helpers.mjs";
import { member } from "./agents-helpers.mjs";
import { watch } from "../setup/setup-helpers.mjs";

test.describe.configure({ mode: "serial" });

const SPACE = "Dateien Nord";
const WORD = "Silberreiherkiste";
const DONE = "Text ist lesbar und durchsuchbar";

let anna;
let ben;
let clara;
let space;
let report;
const found = [];

test.beforeAll(async ({ browser }) => {
  anna = await browser.newContext();
  await signIn(anna, OWNER);
  const people = { ben: await person(anna, MEMBER), clara: await person(anna, CLARA) };
  space = await call(anna, "POST", "/api/spaces", { name: SPACE, kind: "team" });
  await member(anna, space.id, { type: "user", id: people.clara.id }, "viewer");
  report = await publishedPage(anna, space.id, "Quartalsbericht", "Die Zahlen des Jahres.");
  ben = await browser.newContext();
  await signIn(ben, MEMBER);
  clara = await browser.newContext();
  await signIn(clara, CLARA);
});

/** A page of `context`, watched for console errors and failed requests, once its live
 * stream is open (the app has started: its keyboard shortcuts listen). */
async function opened(context, path) {
  const page = await context.newPage();
  const notes = watch(page, []);
  page.on("close", () => found.push(...notes));
  const stream = page.waitForResponse(
    (r) => new URL(r.url()).pathname === "/api/stream" && r.status() === 200,
  );
  await page.goto(path);
  await stream;
  return page;
}

test.afterEach(async () => {
  await closePages(anna, ben, clara);
  expect(found.splice(0)).toEqual([]);
});

test.afterAll(async () => {
  for (const context of [clara, ben, anna]) await context?.close();
});

test("Anna uploads a table and a note; each is queued, then converted", async () => {
  const page = await opened(anna, pageUrl(space, report));
  for (const name of ["bericht.csv", "notiz.html", "leer.txt"]) {
    const made = await uploadFixture(page, name);
    expect(made.conversion?.state).toBe("queued");
  }
  await expect(attachmentRow(page, "bericht.csv")).toContainText(DONE);
  await expect(attachmentRow(page, "notiz.html")).toContainText(DONE);
  await expect(attachmentRow(page, "leer.txt")).toContainText("Umwandlung fehlgeschlagen");
});

test("the preview shows the table, and of the note its text without script or style", async () => {
  const page = await opened(anna, pageUrl(space, report));
  await page.getByRole("button", { name: "Vorschau von bericht.csv" }).click();
  const table = page.getByRole("dialog", { name: "Vorschau: bericht.csv" });
  await expect(table.getByRole("columnheader", { name: "Umsatz" })).toBeVisible();
  await expect(table.getByRole("cell", { name: "135500" })).toBeVisible();
  await table.getByRole("button", { name: "Schließen" }).first().click();

  const titleBefore = await page.title();
  await page.getByRole("button", { name: "Vorschau von notiz.html" }).click();
  const note = page.getByRole("dialog", { name: "Vorschau: notiz.html" });
  await expect(note.getByRole("heading", { name: "Besprechungsnotiz" })).toBeVisible();
  await expect(note.getByText(/Wir treffen uns am/)).toBeVisible();
  await expect(note).not.toContainText("skriptlauf");
  await expect(note).not.toContainText("hotpink");
  await expect(note.locator("script, style")).toHaveCount(0);
  await expect(note.getByRole("link", { name: "Nicht klicken" })).toHaveCount(0);
  expect(await page.title()).toBe(titleBefore);
});

test("„Als Seite anlegen“ makes a draft of the table", async () => {
  const page = await opened(anna, pageUrl(space, report));
  await page.getByRole("button", { name: "Aus bericht.csv eine Seite anlegen" }).click();
  const dialog = page.getByRole("dialog", { name: "Als Seite anlegen" });
  await expect(dialog.getByRole("textbox", { name: "Titel" })).toHaveValue("bericht");
  await dialog.getByRole("button", { name: "Seite anlegen" }).click();
  await expect(dialog.getByText("Der Entwurf „bericht“ ist angelegt.")).toBeVisible();
  await dialog.getByRole("link", { name: "Seite öffnen" }).click();
  await expect(page.getByRole("cell", { name: "128250" })).toBeVisible();
  await expect(page.getByText("Entwurf", { exact: true }).first()).toBeVisible();
});

test("Clara, a reader, previews but neither converts again nor targets the space", async () => {
  const page = await opened(clara, pageUrl(space, report));
  await expect(attachmentRow(page, "leer.txt")).toContainText("Umwandlung fehlgeschlagen");
  await expect(page.getByRole("button", { name: /neu umwandeln$/ })).toHaveCount(0);
  await page.getByRole("button", { name: "Vorschau von bericht.csv" }).click();
  const preview = page.getByRole("dialog", { name: "Vorschau: bericht.csv" });
  await expect(preview.getByRole("cell", { name: "Q2" })).toBeVisible();
  await preview.getByRole("button", { name: "Schließen" }).first().click();
  // Only spaces where she makes pages are offered: her own, never this one (module
  // review M5 MA5-6: asserted outright, so a renamed control fails the test).
  const asPage = page.getByRole("button", { name: "Aus bericht.csv eine Seite anlegen" });
  await expect(asPage).toHaveCount(1);
  await asPage.click();
  const where = page
    .getByRole("dialog", { name: "Als Seite anlegen" })
    .getByRole("combobox", { name: "Bereich" });
  await expect(where).toBeVisible();
  await expect(where.getByRole("option", { name: SPACE })).toHaveCount(0);
});

test("the search finds a converted file's word for Anna and nothing for Ben", async () => {
  const page = await opened(anna, pageUrl(space, report));
  await uploadFixture(page, "lies.txt");
  await expect(attachmentRow(page, "lies.txt")).toContainText(DONE);
  await page.keyboard.press("Control+k");
  await page.getByRole("combobox", { name: "Suchbegriff" }).fill(WORD);
  const hit = page.getByRole("option").filter({ hasText: "lies.txt" });
  await expect(hit).toContainText("Quartalsbericht");
  await hit.click();
  await expect(page).toHaveURL(new RegExp(`/spaces/${space.id}/p/`));

  const hers = await call(anna, "GET", `/api/search?q=${WORD}&types=file`);
  expect(hers.items.map((item) => item.filename)).toEqual(["lies.txt"]);
  const his = await call(ben, "GET", `/api/search?q=${WORD}`);
  expect(his.items).toEqual([]);
  const other = await opened(ben, "/");
  await other.keyboard.press("Control+k");
  await other.getByRole("combobox", { name: "Suchbegriff" }).fill(WORD);
  await expect(other.getByRole("option").filter({ hasText: "lies.txt" })).toHaveCount(0);
});
