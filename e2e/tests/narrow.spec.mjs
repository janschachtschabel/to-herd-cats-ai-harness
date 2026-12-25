// The app on a phone (390 px; audit 5, AU5-7, AU5-8, AU5-9, AU5-11; audit 9, AU9-6): what only a real
// browser's layout can say. No page scrolls sideways as a whole, a Drive hit's name stays
// readable, a code block wider than the screen is reached from the keyboard, and the
// button in an error box keeps the page's text colour in the dark theme.
import { expect, test } from "@playwright/test";
import { aiBasics } from "./ai-helpers.mjs";
import { OWNER, call, pageUrl, publishedPage, signIn } from "./helpers.mjs";
import { person } from "./messaging-helpers.mjs";

const NARROW = { width: 390, height: 844 };
let owner;

test.beforeAll(async ({ browser }) => {
  owner = await browser.newContext({ viewport: NARROW, colorScheme: "dark" });
  await signIn(owner, OWNER);
});
test.afterAll(async () => owner?.close());

/** How far the document as a whole scrolls sideways, in pixels. */
const sideways = (page) =>
  page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);

/** The first button whose right end lies outside the window, by its words. */
const cutOff = (page) =>
  page.evaluate(() => {
    const header = document.querySelector("main header");
    const out = [...(header?.querySelectorAll("a, button") ?? [])].find(
      (e) => e.getBoundingClientRect().right > window.innerWidth,
    );
    return out?.textContent ?? null;
  });

// `shown`: what stands on the page once its content is loaded.
for (const [path, shown] of [
  ["/calendar?view=month", "[role=grid]"],
  ["/calendar?view=week", "[role=group]"],
  ["/admin/skills", "main header a, main header button"],
  ["/admin/sign-in", "main header button"],
  ["/admin/agents", "main header button"],
  ["/admin/ai/index", "#index-model"],
  ["/admin/system", "table"],
  ["/profile", "#presentation-heading"],
  ["/team", "main li a"],
  ["/admin/groups", "main header button"],
]) {
  test(`${path} fits a phone: nothing cut off, no sideways scrolling`, async () => {
    const page = await owner.newPage();
    await page.goto(path);
    await expect(page.locator(shown).first()).toBeVisible();
    expect(await cutOff(page)).toBeNull();
    expect(await sideways(page)).toBe(0);
    await page.close();
  });
}

test("an agent's page fits a phone: nothing cut off, no sideways scrolling", async () => {
  const { hilda } = await aiBasics(owner);
  const page = await owner.newPage();
  await page.goto(`/admin/agents/${hilda.id}`);
  await expect(page.locator("#agent-tasks")).toBeVisible();
  expect(await cutOff(page)).toBeNull();
  expect(await sideways(page)).toBe(0);
  await page.close();
});

test("a person's name and position are read in words, not letters", async () => {
  const { id } = await person(owner, {
    email: "lang@example.com",
    password: "kranich-turm-42-blau",
    name: "Alexandra Wolkenstein-Hohenberger",
  });
  const page = await owner.newPage();
  await page.goto(`/team/${id}`);
  const name = page.getByRole("heading", { level: 1 });
  await expect(name).toContainText("Wolkenstein");
  await expect(page.getByRole("button", { name: "Nachricht" })).toBeVisible();
  expect((await name.boundingBox()).width).toBeGreaterThan(180);
  expect(await sideways(page)).toBe(0);
  await page.close();
});

test("the index model's long name stays inside its box", async () => {
  const page = await owner.newPage();
  await page.goto("/admin/ai/index");
  const box = page.locator("section[aria-labelledby=index-model]");
  await expect(box).toBeVisible();
  const [name, outer] = await Promise.all([box.locator("code").boundingBox(), box.boundingBox()]);
  expect(name.x + name.width).toBeLessThanOrEqual(outer.x + outer.width);
  await page.close();
});

test("the names of the operator's settings are read in a line or two", async () => {
  const page = await owner.newPage();
  await page.goto("/admin/system");
  const names = page.locator("table code");
  await expect(names.first()).toBeVisible();
  const broken = await names.evaluateAll((all) =>
    all.filter((e) => e.getClientRects().length > 2).map((e) => e.textContent),
  );
  expect(broken).toEqual([]);
  await page.close();
});

const link = {
  id: "00000000-0000-4000-8000-000000000001",
  added_by_id: "00000000-0000-4000-8000-000000000002",
  added_by_type: "user",
  created_at: "2026-12-01T09:00:00Z",
  file_id: "folder-1",
  kind: "folder",
  locked_elsewhere: false,
  mime: "application/vnd.google-apps.folder",
  no_ai: false,
  convertible: false,
  copyable: false,
  page_id: null,
  space_id: "00000000-0000-4000-8000-000000000003",
  target: "space",
  ticket_id: null,
  title: "Angebote",
  version: 1,
  via_space: true,
  walk_truncated: false,
  walked_at: null,
  web_link: "https://drive.google.com/open?id=folder-1",
};
const file = {
  convertible: true,
  copyable: true,
  id: "file-1",
  kind: "file",
  mime: "application/pdf",
  modified: "2026-11-30T12:00:00Z",
  name: "Angebot Sanierung Rathausdach 2027.pdf",
  size: 2048,
  web_link: "https://drive.google.com/open?id=file-1",
};

test("a Drive hit's name has the width to be read", async () => {
  const page = await owner.newPage();
  await page.route("**/api/drive/search?*", (route) =>
    route.fulfill({ json: { items: [{ link, file }], next_cursor: null, truncated: false } }),
  );
  await page.goto("/drive/search?q=Angebot");
  const name = page.getByText(file.name, { exact: true });
  await expect(name).toBeVisible();
  await expect(page.getByRole("button", { name: "Als Seite übernehmen" })).toBeVisible();
  expect((await name.boundingBox()).width).toBeGreaterThan(200);
  expect(await sideways(page)).toBe(0);
  await page.close();
});

test("the button in an error box is as readable as the page's text (dark theme)", async () => {
  const page = await owner.newPage();
  await page.route("**/api/drive/search?*", (route) =>
    route.fulfill({ status: 502, json: { error: { code: "google.timeout", message: "x" } } }),
  );
  await page.goto("/drive/search?q=Angebot");
  const retry = page.getByRole("alert").getByRole("button", { name: "Erneut versuchen" });
  await expect(retry).toBeVisible();
  const color = (e) => getComputedStyle(e).color;
  expect(await retry.evaluate(color)).toBe(await page.locator("body").evaluate(color));
  await page.close();
});

test("a code block wider than the screen scrolls from the keyboard, a short one is no stop", async () => {
  const space = await call(owner, "POST", "/api/spaces", { name: "Schmalprobe", kind: "team" });
  const long = "zeile ".repeat(60);
  const made = await publishedPage(
    owner,
    space.id,
    "Schmalprobe",
    `\`\`\`\n${long}\n\`\`\`\n\n\`\`\`\nkurz\n\`\`\`\n`,
  );
  const page = await owner.newPage();
  await page.goto(pageUrl(space, made));
  const blocks = page.locator(".wiki-prose pre");
  await expect(blocks).toHaveCount(2);
  await expect(blocks.first()).toHaveAttribute("tabindex", "0");
  await expect(blocks.last()).not.toHaveAttribute("tabindex");
  await blocks.first().focus();
  await page.keyboard.press("ArrowRight");
  await expect.poll(() => blocks.first().evaluate((e) => e.scrollLeft)).toBeGreaterThan(0);
  await page.close();
});
