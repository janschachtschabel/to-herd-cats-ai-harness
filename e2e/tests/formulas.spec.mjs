// Formulas for people who know no LaTeX and no Markdown: put together in a dialog, shown
// as formulas in the editor, to the other person in it and on the page.
import { expect, test } from "@playwright/test";
import { OWNER, call, publishedPage, signIn, teamSpace } from "./helpers.mjs";
import { clickInto, newLineAtEnd, openLive, toEndOfBlock } from "./live-typing-helpers.mjs";

test("a formula is inserted, seen by both, changed, deleted and read on the page", async ({
  browser,
}) => {
  const anna = await browser.newContext();
  await signIn(anna, OWNER);
  const space = await teamSpace(anna, "Formeln");
  const doc = await publishedPage(anna, space.id, "Kreis", "Kostet 5 $ und 10 $.");
  const problems = [];
  const open = async () => {
    const tab = await anna.newPage();
    // Fonts and styles of the formulas pass the content security policy.
    tab.on("console", (message) => {
      if (message.type() === "error") problems.push(message.text());
    });
    await tab.goto(`/spaces/${space.id}/p/${doc.path}?view=live`);
    const editor = tab.getByRole("textbox", { name: "Inhalt von „Kreis“" });
    await expect(editor).toHaveAttribute("contenteditable", "true");
    return { tab, editor };
  };
  const { tab, editor } = await open();
  const other = await open();
  await tab.bringToFront(); // a tab in the background draws, and so clicks, slowly
  const tool = tab
    .getByRole("toolbar")
    .getByRole("button", { name: "Formel einfügen oder ändern", exact: true });
  const dialog = tab.getByRole("dialog");
  const press = async (name) => {
    await dialog.getByRole("button", { name, exact: true }).click();
    await expect(dialog).toBeHidden();
    await expect(editor).toBeFocused();
  };

  // In the text, from a building block; writing goes on behind it.
  await newLineAtEnd(tab, editor);
  await tab.keyboard.type("Fläche ");
  await tool.click();
  await dialog.getByLabel("Formel", { exact: true }).fill("A = \\pi r");
  await dialog.getByRole("button", { name: "Hochgestellt" }).click();
  await tab.keyboard.type("2");
  await expect(dialog.locator(".katex")).not.toHaveCount(0);
  await press("Einfügen");
  await tab.keyboard.type(" des Kreises");
  for (const surface of [editor, other.editor]) {
    await expect(surface.locator("p .formula .katex-html")).toBeVisible();
    await expect(surface.locator(".formula-source").first()).toBeHidden();
    await expect(surface.locator("p").first()).toHaveText("Kostet 5 $ und 10 $.");
  }

  // On its own line, then changed by a click.
  await tool.click();
  await dialog.getByLabel("Formel", { exact: true }).fill("\\sum_{i=1}^n i");
  await dialog.getByLabel("In einer eigenen Zeile").check();
  await press("Einfügen");
  await tab.keyboard.type("Ende");
  await editor.locator(".formula-block").click();
  await expect(dialog.getByLabel("Formel", { exact: true })).toHaveValue("\\sum_{i=1}^n i");
  await dialog.getByLabel("Formel", { exact: true }).fill("\\int_0^1 x\\,dx");
  await press("Formel speichern");
  await expect(other.editor.locator(".formula-block .katex-html")).toBeVisible();

  // The one in the text is pressed as well; nothing of its source shows before it.
  await expect(editor.locator("p code")).toHaveCSS("padding-left", "0px");
  await editor.locator("p .formula").click();
  await expect(dialog.getByLabel("Formel", { exact: true })).toHaveValue("A = \\pi r^{2}");
  await press("Abbrechen");

  // Behind the text's end: a third one, taken off again with one key.
  await newLineAtEnd(tab, editor);
  await tool.click();
  await dialog.getByLabel("Formel", { exact: true }).fill("x");
  await press("Einfügen");
  await expect(editor.locator(".formula")).toHaveCount(3);
  await tab.keyboard.press("Backspace");
  await expect(editor.locator(".formula")).toHaveCount(2);

  await other.tab.close();
  await tab.getByRole("button", { name: "Fertig" }).click();
  await expect(tab).not.toHaveURL(/view=/);
  const main = tab.getByRole("main");
  await expect(main.locator(".formula .katex-html")).toHaveCount(2);
  await expect(main).toContainText("Kostet 5 $ und 10 $.");
  await expect(main.locator(".formula-block .katex-html")).toBeVisible();
  const fonts = () =>
    tab.evaluate(() => [...document.fonts].some((f) => /KaTeX/.test(f.family) && f.status === "loaded"));
  await expect.poll(fonts).toBe(true);
  const stored = await call(anna, "GET", `/api/pages/${doc.id}`);
  expect(stored.content_md).toBe(
    "Kostet 5 $ und 10 $.\n\nFläche $`A = \\pi r^{2}`$ des Kreises\n\n" +
      "```math\n\\int_0^1 x\\,dx\n```\n\nEnde",
  );
  expect(problems).toEqual([]);
  await anna.close();
});

