// Mail in a real browser (plan M11 task 22, acceptance (b), against the IMAP and SMTP
// stubs of global-setup.mjs; Gmail is not driven here, its paths are proven against the
// Gmail stub in the backend's tests): Anna connects a team mailbox on the space's page
// and switches its intake on, after a dialog that says who then reads the mail; a mail
// arriving at the stub becomes a ticket on the board, reported by the mail intake; an
// HTML mail with a script shows only its text; and a reply goes out once, exactly one
// mail at the SMTP stub.
import { expect, test } from "@playwright/test";
import { OWNER, call, signIn } from "./helpers.mjs";
import { closePages } from "./messaging-helpers.mjs";
import { integrations } from "./drive-helpers.mjs";
import {
  arrive,
  clearMailboxes,
  connectImap,
  mailboxNamed,
  resetMail,
  sentMails,
} from "./mail-helpers.mjs";

test.describe.configure({ mode: "serial" });

const LABEL = "Team Nord Post";
const CUSTOMER = "Kerstin Kunde <kerstin@kunde.example>";
const ASKED = "Anfrage: Wartung der Pumpe";
const HTML_SUBJECT = "Newsletter mit Bildern";

let anna;
let space;
let box;

test.beforeAll(async ({ browser }) => {
  anna = await browser.newContext();
  await signIn(anna, OWNER);
  await resetMail();
  await integrations(anna, { mail_enabled: true });
  space = await call(anna, "POST", "/api/spaces", { name: "Post Nord", kind: "team" });
});

test.afterEach(async () => closePages(anna));

test.afterAll(async () => {
  if (anna) {
    await clearMailboxes(anna);
    await integrations(anna, { mail_enabled: false });
  }
  await anna?.close();
});

test("Anna connects a team mailbox and switches its intake on after reading who then reads it", async () => {
  const page = await anna.newPage();
  await page.goto(`/spaces/${space.id}/settings`);
  const section = page.getByRole("region", { name: "Team-Postfächer" });
  const row = await connectImap(page, section, { address: "team@stub.example", label: LABEL });
  await expect(row.getByText(/Verbunden/)).toBeVisible();

  await row.getByRole("button", { name: "Eingang einschalten …" }).click();
  const dialog = page.getByRole("alertdialog", { name: "Eingang als Tickets einschalten?" });
  await expect(
    dialog.getByText(/Alle, die in diesem Bereich Tickets lesen, lesen dann diese Post/),
  ).toBeVisible();
  await dialog.getByRole("button", { name: "Einschalten" }).click();
  await expect(dialog).toBeHidden();
  await expect(row.getByText("Eingehende Mails werden zu Tickets.")).toBeVisible();
  box = await mailboxNamed(anna, LABEL);
  expect(box.intake).toBe(true);
});

test("a mail arriving at the stub becomes a ticket on the board, reported by the mail intake", async () => {
  await arrive({
    from: CUSTOMER,
    subject: ASKED,
    body: "Guten Tag,\r\nbitte warten Sie die Pumpe in Halle 2.\r\nKerstin Kunde",
    id: "wartung-1",
  });
  // „Prüfen“ makes the mailbox due at once; the worker's poll takes the mail.
  await call(anna, "POST", `/api/mailboxes/${box.id}/check`);
  let made = null;
  await expect
    .poll(
      async () => {
        const list = await call(anna, "GET", `/api/tickets?space_id=${space.id}&limit=100`);
        made = list.items.find((t) => t.title === ASKED) ?? null;
        return made !== null;
      },
      { timeout: 60_000 },
    )
    .toBe(true);

  const page = await anna.newPage();
  await page.goto(`/spaces/${space.id}/board`);
  await expect(page.getByRole("article", { name: new RegExp(ASKED) })).toBeVisible();
  await page.goto(`/tickets/${made.number}`);
  await expect(page.getByText("E-Mail-Eingang").first()).toBeVisible();
  await expect(page.getByText(/bitte warten Sie die Pumpe in Halle 2/).first()).toBeVisible();
});

test("an HTML mail with a script shows only its text", async () => {
  await arrive({
    from: "Werbung <news@werbung.example>",
    subject: HTML_SUBJECT,
    html: true,
    body:
      "<html><head><script>alert('aus der Mail')</script></head><body>" +
      "<p>Hallo Team, <b>hier</b> unsere Neuigkeiten.</p>" +
      "<script>document.title='gekapert'</script><img src='https://werbung.example/p.gif'>" +
      "</body></html>",
    id: "newsletter-1",
  });
  const page = await anna.newPage();
  const dialogs = [];
  page.on("dialog", (d) => {
    dialogs.push(d.message());
    void d.dismiss();
  });
  const outside = [];
  page.on("request", (r) => {
    if (r.url().includes("werbung.example")) outside.push(r.url());
  });
  await page.goto(`/mail?mailbox=${box.id}`);
  const list = page.getByRole("list", { name: "Mails" });
  await list.getByRole("button", { name: new RegExp(HTML_SUBJECT) }).click();
  const mail = page.getByRole("article", { name: HTML_SUBJECT });
  await expect(mail.getByText("Hallo Team, hier unsere Neuigkeiten.")).toBeVisible();
  await expect(
    mail.getByText("Aus HTML umgewandelt: Formatierung, Bilder und Skripte sind weggelassen."),
  ).toBeVisible();
  await expect(mail).not.toContainText("alert(");
  await expect(mail).not.toContainText("document.title");
  expect(await mail.locator("script, img, b").count()).toBe(0);
  expect(await page.title()).not.toBe("gekapert");
  expect(dialogs).toEqual([]);
  expect(outside).toEqual([]);
});

test("Anna answers the customer: one mail reaches the SMTP stub", async () => {
  expect(await sentMails()).toEqual([]);
  const page = await anna.newPage();
  await page.goto(`/mail?mailbox=${box.id}`);
  const list = page.getByRole("list", { name: "Mails" });
  await list.getByRole("button", { name: new RegExp(ASKED) }).click();
  const mail = page.getByRole("article", { name: ASKED });
  await mail.getByRole("button", { name: "Antworten", exact: true }).click();

  const editor = page.getByRole("region", { name: "Antwort" });
  await expect(editor.getByLabel("An")).toHaveValue(/kerstin@kunde\.example/);
  await editor.getByLabel("Text").fill("Guten Tag Frau Kunde,\nwir kommen am Donnerstag.");
  await editor.getByRole("button", { name: "Senden …" }).click();
  const confirm = page.getByRole("alertdialog", { name: "Mail senden?" });
  await expect(confirm.getByRole("list", { name: "An" })).toContainText("kerstin@kunde.example");
  await confirm.getByRole("button", { name: "Jetzt senden" }).click();
  // Sending saves first, so the editor also holds the "Gespeichert." status.
  await expect(editor.getByRole("status").filter({ hasText: /^Gesendet$/ })).toBeVisible({
    timeout: 30_000,
  });

  const sent = await sentMails();
  expect(sent).toHaveLength(1);
  expect(sent[0].sender).toBe("team@stub.example");
  expect(sent[0].recipients).toEqual(["kerstin@kunde.example"]);
  expect(sent[0].text).toContain("wir kommen am Donnerstag.");
  expect(sent[0].text).toMatch(/In-Reply-To: <wartung-1@kunde\.example>/);
});
