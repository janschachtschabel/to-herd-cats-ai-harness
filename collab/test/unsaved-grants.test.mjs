// Many grants with unsaved edits (audit, round 2): every reconnection has a grant of its
// own, and while a page's state cannot be stored each one that typed stays unsaved. The
// API takes at most 200 a request, so the grants are asked about in batches and one per
// login session is kept of those whose connection left.
import { afterEach, test } from "node:test";
import assert from "node:assert/strict";
import { createCollabServer } from "../server.mjs";
import { PAGE, liveFixture, synced, type, until } from "./helpers.mjs";

const MAX = 200; // MAX_EDITORS of the API's `collab_schemas.py`
const REFUSED = [422, { error: { code: "validation_failed" } }];
let live;

afterEach(async () => {
  await live?.stop();
  live = null;
});

/** One open page whose API refuses oversized lists as the real one does; `add` puts
 * unsaved grants of connections that left into its state. */
async function open() {
  live = await liveFixture({ createCollabServer, debounceMs: 30_000, maxDebounceMs: 60_000 });
  const { api } = live;
  const lost = new Set();
  api.lost = lost;
  api.checkAnswer = ({ grants, unsaved_grants: unsaved }) => {
    if (grants.length > MAX || unsaved.length > MAX) return REFUSED;
    const revoked = [...grants, ...unsaved].filter((g) => lost.has(g));
    const ok = !unsaved.some((g) => lost.has(g));
    return [200, { generation_ok: ok, generation: 0, revoked_grants: revoked, ended_grants: [] }];
  };
  api.saveAnswer = ({ editor_grants: editors }) =>
    editors.length > MAX ? REFUSED : [200, { generation: 0, version: 2 }];
  const anna = live.open({ grant: "herd_cg_a" });
  await synced(anna);
  await until(() => api.saves.length === 1);
  const state = live.server.hocuspocus.configuration.extensions
    .find((e) => e.extensionName === "herd-live")
    .live.get(`page:${PAGE}`);
  const add = (count, session) => {
    for (let i = 0; i < count; i++) state.dirty.set(`herd_cg_left_${i}`, session(i));
  };
  return { api, anna, state, add };
}

const save = () => live.server.hocuspocus.flushPendingStores();

test("reconnections of one login leave one unsaved grant, and the page still saves", async () => {
  const { api, anna, add } = await open();
  add(500, () => "session-a");
  type(anna.doc, " Annas Satz");
  await until(() => {
    save();
    return api.saves.some((s) => s.content_md.includes("Annas Satz"));
  });
  assert.deepEqual(api.saves.at(-1).editor_grants, ["herd_cg_a"]);
  assert.deepEqual(anna.closes, []);
});

test("a revoked grant among more than 200 unsaved ones ends the generation", async () => {
  const { api, anna, add } = await open();
  api.lost.add("herd_cg_left_450");
  add(451, (i) => `session-${i}`);
  await until(() => anna.closes.includes(4409));
  assert.ok(api.checks.every((c) => c.unsaved_grants.length <= MAX && c.grants.length <= MAX));
});

test("more than 200 editors are all judged before their edits are saved", async () => {
  const { api, anna, state, add } = await open();
  add(451, (i) => `session-${i}`);
  type(anna.doc, " Annas Satz");
  const before = api.checks.length;
  await until(() => {
    save();
    return api.saves.some((s) => s.content_md.includes("Annas Satz"));
  });
  const asked = new Set(api.checks.slice(before).flatMap((c) => c.unsaved_grants));
  const named = new Set([...asked, ...api.saves.at(-1).editor_grants]);
  for (let i = 0; i < 451; i++) assert.ok(named.has(`herd_cg_left_${i}`), `grant ${i}`);
  assert.equal(api.saves.at(-1).editor_grants.length, MAX);
  await until(() => state.dirty.size === 0);
  assert.deepEqual(anna.closes, []);
});
