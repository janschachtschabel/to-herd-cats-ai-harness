// What an Obsidian vault writes and the live editor must not spoil: embeds, callouts and
// tasks of other states, as Obsidian reads them again.
import assert from "node:assert/strict";
import test from "node:test";

import { jsonToMarkdown, liveDocument } from "../markdown.mjs";
import { sameMeaning } from "../meaning.mjs";
import { wikiLinks } from "../wikilinks.mjs";

/** The page after it was opened live and written again. */
function through(markdown) {
  const { safe, plain, json } = liveDocument(markdown);
  assert.ok(safe && plain, `not shown as built: ${markdown}`);
  return jsonToMarkdown(json);
}

for (const markdown of [
  "![[Note]]",
  "Text ![[Note#Teil]] mehr",
  "| a |\n| --- |\n| ![[Note]] |",
  "> [!note] Titel",
  "> [!tip]- Zu\n>\n> - a",
  "> [!warning]\n>\n> Text",
  "- [/] halb",
  "- [-] aus\n- [>] weiter",
  "a ==wichtig== b",
  "Text ^abc-1",
])
  test(`kept: ${JSON.stringify(markdown)}`, () => assert.equal(through(markdown), markdown));

test("a callout's title stays apart from its text", () => {
  assert.equal(
    through("> [!note] Titel\n> Text **fett**\n> mehr"),
    ["> [!note] Titel", ">", "> Text **fett** mehr"].join("\n"),
  );
  assert.ok(!sameMeaning("> [!note] Titel\n> Text", "> [!note] Titel Text"));
  assert.ok(sameMeaning("> Titel\n> Text", "> Titel Text"));
});

test("a quote that only looks like one keeps its link", () => {
  assert.equal(through("> [!note](https://example.org)"), "> [!note](https://example.org)");
});

test("an embed is no link, an escaped mark no embed", () => {
  assert.deepEqual(wikiLinks("a ![[N]] [[N]] \\![[N]]"), [
    { start: 2, end: 8, title: "N", embed: true },
    { start: 9, end: 14, title: "N", embed: false },
    { start: 17, end: 22, title: "N", embed: false },
  ]);
  assert.ok(!sameMeaning("![[N]]", "[[N]]"));
});
