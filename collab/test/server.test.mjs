// The collab process against a fake internal API (plan M2 task 9).
import { afterEach, beforeEach, test } from "node:test";
import assert from "node:assert/strict";
import WebSocket from "ws";
import { inlineChecks } from "../checks.mjs";
import { createCollabServer, originAllowed } from "../server.mjs";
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

function refusedWith(url, headers) {
  return new Promise((resolve) => {
    const ws = new WebSocket(url, { headers });
    ws.on("unexpected-response", (_request, response) => resolve(response.statusCode));
    ws.on("open", () => resolve("open"));
    ws.on("error", () => {});
  });
}

test("health answers 200", async () => {
  const response = await fetch(`${base.replace("ws", "http")}/health`);
  assert.equal(response.status, 200);
});

test("rejects a connection without a grant, and the session cookie is none", async () => {
  const c = open({});
  await until(() => c.closes.includes(4401));
  const stranger = open({ grant: "herd_cg_unknown" });
  await until(() => stranger.closes.includes(4401));
  // A browser's session cookie, even of a known login, admits nothing here (R14).
  const cookie = open({ cookie: "herd_session=herd_cg_a" });
  await until(() => cookie.closes.includes(4401));
  const notBearer = open({ cookie: "x=1", origin: ORIGIN, grant: "herd_cg_a b" });
  await until(() => notBearer.closes.includes(4401));
  assert.equal(api.saves.length, 0);
  assert.deepEqual(
    api.auths.map((a) => a.grant),
    ["herd_cg_unknown"],
    "only what looks like a grant is asked about",
  );
});

test("refuses foreign origins, other paths and bad generations at the handshake", async () => {
  const authorization = "Bearer herd_cg_a";
  const url = `${base}/collab/${PAGE}?generation=0`;
  assert.equal(await refusedWith(url, { authorization, origin: "http://evil.example" }), 403);
  assert.equal(await refusedWith(url, { authorization }), 403);
  const at = (path) => refusedWith(`${base}${path}`, { authorization, origin: ORIGIN });
  assert.equal(await at("/collab/x?generation=0"), 404);
  assert.equal(await at(`/collab/${PAGE}`), 404);
  assert.equal(await at("/other"), 404);
});

test("the grant goes to the API for exactly the page and generation of the URL", async () => {
  const c = open({ grant: "herd_cg_a" }, { generation: 0 });
  await synced(c);
  assert.deepEqual(api.auths, [{ grant: "herd_cg_a", page_id: PAGE, generation: 0 }]);
  assert.deepEqual(api.loadGrants, ["herd_cg_a"]);
  await until(() => api.checks.length > 0);
  assert.deepEqual(api.checks[0].grants, ["herd_cg_a"]);
});

test("a connection edits only the page of its URL", async () => {
  const c = open({
    grant: "herd_cg_a",
    name: "page:01a1d2d9-0000-75db-9dc6-a6fa1307273d",
  });
  await until(() => c.closes.includes(4403));
});

test("stores markdown after edit", async () => {
  const c = open({ grant: "herd_cg_a" });
  await synced(c);
  // Built from the Markdown and saved at once, unchanged.
  await until(() => api.saves.length === 1);
  assert.equal(api.saves[0].content_md, "# Start");
  assert.deepEqual(api.saves[0].editor_grants, ["herd_cg_a"]);
  type(c.doc, "Hallo Welt");
  await until(() => api.saves.length === 2);
  const save = api.saves[1];
  assert.equal(save.content_md, "# Start\n\nHallo Welt");
  assert.deepEqual(save.editor_grants, ["herd_cg_a"]);
  assert.equal(save.generation, 0);
  assert.equal(save.session_key, api.saves[0].session_key);
  assert.ok(Buffer.from(save.ydoc_b64, "base64").length > 0);
  assert.ok(api.tokens.every((t) => t === TOKEN));
});

test("closes with 4409 when api answers generation_ended", async () => {
  const a = open({ grant: "herd_cg_a" });
  const b = open({ grant: "herd_cg_b" });
  await Promise.all([synced(a), synced(b)]);
  await until(() => api.saves.length === 1);
  api.saveAnswer = () => [
    409,
    { error: { code: "collab.generation_ended", details: { generation: 1 } } },
  ];
  type(a.doc, "veraltet");
  await until(() => a.closes.includes(4409) && b.closes.includes(4409));
});

