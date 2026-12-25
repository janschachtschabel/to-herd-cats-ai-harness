// Teams in a real browser: Anna makes a team with Ben in it and a space of its name in one
// step; Ben finds the space at once, under his team, and the people of the team by its
// filter; Clara, in no team, finds no such space; taken out of the team, Ben loses it.
import { mkdirSync } from "node:fs";
import { expect, test } from "@playwright/test";
import { MEMBER, OWNER, call, signIn } from "./helpers.mjs";
import { CLARA, closePages, person } from "./messaging-helpers.mjs";

test.describe.configure({ mode: "serial" });

const TEAM = "Flussabteilung";
/** Pictures for a person to look at, only where a folder is named. */
const SHOTS = process.env.HERD_E2E_TEAM_SHOTS;
const shot = async (page, name) => {
  if (!SHOTS) return;
  mkdirSync(SHOTS, { recursive: true });
  await page.screenshot({ path: `${SHOTS}/${name}.png`, fullPage: true });
};

let anna;
let ben;
let clara;
let spaceId;

test.beforeAll(async ({ browser }) => {
  anna = await browser.newContext();
  await signIn(anna, OWNER);
  await person(anna, MEMBER);
  await person(anna, CLARA);
  [ben, clara] = [await browser.newContext(), await browser.newContext()];
  await signIn(ben, MEMBER);
  await signIn(clara, CLARA);
});

test.afterEach(() => closePages(anna, ben, clara));
test.afterAll(() => Promise.all([anna, ben, clara].map((context) => context?.close())));

test("a team gets its people and its space in one step", async () => {
  const page = await anna.newPage();
  await page.goto("/admin/groups");
  await page.getByRole("button", { name: "Team anlegen" }).first().click();
  const dialog = page.getByRole("dialog");
  await dialog.getByLabel("Name", { exact: true }).fill(TEAM);
  await dialog.getByRole("combobox", { name: "Personen" }).fill("Ben");
  await dialog.getByRole("option", { name: /Ben/ }).first().click();
  await shot(page, "1-team-anlegen");
  await dialog.getByRole("button", { name: "Team anlegen" }).click();
  await expect(page).toHaveURL(/\/admin\/groups\/[0-9a-f-]+$/);
  const spaces = page.getByRole("region", { name: "Bereiche des Teams" });
  const link = spaces.getByRole("link", { name: TEAM });
  await expect(link).toBeVisible();
  await expect(page.getByRole("cell", { name: /Ben/ }).first()).toBeVisible();
  spaceId = (await link.getAttribute("href")).split("/")[2];
  await shot(page, "2-team-seite");
});

test("its people find the space under the team; others do not", async () => {
  const page = await ben.newPage();
  await page.goto("/spaces");
  const main = page.getByRole("main");
  const section = main.getByRole("region", { name: TEAM });
  await expect(section.getByRole("link", { name: new RegExp(TEAM) })).toBeVisible();
  await shot(page, "3-bereiche");

  await page.goto("/team");
  await page.getByLabel("Nach Team filtern").selectOption(TEAM);
  await expect(main.getByRole("listitem")).toHaveCount(1);
  await expect(main.getByRole("listitem")).toContainText("Ben");
  await shot(page, "4-team-filter");

  const hers = await clara.request.get(`/api/spaces/${spaceId}`);
  expect(hers.status()).toBe(404);
});

test("who leaves the team loses its space", async () => {
  const page = await anna.newPage();
  const { items } = await call(anna, "GET", "/api/teams?limit=100");
  await page.goto(`/admin/groups/${items.find((team) => team.name === TEAM).id}`);
  await page.getByRole("button", { name: /^Ben.* entfernen$/ }).click();
  await expect(page.getByText("Dieses Team hat noch keine Personen.")).toBeVisible();
  const his = await ben.request.get(`/api/spaces/${spaceId}`);
  expect(his.status()).toBe(404);
});
