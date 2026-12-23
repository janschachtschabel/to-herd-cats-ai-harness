// Google Drive in a real browser (plan M11 task 22, acceptance (a), against the Drive stub
// of global-setup.mjs at public port + 11 until Jan's real OAuth client is there,
// question J1): Anna connects her Drive through its consent (the OAuth stub) and hangs
// a file of her own at a ticket; Ben, with no connection, sees only its title and
// „Bei Google öffnen“; once the space has a connection of its own, a file attached
// through it shows its details to Clara, who only reads the space; a Google document
// becomes a page and Anna's file an attachment of it (M5 rest task 9); and an agent
// asked about the ticket's files names them while the space admits AI, and nothing of
// them once its AI policy is `none`.
import { expect, test } from "@playwright/test";
import { MEMBER, OWNER, call, signIn } from "./helpers.mjs";
import { CLARA, closePages, openLive, person, send } from "./messaging-helpers.mjs";
import { aiBasics, scriptStub, stubLog } from "./ai-helpers.mjs";
import { chatRequests, finishedRun, member } from "./agents-helpers.mjs";
import { ticket } from "./tickets-helpers.mjs";
import {
  attachFromFolder,
  clearDrive,
  connectDrive,
  driveApp,
  driveFiles,
  integrations,
  linkRow,
} from "./drive-helpers.mjs";

test.describe.configure({ mode: "serial" });

