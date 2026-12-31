// Demo data from the administration (plan Schlusspaket Task 4) in the real app: the
// owner loads them into an installation that is not fresh (the typed word, a backup
// first), waits for the end on the page, Anna signs in and finds „Team Nord“ with its
// tickets and its calendar; locked by the owner, Anna can no longer sign in.
import { expect, test } from "@playwright/test";
import { ANNA, DEMO_PASSWORD, DEMO_SPACE, demoSpace, signInRefused } from "./demo-helpers.mjs";
import { call, OWNER, signIn } from "./helpers.mjs";
import { openLive } from "./messaging-helpers.mjs";

test("the owner loads the demo data, Anna works in it, and locking ends her sign-in", async ({
  browser,
  context,
}) => {
  test.setTimeout(360_000);
  await signIn(context, OWNER);
  // Not fresh, whichever specs ran before: a space of its own is content.
  const spaces = await call(context, "GET", "/api/spaces?limit=100");
  if (!spaces.items.some((s) => s.name === "Demo-Vorlauf"))
    await call(context, "POST", "/api/spaces", { name: "Demo-Vorlauf", kind: "team" });
  const page = await openLive(context, "/admin/backup");
  const section = page.getByRole("region", { name: "Demo-Daten" });
  await section.getByRole("button", { name: "Demo-Daten laden …" }).click();

  const dialog = page.getByRole("dialog", { name: "Demo-Daten laden" });
  await expect(dialog.getByText(/Vorher wird die Installation gesichert/)).toBeVisible();
  await dialog.getByLabel("Passwort der Demo-Personen").fill(DEMO_PASSWORD);
  const submit = dialog.getByRole("button", { name: "Demo-Daten laden" });
  await expect(submit).toBeDisabled();
  await dialog.getByLabel(/Zur Bestätigung demo\.example eintippen/).fill("demo.example");
  await submit.click();
  await expect(dialog).toBeHidden();
  await expect(section.getByRole("heading", { name: "Demo-Daten" })).toBeFocused();

  // The backup comes first, then every step; the page follows `backup.changed`.
  await expect(section.getByText(/Diese Installation enthält Demo-Daten/)).toBeVisible({
    timeout: 240_000,
  });
  await expect(section.getByText(ANNA.email)).toBeVisible();
  await expect(
    section.getByRole("button", { name: "Stand vor den Demo-Daten einspielen …" }),
  ).toBeVisible();

  const anna = await browser.newContext();
  try {
    await signIn(anna, ANNA);
    const space = await demoSpace(anna);
    const tickets = await anna.newPage();
    await tickets.goto(`/tickets?space=${space.id}&who=all`);
    await expect(tickets.getByText("Kick-off vorbereiten").first()).toBeVisible();
    await tickets.goto(`/calendar?space=${space.id}&view=agenda`);
    await expect(tickets.getByText("Wochenrunde").first()).toBeVisible();
    await expect(tickets.getByText(DEMO_SPACE).first()).toBeVisible();
    // The second team's space: Anna reads it.
    await tickets.goto("/spaces");
    await expect(tickets.getByRole("link", { name: /Kundenservice/ }).first()).toBeVisible();
  } finally {
    await anna.close();
  }

  await section.getByRole("button", { name: "Demo-Personen sperren" }).click();
  await expect(section.getByText("gesperrt")).toHaveCount(6);
  await expect(section.getByRole("button", { name: "Demo-Personen sperren" })).toBeHidden();

  const again = await browser.newContext();
  try {
    await signInRefused(again, ANNA);
  } finally {
    await again.close();
  }
});
