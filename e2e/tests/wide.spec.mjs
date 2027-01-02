// The app on wide screens: a page uses the width it is given instead of a narrow strip
// in the middle, a board of four columns fits Full HD whole, and what is read stays
// readable. Only a real browser's layout can say so (narrow.spec.mjs holds the phone).
import { expect, test } from "@playwright/test";
import { OWNER, call, publishedPage, signIn, pageUrl } from "./helpers.mjs";
import { aiBasics } from "./ai-helpers.mjs";
import { ticket } from "./tickets-helpers.mjs";

const FULL_HD = { width: 1920, height: 1080 };
let owner;
let space;
let agent;
let board;

test.beforeAll(async ({ browser }) => {
  owner = await browser.newContext({ viewport: FULL_HD });
  await signIn(owner, OWNER);
  // Every spec before this one left a sign-in of the owner behind: dozens of them make one
  // box of the profile longer than all others together, and a column stays empty.
  await call(owner, "POST", "/api/auth/me/sessions/sign-out-others");
  space = await call(owner, "POST", "/api/spaces", { name: "Breite Wand", kind: "team" });
  await ticket(owner, space.id, "Breite nutzen");
  await call(owner, "POST", "/api/teams", { name: `Breites Team ${Date.now()}` });
  board = await call(owner, "POST", `/api/spaces/${space.id}/boards`, { title: "Breite Ideen" });
  agent = (await aiBasics(owner)).hilda;
});
test.afterAll(async () => owner?.close());

/** What a view leaves unused or hides sideways: the content's share of `main`, and every
 *  box inside it that scrolls sideways, by its class. */
const layout = (page) =>
  page.evaluate(() => {
    const main = document.querySelector("main");
    const boxes = [
      ...main.querySelectorAll("ul, table, section, form, [role=grid], [role=list]"),
    ].map((e) => e.getBoundingClientRect());
    const left = Math.min(...boxes.map((b) => b.left));
    const right = Math.max(...boxes.map((b) => b.right));
    const scrolls = [...main.querySelectorAll("*")].filter(
      (e) =>
        e.scrollWidth > e.clientWidth + 1 &&
        ["auto", "scroll"].includes(getComputedStyle(e).overflowX),
    );
    return {
      share: (right - left) / main.clientWidth,
      scrolls: scrolls.map((e) => e.className),
    };
  });

const views = () => [
  ["/my-board", "main section h2"],
  [`/spaces/${space.id}/board`, "main article, main li"],
  [`/spaces/${space.id}/board?group=assignee`, "main section h3"],
  ["/whiteboards", "main li a"],
  [`/spaces/${space.id}/calendar?view=month`, "[role=grid]"],
  [`/spaces/${space.id}/whiteboards`, "main li a"],
  [`/spaces/${space.id}/whiteboards/${board.id}`, ".react-flow"],
  ["/spaces", "main li a"],
  ["/profile", "main section h2"],
  ["/calendar?view=month", "[role=grid]"],
  ["/admin/integrations", "main form"],
  ["/admin/ai/index", "#index-model"],
  ["/admin/groups", "main table a"],
  [`/admin/agents/${agent.id}`, "#agent-tasks"],
];

// 1536 is Full HD at the 125 % scaling many laptops come with.
for (const width of [1536, 1920, 2560]) {
  test(`every view uses a window of ${width} px and hides nothing sideways`, async () => {
    const page = await owner.newPage();
    await page.setViewportSize({ width, height: 1080 });
    for (const [path, shown] of views()) {
      await page.goto(path);
      await expect(page.locator(shown).first(), path).toBeVisible();
      const { share, scrolls } = await layout(page);
      expect.soft(share, `${path}: share of the width`).toBeGreaterThan(0.85);
      expect.soft(scrolls, `${path}: scrolls sideways`).toEqual([]);
    }
    await page.close();
  });
}

test("a page's text keeps a readable line, its table takes the width", async () => {
  const words = "Ein langer Absatz über die Breite einer Zeile. ".repeat(30);
  const made = await publishedPage(
    owner,
    space.id,
    "Breite Seite",
    `${words}\n\n| A | B |\n|---|---|\n| ${words} | b |`,
  );
  const page = await owner.newPage();
  await page.setViewportSize({ width: 2560, height: 1080 });
  await page.goto(pageUrl(space, made));
  const text = page.locator(".wiki-prose > p").first();
  await expect(text).toBeVisible();
  const [line, table] = await Promise.all([
    text.boundingBox(),
    page.locator(".wiki-prose table").boundingBox(),
  ]);
  expect(line.width).toBeLessThan(900);
  expect(table.width).toBeGreaterThan(1200);
  await page.close();
});

test("a long epic or sprint name widens neither the board nor the backlog", async () => {
  const other = await call(owner, "POST", "/api/spaces", { name: "Lange Namen", kind: "team" });
  const long = "Umstellung der gesamten Angebotsverwaltung auf das neue Verfahren "
    .repeat(3)
    .trim();
  await ticket(owner, other.id, long, { kind: "epic" });
  await ticket(owner, other.id, "Kurz");
  await call(owner, "POST", `/api/spaces/${other.id}/sprints`, {
    name: long.slice(0, 80),
    starts_on: "2027-01-04",
    ends_on: "2027-01-15",
  });
  const page = await owner.newPage();
  for (const width of [768, 1366]) {
    await page.setViewportSize({ width, height: 900 });
    for (const view of ["board", "backlog"]) {
      await page.goto(`/spaces/${other.id}/${view}`);
      const option = view === "board" ? "Angebotsverwaltung" : long.slice(0, 80);
      await expect(page.locator("main option", { hasText: option }).first()).toBeAttached();
      await expect(page.getByText("Kurz").first()).toBeVisible();
      const over = await page.evaluate(() => {
        const main = document.querySelector("main");
        return main.scrollWidth - main.clientWidth;
      });
      expect.soft(over, `${view} at ${width} px`).toBeLessThanOrEqual(0);
    }
  }
  await page.close();
});
