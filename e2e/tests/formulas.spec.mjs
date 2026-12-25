// Formulas for people who know no LaTeX and no Markdown: put together in a dialog, shown
// as formulas in the editor, to the other person in it and on the page.
import { expect, test } from "@playwright/test";
import { OWNER, call, publishedPage, signIn, teamSpace } from "./helpers.mjs";
import { newLineAtEnd } from "./live-typing-helpers.mjs";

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