test("a stale browser document is refused", async () => {
  api.generation = 1;
  const c = open({ grant: "herd_cg_a" }, { generation: 0 });
  await until(() => c.closes.includes(4409));
  assert.equal(api.saves.length, 0);
});

test("ends every connection when the check reports a new generation", async () => {
  const a = open({ grant: "herd_cg_a" });
  await synced(a);
  api.checkAnswer = () => [
    200,
    { generation_ok: false, generation: 1, revoked_grants: [], ended_grants: [] },
  ];
  await until(() => a.closes.includes(4409));
});

test("maintenance closes every connection with 4503 and saves nothing", async () => {
  const a = open({ grant: "herd_cg_a" });
  const b = open({ grant: "herd_cg_b" });
  await Promise.all([synced(a), synced(b)]);
  await until(() => api.saves.length === 1);
  const answer = api.saveAnswer;
  // In maintenance the API refuses saves (503: tried again later) and the check
  // reports it.
  api.saveAnswer = () => [503, { error: { code: "maintenance.active" } }];
  type(a.doc, "kurz vor der Wartung");
  api.checkAnswer = () => [
    200,
    {
      generation_ok: false,
      generation: 0,
      revoked_grants: [],
      ended_grants: [],
      maintenance: true,
    },
  ];
  await until(() => a.closes.includes(4503) && b.closes.includes(4503));
  api.saveAnswer = answer; // maintenance over: a retry would be stored now
  const after = api.saves.length;
  await new Promise((resolve) => setTimeout(resolve, 600));
  assert.deepEqual(api.saves.slice(after), [], "the dropped document is never saved");
});

test("a save whose check is still running when maintenance drops the document is not sent", async () => {
  // Its own server: the check of the save waits until maintenance has closed everyone.
  await server.close();
  const inline = inlineChecks();
  let release;
  const gate = new Promise((resolve) => (release = resolve));
  let held = false;
  server = createCollabServer({
    apiUrl: api.url,
    token: TOKEN,
    publicUrl: ORIGIN,
    checkIntervalMs: 100,
    debounceMs: 50,
    maxDebounceMs: 200,
    retryMs: 50,
    log: () => {},
    checks: {
      ...inline,
      async readBack(json, chars) {
        if (JSON.stringify(json).includes("Wartung")) {
          held = true;
          await gate;
        }
        return inline.readBack(json, chars);
      },
    },
  });
  base = `ws://127.0.0.1:${(await server.listen(0, "127.0.0.1")).port}`;
  const a = open({ grant: "herd_cg_a" });
  await synced(a);
  await until(() => api.saves.length === 1);
  type(a.doc, "kurz vor der Wartung");
  await until(() => held); // this save is being checked
  api.checkAnswer = () => [
    200,
    {
      generation_ok: false,
      generation: 0,
      revoked_grants: [],
      ended_grants: [],
      maintenance: true,
    },
  ];
  await until(() => a.closes.includes(4503));
  release();
  await new Promise((resolve) => setTimeout(resolve, 300));
  assert.equal(api.saves.length, 1, "the dropped document is never saved");
});

test("origin check without HERD_PUBLIC_URL compares hosts", () => {
  assert.ok(originAllowed({ origin: "https://wiki.example", host: "wiki.example" }, null));
  assert.ok(
    originAllowed(
      {
        origin: "https://wiki.example",
        host: "127.0.0.1:1234",
        "x-forwarded-host": "wiki.example",
      },
      null,
    ),
  );
  assert.ok(!originAllowed({ origin: "https://evil.example", host: "wiki.example" }, null));
  assert.ok(!originAllowed({ host: "wiki.example" }, null));
  assert.ok(!originAllowed({ origin: "https://wiki.example:8443", host: "wiki.example" }, null));
  assert.ok(!originAllowed({ origin: "http://wiki.example" }, "https://wiki.example"));
});

test("presence colours carry white text at WCAG AA contrast", async () => {
  const { colorFor } = await import("../live.mjs");
  const luminance = (hex) => {
    const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
    const lin = (c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
  };
  const colours = new Set(Array.from({ length: 200 }, (_, i) => colorFor(`user-${i}`)));
  assert.ok(colours.size > 3);
  for (const colour of colours) {
    assert.ok(1.05 / (luminance(colour) + 0.05) >= 4.5, colour);
  }
});