/** A direct message's composer is named after its people (the agent). */
const DM_COMPOSER = /^Nachricht an [^#]/;
const NOTES = "Notizen Kranich.txt";
const OFFER = "Angebot Kranich";

let anna;
let ben;
let clara;
let app;
let space;
let made;
let hilda;
let dm;

test.beforeAll(async ({ browser }) => {
  // The consent's redirect goes through the OAuth stub's certificate.
  anna = await browser.newContext({ ignoreHTTPSErrors: true });
  await signIn(anna, OWNER);
  await integrations(anna, { drive_enabled: true });
  const people = { ben: await person(anna, MEMBER), clara: await person(anna, CLARA) };
  space = await call(anna, "POST", "/api/spaces", { name: "Drive Nord", kind: "team" });
  await member(anna, space.id, { type: "user", id: people.ben.id }, "editor");
  await member(anna, space.id, { type: "user", id: people.clara.id }, "viewer");
  made = await ticket(anna, space.id, "Angebot für Kranich vorbereiten");
  ben = await browser.newContext();
  await signIn(ben, MEMBER);
  clara = await browser.newContext();
  await signIn(clara, CLARA);
  app = await driveApp(anna);
  const { hilda: agent } = await aiBasics(anna);
  hilda = agent;
  await member(anna, space.id, { type: "agent", id: hilda.id }, "viewer");
  dm = await call(anna, "POST", "/api/dms", { agent_id: hilda.id });
});

test.afterEach(async () => closePages(anna, ben, clara));

test.afterAll(async () => {
  if (anna) {
    await scriptStub(anna.request);
    await clearDrive(anna, app);
    await integrations(anna, { drive_enabled: false });
  }
  for (const context of [clara, ben, anna]) await context?.close();
});

test("Anna connects her Drive and hangs a file of hers at the ticket", async () => {
  const page = await anna.newPage();
  await page.goto("/profile");
  await connectDrive(page, "Mit Google Drive verbinden");
  await page.goto("/profile");
  await expect(page.getByText("Verbunden", { exact: true })).toBeVisible();
  await page.goto(`/tickets/${made.number}`);
  await attachFromFolder(page, driveFiles(page), /^Meine Verbindung/, NOTES);
});

test("Ben, with no connection, sees only the title and „Bei Google öffnen“", async () => {
  const page = await ben.newPage();
  await page.goto(`/tickets/${made.number}`);
  const row = linkRow(driveFiles(page), NOTES);
  await expect(row.getByRole("link", { name: "Bei Google öffnen" })).toHaveAttribute(
    "href",
    /file-notizen/,
  );
  await row.getByRole("button", { name: "Details" }).click();
  await expect(
    row.getByText("Du hast keinen Zugang zu dieser Datei. Du siehst nur ihren Titel."),
  ).toBeVisible();
});

test("through the space's connection Clara, a reader of the space, sees the details", async () => {
  const page = await anna.newPage();
  await page.goto(`/spaces/${space.id}/settings`);
  await connectDrive(page, "Bereich mit Google Drive verbinden");
  await page.goto(`/tickets/${made.number}`);
  await attachFromFolder(page, driveFiles(page), /^Verbindung des Bereichs/, OFFER);

  const hers = await clara.newPage();
  await hers.goto(`/tickets/${made.number}`);
  const row = linkRow(driveFiles(hers), OFFER);
  await row.getByRole("button", { name: "Details" }).click();
  await expect(row.getByText("application/vnd.google-apps.document")).toBeVisible();
  // Her own file stays closed to her: no connection of hers opens it.
  const notes = linkRow(driveFiles(hers), NOTES);
  await notes.getByRole("button", { name: "Details" }).click();
  await expect(notes.getByText(/Du hast keinen Zugang/)).toBeVisible();
});

test("the Google document becomes a page", async () => {
  const page = await ben.newPage();
  await page.goto(`/tickets/${made.number}`);
  const row = linkRow(driveFiles(page), OFFER);
  await row.getByRole("button", { name: "Als Seite übernehmen" }).click();
  const dialog = page.getByRole("dialog", { name: "Als Seite übernehmen" });
  const where = dialog.getByRole("combobox", { name: "Bereich" });
  await where.selectOption(
    await where.getByRole("option", { name: "Drive Nord" }).getAttribute("value"),
  );
  await dialog.getByRole("button", { name: "Übernehmen" }).click();
  await expect(dialog.getByText(`Die Seite „${OFFER}“ ist angelegt.`)).toBeVisible();
  await dialog.getByRole("link", { name: "Seite öffnen" }).click();
  await expect(
    page.getByText("Leistungen, Termine und Preise für das Projekt Kranich."),
  ).toBeVisible();
});

test("Anna copies her file to the page as an attachment, which Ben downloads", async () => {
  const page = await anna.newPage();
  await page.goto(`/tickets/${made.number}`);
  const offer = linkRow(driveFiles(page), OFFER);
  await expect(offer.getByRole("button", { name: "Als Seite übernehmen" })).toBeVisible();
  // A Google document has no file to copy.
  await expect(offer.getByRole("button", { name: "Als Anhang kopieren" })).toHaveCount(0);
  await linkRow(driveFiles(page), NOTES)
    .getByRole("button", { name: "Als Anhang kopieren" })
    .click();
  const dialog = page.getByRole("dialog", { name: "Als Anhang kopieren" });
  await dialog
    .getByRole("combobox", { name: "Bereich" })
    .selectOption({ label: "Drive Nord" });
  await dialog.getByRole("combobox", { name: "Seite" }).selectOption({ label: OFFER });
  await dialog.getByRole("button", { name: "Kopieren" }).click();
  await expect(
    dialog.getByText(`„${NOTES}“ hängt jetzt an der Seite „${OFFER}“.`),
  ).toBeVisible();

  // Ben has no connection; as an author he reads the draft and its files.
  const tree = await call(ben, "GET", `/api/spaces/${space.id}/pages/tree`);
  const target = tree.items.find((node) => node.title === OFFER);
  const files = await call(ben, "GET", `/api/pages/${target.id}/attachments`);
  expect(files.items.map((file) => file.filename)).toEqual([NOTES]);
  const got = await ben.request.get(`/api/attachments/${files.items[0].id}`);
  expect(await got.text()).toContain("Kick-off am Mittwoch");
  await dialog.getByRole("link", { name: "Seite öffnen" }).click();
  await expect(page.getByText(NOTES, { exact: true })).toBeVisible();
});

/** Asks Hilda in Anna's DM for the ticket's Drive files (the stub scripts the call). */
async function askForFiles(answer) {
  await scriptStub(anna.request, {
    replies: [
      { tool_calls: [{ name: "list_drive_links", arguments: { ticket: made.key } }] },
      { content: answer },
    ],
  });
  const page = await openLive(anna, `/c/${dm.id}`);
  const before = (await call(anna, "GET", `/api/runs?agent_id=${hilda.id}&limit=1`)).items[0];
  await send(page, DM_COMPOSER, `Welche Drive-Dateien hängen an ${made.key}?`);
  await expect(
    page.getByRole("article", { name: "Nachricht von Hilda" }).filter({ hasText: answer }),
  ).toBeVisible({ timeout: 60_000 });
  await finishedRun(anna, hilda.id, before?.id ?? null);
  const asked = chatRequests(JSON.parse(await stubLog(anna.request)));
  expect(asked).toHaveLength(2);
  return { page, given: JSON.stringify(asked[1].body.messages.at(-1)) };
}

test("an agent names the files while the space admits AI, and nothing once it is `none`", async () => {
  const open = await askForFiles("Ich habe nachgesehen.");
  expect(open.given).toContain(NOTES);
  expect(open.given).toContain(OFFER);

  const stored = await call(anna, "GET", `/api/spaces/${space.id}`);
  await call(anna, "PATCH", `/api/spaces/${space.id}`, {
    ai_policy: "none",
    version: stored.version,
  });
  const closed = await askForFiles("Dazu finde ich nichts.");
  expect(closed.given).toContain("No Drive links found");
  const everything = await stubLog(anna.request);
  for (const title of [NOTES, OFFER]) {
    expect(everything).not.toContain(title);
    await expect(
      closed.page.getByRole("article", { name: "Nachricht von Hilda" }).filter({ hasText: title }),
    ).toHaveCount(0);
  }
});
