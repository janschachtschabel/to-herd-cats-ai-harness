// Starts the app as it runs in production with role all (`python -m app.launch`: API,
// SPA from frontend/dist, worker, collab process as its child) on a scratch database,
// and a local stand-in for an AI provider (the OpenAI stub of the backend tests, on the
// public port + 3: no real provider, no network), and returns the teardown that stops
// both and drops the database.
//
// Restarting the worker (plan M6 task 13): in role all the worker runs in the app's
// process, so a test restarts the app. The app is started as a process group of its
// own (uv, python and the collab child); a control route on the public port + 4,
// `POST /restart-app`, kills that group with SIGKILL (a crash: no orderly stop, the
// runs in progress keep their lease), starts the app again on the same database and
// answers once it is ready (`restartApp()` in tests/ai-helpers.mjs). The runs' lease is
// 5 s here (HERD_RUN_LEASE_SECONDS), so the new worker takes a crashed run up soon.
//
// Moving the app's time (plan M7 task 10): the app starts through
// `python -m tests.support.e2e_clock`, which makes the clock that schedules
// (`app.core.clock.SYSTEM_CLOCK`) the system time plus an offset read from a file in
// the scratch data directory, then runs `app.launch` as usual. `POST /clock` on the
// control port with `{"offset_seconds": n}` writes that offset (`GET /clock` reads it),
// so a term comes due at once instead of in minutes or days (`clockTo()` in
// tests/automations-helpers.mjs). The launcher lives in the backend's test tree,
// which the image never contains; nothing under `app/` knows it.
//
// MCP (plan M8 task 12): the MCP stub (public port + 5, endpoint `/mcp`) and the OAuth
// stub (public port + 6) of the backend tests run as processes over https for the name
// `localhost`, with a certificate made here for the run. The app dials external servers
// and OAuth endpoints over https only and private hosts only when the operator lists
// them, so it gets HERD_MCP_ALLOWED_HOSTS=localhost and trusts the certificate through
// SSL_CERT_FILE (its outbound clients read it; nothing else it calls uses TLS here).
// HERD_PUBLIC_URL makes the OAuth redirect address; HERD_MCP_CATALOG_DIR holds an
// operator catalogue file whose entry points at the MCP stub (and one broken file).
// The browser accepts the stubs' certificate per context (`ignoreHTTPSErrors`), as do
// the tests' requests to their control routes (tests/mcp-helpers.mjs).
//
// Sign-in (plan M9 task 5): the OIDC stub of the backend tests (public port + 7) runs
// the same way over https for `localhost`; HERD_OIDC_ALLOWED_HOSTS=localhost lets the
// app reach it, and HERD_OIDC_STUB_SECRET is the client secret a provider may name as
// `env:` (tests/oidc-helpers.mjs).
//
// Calendar subscriptions (plan M10 task 12b): a small https server (public port + 8,
// the same certificate) serves the `.ics` files of `fixtures/ics/` by name, so the
// worker's fetch loop subscribes to a real address; HERD_CALENDAR_ALLOWED_HOSTS=localhost
// lets the app reach it (tests/calendar-helpers.mjs).
//
// Connected calendars (plan M10 task 17): the CalDAV stub of the backend tests runs as
// a process (public port + 9, the same certificate, `tests.support.caldav_stub_process`)
// with one calendar „Arbeit“ holding one event, user „user“, app password
// „app-password“; `POST /_stub/retitle` changes the event as another client would
// (tests/calendar-sync.spec.mjs).
//
// Google Calendar (plan M10 task 22): the Google stub of the backend tests runs as a
// process (public port + 10, the same certificate,
// `tests.support.google_calendar_stub_process`) with one Google account per person:
// `POST /_stub/expect` names whose consent comes next, `/_stub/events` and
// `/_stub/edit` read and change an account's events as Google would. The launcher
// points the app's Google provider at it (HERD_E2E_GOOGLE_BASE,
// `tests/support/e2e_google.py`); the consent itself goes through the OAuth stub
// (public port + 6) with a calendar app of the spec's (tests/calendar-google.spec.mjs).
//
// Drive and mail (plan M11 task 22): the Drive stub of the backend tests runs as a
// process (public port + 11, the same certificate,
// `tests.support.google_drive_stub_process`) with its seeded files (the folder
// „Projekt Kranich“ with the Google document „Angebot Kranich“); the launcher points the
// app's Drive client at it (HERD_E2E_DRIVE_BASE, `tests/support/e2e_drive.py`), and the
// consent goes through the OAuth stub with a Drive app of the spec's
// (tests/drive-helpers.mjs). The IMAP and SMTP stubs run as one process
// (`tests.support.mail_stub_process`: IMAP on public port + 12, SMTP on + 13, both TLS
// with the same certificate, one fixed user; plain-http control on + 14: put a mail
// into the inbox, read what was sent); HERD_MAIL_ALLOWED_HOSTS=localhost lets the app
// reach them on these ports (tests/mail-helpers.mjs).
//
// Backup copies in Google Drive: the stub of the backend tests as a process (public port
// + 15, `tests.support.google_upload_stub`), the consent through the OAuth stub; the
// launcher points the copies and their app at both (HERD_E2E_BACKUP_DRIVE,
// `tests/support/e2e_backup_drive.py`; tests/backup-drive.spec.mjs).
//
// Search by meaning (plan M5 rest Task 13): HERD_MODEL_DIR is an empty directory, so the
// app searches by words, as without a model. `POST /model` on the control port with
// `{"present": true}` lets the launcher's stand-in for the embedding model be found there
// (HERD_E2E_EMBEDDER, `tests/support/e2e_embedder.py`), as one fetched later would be;
// with `false` it is gone for the next start (`modelPresent()` in
// tests/search-helpers.mjs).
//
// A fresh installation (plan Einrichtungsassistent, Task 6): with HERD_E2E_NO_OWNER=1
// the app starts without HERD_BOOTSTRAP_ADMIN_*, so nobody exists and the setup wizard
// is open (`setup/setup.config.mjs` sets it). The app's stdout then goes to the file
// HERD_E2E_APP_LOG (default `app.log` in the scratch data directory, removed with it;
// the variable is set for the test workers), where the start writes the setup code.
// HERD_MODEL_DIR stays unset there, as in a shipped installation of one container, so
// the administration offers "Install model".
import { execFileSync, spawn } from "node:child_process";
import { createServer } from "node:http";
import { createServer as createTlsServer, get as httpsGet } from "node:https";
import {
  closeSync,
  existsSync,
  mkdirSync,
  mkdtempSync,
  openSync,
  readFileSync,
  renameSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const BACKEND = join(ROOT, "backend");
const DIST = join(ROOT, "frontend", "dist");
export const OWNER = { email: "anna@e2e.example", password: "e2e-password-123" };
/** The server key for `enc:` secrets (the AI connections' keys) in the scratch app. */
const SECRET_KEY = "e2e-secret-key-".padEnd(48, "k");

function psql(adminUrl, sql) {
  execFileSync("psql", [adminUrl, "-qc", sql], { stdio: "ignore" });
}

/** The vector extension in its own schema, as `python -m app.stack db-owner` makes it
 * (plan M5 rest decision 16): the migration needs it. A role that may not create it
 * (locally `herd`) leaves it to the migration's message (`migrate.vector_missing`). */
const VECTOR =
  "CREATE SCHEMA IF NOT EXISTS herd_vector; " +
  "CREATE EXTENSION IF NOT EXISTS vector SCHEMA herd_vector; " +
  "GRANT USAGE ON SCHEMA herd_vector TO PUBLIC";

function withVector(adminUrl, database) {
  const url = new URL(adminUrl);
  url.pathname = `/${database}`;
  try {
    psql(url.toString(), VECTOR);
  } catch {
    // the migration says what is missing
  }
}

async function ready(url, deadline) {
  while (Date.now() < deadline) {
    try {
      if ((await fetch(url)).status === 200) return;
    } catch {
      // not listening yet
    }
    await new Promise((resolve) => setTimeout(resolve, 250));
  }
  throw new Error(`not ready: ${url}`);
}

/** Answers once `url` (https, trusting only `ca`) answers 200. */
async function readyTls(url, ca, deadline) {
  const once = () =>
    new Promise((resolve) => {
      const request = httpsGet(url, { ca }, (response) => {
        response.resume();
        resolve(response.statusCode === 200);
      });
      request.on("error", () => resolve(false));
    });
  while (Date.now() < deadline) {
    if (await once()) return;
    await new Promise((resolve) => setTimeout(resolve, 250));
  }
  throw new Error(`not ready: ${url}`);
}

/** A certificate for `localhost` (its own CA) and its key, in `directory`. */
function stubCertificate(directory) {
  const script = [
    "import sys",
    "from pathlib import Path",
    "from tests.support.openai_stub import self_signed",
    "self_signed(Path(sys.argv[1]), ['localhost'])",
  ].join("\n");
  execFileSync("uv", ["run", "--no-sync", "python", "-c", script, directory], { cwd: BACKEND });
  return { cert: join(directory, "stub-cert.pem"), key: join(directory, "stub-key.pem") };
}

/** An operator catalogue: one entry for the MCP stub, one file that does not load. */
function operatorCatalogue(directory, mcpUrl) {
  mkdirSync(directory);
  const entry = [
    "id: e2e-tracker",
    "name: Tracker",
    'description: {de: "Der Tracker der Browser-Tests.", en: "The browser tests\' tracker."}',
    `url: "${mcpUrl}"`,
    "data_location: local",
    "connector_scopes: [none, shared, personal]",
    "auth:",
    "  - kind: bearer",
    "tools:",
    "  search_issues: read",
    "  create_issue: write",
    "",
  ].join("\n");
  writeFileSync(join(directory, "tracker.yaml"), entry);
  writeFileSync(join(directory, "broken.yaml"), "id: broken\nname: Kaputt\nunknown_field: 1\n");
}

/** Resolves once `server` listens on 127.0.0.1:`port`; rejects (with what to do) if it
 *  cannot, e.g. when the port is taken. */
function listenOn(server, port) {
  return new Promise((resolve, reject) => {
    const failed = (error) =>
      reject(
        new Error(
          `cannot listen on 127.0.0.1:${port} (${error.code ?? error.message}); ` +
            "HERD_E2E_PORT moves the ports",
        ),
      );
    server.once("error", failed);
    server.listen(port, "127.0.0.1", () => {
      server.off("error", failed);
      resolve();
    });
  });
}

/** Serves `fixtures/ics/<name>.ics` over https (`text/calendar`), anything else 404. */
function icsServer(tls) {
  const directory = join(ROOT, "e2e", "fixtures", "ics");
  return createTlsServer(
    { cert: readFileSync(tls.cert), key: readFileSync(tls.key) },
    (request, response) => {
      const name = /^\/([a-z0-9-]+\.ics)$/.exec(request.url ?? "")?.[1];
      const file = name && join(directory, name);
      if (request.method !== "GET" || !file || !existsSync(file)) {
        response.writeHead(404).end();
        return;
      }
      response.writeHead(200, { "Content-Type": "text/calendar; charset=utf-8" });
      response.end(readFileSync(file));
    },
  );
}

export default async function globalSetup() {
  if (!existsSync(join(DIST, "index.html"))) {
    throw new Error("frontend/dist is missing: run `npm run build` in frontend/ first");
  }
  const adminUrl =
    process.env.HERD_E2E_ADMIN_URL || "postgresql://herd:herd@localhost:5433/herd_test";
  const port = Number(process.env.HERD_E2E_PORT || 18080);
  const database = `herd_e2e_${process.pid}`;
  const url = new URL(adminUrl);
  psql(adminUrl, `DROP DATABASE IF EXISTS ${database}`);
  // HERD_E2E_DATABASE_TEMPLATE: a database that holds the extension already, where the
  // role may not create it (as HERD_TEST_DATABASE_TEMPLATE of the backend's tests).
  const template = process.env.HERD_E2E_DATABASE_TEMPLATE;
  psql(adminUrl, `CREATE DATABASE ${database}${template ? ` TEMPLATE ${template}` : ""}`);
  withVector(adminUrl, database);
  const dataDir = mkdtempSync(join(tmpdir(), "herd-e2e-"));
  const clockFile = join(dataDir, "clock-offset");
  const modelDir = join(dataDir, "models");
  mkdirSync(modelDir);
  const modelFile = join(modelDir, "present");
  const tls = stubCertificate(dataDir);
  // Listening before anything else starts: a taken port fails here with a message,
  // leaving no app or stub behind (only the database, dropped again).
  const icsStub = icsServer(tls);
  try {
    await listenOn(icsStub, port + 8);
  } catch (error) {
    psql(adminUrl, `DROP DATABASE IF EXISTS ${database}`);
    throw error;
  }
  const mcpUrl = `https://localhost:${port + 5}/mcp`;
  const catalogDir = join(dataDir, "mcp-catalog");
  operatorCatalogue(catalogDir, mcpUrl);
  const databaseUrl = `postgresql+asyncpg://${url.username}:${url.password}@${url.host}/${database}`;
  // For what the tests make through the backend itself (`seedProposal`): the workers
  // inherit this process's environment.
  process.env.HERD_E2E_DATABASE_URL = databaseUrl;
  // The backups (Verwaltung → Sicherung): the spec `backup` reads and changes the
  // archives the app's worker writes there.
  const backupDir = mkdtempSync(join(tmpdir(), "herd-e2e-backups-"));
  process.env.HERD_E2E_BACKUP_DIR = backupDir;
  const noOwner = process.env.HERD_E2E_NO_OWNER === "1";
  const appLog = process.env.HERD_E2E_APP_LOG || (noOwner ? join(dataDir, "app.log") : "");
  if (appLog) process.env.HERD_E2E_APP_LOG = appLog;
  const appEnv = {
    ...process.env,
    HERD_ROLE: "all",
    HERD_ENVIRONMENT: "development",
    HERD_DATABASE_URL: databaseUrl,
    HERD_PUBLIC_PORT: String(port),
    HERD_INTERNAL_PORT: String(port + 1),
    HERD_COLLAB_PORT: String(port + 2),
    HERD_INTERNAL_TOKEN: "e2e-".padEnd(48, "x"),
    HERD_BOOTSTRAP_ADMIN_EMAIL: noOwner ? "" : OWNER.email,
    HERD_BOOTSTRAP_ADMIN_PASSWORD: noOwner ? "" : OWNER.password,
    HERD_STATIC_DIR: DIST,
    HERD_DATA_DIR: dataDir,
    HERD_BACKUP_DIR: backupDir,
    HERD_LOG_FORMAT: "text",
    HERD_SECRET_KEY: SECRET_KEY,
    HERD_RUN_LEASE_SECONDS: "5",
    HERD_E2E_CLOCK_FILE: clockFile,
    HERD_MODEL_DIR: noOwner ? "" : modelDir,
    HERD_E2E_EMBEDDER: modelFile,
    HERD_PUBLIC_URL: `http://127.0.0.1:${port}`,
    HERD_MCP_ALLOWED_HOSTS: "localhost",
    HERD_MCP_CATALOG_DIR: catalogDir,
    HERD_OIDC_ALLOWED_HOSTS: "localhost",
    HERD_CALENDAR_ALLOWED_HOSTS: "localhost",
    HERD_E2E_GOOGLE_BASE: `https://localhost:${port + 10}/calendar/v3`,
    HERD_E2E_DRIVE_BASE: `https://localhost:${port + 11}/drive/v3`,
    HERD_E2E_BACKUP_DRIVE: `https://localhost:${port + 15} https://localhost:${port + 6}`,
    HERD_MAIL_ALLOWED_HOSTS: "localhost",
    HERD_MAIL_POLL_MINUTES: "1",
    HERD_OIDC_STUB_SECRET: "oidc-SECRET-value-7",
    // Every person of every spec signs in from the one address 127.0.0.1, and the
    // limit per client address (30 attempts a minute, the second step of a TOTP
    // sign-in included) counts them all: the whole suite is one client to it. How
    // many fall into a minute depends on the runner's speed (25 locally, over 30 on
    // CI before totp.spec), so it is raised here, as in deploy/compose/load.sh. The
    // limit on failures per address and email stays as in production.
    HERD_LOGIN_IP_RATE_LIMIT_PER_MINUTE: "1000",
    // live-opening.spec creates and publishes a few hundred pages as one person in a
    // few minutes, far beyond the per-person write limit a team member meets (120 a
    // minute). The limit itself is proven by the backend's tests.
    HERD_WRITE_RATE_PER_MINUTE: "100000",
    HERD_UPLOAD_RATE_PER_MINUTE: "100000",
    SSL_CERT_FILE: tls.cert,
  };
  const startApp = () => {
    const shown = process.env.HERD_E2E_VERBOSE ? "inherit" : "ignore";
    const out = appLog ? openSync(appLog, "a") : shown;
    const child = spawn("uv", ["run", "--no-sync", "python", "-m", "tests.support.e2e_clock"], {
      cwd: BACKEND,
      stdio: ["ignore", out, shown],
      env: appEnv,
      detached: true, // a process group of its own: the restart kills all of it
    });
    if (typeof out === "number") closeSync(out); // the child holds its own copy
    return { child, exited: new Promise((resolve) => child.once("exit", resolve)) };
  };
  const killGroup = (child, signal) => {
    try {
      process.kill(-child.pid, signal);
    } catch {
      // already gone
    }
  };
  let app = startApp();
  // Should this process end without the teardown, the app's group goes with it.
  const orphanGuard = () => killGroup(app.child, "SIGKILL");
  process.once("exit", orphanGuard);
  const appReady = async () => {
    const deadline = Date.now() + 90_000;
    await ready(`http://127.0.0.1:${port + 1}/ready`, deadline);
    await ready(`http://127.0.0.1:${port + 2}/health`, deadline);
  };
  let restarting = Promise.resolve();
  const offset = () => (existsSync(clockFile) ? Number(readFileSync(clockFile, "utf8")) : 0);
  const clock = (request, response) => {
    const answer = () => {
      response.writeHead(200, { "Content-Type": "application/json" });
      response.end(JSON.stringify({ offset_seconds: offset() }));
    };
    if (request.method === "GET") return answer();
    let body = "";
    request.on("data", (chunk) => (body += chunk));
    request.on("end", () => {
      const seconds = Number(JSON.parse(body || "{}").offset_seconds);
      if (!Number.isFinite(seconds)) return response.writeHead(400).end();
      writeFileSync(`${clockFile}.next`, String(seconds));
      renameSync(`${clockFile}.next`, clockFile); // the app never reads half a number
      answer();
    });
  };
  const model = (request, response) => {
    let body = "";
    request.on("data", (chunk) => (body += chunk));
    request.on("end", () => {
      if (JSON.parse(body || "{}").present) writeFileSync(modelFile, "");
      else rmSync(modelFile, { force: true });
      response.writeHead(204).end();
    });
  };
  const control = createServer((request, response) => {
    if (request.url === "/model" && request.method === "POST") {
      model(request, response);
      return;
    }
    if (request.url === "/clock" && ["GET", "POST"].includes(request.method)) {
      clock(request, response);
      return;
    }
    if (request.method !== "POST" || request.url !== "/restart-app") {
      response.writeHead(404).end();
      return;
    }
    restarting = restarting.then(async () => {
      try {
        killGroup(app.child, "SIGKILL");
        await app.exited;
        app = startApp();
        await appReady();
        response.writeHead(200, { "Content-Type": "application/json" });
        response.end(JSON.stringify({ pid: app.child.pid }));
      } catch (error) {
        response.writeHead(500).end(String(error));
      }
    });
  });
  await new Promise((resolve) => control.listen(port + 4, "127.0.0.1", resolve));
  const stub = spawn(
    "uv",
    ["run", "--no-sync", "python", "-m", "tests.support.openai_stub", "--port", String(port + 3)],
    { cwd: BACKEND, stdio: process.env.HERD_E2E_VERBOSE ? "inherit" : "ignore" },
  );
  const stubExited = new Promise((resolve) => stub.once("exit", resolve));
  const tlsStub = (module, stubPort) => {
    const child = spawn(
      "uv",
      [
        "run",
        "--no-sync",
        "python",
        "-m",
        module,
        "--port",
        String(stubPort),
        "--certfile",
        tls.cert,
        "--keyfile",
        tls.key,
        "--name",
        "localhost",
      ],
      { cwd: BACKEND, stdio: process.env.HERD_E2E_VERBOSE ? "inherit" : "ignore" },
    );
    return { child, exited: new Promise((resolve) => child.once("exit", resolve)) };
  };
  const mcpStub = tlsStub("tests.support.mcp_stub", port + 5);
  const oauthStub = tlsStub("tests.support.oauth_stub", port + 6);
  const oidcStub = tlsStub("tests.support.oidc_stub", port + 7);
  const caldavStub = tlsStub("tests.support.caldav_stub_process", port + 9);
  const googleStub = tlsStub("tests.support.google_calendar_stub_process", port + 10);
  const driveStub = tlsStub("tests.support.google_drive_stub_process", port + 11);
  const copiesStub = tlsStub("tests.support.google_upload_stub", port + 15);
  const mailStub = (() => {
    const child = spawn(
      "uv",
      [
        "run",
        "--no-sync",
        "python",
        "-m",
        "tests.support.mail_stub_process",
        "--imap-port",
        String(port + 12),
        "--smtp-port",
        String(port + 13),
        "--control-port",
        String(port + 14),
        "--certfile",
        tls.cert,
        "--keyfile",
        tls.key,
      ],
      { cwd: BACKEND, stdio: process.env.HERD_E2E_VERBOSE ? "inherit" : "ignore" },
    );
    return { child, exited: new Promise((resolve) => child.once("exit", resolve)) };
  })();
  const stubs = [mcpStub, oauthStub, oidcStub, caldavStub, googleStub, driveStub, copiesStub, mailStub];
  const teardown = async () => {
    control.closeAllConnections();
    await new Promise((resolve) => control.close(resolve));
    icsStub.closeAllConnections();
    await new Promise((resolve) => icsStub.close(resolve));
    await restarting;
    if (app.child.exitCode === null) killGroup(app.child, "SIGTERM");
    if (stub.exitCode === null) stub.kill("SIGTERM");
    for (const { child } of stubs) {
      if (child.exitCode === null) child.kill("SIGTERM");
    }
    await app.exited;
    await stubExited;
    for (const { exited } of stubs) await exited;
    process.removeListener("exit", orphanGuard);
    psql(adminUrl, `DROP DATABASE IF EXISTS ${database} WITH (FORCE)`);
    rmSync(dataDir, { recursive: true, force: true });
    rmSync(backupDir, { recursive: true, force: true });
  };
  try {
    await appReady();
    await ready(`http://127.0.0.1:${port + 3}/_stub/log`, Date.now() + 90_000);
    const ca = readFileSync(tls.cert);
    await readyTls(`https://localhost:${port + 5}/_stub/log`, ca, Date.now() + 90_000);
    await readyTls(`https://localhost:${port + 6}/_stub/log`, ca, Date.now() + 90_000);
    await readyTls(`https://localhost:${port + 7}/_stub/log`, ca, Date.now() + 90_000);
    await readyTls(`https://localhost:${port + 9}/_stub/log`, ca, Date.now() + 90_000);
    await readyTls(`https://localhost:${port + 10}/_stub/log`, ca, Date.now() + 90_000);
    await readyTls(`https://localhost:${port + 11}/_stub/log`, ca, Date.now() + 90_000);
    await readyTls(`https://localhost:${port + 15}/_stub/log`, ca, Date.now() + 90_000);
    await ready(`http://127.0.0.1:${port + 14}/_stub/log`, Date.now() + 90_000);
  } catch (error) {
    await teardown();
    throw error;
  }
  return teardown;
}
