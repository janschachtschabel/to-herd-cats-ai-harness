// The AI chat for everyone in a real browser (design 2026-12-25-ki-chat), with the OpenAI
// stub as the only provider: the admin switches it on and says what it may do; a person
// without an agent of her own hands it a file and gets an answer; it asks an AI member for
// her; a branch of the wiki locked for AI stays out of its reach; the page stays usable on
// a phone. The app runs in role all, so its worker runs the chat.
import { expect, test } from "@playwright/test";
import { fileURLToPath } from "node:url";
import { OWNER, call, pageUrl, publishedPage, signIn } from "./helpers.mjs";
import { closePages, composer, person, send } from "./messaging-helpers.mjs";
import { aiBasics, scriptStub, stubLog } from "./ai-helpers.mjs";

test.describe.configure({ mode: "serial" });

const PAULA = { email: "paula@e2e.example", password: "e2e-password-654", name: "Paula" };
const COMPOSER = "Nachricht an den KI-Chat";
const NOTE = fileURLToPath(new URL("../fixtures/files/merkblatt.txt", import.meta.url));
let owner;
let paula;
let hilda;

/** Pictures for a look by eye: `HERD_E2E_SHOTS=<directory>`. */
const shot = async (page, name) => {
  const directory = process.env.HERD_E2E_SHOTS;
  if (directory) await page.screenshot({ path: `${directory}/${name}.png` });
};
const OPEN = /\/chat\/[0-9a-f-]{36}$/;
const answer = (page, text) =>
  page.getByRole("article", { name: "Nachricht von KI-Chat" }).filter({ hasText: text });

test.beforeAll(async ({ browser }) => {
  owner = await browser.newContext();
  paula = await browser.newContext();
  await signIn(owner, OWNER);
  await person(owner, PAULA);
  ({ hilda } = await aiBasics(owner));
  await signIn(paula, PAULA);
});
test.beforeEach(async () => scriptStub(owner.request));
test.afterEach(async () => closePages(owner, paula));
test.afterAll(async () => {
  // Off again: the other files' sidebars and searches stay as they were.
  const now = await call(owner, "GET", "/api/admin/assistant");
  if (now.enabled) {
    await call(owner, "PUT", "/api/admin/assistant", {
      enabled: false,
      name: now.name,
      instructions: now.instructions,
      areas: {},
      version: now.version,
    });
  }
  await owner?.close();
  await paula?.close();
});

test("the chat is there from the start for everyone with AI, as no colleague; an admin switches it off", async () => {
  const before = await paula.newPage();
  await before.goto("/spaces");
  const nav = before.getByRole("navigation", { name: "Hauptnavigation" });
  const link = nav.getByRole("link", { name: "KI-Chat" });
  await expect(link).toBeVisible();

  const admin = await owner.newPage();
  await admin.goto("/admin/assistant");
  const on = admin.getByRole("checkbox", { name: "KI-Chat einschalten" });
  const save = async () => {
    await admin.getByRole("button", { name: "Speichern" }).click();
    await expect(admin.getByRole("status").filter({ hasText: "Gespeichert" })).toBeVisible();
  };
  await expect(on).toBeChecked();
  await on.uncheck();
  await save();
  await before.reload();
  await expect(nav.getByRole("link").first()).toBeVisible();
  await expect(link).toHaveCount(0);
  await admin.reload();
  await on.check();
  await admin.getByLabel("E-Mail", { exact: true }).selectOption({ label: "Aus" });
  await shot(admin, "admin");
  await save();
  await admin.goto("/admin/agents");
  await expect(admin.getByText("Hilda").first()).toBeVisible();
  await expect(admin.locator("main").getByText("KI-Chat", { exact: true })).toHaveCount(0);

  await before.reload();
  await link.click();
  await expect(before).toHaveURL(/\/chat$/);
  await expect(before.getByText("Wissen durchsuchen, Seiten und Dateien lesen")).toBeVisible();
  await expect(before.getByText("E-Mails lesen und Antworten entwerfen")).toHaveCount(0);
  await shot(before, "start");
});

