// A wiki that AI keeps, in a real browser: Ben has an AI member of his own keep his space
// from its menu; the four pages and the agent are there, its three tasks are his.
import { mkdirSync } from "node:fs";
import { expect, test } from "@playwright/test";
import { aiBasics } from "./ai-helpers.mjs";
import { MEMBER, OWNER, call, signIn } from "./helpers.mjs";
import { closePages, person } from "./messaging-helpers.mjs";

/** Pictures for a person to look at, only where a folder is named. */
const SHOTS = process.env.HERD_E2E_CARE_SHOTS;
const shot = async (page, name) => {
  if (!SHOTS) return;
  mkdirSync(SHOTS, { recursive: true });
  await page.screenshot({ path: `${SHOTS}/${name}.png` });
};

let anna;
let ben;

test.beforeAll(async ({ browser }) => {
  anna = await browser.newContext();
  await signIn(anna, OWNER);
  await person(anna, MEMBER);
  await aiBasics(anna);
  ben = await browser.newContext();
  await signIn(ben, MEMBER);
});

test.afterEach(() => closePages(anna, ben));
test.afterAll(() => Promise.all([anna, ben].map((context) => context?.close())));

test("a person has AI keep the wiki of their own space", async () => {
  const spaces = await call(ben, "GET", "/api/spaces?limit=100");
  const own = spaces.items.find((space) => space.kind === "personal");
  const page = await ben.newPage();
  await page.goto(`/spaces/${own.id}`);
  await page.getByRole("button", { name: "Aktionen für diesen Bereich" }).click();
  await page.getByRole("menuitem", { name: "Von KI pflegen lassen …" }).click();
  const dialog = page.getByRole("dialog", { name: "Wiki von KI pflegen lassen" });
  await expect(dialog.getByRole("radio", { name: /Er schreibt selbst/ })).toBeChecked();
  await shot(page, "1-einrichten");
  await dialog.getByRole("button", { name: "Einrichten" }).click();
  await expect(dialog.getByText("„Wiki-Pflege“ pflegt dieses Wiki.")).toBeVisible();
  await shot(page, "2-eingerichtet");
  await dialog.getByRole("button", { name: "Schließen" }).click();
  for (const title of ["Regeln der Wiki-Pflege", "Verzeichnis", "Quellen"]) {
    await expect(page.getByRole("link", { name: title, exact: true }).first()).toBeVisible();
  }
  await page.getByRole("link", { name: "Regeln der Wiki-Pflege", exact: true }).first().click();
  await expect(page.getByRole("heading", { name: "Was wo steht" })).toBeVisible();
  await shot(page, "3-regeln");

  const tasks = (await call(ben, "GET", "/api/automations?limit=50")).items;
  expect(tasks.filter((task) => task.agent.name === "Wiki-Pflege")).toHaveLength(3);
});
