// The repository's files as pages (`pages.mjs`): a section longer than a page is cut
// after its blank lines and before its top-level list items outside code fences, never
// inside one, and nothing is lost.
import assert from "node:assert/strict";
import { test } from "node:test";
import { MAX_PAGE_CHARS, fitted } from "../pages.mjs";

const paragraph = (i) => `Absatz ${i}: ${"x".repeat(9_000)}`;

test("a section longer than a page is cut at its blank lines and fits", () => {
  const fence = ["```", "", "inside a fence", "", "```"].join("\n");
  const section = Array.from({ length: 60 }, (_, i) => (i === 30 ? fence : paragraph(i)));
  const markdown = [
    "# Title",
    "",
    "intro",
    "",
    "## Long",
    "",
    section.join("\n\n"),
    "",
    "## Short",
    "end",
  ].join("\n");
  assert.ok(markdown.length > 2 * MAX_PAGE_CHARS);
  const parts = fitted(markdown);
  assert.ok(parts.length >= 3);
  for (const part of parts) assert.ok(part.length <= MAX_PAGE_CHARS);
  assert.equal(parts.join("\n"), markdown);
  assert.ok(
    parts.some((part) => part.includes(fence)),
    "a fence stays whole",
  );
});

test("a long list without blank lines is cut between its items", () => {
  const items = Array.from({ length: 40 }, (_, i) => `- item ${i}\n  ${"z".repeat(9_000)}`);
  const markdown = ["## Stack", ...items].join("\n");
  const parts = fitted(markdown);
  assert.ok(parts.length >= 2);
  for (const part of parts) assert.ok(part.length <= MAX_PAGE_CHARS);
  assert.equal(parts.join("\n"), markdown);
  for (const part of parts.slice(1)) assert.match(part, /^- item /);
});

test("a single paragraph longer than a page is refused", () => {
  const markdown = ["# Title", "", "y".repeat(MAX_PAGE_CHARS + 1)].join("\n");
  assert.throws(() => fitted(markdown), /longer than a page/);
});
