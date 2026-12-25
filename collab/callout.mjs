// Obsidian's callouts: a quote whose first line names a kind, `> [!note] Title`. The line
// after it is no longer the title, so the line break there means something, unlike any
// other in a paragraph: the live editor's parser, the meaning check and the page view all
// read the title as a paragraph of its own. Plain ESM without dependencies.

const HEAD = /^\[!([\w-]+)\]([+-]?)/;

/** `{ kind, fold, length }` of the callout a quote (an mdast node) is, else null; `length`:
 * of the mark at the start of its first text. */
export function calloutOf(node) {
  const first = node.type === "blockquote" ? node.children[0] : undefined;
  const text = first?.type === "paragraph" ? first.children[0] : undefined;
  const match = text?.type === "text" ? HEAD.exec(text.value) : null;
  if (!match) return null;
  return { kind: match[1].toLowerCase(), fold: match[2], length: match[0].length };
}

/** The quote's blocks, a callout's title apart from the text on the lines after it. */
export function quoteBlocks(node) {
  if (!calloutOf(node)) return node.children;
  const [first, ...rest] = node.children;
  const at = first.children.findIndex((c) => c.type === "text" && c.value.includes("\n"));
  if (at === -1) return node.children;
  const { value } = first.children[at];
  const cut = value.indexOf("\n");
  const text = (part) => (part ? [{ type: "text", value: part }] : []);
  const title = [...first.children.slice(0, at), ...text(value.slice(0, cut))];
  const body = [...text(value.slice(cut + 1)), ...first.children.slice(at + 1)];
  return [
    { type: "paragraph", children: title },
    ...(body.length ? [{ type: "paragraph", children: body }] : []),
    ...rest,
  ];
}

/** The quote's Markdown with the callout's mark as Obsidian reads it, unescaped. */
export function calloutText(markdown) {
  return markdown.replace(/^\\\[!([\w-]+)\\\](?![([:])/, "[!$1]");
}
