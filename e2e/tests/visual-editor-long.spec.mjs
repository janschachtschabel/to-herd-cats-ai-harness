// The visual editor on a long page and a bad line: the bar with the tools and "Fertig"
// stays in sight without covering the caret, text written during an outage is offered
// whatever the browser notices first; and pages with wide tables, on a phone, on paper.
import { expect, test } from "@playwright/test";
import { OWNER, call, pageUrl, publishedPage, signIn, teamSpace } from "./helpers.mjs";
import { caretIs, clickInto, newLineAtEnd, openLive } from "./live-typing-helpers.mjs";

const LONG = Array.from({ length: 80 }, (_, i) => `Absatz ${i + 1} der Seite.`).join("\n\n");

let anna;
test.beforeEach(async ({ browser }) => {
  anna = await browser.newContext();
  await signIn(anna, OWNER);
});
test.afterEach(async () => {
  await anna?.close();
});

/** Where the page's scroller, the editor's bar and the caret are, in window pixels. */
const places = (tab) =>
  tab.evaluate(() => {
    const main = document.querySelector("main");
    const bar = document.querySelector("[data-editor-bar]").getBoundingClientRect();
    const { view, state } = document.querySelector(".ProseMirror").editor;
    const caret = view.coordsAtPos(state.selection.head);
    return {
      scroll: main.scrollTop,
      main: main.getBoundingClientRect().top,
      bar: { top: bar.top, bottom: bar.bottom, height: bar.height },
      caret: { top: caret.top, bottom: caret.bottom },
      sideways: main.scrollWidth - main.clientWidth,
    };
  });

for (const [name, viewport] of [
  ["a desktop", { width: 1366, height: 768 }],
  ["a phone", { width: 390, height: 844 }],
]) {
  test(`the tools stay in sight and the caret clear of them on ${name}`, async () => {
    const space = await teamSpace(anna, `Lange Seite ${viewport.width}`);
    const doc = await publishedPage(anna, space.id, "Lang", LONG);
    const tab = await anna.newPage();
    await tab.setViewportSize(viewport);
    const { editor, status } = await openLive(tab, space, doc, "Lang");
    await newLineAtEnd(tab, editor);
    await tab.keyboard.type("Fett");
    await tab.keyboard.press("Shift+Home");
    const before = await places(tab);
    expect(before.scroll).toBeGreaterThan(500);
    expect(before.bar.top).toBeCloseTo(before.main, 0);
    expect(before.bar.height).toBeLessThan(viewport.width < 640 ? 100 : 130);
    expect(before.sideways).toBe(0);
    await expect(tab.getByRole("button", { name: "Fertig" })).toBeInViewport({ ratio: 1 });
    // The focus frame goes around the whole box: the text's own would be cut at its sides.
    const frames = await editor.evaluate((text) =>
      [text, text.closest(".wiki-editor")].map((e) => getComputedStyle(e).outlineStyle),
    );
    expect(frames).toEqual(["none", "solid"]);
    // The connection's state is readable whole; the page's name gives way first.
    expect(await status.evaluate((e) => e.scrollWidth - e.clientWidth)).toBe(0);

    await tab.getByRole("button", { name: "Fett", exact: true }).click();
    await expect(editor.locator("strong")).toHaveText("Fett");
    expect((await places(tab)).scroll).toBe(before.scroll);

    // A dialog of the bar, closed again, and going into the bar by keyboard leave the text
    // where it is.
    for (const tool of ["Link einfügen oder ändern", "Formel einfügen oder ändern"]) {
      const button = tab.getByRole("toolbar").getByRole("button", { name: tool });
      await button.scrollIntoViewIfNeeded(); // on a phone the tools are one row to scroll
      await newLineAtEnd(tab, editor);
      const { scroll } = await places(tab);
      // With the mouse itself: `click()` scrolls first, as no person does.
      const { x, y, width, height } = await button.boundingBox();
      await tab.mouse.click(x + width / 2, y + height / 2);
      await expect(tab.getByRole("dialog")).toBeVisible();
      await tab.keyboard.press("Escape");
      await expect(tab.getByRole("dialog")).toBeHidden();
      await expect(tab.locator("[data-editor-bar] :focus, .ProseMirror:focus")).toHaveCount(1);
      expect((await places(tab)).scroll, tool).toBe(scroll);
      for (let i = 0; i < 3; i++) {
        await tab.keyboard.press("Shift+Tab");
        await expect(tab.locator("[data-editor-bar] :focus")).toHaveCount(1);
        expect((await places(tab)).scroll, `Shift+Tab ${i}`).toBe(scroll);
      }
    }

    // Upwards by the keyboard: the line written in is never under the bar.
    await clickInto(tab, editor, "Absatz 80 der Seite.");
    for (let i = 79; i > 40; i--) {
      await tab.keyboard.press("ArrowUp");
      await caretIs(tab, { text: `Absatz ${i} der Seite.` });
      const now = await places(tab);
      expect(now.caret.top, `Absatz ${i}`).toBeGreaterThanOrEqual(now.bar.bottom);
    }
    // Scrolled past the caret, typing brings it back below the bar.
    await tab.evaluate(() => (document.querySelector("main").scrollTop += 300));
    await tab.keyboard.type("x");
    await expect
      .poll(async () => {
        const now = await places(tab);
        return now.caret.top >= now.bar.bottom && now.caret.bottom <= viewport.height;
      })
      .toBe(true);

    // The menus of the bar open over the text, and the table is made where the caret is.
    await newLineAtEnd(tab, editor);
    const tools = tab.getByRole("toolbar");
    await tools.getByRole("button", { name: "Tabelle einfügen" }).click();
    await tab.keyboard.type("Wer");
    await tools.getByRole("button", { name: "Tabelle bearbeiten" }).click();
    await tab.getByRole("menuitem", { name: "Zeile löschen" }).click();
    await expect(editor.getByRole("row")).toHaveCount(2);
    await expect(
      editor.getByRole("cell").or(editor.getByRole("columnheader")).first(),
    ).toBeInViewport();
    await tab.getByRole("button", { name: "Fertig" }).click();
    await expect(tab).not.toHaveURL(/view=/);
    await tab.close();
  });
}

