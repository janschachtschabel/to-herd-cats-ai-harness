// A restart of the single container (HERD_ROLE=all, audit AU7-1): SIGTERM reaches the
// launcher while a page holds an edit that is not saved yet. The collab child saves it
// and releases its pages through the internal port, which stays open until it has ended.
import { after, before, test } from "node:test";
import assert from "node:assert/strict";
import { synced, type } from "./helpers.mjs";
import { enabled, startBackend } from "./integration-backend.mjs";

let it;

before(async () => {
  if (enabled) it = await startBackend();
});

after(async () => {
  await it?.stop();
});

test("SIGTERM saves the last edit and releases the page", { skip: !enabled }, async () => {
  const { cookie } = await it.login("owner@it.example");
  const post = async (path, body) => (await it.api(path, { method: "POST", cookie, body })).body;
  const space = await post("/api/spaces", { name: "Neustart", kind: "team" });
  const page = await post(`/api/spaces/${space.id}/pages`, {
    title: "Neustart",
    content_md: "# Start",
  });
  const browser = it.open(cookie, page.id, 0);
  await synced(browser);
  assert.equal(it.psql("SELECT count(*) FROM collab_instance"), "1");
  type(browser.doc, "zuletzt getippt");
  // Sent, but well before the first save (2 s after a change).
  await new Promise((resolve) => setTimeout(resolve, 300));
  await it.terminate();
  browser.destroy(); // the tab is closed: nobody sends the text again

  const stored = it.psql(`SELECT content_md FROM page WHERE id = '${page.id}'`);
  assert.equal(stored, "# Start\n\nzuletzt getippt");
  assert.equal(it.psql("SELECT count(*) FROM collab_instance"), "0");
});
