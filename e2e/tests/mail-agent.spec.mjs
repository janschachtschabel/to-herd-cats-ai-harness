// An agent drafting and sending mail in a real browser (plan M11 task 22, acceptance (b),
// against the IMAP and SMTP stubs of global-setup.mjs and the OpenAI stub): Anna opens
// her own mailbox to her agents in the profile; alone with Malte, an organisation agent
// at level 4 (personal agents end at level 2), she asks for a reply: the draft is there
// and nothing went out. Asked to send it, Malte waits for Anna's release, whose card
// shows the recipients and the text; once released, exactly one mail reaches the SMTP
// stub.
import { expect, test } from "@playwright/test";
import { OWNER, call, signIn } from "./helpers.mjs";
import { closePages, openLive, send } from "./messaging-helpers.mjs";
import { aiBasics, scriptStub } from "./ai-helpers.mjs";
import { finishedRun, latestRun, levelAgent } from "./agents-helpers.mjs";
import { integrations } from "./drive-helpers.mjs";
import { clearMailboxes, mailStub, resetMail, sentMails } from "./mail-helpers.mjs";

test.describe.configure({ mode: "serial" });

/** A direct message's composer is named after its people (the agent). */
const DM_COMPOSER = /^Nachricht an [^#]/;
const LABEL = "Annas Postfach";
const TO = { name: "Kerstin Kunde", address: "kerstin@kunde.example" };
const SUBJECT = "Re: Wartung der Pumpe";
const TEXT = "Guten Tag Frau Kunde, wir kommen am Donnerstag um neun Uhr.";

let anna;
let malte;
let dm;
let box;

test.beforeAll(async ({ browser }) => {
  anna = await browser.newContext();
  await signIn(anna, OWNER);
  await resetMail();
  await integrations(anna, { mail_enabled: true });
  const stub = await mailStub();
  const connected = await call(anna, "POST", "/api/mailboxes", {
    kind: "imap",
    address: "anna@stub.example",
    label: LABEL,
    username: stub.user,
    password: stub.password,
    imap_host: "localhost",
    imap_port: stub.imap_port,
    imap_security: "tls",
    smtp_host: "localhost",
    smtp_port: stub.smtp_port,
    smtp_security: "tls",
  });
  box = connected.mailbox ?? connected;
  const { connection } = await aiBasics(anna);
  malte = await levelAgent(anna, "Malte", connection, 4);
  expect(malte.level).toBe(4);
  dm = await call(anna, "POST", "/api/dms", { agent_id: malte.id });
});

test.afterEach(async () => closePages(anna));

test.afterAll(async () => {
  if (anna) {
    await scriptStub(anna.request);
    await clearMailboxes(anna);
    await integrations(anna, { mail_enabled: false });
  }
  await anna?.close();
});

async function drafts() {
  const page = await call(anna, "GET", `/api/mailboxes/${box.id}/drafts?limit=100`);
  return page.items;
}

test("Anna opens her mailbox to her agents in the profile", async () => {
  const page = await anna.newPage();
  await page.goto("/profile");
  const row = page.getByRole("listitem", { name: LABEL, exact: true });
  await expect(row.getByText("Deine Agenten lesen dieses Postfach nicht.")).toBeVisible();
  await row.getByRole("button", { name: "Für Agenten öffnen …" }).click();
  const dialog = page.getByRole("alertdialog", { name: "Postfach für deine Agenten öffnen?" });
  await dialog.getByRole("button", { name: "Öffnen", exact: true }).click();
  await expect(row.getByText("Deine Agenten dürfen dieses Postfach lesen.")).toBeVisible();
});

test("asked for a reply, Malte drafts it and nothing goes out", async () => {
  await scriptStub(anna.request, {
    replies: [
      {
        tool_calls: [
          {
            name: "draft_mail",
            arguments: { mailbox_id: box.id, to: [TO], subject: SUBJECT, text: TEXT },
          },
        ],
      },
      { content: "Der Entwurf liegt in deinem Postfach bereit." },
    ],
  });
  const before = await latestRun(anna, malte.id);
  const page = await openLive(anna, `/c/${dm.id}`);
  await send(page, DM_COMPOSER, "Entwirf bitte eine Antwort an Frau Kunde zur Pumpe.");
  await finishedRun(anna, malte.id, before?.id);
  await expect(page.getByText("Der Entwurf liegt in deinem Postfach bereit.")).toBeVisible();

  const made = await drafts();
  expect(made).toHaveLength(1);
  expect(made[0].state).toBe("draft");
  expect(made[0].subject).toBe(SUBJECT);
  expect(made[0].to.map((p) => p.address)).toEqual([TO.address]);
  expect(await sentMails()).toEqual([]);

  // Anna finds it among her drafts.
  await page.goto(`/mail?mailbox=${box.id}&view=drafts`);
  await expect(page.getByRole("list", { name: "Entwürfe" })).toContainText(SUBJECT);
});

test("asked to send it, Malte waits for the release, which shows recipients and text; then one mail goes out", async () => {
  const [draft] = await drafts();
  await scriptStub(anna.request, {
    replies: [
      { tool_calls: [{ name: "send_mail", arguments: { draft_id: draft.id } }] },
      { content: "Die Mail ist gesendet." },
    ],
  });
  const before = await latestRun(anna, malte.id);
  const page = await openLive(anna, `/c/${dm.id}`);
  await send(page, DM_COMPOSER, "Sende ihn bitte.");

  const card = page.getByRole("region", { name: "Freigabe" }).last();
  await expect(card.getByText("Wartet auf Entscheidung")).toBeVisible({ timeout: 30_000 });
  const mail = card.getByRole("figure", { name: "E-Mail, die gesendet würde" });
  await expect(mail).toContainText(TO.address);
  await expect(mail).toContainText(SUBJECT);
  await expect(mail).toContainText(TEXT);
  await expect(mail).toContainText("anna@stub.example");
  expect(await sentMails()).toEqual([]);

  await card.getByRole("button", { name: "Freigeben" }).click();
  await finishedRun(anna, malte.id, before?.id);
  await expect(page.getByText("Die Mail ist gesendet.")).toBeVisible();
  const sent = await sentMails();
  expect(sent).toHaveLength(1);
  expect(sent[0].sender).toBe("anna@stub.example");
  expect(sent[0].recipients).toEqual([TO.address]);
  expect(sent[0].text).toContain("wir kommen am Donnerstag um neun Uhr.");
  const [after] = await drafts();
  expect(after.state).toBe("sent");
});