test("text written during an outage is offered when the page changed meanwhile", async ({
  browser,
}) => {
  const space = await teamSpace(anna, "Ausfall");
  const doc = await publishedPage(anna, space.id, "Plan", "Alter Text");
  const tab = await anna.newPage();
  await anna.grantPermissions(["clipboard-read", "clipboard-write"]);
  let down = false;
  const sockets = new Set();
  await tab.routeWebSocket(/\/collab\//, (ws) => {
    if (down) return void ws.close({ code: 1001, reason: "" });
    ws.connectToServer();
    sockets.add(ws);
  });
  const { editor, status } = await openLive(tab, space, doc, "Plan");
  down = true;
  await anna.setOffline(true);
  for (const ws of sockets) await ws.close({ code: 1001, reason: "" });
  await expect(status).toHaveText(/Getrennt/);
  await newLineAtEnd(tab, editor);
  await tab.keyboard.type("Eine halbe Stunde Arbeit im Zug");

  const other = await browser.newContext();
  await signIn(other, OWNER);
  const now = await call(other, "GET", `/api/pages/${doc.id}`);
  const saved = { content_md: "Von Ben als Markdown", version: now.version };
  await call(other, "PATCH", `/api/pages/${doc.id}`, saved);
  await other.close();

  // Back online the page is read anew before the socket is there again.
  await anna.setOffline(false);
  await expect(editor).not.toContainText("Zug");
  down = false;
  await expect(tab.getByRole("alert")).toContainText("vielleicht nicht gespeichert");
  await expect(editor).toHaveText("Von Ben als Markdown", { timeout: 40_000 });
  await tab.getByRole("button", { name: "Meinen Text als Markdown kopieren" }).click();
  expect(await tab.evaluate(() => navigator.clipboard.readText())).toBe(
    "Alter Text\n\nEine halbe Stunde Arbeit im Zug",
  );
  await tab.close();
});

const TABLE = [
  "| Lieferant | Ansprechpartner | Telefonnummer | Vertragsbeginn | Kündigungsfrist | Bemerkung |",
  "|---|---|---|---|---|---|",
  "| Bürobedarf Schmidt | Katharina Hoffmann | 030 1234567 | 01.04.2026 | drei Monate | Rahmenvertrag, jährliche Verlängerung |",
].join("\n");