test("a file and a question: the chat reads the file and answers", async () => {
  const page = await paula.newPage();
  await page.goto("/chat");
  await page.locator('input[type="file"]').setInputFiles(NOTE);
  await expect(page.getByText("Bereit, die KI kann sie lesen")).toBeVisible({ timeout: 30_000 });
  await shot(page, "file");
  const files = await call(paula, "GET", `/api/spaces/${await ownSpace()}/files`);
  await scriptStub(owner.request, {
    replies: [
      {
        tool_calls: [{ name: "read_attachment", arguments: { attachment_id: files.items[0].id } }],
      },
      { content: "Im Merkblatt steht das Wichtigste." },
    ],
  });
  // The chat is made with its first message, the file in it; none is ever left empty.
  expect((await call(paula, "GET", "/api/assistant/chats")).items).toHaveLength(0);
  await send(page, COMPOSER, "Fasse das zusammen");
  await expect(page).toHaveURL(OPEN);
  await expect(composer(page, COMPOSER)).toBeFocused();
  await expect(answer(page, "Im Merkblatt steht das Wichtigste.")).toBeVisible({ timeout: 20_000 });
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Fasse das zusammen");
  expect(await stubLog(owner.request)).toContain(files.items[0].id);
  await shot(page, "answer");
  // It is no conversation among the messages.
  expect((await call(paula, "GET", "/api/dms")).items).toHaveLength(0);
});

test("the chat makes an Excel file in her own space at once, a Word file elsewhere once she released it", async () => {
  const page = await paula.newPage();
  await page.goto("/chat");
  const sheet = {
    name: "Kosten",
    columns: [{ title: "Posten" }, { title: "Betrag", format: "eur", total: true }],
    rows: [
      ["Miete", 800],
      ["Strom", 120.5],
    ],
    total_label: "Summe",
  };
  await scriptStub(owner.request, {
    replies: [
      {
        tool_calls: [
          { name: "create_spreadsheet", arguments: { title: "Kosten 2027", sheets: [sheet] } },
        ],
      },
      { content: "Die Tabelle ist fertig." },
    ],
  });
  await send(page, COMPOSER, "Mach daraus eine Excel-Datei");
  await expect(answer(page, "Die Tabelle ist fertig.")).toBeVisible({ timeout: 20_000 });
  const made = await call(paula, "GET", `/api/spaces/${await ownSpace()}/files?q=Kosten`);
  expect(made.items.map((f) => f.filename)).toEqual(["Kosten 2027.xlsx"]);

  // The link the model was given opens the file.
  const link = `[Kosten 2027.xlsx](/api/attachments/${made.items[0].id})`;
  expect(await stubLog(owner.request)).toContain(link);
  await scriptStub(owner.request, { replies: [{ content: `Hier ist sie: ${link}` }] });
  await send(page, COMPOSER, "Wo liegt sie?");
  const given = answer(page, "Hier ist sie").getByRole("link", { name: "Kosten 2027.xlsx" });
  await expect(given).toBeVisible({ timeout: 20_000 });
  const file = await paula.request.get(await given.getAttribute("href"));
  expect(file.ok()).toBeTruthy();
  expect((await file.body()).subarray(0, 2).toString()).toBe("PK");
  await shot(page, "made");

  const space = await call(owner, "POST", "/api/spaces", { name: "Einkauf", kind: "open" });
  const me = (await call(paula, "GET", "/api/auth/me")).user;
  await call(owner, "PUT", `/api/spaces/${space.id}/members`, {
    member_type: "user",
    member_id: me.id,
    role: "editor",
  });
  const args = {
    title: "Angebot",
    content_md: "# Angebot\n\nZehn Stühle.",
    space_id: space.id,
  };
  await scriptStub(owner.request, {
    replies: [
      { tool_calls: [{ name: "create_document", arguments: args }] },
      { content: "Das Angebot liegt im Einkauf." },
    ],
  });
  await send(page, COMPOSER, "Und ein Angebot als Word-Datei in den Einkauf");
  const release = page.getByRole("button", { name: "Freigeben" });
  await expect(release).toBeVisible({ timeout: 20_000 });
  await shot(page, "made-release");
  const files = () => call(paula, "GET", `/api/spaces/${space.id}/files`);
  expect((await files()).items).toHaveLength(0);
  await release.click();
  await expect(answer(page, "Das Angebot liegt im Einkauf.")).toBeVisible({ timeout: 20_000 });
  expect((await files()).items.map((f) => f.filename)).toEqual(["Angebot.docx"]);
});

test("the chat asks an AI member and goes on with its answer", async () => {
  const page = await paula.newPage();
  await page.goto("/chat");
  await scriptStub(owner.request, {
    replies: [
      {
        tool_calls: [
          {
            name: "ask_agent",
            arguments: { agent_id: hilda.id, question: "Wann öffnet das Lager?" },
          },
        ],
      },
      { content: "Das Lager öffnet um sieben." },
      { content: "Hilda sagt: um sieben." },
    ],
  });
  await send(page, COMPOSER, "Frag Hilda nach dem Lager");
  await expect(page).toHaveURL(OPEN);
  await expect(answer(page, "Hilda sagt: um sieben.")).toBeVisible({ timeout: 40_000 });
  await shot(page, "asked");
  const log = await stubLog(owner.request);
  expect(log).toContain("Das Lager öffnet um sieben.");
});