test("what is copied from the page is pasted as the page's own Markdown", async ({ browser }) => {
  const anna = await browser.newContext();
  await signIn(anna, OWNER);
  await anna.grantPermissions(["clipboard-read", "clipboard-write"]);
  const space = await teamSpace(anna, "Kopieren");
  const image = "/api/attachments/01900000-0000-7000-8000-000000000000?inline=1";
  const text =
    `Es gilt $\`E = mc^2\`$ immer.\n\nBild ![Zelt](${image}) da, [mehr](/spaces/${space.id}).\n\n` +
    "```math\n\\frac{a}{b}\n```\n\nEnde";
  const source = await publishedPage(anna, space.id, "Quelle", text);
  const target = await publishedPage(anna, space.id, "Ziel", "Anfang");
  const page = await anna.newPage();
  await page.goto(`/spaces/${space.id}/p/${source.path}`);
  const formulas = page.locator(".wiki-prose .formula");
  await expect(formulas.locator(".katex-html")).toHaveCount(2);
  await page.evaluate(() => getSelection().selectAllChildren(document.querySelector(".wiki-prose")));
  await page.keyboard.press("Control+c");

  const tab = await anna.newPage();
  const { editor } = await openLive(tab, space, target, "Ziel");
  await newLineAtEnd(tab, editor);
  await tab.keyboard.press("Control+v");
  await expect(editor.locator(".formula .katex-html")).toHaveCount(2);

  // One formula alone, taken by a double click.
  await page.bringToFront();
  await formulas.first().dblclick();
  await page.keyboard.press("Control+c");
  await tab.bringToFront();
  await clickInto(tab, editor, "Ende"); // a click into the middle would open a formula
  await toEndOfBlock(tab);
  await tab.keyboard.press("Enter");
  await tab.keyboard.press("Control+v");
  await expect(editor.locator(".formula .katex-html")).toHaveCount(3);
  await tab.getByRole("button", { name: "Fertig" }).click();
  await expect(tab).not.toHaveURL(/view=/);
  const stored = await call(anna, "GET", `/api/pages/${target.id}`);
  expect(stored.content_md).toBe(`Anfang\n\n${text}\n\n$\`E = mc^2\`$`);
  await anna.close();
});

test("a formula paints nothing over the page around it, and none makes it hang", async ({
  browser,
}) => {
  const anna = await browser.newContext();
  await signIn(anna, OWNER);
  const space = await teamSpace(anna, "Grenzen");
  const moved = "\\rlap{\\smash{\\raisebox{20em}{\\colorbox{red}{\\rule{20em}{5em}}}}}";
  const bomb = `\\def\\a{${"x".repeat(2500)}}${"\\a".repeat(400)}`;
  const deep = `${"\\sqrt{".repeat(400)}x${"}".repeat(400)}`;
  const doc = await publishedPage(
    anna,
    space.id,
    "Fremd",
    [moved, bomb, deep, "y\\llap{\\rule{20em}{1em}\\rule{20em}{1em}\\rule{20em}{1em}}"].map((latex) => `$\`${latex}\`$`).join("\n\n"),
  );
  const tab = await anna.newPage();
  await tab.goto(`/spaces/${space.id}/p/${doc.path}`);
  // The bomb and the nested one stand there as their source, the others are drawn.
  await expect(tab.locator(".wiki-prose .katex-html")).toHaveCount(2);
  const above = () =>
    tab.evaluate(() => {
      const top = document.querySelector(".formula .katex-base").getBoundingClientRect().top - 60;
      const over = [];
      for (let y = 5; y < top; y += 10)
        for (let x = 5; x < innerWidth; x += 10)
          if (document.elementFromPoint(x, y)?.closest(".katex")) over.push([x, y]);
      return over.length;
    });
  await tab.evaluate(() => scrollTo(0, 0));
  expect(await above()).toBe(0);
  // Nor over what stands beside the text.
  const beside = await tab.evaluate(() => {
    const text = document.querySelector(".wiki-prose").getBoundingClientRect();
    const formula = [...document.querySelectorAll(".formula")].at(-1).getBoundingClientRect();
    const over = [];
    for (let x = 1; x < text.left - 25; x += 5)
      if (document.elementFromPoint(x, formula.top + formula.height / 2)?.closest(".katex")) over.push(x);
    return { over, room: text.left };
  });
  expect(beside.room).toBeGreaterThan(100);
  expect(beside.over).toEqual([]);
  await tab.getByRole("link", { name: "Bearbeiten", exact: true }).click();
  await expect(tab).toHaveURL(/view=live/);
  await anna.close();
});

