// Mail against the IMAP and SMTP stubs of global-setup.mjs (plan M11 task 22;
// `tests.support.mail_stub_process`: IMAP at public port + 12, SMTP at + 13, both TLS
// from the start under the run's localhost certificate, one user; its control routes
// over plain http at + 14): putting a mail into the inbox, what the SMTP stub received,
// connecting a mailbox through the dialog, and letting every mailbox go again.
import { expect, request as playwrightRequest } from "@playwright/test";
import { call } from "./helpers.mjs";

const port = Number(process.env.HERD_E2E_PORT || 18080);
const CONTROL = `http://127.0.0.1:${port + 14}`;

async function control(method, path, data) {
  const stub = await playwrightRequest.newContext();
  const answer = await stub.fetch(`${CONTROL}${path}`, {
    method,
    data,
    headers: typeof data === "string" ? { "content-type": "message/rfc822" } : undefined,
  });
  expect(answer.ok(), `${method} ${path}: ${answer.status()}`).toBeTruthy();
  const body = await answer.json();
  await stub.dispose();
  return body;
}

/** The stub's ports, user and password (its fixed test access, no secret). */
export const mailStub = () => control("GET", "/_stub/log");

/** An empty inbox under a new UIDVALIDITY, nothing sent. */
export const resetMail = () => control("POST", "/_stub/reset");

/** Every mail the SMTP stub accepted: `{sender, recipients, text}`. */
export const sentMails = async () => (await control("GET", "/_stub/sent")).items;

/** One mail arriving in the inbox now; `html` makes its body text/html. */
export async function arrive({ from, subject, body, html = false, id }) {
  const raw = [
    `From: ${from}`,
    "To: team@stub.example",
    `Subject: ${subject}`,
    `Date: ${new Date().toUTCString().replace("GMT", "+0000")}`,
    `Message-ID: <${id}@kunde.example>`,
    "MIME-Version: 1.0",
    `Content-Type: ${html ? "text/html" : "text/plain"}; charset=utf-8`,
    "Content-Transfer-Encoding: 8bit",
    "",
    body,
    "",
  ].join("\r\n");
  return control("POST", "/_stub/mail", raw);
}

/** Connects an IMAP mailbox through „IMAP-Postfach verbinden …“ in `scope` (the
 *  profile's or a space's section) with the stub's servers; waits for its row. */
export async function connectImap(page, scope, { address, label }) {
  const stub = await mailStub();
  await scope.getByRole("button", { name: "IMAP-Postfach verbinden …" }).click();
  const dialog = page.getByRole("dialog", { name: "IMAP-Postfach verbinden" });
  await dialog.getByLabel("Adresse", { exact: true }).fill(address);
  await dialog.getByLabel("Name (optional)", { exact: true }).fill(label);
  await dialog.getByLabel("Benutzername (optional)", { exact: true }).fill(stub.user);
  await dialog.getByLabel("Passwort", { exact: true }).fill(stub.password);
  await dialog.getByLabel("IMAP-Server", { exact: true }).fill("localhost");
  await dialog.getByLabel("IMAP-Port", { exact: true }).fill(String(stub.imap_port));
  await dialog.getByLabel("SMTP-Server", { exact: true }).fill("localhost");
  await dialog.getByLabel("SMTP-Port", { exact: true }).fill(String(stub.smtp_port));
  // Ports outside 993/465 preset nothing: TLS from the start, as the stub speaks.
  for (const security of await dialog.getByLabel("Sicherung", { exact: true }).all()) {
    await security.selectOption("tls");
  }
  await dialog.getByRole("button", { name: "Verbinden" }).click();
  await expect(dialog).toBeHidden({ timeout: 30_000 });
  const row = scope.getByRole("listitem", { name: label, exact: true });
  await expect(row).toBeVisible();
  return row;
}

/** Every mailbox of the organisation let go (the administration's overview). */
export async function clearMailboxes(admin) {
  const all = await call(admin, "GET", "/api/admin/mailboxes?limit=100");
  for (const box of all.items) {
    await call(admin, "POST", `/api/admin/mailboxes/${box.id}/disconnect`);
  }
  await resetMail();
}

/** The mailbox of `context` with this label. */
export async function mailboxNamed(context, label) {
  const list = await call(context, "GET", "/api/mailboxes?limit=100");
  const found = list.items.find((box) => box.label === label);
  expect(found, `mailbox ${label}`).toBeTruthy();
  return found;
}
