// Review G4-2: where the keyboard's focus is once a dialog has closed (WCAG 2.4.3).
// A confirmation whose opener is gone with what was deleted leaves the focus on <body>:
// a keyboard user starts again at the top, a screen reader loses its place. Only the
// calendar pages move it on (focus.useReturnFocus, review M10a-C-2/C-6).
import { expect, test } from "@playwright/test";
import { call, OWNER, signIn } from "./helpers.mjs";

const active = (page) =>
  page.evaluate(() => {
    const el = document.activeElement;
    return el === document.body || el === null
      ? "body"
      : `${el.tagName.toLowerCase()}:${el.getAttribute("aria-label") ?? el.textContent.trim().slice(0, 40)}`;
  });

test.describe("focus after a dialog closes (G4-2)", () => {
  test("deleting a tag leaves the focus somewhere on the page", async ({ page, context }) => {
    await signIn(context, OWNER);
    const name = `fokus-${Date.now()}`;
    await call(context, "POST", "/api/tags", { name, color: "#2563eb" });
    await page.goto("/admin/tags");
    const open = page.getByRole("button", { name: `Tag „${name}“ löschen` });
    await open.focus();
    await page.keyboard.press("Enter");
    const dialog = page.getByRole("alertdialog");
    await expect(dialog).toBeVisible();
    await dialog.getByRole("button", { name: "Löschen" }).click();
    await expect(dialog).toBeHidden();
    await expect(page.getByRole("cell", { name })).toHaveCount(0);
    await expect.poll(() => active(page)).not.toBe("body");
    // The fallback is the page's heading (ConfirmDialog, shared/focus.pageStart).
    await expect(page.getByRole("heading", { level: 1 })).toBeFocused();
  });
});