test("a branch locked for AI is out of the chat's reach, pages made below it later too", async () => {
  const space = await call(owner, "POST", "/api/spaces", { name: "Lohnbüro", kind: "open" });
  const top = await publishedPage(owner, space.id, "Gehälter", "Oberseite");
  const admin = await owner.newPage();
  await admin.goto(pageUrl(space, top));
  await admin.getByRole("button", { name: "Weitere Aktionen" }).click();
  await admin.getByRole("menuitem", { name: "Für KI sperren" }).click();
  const dialog = admin.getByRole("alertdialog");
  await expect(dialog.getByRole("checkbox", { name: "Auch alle Seiten darunter" })).toBeChecked();
  await shot(admin, "lock");
  await dialog.getByRole("button", { name: "Für KI sperren" }).click();
  await expect(dialog).toHaveCount(0);
  const made = await call(owner, "POST", `/api/spaces/${space.id}/pages`, {
    title: "Zulagen",
    content_md: "Geheimwort Zwetschgenmus",
    parent_id: top.id,
  });
  const below = await call(owner, "POST", `/api/pages/${made.id}/publish`, {
    version: made.version,
  });
  expect(below.no_ai).toBe(true);

  const page = await paula.newPage();
  await page.goto("/chat");
  await scriptStub(owner.request, {
    replies: [
      { tool_calls: [{ name: "read_page", arguments: { page_id: below.id } }] },
      { content: "Dazu finde ich nichts." },
    ],
  });
  await send(page, COMPOSER, "Was steht bei den Zulagen?");
  await expect(answer(page, "Dazu finde ich nichts.")).toBeVisible({ timeout: 20_000 });
  expect(await stubLog(owner.request)).not.toContain("Zwetschgenmus");
});

test("a new chat begins in the field; after a deletion one stands at the heading", async () => {
  const chats = await call(paula, "GET", "/api/assistant/chats");
  const count = chats.items.length;
  const page = await paula.newPage();
  await page.goto(`/chat/${chats.items[0].id}`);
  await page.getByRole("button", { name: "Neuer Chat" }).click();
  await expect(page).toHaveURL(/\/chat$/);
  await expect(composer(page, COMPOSER)).toBeFocused();
  await page.keyboard.type("Noch nicht gesendet");
  await expect(composer(page, COMPOSER)).toHaveValue("Noch nicht gesendet");
  await composer(page, COMPOSER).fill("");
  expect((await call(paula, "GET", "/api/assistant/chats")).items).toHaveLength(count);

  const doomed = await call(paula, "POST", "/api/assistant/chats");
  await page.goto(`/chat/${doomed.id}`);
  await page.getByRole("button", { name: "Chat löschen" }).click();
  await page.getByRole("alertdialog").getByRole("button", { name: "Chat löschen" }).click();
  await expect(page).toHaveURL(/\/chat$/);
  await expect(page.getByRole("heading", { level: 1, name: "KI-Chat" })).toBeFocused();
});

test("chat and settings fit a phone and use a wide screen", async () => {
  const chats = await call(paula, "GET", "/api/assistant/chats");
  const views = [
    [paula, "/chat", "main textarea"],
    [paula, "/chat", "main ul li"],
    [paula, `/chat/${chats.items[0].id}`, "main textarea"],
    [owner, "/admin/assistant", "main select"],
  ];
  for (const [context, path, shown] of views) {
    const page = await context.newPage();
    for (const width of [390, 1920]) {
      await page.setViewportSize({ width, height: width === 390 ? 844 : 1080 });
      await page.goto(path);
      await expect(page.locator(shown).filter({ visible: true }).first(), path).toBeVisible();
      const over = await page.evaluate(
        () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
      );
      expect(over, `${path} at ${width}`).toBe(0);
      await shot(page, `${path.split("/")[1]}-${path.length}-${width}`);
    }
    await page.close();
  }
});

async function ownSpace() {
  const me = (await call(paula, "GET", "/api/auth/me")).user;
  const spaces = await call(paula, "GET", "/api/spaces?limit=100");
  return spaces.items.find((s) => s.owner_user_id === me.id).id;
}
