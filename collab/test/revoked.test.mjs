// The collab process against a fake internal API (plan M2 task 9): revoked grants.
import { afterEach, beforeEach, test } from "node:test";
import assert from "node:assert/strict";
import { createCollabServer } from "../server.mjs";
import { ORIGIN, PAGE, client, fakeApi, synced, type, until } from "./helpers.mjs";

const TOKEN = "i".repeat(40);
let api;
let server;
let base;
const clients = [];

beforeEach(async () => {
  api = await fakeApi();
  server = createCollabServer({
    apiUrl: api.url,
    token: TOKEN,
    publicUrl: ORIGIN,
    checkIntervalMs: 100,
    debounceMs: 50,
    maxDebounceMs: 200,
    retryMs: 50,
    log: () => {},
  });
  const address = await server.listen(0, "127.0.0.1");
  base = `ws://127.0.0.1:${address.port}`;
});

afterEach(async () => {
  for (const c of clients.splice(0)) c.destroy();
  await server.close();
  await api.close();
});

function open(options, { generation = 0, page = PAGE } = {}) {
  const c = client(`${base}/collab/${page}?generation=${generation}`, options);
  clients.push(c);
  return c;
}

test("closes a revoked grant's connection with 4403", async () => {
  const a = open({ grant: "herd_cg_a" });
  const b = open({ grant: "herd_cg_b" });
  await Promise.all([synced(a), synced(b)]);
  api.checkAnswer = () => [
    200,
    { generation_ok: true, generation: 0, revoked_grants: ["herd_cg_b"], ended_grants: [] },
  ];
  await until(() => b.closes.includes(4403));
  await new Promise((resolve) => setTimeout(resolve, 300));
  assert.ok(!a.closes.length, "Anna did nothing wrong and keeps editing");
  api.checkAnswer = () => [
    200,
    { generation_ok: true, generation: 0, revoked_grants: [], ended_grants: [] },
  ];
  type(a.doc, "weiter");
  await until(() => api.saves.some((s) => s.content_md.includes("weiter")));
});

/** The API's check: Ben's grant is revoked; unsaved edits through it end the generation. */
function revokedB(body) {
  const ended = body.unsaved_grants.includes("herd_cg_b");
  return [
    200,
    {
      generation_ok: !ended,
      generation: ended ? 1 : 0,
      revoked_grants: ["herd_cg_b"],
      ended_grants: [],
    },
  ];
}

test("a revoked editor's refused save ends the generation; nothing of it is saved", async () => {
  const a = open({ grant: "herd_cg_a" });
  const b = open({ grant: "herd_cg_b" });
  await Promise.all([synced(a), synced(b)]);
  await until(() => api.saves.length === 1);
  api.saveAnswer = (body) =>
    body.editor_grants.includes("herd_cg_b")
      ? [
          403,
          {
            error: {
              code: "collab.editors_revoked",
            },
          },
        ]
      : [200, { generation: 0, version: 3 }];
  api.checkAnswer = revokedB;
  type(b.doc, "verboten");
  await until(() => b.closes.includes(4403) && a.closes.includes(4409));
  assert.ok(api.checks.some((c) => c.unsaved_grants.includes("herd_cg_b")));
  assert.ok(
    api.checks.every((c) => c.grants.includes("herd_cg_a")),
    "names the page's org",
  );
  assert.ok(
    !api.saves.some(
      (s) => s.content_md.includes("verboten") && !s.editor_grants.includes("herd_cg_b"),
    ),
  );
});

test("a check that finds a revoked editor's unsaved edits ends the generation", async () => {
  const a = open({ grant: "herd_cg_a" });
  const b = open({ grant: "herd_cg_b" });
  await Promise.all([synced(a), synced(b)]);
  await until(() => api.saves.length === 1);
  api.saveAnswer = () => [503, {}]; // the save does not get through: b's edit stays unsaved
  type(b.doc, "verboten");
  await new Promise((resolve) => setTimeout(resolve, 150));
  api.checkAnswer = revokedB;
  await until(() => b.closes.includes(4403) && a.closes.includes(4409));
  assert.equal(a.closes[0], 4409);
});

test("while the generation cannot be ended, the document takes no one", async () => {
  const a = open({ grant: "herd_cg_a" });
  const b = open({ grant: "herd_cg_b" });
  await Promise.all([synced(a), synced(b)]);
  await until(() => api.saves.length === 1);
  api.saveAnswer = () => [
    403,
    {
      error: {
        code: "collab.editors_revoked",
      },
    },
  ];
  api.checkAnswer = () => [503, {}];
  type(b.doc, "verboten");
  // The save was refused: the document is held until the generation has ended.
  await until(() => [...server.extension.live.values()].some((state) => state.holding));
  const late = open({ grant: "herd_cg_a" });
  await until(() => late.closes.includes(1013));
  assert.ok(!late.provider.synced);
  api.checkAnswer = revokedB;
  await until(() => a.closes.includes(4409) && b.closes.includes(4403));
});
