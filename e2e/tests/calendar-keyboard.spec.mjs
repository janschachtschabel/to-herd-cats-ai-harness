// Module review M10a (area C), findings M10a-C-2 and M10a-C-6: the calendar from the
// keyboard in a real browser (plan M10 decision 17: keyboard and screen readers after
// WCAG 2.2 AA). An event opened from the keyboard, or „Neuer Termin“, gives the focus
// back to the button it came from when it closes (WCAG 2.4.3); Enter on a day of the
// month opens the day and leaves the keyboard in the calendar.
import { expect, test } from "@playwright/test";
import { OWNER, call, signIn } from "./helpers.mjs";

let anna;
let made;

const focused = (page) =>
  page.evaluate(() => {
    const at = document.activeElement;
    return at === document.body ? "body" : `${at.tagName.toLowerCase()}: ${at.textContent}`;
  });

test.beforeAll(async ({ browser }) => {
  anna = await browser.newContext({ timezoneId: "Europe/Berlin" });
  await signIn(anna, OWNER);
  const calendars = await call(anna, "GET", "/api/calendars?limit=100");
  const spaces = await call(anna, "GET", "/api/spaces?limit=100&include_others_personal=false");
  const personal = spaces.items.find((space) => space.kind === "personal");
  const mine = calendars.items.find((c) => c.space_id === personal.id && c.is_default);
  made = await call(anna, "POST", `/api/calendars/${mine.id}/events`, {
    title: "Tastaturprobe",
    starts_at: "2027-03-10T09:00:00Z",
    ends_at: "2027-03-10T10:00:00Z",
    time_zone: "Europe/Berlin",
  });
});

test.afterAll(async () => {
  if (anna && made) {
    const stored = await call(anna, "GET", `/api/events/${made.id}`);
    await call(anna, "DELETE", `/api/events/${made.id}?scope=all&version=${stored.version}`);
  }
  await anna?.close();
});

for (const view of ["agenda", "day", "week"]) {
  test(`M10a-C-2: closing an event opened from the keyboard gives the focus back (${view})`, async () => {
    const page = await anna.newPage();
    await page.goto(`/calendar?view=${view}&date=2027-03-10`);
    const event = page.getByRole("button", { name: /Tastaturprobe/ });
    await event.focus();
    await page.keyboard.press("Enter");
    const dialog = page.getByRole("dialog", { name: "Tastaturprobe" });
    await expect(dialog).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(dialog).toBeHidden();
    await expect.poll(() => focused(page), { timeout: 3000 }).toContain("Tastaturprobe");
    await page.close();
  });
}

test("M10a-C-2: closing „Neuer Termin“ gives the focus back to its button", async () => {
  const page = await anna.newPage();
  await page.goto("/calendar?view=agenda&date=2027-03-10");
  await page.getByRole("button", { name: "Neuer Termin" }).focus();
  await page.keyboard.press("Enter");
  const dialog = page.getByRole("dialog", { name: "Neuer Termin" });
  await expect(dialog).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(dialog).toBeHidden();
  await expect.poll(() => focused(page), { timeout: 3000 }).toContain("Neuer Termin");
  await page.close();
});

test("M10a-C-6: Enter on a day of the month leaves the keyboard in the calendar", async () => {
  const page = await anna.newPage();
  await page.goto("/calendar?date=2027-03-10");
  await expect(page.getByRole("button", { name: /Tastaturprobe/ })).toBeVisible();
  await page.locator('[role=gridcell][tabindex="0"]').focus();
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/view=day/);
  await expect(page.getByRole("button", { name: /Tastaturprobe/ })).toBeVisible();
  // The month's hint promises the day's events from the keyboard: the focus must not
  // fall back to the top of the document, a whole page of tab stops away from them.
  await expect.poll(() => focused(page), { timeout: 3000 }).not.toBe("body");
  await page.close();
});
