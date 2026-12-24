// The search by words and by meaning (plan M5 rest Task 13): whether the app finds the
// stand-in for the embedding model (`backend/tests/support/e2e_embedder.py`; the control
// route lives in `global-setup.mjs`, public port + 4), and the command palette.
import { expect } from "@playwright/test";
import { call } from "./helpers.mjs";

const port = Number(process.env.HERD_E2E_PORT || 18080);
const CONTROL = `http://127.0.0.1:${port + 4}`;

/** Puts the stand-in where the app looks for the model, or takes it away (then a process
 * that loaded it keeps it until it restarts, as with the real one). */
export async function modelPresent(request, present) {
  const r = await request.post(`${CONTROL}/model`, { data: { present } });
  expect(r.status()).toBe(204);
}

/** Waits until the first index is built and in use. */
export async function indexReady(admin) {
  await expect
    .poll(async () => (await call(admin, "GET", "/api/ai/embedding-index")).semantic, {
      timeout: 60_000,
    })
    .toBe(true);
}

/** Opens the command palette, searches for `text` and returns the options' locator. */
export async function searchPalette(page, text) {
  await page.keyboard.press("Control+k");
  const answered = page.waitForResponse((r) => {
    const url = new URL(r.url());
    return url.pathname === "/api/search" && url.searchParams.get("q") === text;
  });
  await page.getByRole("combobox", { name: "Suchbegriff" }).fill(text);
  expect((await answered).status()).toBe(200);
  return page.getByRole("option");
}
