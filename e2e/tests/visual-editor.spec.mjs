// The visual editor as the way everybody edits a page: a new page opens in it, and a
// person who knows no Markdown makes a table, links, a picture and a file from the
// toolbar; Markdown stays an entry of the page's menu.
import { expect, test } from "@playwright/test";
import { OWNER, call, publishedPage, signIn, teamSpace } from "./helpers.mjs";
import { newLineAtEnd } from "./live-typing-helpers.mjs";

// The smallest PNG a browser shows (one pixel).
const PNG = Buffer.from(
  "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==",
  "base64",
);

let anna;
test.beforeEach(async ({ browser }) => {
  anna = await browser.newContext();
  await signIn(anna, OWNER);
});
test.afterEach(async () => {
  await anna?.close();
});

test("a new page is written without Markdown: table, links, picture and file", async () => {
  const space = await teamSpace(anna, "Ohne Markdown");
  await publishedPage(anna, space.id, "Handbuch", "Alles Wichtige.");
  const tab = await anna.newPage();
  await tab.goto(`/spaces/${space.id}`);
  await tab.getByRole("button", { name: "Neue Seite" }).first().click();
  await tab.getByLabel("Titel").fill("Sommerfest");
  await tab.getByRole("button", { name: "Anlegen", exact: true }).click();
  await expect(tab).toHaveURL(/view=live/);

  const editor = tab.getByRole("textbox", { name: "Inhalt von „Sommerfest“" });
  await expect(editor).toHaveAttribute("contenteditable", "true");
  const tool = (name) => tab.getByRole("toolbar").getByRole("button", { name, exact: true });
  const dialog = tab.getByRole("dialog");
  const submit = async () => {
    await dialog.getByRole("button", { name: "Einfügen", exact: true }).click();
    await expect(dialog).toBeHidden();
    await expect(editor).toBeFocused(); // the person writes on where the insertion went
  };

  await editor.click();
  await tab.keyboard.type("Mehr unter ");
  await tool("Link einfügen oder ändern").click();
  await dialog.getByLabel("Adresse", { exact: true }).fill("www.example.org/fest");
  await dialog.getByLabel("Text des Links (freiwillig)").fill("Einladung");
  await submit();
  await tab.keyboard.type(" und ");
  await tool("Link einfügen oder ändern").click();
  await dialog.getByLabel("Seite in diesem Wiki").check();
  await dialog.getByLabel("Seite", { exact: true }).selectOption({ label: "Handbuch" });
  await submit();

  await newLineAtEnd(tab, editor);
  await tool("Bild einfügen").click();
  await dialog
    .locator("input[type=file]")
    .setInputFiles({ name: "zelt.png", mimeType: "image/png", buffer: PNG });
  await dialog.getByLabel("Beschreibung des Bildes").fill("Das Zelt");
  await submit();
  await expect(editor.getByRole("img", { name: "Das Zelt" })).toHaveJSProperty("complete", true);

  await newLineAtEnd(tab, editor);
  await tool("Datei einfügen").click();
  await dialog
    .locator("input[type=file]")
    .setInputFiles(new URL("../fixtures/files/lies.txt", import.meta.url).pathname);
  await submit();

  await newLineAtEnd(tab, editor);
  await tool("Tabelle einfügen").click();
  for (const word of ["Wer", "Was", "Wann", "Ben", "Grill", "18 Uhr"]) {
    await tab.keyboard.type(word);
    await tab.keyboard.press("Tab");
  }
  await tool("Tabelle bearbeiten").click();
  await tab.getByRole("menuitem", { name: "Zeile löschen" }).click(); // the empty third row

  await tab.getByRole("button", { name: "Fertig" }).click();
  await expect(tab).not.toHaveURL(/view=/);
  const main = tab.getByRole("main");
  await expect(main.getByRole("cell", { name: "Grill" })).toBeVisible();
  await expect(main.getByRole("row")).toHaveCount(2);
  await expect(main.getByRole("link", { name: "Einladung" })).toHaveAttribute(
    "href",
    "https://www.example.org/fest",
  );
  const picture = main.getByRole("img", { name: "Das Zelt" });
  await expect.poll(() => picture.evaluate((img) => img.naturalWidth)).toBe(1);
  await expect(main.getByRole("link", { name: "lies.txt" }).first()).toBeVisible();
  await tab.getByRole("article").getByRole("link", { name: "Handbuch" }).click();
  await expect(tab.getByRole("main")).toContainText("Alles Wichtige.");
  await tab.close();
});

test("a pasted picture is uploaded into the text; Markdown stays in the menu", async () => {
  const space = await teamSpace(anna, "Einfügen");
  const doc = await publishedPage(anna, space.id, "Fotos", "Unser Team:");
  const tab = await anna.newPage();
  await tab.goto(`/spaces/${space.id}/p/${doc.path}`);
  await tab.getByRole("link", { name: "Bearbeiten", exact: true }).click();
  const editor = tab.getByRole("textbox", { name: "Inhalt von „Fotos“" });
  await expect(editor).toHaveAttribute("contenteditable", "true");
  await newLineAtEnd(tab, editor);
  await editor.evaluate(
    (node, bytes) => {
      const data = new DataTransfer();
      data.items.add(new File([new Uint8Array(bytes)], "team.png", { type: "image/png" }));
      node.dispatchEvent(
        new ClipboardEvent("paste", { clipboardData: data, bubbles: true, cancelable: true }),
      );
    },
    [...PNG],
  );
  await expect(editor.getByRole("img", { name: "team" })).toBeVisible();
  await tab.getByRole("button", { name: "Fertig" }).click();
  await expect(tab).not.toHaveURL(/view=/);
  const stored = await call(anna, "GET", `/api/pages/${doc.id}`);
  expect(stored.content_md).toMatch(
    /^Unser Team:\n\n!\[team\]\(\/api\/attachments\/[0-9a-f-]+\?inline=1\)$/,
  );

  await tab.getByRole("button", { name: "Weitere Aktionen" }).click();
  await tab.getByRole("menuitem", { name: "Als Markdown bearbeiten" }).click();
  await expect(tab.getByRole("textbox", { name: "Markdown" })).toHaveValue(stored.content_md);
  await tab.close();
});
