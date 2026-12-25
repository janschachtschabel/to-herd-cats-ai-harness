// The search by words and by meaning in a real browser (plan M5 rest Task 13): Anna asks
// in other words than the page and the file that answer her. Without a model the same
// palette finds by words alone, and says nothing of it; once the model is there, the
// worker builds the index by itself, and the question finds both. Ben, no member of the
// space, finds neither, by words or by meaning. Taken away again, everything still finds
// by words. The model is a stand-in that takes a few words for the same
// (`backend/tests/support/e2e_embedder.py`): how well the real one does is measured in the
// workflow „Models“. Every page is watched: no console error, no failed request.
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
import { closePages, person } from "./messaging-helpers.mjs";
import { restartApp } from "./agents-helpers.mjs";
import { indexReady, modelPresent, searchPalette } from "./search-helpers.mjs";
import { watch } from "../setup/setup-helpers.mjs";

test.describe.configure({ mode: "serial" });

const QUESTION = "Was tun bei Fieber und Husten?";
const SPACE = "Personal Nord";
const TITLE = "Krankmeldung";
const FILE = "merkblatt.txt";
const TEXT = "Wer arbeitsunfähig ist, meldet sich bis neun Uhr bei der Teamleitung.";

let anna;
let ben;
let space;
let sheet;
const found = [];

test.beforeAll(async ({ browser }) => {
  anna = await browser.newContext();
  await signIn(anna, OWNER);
  await person(anna, MEMBER);
  space = await call(anna, "POST", "/api/spaces", { name: SPACE, kind: "team" });
  sheet = await publishedPage(anna, space.id, TITLE, TEXT);
  ben = await browser.newContext();
  await signIn(ben, MEMBER);
});

/** A page of `context`, watched, once its live stream is open (the app has started). */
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

// In her space alone: other files of the suite publish the documents as pages, and
// `docs/demo/m5.md` names both the file and its words.
const inSpace = (options) =>
  options.filter({ has: options.page().getByText(SPACE, { exact: true }) });
const ofPage = (options) =>
  inSpace(options).filter({ hasText: TITLE }).filter({ hasNotText: FILE });
const ofFile = (options) => inSpace(options).filter({ hasText: FILE });

test.afterEach(async () => {
  await closePages(anna, ben);
  expect(found.splice(0)).toEqual([]);
});

test.afterAll(async () => {
  // The other files search as without a model again.
  await modelPresent(anna.request, false);
  await restartApp(anna.request);
  for (const context of [ben, anna]) await context?.close();
});

test("without a model the palette finds by words, and the question finds nothing", async () => {
  const page = await opened(anna, pageUrl(space, sheet));
  await uploadFixture(page, FILE);
  await expect(attachmentRow(page, FILE)).toContainText("Text ist lesbar und durchsuchbar");

  const words = await searchPalette(page, "Teamleitung");
  await expect(ofPage(words)).toHaveCount(1);
  await page.keyboard.press("Escape");
  const inFile = await searchPalette(page, "Attest");
  await expect(ofFile(inFile)).toHaveCount(1);
  await page.keyboard.press("Escape");

  const asked = await searchPalette(page, QUESTION);
  await expect(ofPage(asked)).toHaveCount(0);
  await expect(ofFile(asked)).toHaveCount(0);

  const admin = await opened(anna, "/admin/ai/index");
  await expect(admin.getByText(/^Noch kein Index\./)).toBeVisible();
});

test("with a model the index builds itself, and the question finds the page and the file", async () => {
  await modelPresent(anna.request, true);
  await indexReady(anna);
  const page = await opened(anna, "/");
  const asked = await searchPalette(page, QUESTION);
  await expect(ofPage(asked)).toHaveCount(1);
  await expect(ofFile(asked)).toHaveCount(1);
  await ofFile(asked).click();
  await expect(page).toHaveURL(new RegExp(`/spaces/${space.id}/p/`));
  await expect(page.getByRole("heading", { name: TITLE })).toBeVisible();

  // Words still find, and a phrase in quotes is asked by words alone.
  const words = await searchPalette(page, "Teamleitung");
  await expect(ofPage(words)).toHaveCount(1);
  await page.keyboard.press("Escape");
  const quoted = await searchPalette(page, `"${QUESTION}"`);
  await expect(ofPage(quoted)).toHaveCount(0);
  await page.keyboard.press("Escape");

  const admin = await opened(anna, "/admin/ai/index");
  await expect(
    admin.getByText("Die Suche nutzt den semantischen Index neben dem Volltext."),
  ).toBeVisible();
});

test("Ben, who is no member, finds neither by meaning nor by words", async () => {
  const page = await opened(ben, "/");
  for (const text of [QUESTION, "Teamleitung", "Attest"]) {
    const options = await searchPalette(page, text);
    await expect(ofPage(options)).toHaveCount(0);
    await expect(ofFile(options)).toHaveCount(0);
    await page.keyboard.press("Escape");
  }
});