/** Formulas whose signs reach beyond the box KaTeX measures, among ordinary ones. */
const REACHING = [
  String.raw`\sum_{\mathclap{1\le i\le j\le n}} a_{ij}`,
  String.raw`\clap{breiter Text}`,
  String.raw`\mathrlap{abc}x`,
  String.raw`x\llap{/}`,
  String.raw`\sqrt{\smash[b]{y}}`,
  String.raw`\smash[b]{\sum_{i=1}^{n}}`,
  String.raw`\smash{\begin{pmatrix}a\\b\\c\end{pmatrix}}`,
  String.raw`\smash{\raisebox{1em}{hoch}}`,
  String.raw`\int\!\!\!\int_{D} f\,dx`,
  String.raw`\underbrace{x}_{\text{sehr langer Text darunter}}`,
  String.raw`\widehat{ABC}\not\in\left(\frac{\frac ab}{c}\right)`,
  String.raw`\sum_{\mathclap{1\le i\le j\le n}} ${"a_{ij} + ".repeat(60)} b`,
];

test("no sign of a formula is cut, in the text and on its own line", async ({ browser }) => {
  const anna = await browser.newContext();
  await signIn(anna, OWNER);
  const space = await teamSpace(anna, "Ganze Zeichen");
  const text = REACHING.map((f) => `Text $\`${f}\`$ Ende\n\n\`\`\`math\n${f}\n\`\`\``).join("\n\n");
  const doc = await publishedPage(anna, space.id, "Zeichen", text);
  const tab = await anna.newPage();
  await tab.goto(`/spaces/${space.id}/p/${doc.path}`);
  const all = tab.locator(".wiki-prose .formula");
  await expect(all.locator(".katex-html")).toHaveCount(2 * REACHING.length);
  await tab.evaluate(() => document.fonts.ready);
  const cut = await tab.evaluate(() => {
    const found = [];
    const column = document.querySelector(".wiki-prose").getBoundingClientRect();
    for (const formula of document.querySelectorAll(".wiki-prose .formula")) {
      const block = formula.classList.contains("formula-block");
      const box = formula.getBoundingClientRect();
      const texts = document.createTreeWalker(formula.querySelector(".katex-html"), NodeFilter.SHOW_TEXT);
      for (let node = texts.nextNode(); node; node = texts.nextNode()) {
        const sign = node.textContent.replace(/[\s\u200b]/g, "");
        if (!sign) continue;
        // The clip of the formula's piece around it, as the browser has it.
        const base = node.parentElement.closest(".katex-base");
        const style = getComputedStyle(base);
        const reach = parseFloat(style.clipPath.match(/^inset\((-[\d.]+)px/)?.[1] ?? "0");
        const { top, bottom } = base.getBoundingClientRect();
        const range = document.createRange();
        range.selectNodeContents(node);
        const at = range.getBoundingClientRect();
        const middle = (at.top + at.bottom) / 2; // a font's box is higher than its signs
        const size = parseFloat(getComputedStyle(node.parentElement).fontSize) / 2;
        const seen =
          middle - size >= top + reach &&
          middle + size <= bottom - reach &&
          at.left >= (block ? box.left : column.left - 24) &&
          (block ? at.right <= box.left + formula.scrollWidth + 1 : at.right <= column.right + 24) &&
          (!block || (middle - size >= box.top && middle + size <= box.bottom));
        if (!seen) found.push(`${block ? "block" : "text"} ${formula.dataset.latex.slice(0, 40)}: ${sign}`);
      }
    }
    return found;
  });
  expect(cut).toEqual([]);
  await anna.close();
});
