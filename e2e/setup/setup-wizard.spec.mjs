// A fresh installation set up in the browser (plan Einrichtungsassistent, Task 6): the
// empty installation leads to /setup, a wrong code is refused, the code from the app's
// log opens the way, the owner chooses English, her organisation, account and zone, is
// signed in on „First steps“, and the wizard is closed for good: /setup leads on, a
// sign-out shows the sign-in, a second browser with the old code gets 404. Nothing on
// the page fails but the wrong code's expected 403.
import { expect, test } from "@playwright/test";
import { codeFromLog, HEADERS, setupLines, watch } from "./setup-helpers.mjs";

const OWNER = {
  org_name: "Hafenwerk eG",
  name: "Olga Ober",
  email: "olga@hafenwerk.example",
  password: "Kranhaken-Abendrot-58",
  time_zone: "Europe/Vienna",
};
const WRONG = "AAAAA-AAAAA-AAAAA-AAAAA";

test("a fresh installation is set up through the wizard, once", async ({ page, browser }) => {
  const expected = [[403, "POST", "/api/setup/code"]];
  const problems = watch(page, expected);
  const code = codeFromLog();
  expect(setupLines()).toEqual(
    expect.arrayContaining([expect.stringMatching(/^setup: Einrichtung offen \/ setup is open: /)]),
  );

  await test.step("the empty installation leads to the wizard", async () => {
    await page.goto("/");
    await expect(page).toHaveURL(/\/setup$/);
    await page.goto("/login");
    await expect(page).toHaveURL(/\/setup$/);
    await expect(page.getByRole("heading", { name: "Einrichtung", level: 1 })).toBeVisible();
  });

  await test.step("English is chosen and a wrong code refused", async () => {
    await page.getByRole("radio", { name: "English" }).check();
    await expect(page.getByRole("heading", { name: "Setup", level: 1 })).toBeVisible();
    await page.getByLabel("Setup code").fill(WRONG);
    await page.getByRole("button", { name: "Next" }).click();
    await expect(page.getByRole("alert")).toContainText("This setup code is not correct");
    await expect(page.getByLabel("Setup code")).toBeVisible();
  });

  await test.step("the code from the log opens the account step", async () => {
    await page.getByLabel("Setup code").fill(code.toLowerCase().replaceAll("-", " "));
    await page.getByRole("button", { name: "Next" }).click();
    await expect(
      page.getByRole("heading", { name: "Organisation and account", level: 2 }),
    ).toBeFocused();
  });

  await test.step("organisation, account and zone, then the summary", async () => {
    await page.getByLabel("Name of the organisation").fill(OWNER.org_name);
    await page.getByLabel("Your name").fill(OWNER.name);
    await page.getByLabel("Email address").fill(OWNER.email);
    await page.getByLabel("Password").fill(OWNER.password);
    await page.getByLabel("Time zone").selectOption(OWNER.time_zone);
    await page.getByRole("button", { name: "Next" }).click();
    await expect(page.getByRole("heading", { name: "Summary", level: 2 })).toBeFocused();
    for (const value of [OWNER.org_name, OWNER.name, OWNER.email, OWNER.time_zone, "English"])
      await expect(page.getByText(value, { exact: true })).toBeVisible();
  });

  await test.step("setting up signs her in on the first steps", async () => {
    await page.getByRole("button", { name: "Set up", exact: true }).click();
    await expect(page.getByRole("heading", { name: "First steps", level: 1 })).toBeVisible();
    await expect(page).toHaveURL(/\/welcome$/);
    await expect(page.getByRole("navigation", { name: "Main navigation" })).toBeVisible();
    const me = await (await page.request.get("/api/auth/me")).json();
    expect(me.user).toMatchObject({
      email: OWNER.email,
      name: OWNER.name,
      locale: "en",
      time_zone: OWNER.time_zone,
      system_role: "owner",
    });
    expect(me.org.name).toBe(OWNER.org_name);
  });

  await test.step("the demo card opens the existing dialog, nothing is loaded", async () => {
    await page.getByRole("button", { name: "Load demo data …" }).click();
    const dialog = page.getByRole("dialog", { name: "Load demo data" });
    await expect(dialog).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(dialog).toBeHidden();
    const demo = await (await page.request.get("/api/admin/demo")).json();
    expect(demo.load).toBeNull();
  });

  await test.step("the wizard is closed: /setup leads on, and after signing out to the sign-in", async () => {
    await page.goto("/setup");
    await expect(page).toHaveURL(/\/spaces/);
    const status = await (await page.request.get("/api/setup/status")).json();
    expect(status).toEqual({ open: false });
    // The shell's own reads that are under way when the session ends answer 401: the
    // app's sign-out, not the wizard's (everything before this step is held to none).
    expect(problems).toEqual([]);
    expected.push([401, "GET", /^\/api\//]);
    await page.getByRole("button", { name: `Menu of ${OWNER.name}` }).click();
    await page.getByRole("menuitem", { name: "Log out" }).click();
    await expect(page).toHaveURL(/\/login$/);
    await page.goto("/setup");
    await expect(page).toHaveURL(/\/login$/);
    await expect(page.getByRole("heading", { name: "Log in" })).toBeVisible();
  });

  await test.step("another browser with the old code gets 404", async () => {
    const other = await browser.newContext();
    try {
      const again = await other.request.post("/api/setup", {
        headers: HEADERS,
        data: { code, ...OWNER, email: "zweite@hafenwerk.example", locale: "de" },
      });
      expect(again.status()).toBe(404);
      expect((await again.json()).error.code).toBe("setup.not_found");
      const checked = await other.request.post("/api/setup/code", {
        headers: HEADERS,
        data: { code },
      });
      expect(checked.status()).toBe(404);
    } finally {
      await other.close();
    }
  });

  expect(problems).toEqual([]);
});