/** The words of the element's text that stand on more than one line. */
const brokenWords = (element) => {
  const broken = [];
  const texts = document.createTreeWalker(element, NodeFilter.SHOW_TEXT);
  for (let node = texts.nextNode(); node; node = texts.nextNode()) {
    for (const word of node.textContent.matchAll(/[\p{L}\d.]+/gu)) {
      const range = document.createRange();
      range.setStart(node, word.index);
      range.setEnd(node, word.index + word[0].length);
      const lines = new Set([...range.getClientRects()].map((r) => Math.round(r.top)));
      if (lines.size > 1) broken.push(word[0]);
    }
  }
  return broken;
};

test("a table keeps its words whole; one endless string breaks neither it nor the page", async () => {
  const space = await teamSpace(anna, "Tabellen");
  const endless = "x".repeat(3000);
  const text = `${TABLE}\n\n| Schlüssel | Wert |\n|---|---|\n| lang | ${endless} |\n\n${endless}`;
  const doc = await publishedPage(anna, space.id, "Lieferanten", text);
  const tab = await anna.newPage();
  for (const width of [390, 1024, 1280]) {
    await tab.setViewportSize({ width, height: 800 });
    await tab.goto(pageUrl(space, doc));
    const tables = tab.getByRole("main").locator("table");
    await expect(tables).toHaveCount(2);
    expect(await tables.first().evaluate(brokenWords), `${width}`).toEqual([]);
    expect(await tables.nth(1).evaluate((t) => t.scrollWidth)).toBeLessThan(1000);
    const sideways = await tab.getByRole("main").evaluate((m) => m.scrollWidth - m.clientWidth);
    expect(sideways, `${width}`).toBe(0);
  }
  await tab.close();
});

test("the Markdown editor fits a phone whatever its preview holds", async () => {
  const space = await teamSpace(anna, "Markdown schmal");
  const line = "const wert = 1; ".repeat(60);
  const formula = `$\`${"a + b + ".repeat(60)}c\`$`;
  const text = `\`\`\`\n${line}\n\`\`\`\n\n${formula}\n\n${TABLE}`;
  const doc = await publishedPage(anna, space.id, "Schmal", text);
  const tab = await anna.newPage();
  await tab.setViewportSize({ width: 390, height: 844 });
  await tab.goto(pageUrl(space, doc, "edit"));
  await expect(tab.locator(".wiki-prose .katex-html")).toHaveCount(1);
  const main = tab.getByRole("main");
  expect(await main.evaluate((m) => m.scrollWidth - m.clientWidth)).toBe(0);
  const box = await tab.getByRole("textbox", { name: "Markdown" }).boundingBox();
  expect(box.x + box.width).toBeLessThanOrEqual(390);
  await tab.close();
});

test("a page is printed whole, without what surrounds it on the screen", async () => {
  const space = await teamSpace(anna, "Drucken");
  const doc = await publishedPage(anna, space.id, "Lang", `${LONG}\n\n${TABLE}`);
  const tab = await anna.newPage();
  await tab.goto(pageUrl(space, doc));
  await expect(tab.getByText("Absatz 80 der Seite.")).toBeAttached();
  await tab.emulateMedia({ media: "print" });
  await expect(tab.locator("#sidebar")).toBeHidden();
  await expect(tab.getByRole("complementary", { name: "Seiten" })).toBeHidden();
  await expect(tab.getByRole("button")).toHaveCount(0);
  // A sheet cannot be scrolled: the wide table fits it.
  await tab.setViewportSize({ width: 720, height: 1000 });
  const table = await tab.getByRole("main").locator("table").boundingBox();
  expect(table.x + table.width).toBeLessThanOrEqual(720);
  const cells = tab.getByRole("main").locator("th");
  const last = await cells.last().boundingBox();
  expect(last.x + last.width).toBeLessThanOrEqual(720);
  // Its words stay whole there too.
  const lines = await cells.evaluateAll((all) =>
    all.map((cell) => {
      const range = document.createRange();
      range.selectNodeContents(cell);
      return new Set([...range.getClientRects()].map((r) => Math.round(r.top))).size;
    }),
  );
  expect(new Set(lines)).toEqual(new Set([1]));
  // The sheets follow the document: it is as high as the page's text, nothing scrolls.
  const { end, height } = await tab.evaluate(() => ({
    end: document.querySelector(".wiki-prose").getBoundingClientRect().bottom,
    height: document.documentElement.scrollHeight,
  }));
  expect(end).toBeGreaterThan(2000);
  expect(height).toBeGreaterThanOrEqual(Math.floor(end));
  await tab.close();
});
