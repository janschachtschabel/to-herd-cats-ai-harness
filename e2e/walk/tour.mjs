// The tour's pictures (plan 2026-12-18-zweisprachige-doku, Task 8): a fresh
// installation in one language (HERD_WALK_LANG), set up through the wizard, the demo
// data loaded from the administration in that language, a team mailbox and a Drive
// connection on the stubs, then Anna (moderator of the team space) and the owner walk
// the app; each station is a picture `NN-<name>.png` in HERD_WALK_SCREENS. The names
// are the same in both languages, so `docs/TOUR.md` and `docs/de/RUNDGANG.md` show the
// same views. What goes wrong on the way lands in `walk-findings.json` and fails the
// run. Started with `npm run tour`; `scripts/tour-images.mjs` turns the pictures into
// the documents' WebP files.
import { expect, test } from "@playwright/test";
import { codeFromLog } from "../setup/setup-helpers.mjs";
import { scriptStub, standardAssignment, stubConnection } from "../tests/ai-helpers.mjs";
import { grant } from "../tests/agents-helpers.mjs";
import { driveApp, driveStub, integrations } from "../tests/drive-helpers.mjs";
import { call, publishedPage, signIn } from "../tests/helpers.mjs";
import { clickInto, toEndOfBlock } from "../tests/live-typing-helpers.mjs";
import { arrive, mailStub } from "../tests/mail-helpers.mjs";
import { post } from "../tests/messaging-helpers.mjs";
import { mcpSwitch } from "../tests/mcp-helpers.mjs";
import { Findings, station, walkPassword, watch } from "./walk-helpers.mjs";

const LANG = process.env.HERD_WALK_LANG === "de" ? "de" : "en";

/** What the tour reads and types, per language: the wizard's and the demo dialog's
 *  labels (`frontend/src/locales`), the demo's own names (`backend/app/demo`). */
const WORDS = {
  en: {
    language: "English",
    code: "Setup code",
    next: "Next",
    orgName: "Name of the organisation",
    yourName: "Your name",
    email: "Email address",
    password: "Password",
    timeZone: "Time zone",
    setUp: "Set up",
    accountStep: "Organisation and account",
    firstSteps: "First steps",
    demoRegion: "Demo data",
    demoOpen: "Load demo data …",
    demoDialog: "Load demo data",
    demoPassword: "Password of the demo people",
    demoDone: /This installation holds demo data/,
    library: "From library …",
    libraryDialog: "Skill library",
    installModel: "Install model",
    play: "Play frames",
    quickMenu: "Saved and recent",
    recent: "Opened recently",
    newPage: { open: "New", page: "Page", dialog: "New page", title: "Title" },
    newPageTitle: "Meeting of 12 January",
    template: { label: "Template", choice: "Meeting" },
    watch: { on: "Watch: on", branch: "With all pages below it" },
    chat: {
      composer: "Message to the AI chat",
      ask: "How many days of leave do we have?",
      answer: (link) =>
        `30 days a year, part-time pro rata. It says so on the page [Leave](${link}).`,
      said: "30 days a year",
      table: "Please make an Excel file to plan them in.",
      made: (link) =>
        `The table is done: [Leave plan.xlsx](${link}). It adds the days up; the names and dates are examples for you to change.`,
      file: "Leave plan",
      sheet: "Leave",
      columns: ["Name", "From", "Days"],
      total: "Total",
    },
    spaceMenu: "Actions for this space",
    care: { menu: "Have AI keep it …", dialog: "Have AI keep this wiki" },
    obsidian: { menu: "Connect Obsidian …", dialog: "Connect Obsidian" },
    owner: { org: "Harbour Works", name: "Olga Owner", email: "olga@harbour.example" },
    space: "Team North",
    handbook: "Handbook",
    leave: "Leave",
    table: "leave-plan.csv",
    preview: (name) => `Preview of ${name}`,
    previewDialog: (name) => `Preview: ${name}`,
    converted: "Text can be read and searched",
    project: "project-crane",
    reading: /Our rule: the day a shift starts on/,
    dmAsk: /about the budget/,
    together: {
      title: "Kick-off of Project Crane",
      md: "We prepare the kick-off here together.\n\n## Agenda\n\n| Time | Topic | Who |\n| --- | --- | --- |\n| 09:00 | Welcome and goals | Anna |\n| 09:30 | Schedule and budget | Ben |\n| 10:30 | Open questions | Clara |\n\n## Budget\n\nThe hours of all tasks times their rate:\n\n```math\n\\text{Budget} = \\sum_{i=1}^{n} \\text{Hours}_i \\cdot \\text{Rate}_i\n```\n\n## To do\n\n- Book the room\n- Invite the customer\n",
      cell: "Schedule and budget",
      typed: ", first draft",
    },
    partTime: /part-time too/,
    kickoff: "Prepare the kick-off",
    figures: "Collect the figures for the first quarter",
    sprint: "Sprint 46",
    epic: "Project Crane",
    weekly: "Weekly meeting",
    summarise:
      "Summarise what happened in Team North yesterday: new pages, tickets, open questions.",
    reminder: "Remind me to log the week's working hours.",
    search: "Crane",
    folder: { id: "tour-crane", name: "Project Crane" },
    offer: { id: "tour-offer", name: "Crane proposal" },
    offerText: "# Crane proposal\n\nServices, dates and prices for Project Crane.\n",
    mailbox: "Team North Mail",
    customer: "Kim Customer <kim@customer.example>",
    subject: "Question about the Crane proposal",
    body: "Hello,\n\ncould you send us the dates for the kick-off?\n\nKind regards\nKim",
    offerName: "Crane proposal",
    subjectLabel: "Subject",
    agentAsk: "Please create a ticket: book the room for the kick-off.",
    agentTicket: "Book the room for the kick-off",
    pending: "Waiting for a decision",
    connection: {
      open: "Set up connection",
      name: "Name",
      kind: "Kind",
      local: "Local",
      baseUrl: "Address (base URL)",
      noKey: "No key",
      models: "Models",
      location: "Data location",
      title: "Ollama on this computer",
    },
  },
  de: {
    language: "Deutsch",
    code: "Einrichtungscode",
    next: "Weiter",
    orgName: "Name der Organisation",
    yourName: "Dein Name",
    email: "E-Mail-Adresse",
    password: "Passwort",
    timeZone: "Zeitzone",
    setUp: "Einrichten",
    accountStep: "Organisation und Konto",
    firstSteps: "Erste Schritte",
    demoRegion: "Demo-Daten",
    demoOpen: "Demo-Daten laden …",
    demoDialog: "Demo-Daten laden",
    demoPassword: "Passwort der Demo-Personen",
    demoDone: /Diese Installation enthält Demo-Daten/,
    library: "Aus Bibliothek …",
    libraryDialog: "Skill-Bibliothek",
    installModel: "Modell installieren",
    play: "Rahmen abspielen",
    quickMenu: "Merkliste",
    recent: "Zuletzt geöffnet",
    newPage: { open: "Neu", page: "Seite", dialog: "Neue Seite", title: "Titel" },
    newPageTitle: "Besprechung vom 12. Januar",
    template: { label: "Vorlage", choice: "Besprechung" },
    watch: { on: "Beobachten: an", branch: "Mit allen Seiten darunter" },
    chat: {
      composer: "Nachricht an den KI-Chat",
      ask: "Wie viele Tage Urlaub haben wir?",
      answer: (link) =>
        `30 Tage im Jahr, Teilzeit anteilig. So steht es auf der Seite [Urlaub](${link}).`,
      said: "30 Tage im Jahr",
      table: "Mach bitte eine Excel-Datei daraus, in der wir sie planen.",
      made: (link) =>
        `Die Tabelle ist fertig: [Urlaubsplanung.xlsx](${link}). Sie zählt die Tage zusammen; Namen und Daten sind Beispiele, die ihr ersetzt.`,
      file: "Urlaubsplanung",
      sheet: "Urlaub",
      columns: ["Name", "Ab", "Tage"],
      total: "Summe",
    },
    spaceMenu: "Aktionen für diesen Bereich",
    care: { menu: "Von KI pflegen lassen …", dialog: "Wiki von KI pflegen lassen" },
    obsidian: { menu: "Mit Obsidian verbinden …", dialog: "Mit Obsidian verbinden" },
    owner: { org: "Hafenwerk eG", name: "Olga Ober", email: "olga@hafenwerk.example" },
    space: "Team Nord",
    handbook: "Handbuch",
    leave: "Urlaub",
    table: "urlaubsplan.csv",
    preview: (name) => `Vorschau von ${name}`,
    previewDialog: (name) => `Vorschau: ${name}`,
    converted: "Text ist lesbar und durchsuchbar",
    project: "projekt-kranich",
    reading: /Regel für uns: Es zählt immer der Tag/,
    dmAsk: /wegen des Budgets/,
    together: {
      title: "Kick-off Projekt Kranich",
      md: "Hier bereiten wir den Kick-off gemeinsam vor.\n\n## Ablauf\n\n| Uhrzeit | Thema | Wer |\n| --- | --- | --- |\n| 09:00 | Begrüßung und Ziele | Anna |\n| 09:30 | Zeitplan und Budget | Ben |\n| 10:30 | Offene Fragen | Clara |\n\n## Budget\n\nDie Stunden aller Aufgaben mal ihrem Satz:\n\n```math\n\\text{Budget} = \\sum_{i=1}^{n} \\text{Stunden}_i \\cdot \\text{Satz}_i\n```\n\n## Zu tun\n\n- Raum buchen\n- Kundin einladen\n",
      cell: "Zeitplan und Budget",
      typed: ", erster Entwurf",
    },
    partTime: /auch für Teilzeit/,
    kickoff: "Kick-off vorbereiten",
    figures: "Zahlen für das erste Quartal sammeln",
    sprint: "Sprint 46",
    epic: "Projekt Kranich",
    weekly: "Wochenrunde",
    summarise:
      "Fasse zusammen, was gestern in Team Nord geschah: neue Seiten, Tickets, offene Fragen.",
    reminder: "Erinnere mich an die Zeiterfassung der Woche.",
    search: "Kranich",
    folder: { id: "fold-kranich", name: "Projekt Kranich" },
    offer: null, // the Drive stub's seeded folder is German already
    offerText: null,
    mailbox: "Team Nord Post",
    customer: "Kim Kunde <kim@kunde.example>",
    subject: "Frage zum Angebot Kranich",
    body: "Hallo,\n\nkönnen Sie uns die Termine für den Kick-off schicken?\n\nViele Grüße\nKim",
    offerName: "Angebot Kranich",
    subjectLabel: "Betreff",
    agentAsk: "Lege bitte ein Ticket an: Raum für den Kick-off buchen.",
    agentTicket: "Raum für den Kick-off buchen",
    pending: "Wartet auf Entscheidung",
    connection: {
      open: "Verbindung einrichten",
      name: "Name",
      kind: "Art",
      local: "Lokal",
      baseUrl: "Adresse (Basis-URL)",
      noKey: "Ohne Schlüssel",
      models: "Modelle",
      location: "Datenort",
      title: "Ollama auf diesem Rechner",
    },
  },
}[LANG];

const ANNA = "anna.nord@demo.example";
const BEN = "ben.berg@demo.example";

// The demo's calendar week begins next Monday (`app/demo/calendar.next_monday`).
const DEMO_WEEK = (() => {
  const today = new Date();
  const day = new Date(Date.UTC(today.getFullYear(), today.getMonth(), today.getDate()));
  day.setUTCDate(day.getUTCDate() + (8 - (day.getUTCDay() || 7)));
  return day.toISOString().slice(0, 10);
})();

let n = 0;
const next = (name) => `${String(++n).padStart(2, "0")}-${name}`;

/** A person's own browser context, page and watcher. */
async function person(browser, findings, who, credentials, options = {}) {
  const context = await browser.newContext(options);
  if (credentials) await signIn(context, credentials);
  const page = await context.newPage();
  const state = watch(page, findings, who);
  const shot = (name, opts) => station(page, state, findings, next(name), opts);
  return { context, page, state, shot };
}

/** Waits until `probe()` returns something, asking every two seconds. */
async function eventually(probe, what, seconds = 180) {
  for (let i = 0; i < seconds / 2; i++) {
    const found = await probe();
    if (found) return found;
    await new Promise((done) => setTimeout(done, 2_000));
  }
  throw new Error(`${what} did not appear within ${seconds} s`);
}

test(`the tour (${LANG})`, async ({ browser }) => {
  const password = walkPassword();
  const findings = new Findings();
  try {
    // --- A new installation: the wizard with the code from the app's log.
    const owner = await person(browser, findings, "owner");
    owner.state.allow = [];
    await owner.page.goto("/");
    await expect(owner.page).toHaveURL(/\/setup$/);
    await owner.page.getByRole("radio", { name: WORDS.language }).check();
    await owner.shot("setup-code", {
      ready: (p) => expect(p.getByLabel(WORDS.code)).toBeVisible(),
      full: false,
    });
    await owner.page.getByLabel(WORDS.code).fill(codeFromLog());
    await owner.page.getByRole("button", { name: WORDS.next }).click();
    await expect(
      owner.page.getByRole("heading", { name: WORDS.accountStep, level: 2 }),
    ).toBeFocused();
    await owner.page.getByLabel(WORDS.orgName).fill(WORDS.owner.org);
    await owner.page.getByLabel(WORDS.yourName).fill(WORDS.owner.name);
    await owner.page.getByLabel(WORDS.email).fill(WORDS.owner.email);
    await owner.page.getByLabel(WORDS.password).fill(password);
    await owner.page.getByLabel(WORDS.timeZone).selectOption("Europe/Berlin");
    await owner.shot("setup-account", {
      ready: (p) => expect(p.getByLabel(WORDS.orgName)).toHaveValue(WORDS.owner.org),
      full: false,
    });
    await owner.page.getByRole("button", { name: WORDS.next }).click();
    await owner.page.getByRole("button", { name: WORDS.setUp, exact: true }).click();
    await owner.shot("first-steps", {
      ready: (p) =>
        expect(p.getByRole("heading", { name: WORDS.firstSteps, level: 1 })).toBeVisible(),
    });

    // A model for everyone (the demo's agents need one), access tokens allowed, Drive
    // and mail switched on with a Drive app on the stubs.
    await standardAssignment(owner.context, await stubConnection(owner.context, "Stub"));
    await mcpSwitch(owner.context, true);
    await integrations(owner.context, { drive_enabled: true, mail_enabled: true });
    const app = await driveApp(owner.context);
    const calendarSettings = await call(owner.context, "GET", "/api/admin/calendar-settings");
    await call(owner.context, "PUT", "/api/admin/calendar-settings", {
      sync_enabled: true,
      version: calendarSettings.version,
    });

    // --- The demo data, loaded from the backup page in the owner's language.
    const section = owner.page.getByRole("region", { name: WORDS.demoRegion });
    await owner.page.goto("/admin/backup");
    await section.getByRole("button", { name: WORDS.demoOpen }).click();
    const dialog = owner.page.getByRole("dialog", { name: WORDS.demoDialog });
    await owner.shot("demo-dialog", {
      ready: () => expect(dialog.getByLabel(WORDS.demoPassword)).toHaveValue(""),
      full: false,
    });
    await dialog.getByLabel(WORDS.demoPassword).fill(password);
    await dialog.getByRole("button", { name: WORDS.demoDialog, exact: true }).click();
    await expect(dialog).toBeHidden();
    await expect(section.getByText(WORDS.demoDone)).toBeVisible({ timeout: 600_000 });
    await owner.shot("demo-loaded", {
      ready: () => expect(section.getByText(ANNA)).toBeVisible(),
    });

    // --- Anna, moderator of the team space: a team mailbox with its intake and the
    // space's Drive, then the views.
    const anna = await person(browser, findings, "anna", { email: ANNA, password });
    const spaces = await call(anna.context, "GET", "/api/spaces?limit=100");
    const space = spaces.items.find((s) => s.name === WORDS.space);
    expect(space, `${WORDS.space} is listed`).toBeTruthy();
    const spaceUrl = `/spaces/${space.id}`;
    const tree = await call(anna.context, "GET", `/api/spaces/${space.id}/pages/tree?limit=100`);
    const leave = tree.items.find((p) => p.title === WORDS.leave);
    const leaveUrl = `${spaceUrl}/p/${leave.path}`;
    const channels = await call(anna.context, "GET", `/api/spaces/${space.id}/channels?limit=100`);
    const project = channels.items.find((c) => c.name === WORDS.project);
    const ticket = async (title) =>
      (
        await call(
          anna.context,
          "GET",
          `/api/tickets?space_id=${space.id}&q=${encodeURIComponent(title)}`,
        )
      ).items[0];
    const figures = await ticket(WORDS.figures);

    const stub = await mailStub();
    const connected = await call(anna.context, "POST", `/api/spaces/${space.id}/mailboxes`, {
      kind: "imap",
      address: "team@stub.example",
      label: WORDS.mailbox,
      username: stub.user,
      password: stub.password,
      imap_host: "localhost",
      imap_port: stub.imap_port,
      imap_security: "tls",
      smtp_host: "localhost",
      smtp_port: stub.smtp_port,
      smtp_security: "tls",
    });
    const box = await call(anna.context, "PATCH", `/api/mailboxes/${connected.mailbox.id}`, {
      intake: true,
      version: connected.mailbox.version,
    });
    await arrive({ from: WORDS.customer, subject: WORDS.subject, body: WORDS.body, id: "tour-1" });
    const fromMail = await eventually(() => ticket(WORDS.subject), "the ticket from the mail");

    if (WORDS.offer) {
      await driveStub("POST", "/_stub/files", {
        id: WORDS.folder.id,
        name: WORDS.folder.name,
        mime: "application/vnd.google-apps.folder",
        parents: ["root"],
      });
      await driveStub("POST", "/_stub/files", {
        id: WORDS.offer.id,
        name: WORDS.offer.name,
        mime: "application/vnd.google-apps.document",
        parents: [WORDS.folder.id],
        exports: { "text/markdown": WORDS.offerText },
      });
    }
    const started = await call(anna.context, "POST", `/api/spaces/${space.id}/drive-account`, {
      oauth_client_id: app.id,
      label: `${WORDS.space} Drive`,
    });
    // Anna's first page of the app stores her browser's time zone: left before the answer,
    // the next page would send it again at the old version (409, then once more).
    const zone = anna.page.waitForResponse(
      (r) => r.request().method() === "PATCH" && new URL(r.url()).pathname === "/api/auth/me",
    );
    await anna.page.goto(started.authorization_url);
    await expect(anna.page).toHaveURL(/\/drive\/connected/);
    await zone;
    await call(anna.context, "POST", `/api/tickets/${figures.number}/drive-links`, {
      account_id: started.account.id,
      file_id: WORDS.folder.id,
    });

    await anna.shot("spaces", {
      url: "/spaces",
      ready: (p) => expect(p.getByRole("link", { name: WORDS.space }).first()).toBeVisible(),
    });
    await anna.shot("space-wiki", {
      url: spaceUrl,
      ready: (p) => expect(p.getByRole("link", { name: WORDS.handbook }).first()).toBeVisible(),
    });
    await anna.shot("page", {
      url: leaveUrl,
      ready: (p) => expect(p.getByRole("heading", { name: WORDS.leave }).first()).toBeVisible(),
    });
    // Two people in one document: Ben writes in the table while Anna looks on.
    const together = await publishedPage(
      anna.context,
      space.id,
      WORDS.together.title,
      WORDS.together.md,
    );
    const togetherUrl = `${spaceUrl}/p/${together.path}?view=live`;
    const ben = await person(browser, findings, "ben", { email: BEN, password });
    await anna.page.goto(togetherUrl);
    await expect(anna.page.locator(".ProseMirror td").first()).toBeVisible();
    await ben.page.goto(togetherUrl);
    const text = ben.page.locator(".ProseMirror");
    await expect(text).toHaveAttribute("contenteditable", "true");
    await clickInto(ben.page, text, WORDS.together.cell);
    await toEndOfBlock(ben.page);
    await ben.page.keyboard.type(WORDS.together.typed);
    await anna.shot("page-live-editing", {
      ready: async (p) => {
        const cell = p.locator(".ProseMirror td", { hasText: WORDS.together.typed });
        await expect(cell).toContainText("Ben Berg"); // his cursor carries his name
        await expect(p.locator(".ProseMirror .katex").first()).toBeVisible();
      },
      full: false,
    });
    await ben.context.close();
    await anna.shot("page-discussion", {
      url: `${leaveUrl}?discussion=true`,
      ready: (p) =>
        expect(p.getByText(WORDS.partTime).filter({ visible: true }).first()).toBeVisible(),
      full: false,
    });
    const messages = await call(
      anna.context,
      "GET",
      `/api/conversations/${project.id}/messages?limit=100`,
    );
    const root = messages.items.find((m) => (m.reply_count ?? 0) > 0) ?? messages.items[0];
    await anna.shot("channel-thread", {
      url: `/c/${project.id}?thread=${root.id}`,
      ready: (p) =>
        expect(p.getByText(WORDS.reading).filter({ visible: true }).first()).toBeVisible(),
    });
    const dms = await call(anna.context, "GET", "/api/dms?limit=100");
    const withBen = dms.items.find((dm) => dm.participants.length <= 2);
    await anna.shot("direct-message", {
      url: `/c/${withBen.id}`,
      ready: (p) =>
        expect(p.getByText(WORDS.dmAsk).filter({ visible: true }).first()).toBeVisible(),
    });
    await anna.shot("activity", { url: "/activity" });
    await anna.shot("tickets", {
      url: `/tickets?space=${space.id}&who=all`,
      ready: (p) =>
        expect(p.getByText(WORDS.kickoff).filter({ visible: true }).first()).toBeVisible(),
    });
    await anna.shot("board", {
      url: `${spaceUrl}/board`,
      ready: (p) =>
        expect(p.getByText(WORDS.kickoff).filter({ visible: true }).first()).toBeVisible(),
    });
    await anna.shot("daily-view", {
      url: `${spaceUrl}/board?group=assignee`,
      ready: (p) => expect(p.getByText("Ben Berg").filter({ visible: true }).first()).toBeVisible(),
    });
    await anna.shot("sprints", {
      url: `${spaceUrl}/sprints`,
      ready: (p) =>
        expect(p.getByText(WORDS.sprint).filter({ visible: true }).first()).toBeVisible(),
    });
    await anna.shot("epics", {
      url: `${spaceUrl}/epics`,
      ready: (p) => expect(p.getByText(WORDS.epic).filter({ visible: true }).first()).toBeVisible(),
    });
    await anna.shot("ticket", {
      url: `/tickets/${figures.number}`,
      ready: (p) =>
        expect(p.getByText(WORDS.folder.name).filter({ visible: true }).first()).toBeVisible(),
    });
    await anna.shot("my-board", { url: "/my-board" });
    await anna.shot("calendar-month", {
      url: `/calendar?view=month&date=${DEMO_WEEK}`,
      ready: (p) =>
        expect(p.getByText(WORDS.weekly).filter({ visible: true }).first()).toBeVisible(),
    });
    await anna.shot("calendar-week", {
      url: `/calendar?view=week&date=${DEMO_WEEK}`,
      ready: (p) =>
        expect(p.getByText(WORDS.weekly).filter({ visible: true }).first()).toBeVisible(),
    });
    await anna.page
      .getByRole("button", { name: new RegExp(WORDS.weekly) })
      .first()
      .click();
    await anna.shot("calendar-event", {
      // What one may do comes with the event itself, the last thing to arrive.
      ready: (p) =>
        expect(
          p.getByRole("dialog").getByRole("button", { name: /^(Bearbeiten|Edit)$/ }),
        ).toBeVisible(),
      full: false,
    });
    await anna.page.keyboard.press("Escape");
    await anna.shot("connected-calendars", { url: "/calendar/accounts" });
    await anna.page.keyboard.press("Control+k");
    const palette = anna.page.getByRole("dialog");
    await palette.getByRole("combobox").or(palette.getByRole("textbox")).first().fill(WORDS.search);
    await anna.shot("search", {
      ready: () =>
        // The list of hits by its name: what was opened recently names the epic too.
        expect(palette.getByRole("listbox", { name: /^(Treffer|Results)$/ })).toBeVisible(),
      full: false,
    });
    await anna.page.keyboard.press("Escape");
    const listed = await call(anna.context, "GET", `/api/mailboxes/${box.id}/messages?limit=10`);
    await anna.shot("mail", {
      url: `/mail?mailbox=${box.id}&mail=${encodeURIComponent(listed.items[0].remote_id)}`,
      ready: (p) =>
        expect(
          p
            .getByText(/kick-off|Kick-off/)
            .filter({ visible: true })
            .first(),
        ).toBeVisible(),
    });
    await anna.shot("ticket-from-mail", {
      url: `/tickets/${fromMail.number}`,
      ready: (p) =>
        expect(p.getByText(WORDS.subject).filter({ visible: true }).first()).toBeVisible(),
    });
    // The demo the administration loads makes no automation (it never starts a run), so
    // Anna sets up two here, as `backend/app/demo/automations.py` does: neither runs.
    const otto = (await call(owner.context, "GET", "/api/agents?limit=100")).items.find(
      (a) => a.name === "Otto",
    );
    await call(anna.context, "POST", "/api/automations", {
      agent_id: otto.id,
      place: { type: "channel", conversation_id: project.id },
      instruction: WORDS.summarise,
      schedule: { kind: "recurring", cron: "0 8 * * 1-5", time_zone: "Europe/Berlin" },
    });
    const weekly = await call(anna.context, "POST", "/api/automations", {
      agent_id: otto.id,
      place: { type: "channel", conversation_id: project.id },
      instruction: WORDS.reminder,
      schedule: { kind: "recurring", cron: "0 16 * * 5", time_zone: "Europe/Berlin" },
    });
    await call(anna.context, "POST", `/api/automations/${weekly.id}/pause`, {
      version: weekly.version,
    });
    await anna.shot("automations", {
      url: `${spaceUrl}/automations`,
      ready: (p) => expect(p.getByTestId("automation-row")).toHaveCount(2),
    });
    await anna.shot("profile", { url: "/profile" });
    await anna.shot("access-tokens", { url: "/profile/tokens" });

    // --- The owner: agents, skills, automations, runs and the administration.
    const agents = await call(owner.context, "GET", "/api/agents?limit=100");
    const hilda = agents.items.find((a) => a.name === "Hilda");
    await owner.shot("agents", {
      url: "/admin/agents",
      ready: (p) => expect(p.getByText("Hilda").filter({ visible: true }).first()).toBeVisible(),
    });
    await owner.shot("agent", {
      url: `/admin/agents/${hilda.id}`,
      ready: (p) => expect(p.getByText("Hilda").filter({ visible: true }).first()).toBeVisible(),
    });
    await owner.page.goto("/admin/skills");
    await owner.page.getByRole("button", { name: WORDS.library }).first().click();
    await owner.shot("skill-library", {
      ready: (p) => expect(p.getByRole("dialog", { name: WORDS.libraryDialog })).toBeVisible(),
      full: false,
    });
    await owner.page.keyboard.press("Escape");
    await owner.shot("administration", { url: "/admin" });
    await owner.shot("integrations", { url: "/admin/integrations" });
    await owner.shot("ai-connections", { url: "/admin/ai" });
    await owner.shot("system", { url: "/admin/system" });

    // --- The dark theme and a phone.
    const dark = await person(
      browser,
      findings,
      "anna-dark",
      { email: ANNA, password },
      {
        colorScheme: "dark",
      },
    );
    await dark.shot("dark-board", {
      url: `${spaceUrl}/board`,
      ready: (p) =>
        expect(p.getByText(WORDS.kickoff).filter({ visible: true }).first()).toBeVisible(),
    });
    const phone = await person(
      browser,
      findings,
      "anna-phone",
      { email: ANNA, password },
      {
        viewport: { width: 390, height: 844 },
        isMobile: true,
        hasTouch: true,
      },
    );
    await phone.shot("phone-channel", {
      url: `/c/${project.id}`,
      ready: (p) =>
        expect(
          p
            .getByText(/Kick-off/)
            .filter({ visible: true })
            .first(),
        ).toBeVisible(),
      full: false,
    });

    // --- A file at the page "Leave", turned into Markdown by the worker (plan M5 rest
    // Task 7): appended last, so the earlier pictures keep their numbers.
    await anna.shot("attachment-preview", {
      url: leaveUrl,
      ready: async (p) => {
        await expect(p.getByText(WORDS.converted).filter({ visible: true }).first()).toBeVisible({
          timeout: 90_000,
        });
        await p.getByRole("button", { name: WORDS.preview(WORDS.table) }).click();
        const dialog = p.getByRole("dialog", { name: WORDS.previewDialog(WORDS.table) });
        await expect(dialog.getByRole("table")).toBeVisible();
      },
      full: false,
    });

    // --- Views the documents' guides show (docs/ADMINISTRATION.md and the topic
    // documents), appended so the earlier pictures keep their numbers: the people, a
    // space's settings, a page's versions, the Drive search, a reply drafted in the
    // app, an agent asking for a release, the backup page, the audit log and sign-in.
    await owner.shot("people", {
      url: "/admin/users",
      ready: (p) => expect(p.getByText(ANNA).filter({ visible: true }).first()).toBeVisible(),
    });
    await owner.shot("space-settings", {
      url: `${spaceUrl}/settings`,
      ready: (p) => expect(p.getByText("Ben Berg").filter({ visible: true }).first()).toBeVisible(),
    });
    await anna.shot("page-versions", {
      url: `${leaveUrl}?view=versions`,
      ready: (p) => expect(p.getByRole("heading", { name: WORDS.leave }).first()).toBeVisible(),
    });
    await anna.shot("drive-search", {
      url: `/drive/search?q=${encodeURIComponent(WORDS.search)}`,
      ready: (p) =>
        expect(p.getByText(WORDS.offerName).filter({ visible: true }).first()).toBeVisible(),
    });
    const reply = await call(
      anna.context,
      "POST",
      `/api/mailboxes/${box.id}/messages/${encodeURIComponent(listed.items[0].remote_id)}/reply`,
      { all: false },
    );
    await anna.shot("mail-draft", {
      url: `/mail?mailbox=${box.id}&draft=${reply.id}`,
      ready: (p) =>
        expect(p.getByLabel(WORDS.subjectLabel, { exact: true })).toHaveValue(
          new RegExp(WORDS.subject),
        ),
    });
    // Otto asks before he creates a ticket: his grant for it is "confirm".
    await grant(owner.context, otto.id, "create_ticket", "confirm");
    await scriptStub(anna.context.request, {
      replies: [
        {
          tool_calls: [
            {
              name: "create_ticket",
              arguments: { space_id: space.id, title: WORDS.agentTicket },
            },
          ],
        },
      ],
    });
    const ottoDm = await call(anna.context, "POST", "/api/dms", { agent_id: otto.id });
    await post(anna.context, ottoDm.id, WORDS.agentAsk);
    await anna.shot("agent-release", {
      url: `/c/${ottoDm.id}`,
      ready: (p) =>
        expect(p.getByText(WORDS.pending).filter({ visible: true }).first()).toBeVisible({
          timeout: 60_000,
        }),
    });
    await owner.shot("backup", {
      url: "/admin/backup",
      ready: (p) =>
        expect(
          p
            .getByText(/herd-\d{8}T/)
            .filter({ visible: true })
            .first(),
        ).toBeVisible(),
    });
    await owner.shot("audit", { url: "/admin/audit" });
    await owner.shot("sign-in-providers", { url: "/admin/sign-in" });
    // A connection to a model on the same computer, filled in as docs/AI.md "A language
    // model on your own machine" says, and left unsaved (nothing listens there).
    await owner.page.goto("/admin/ai");
    await owner.page.getByRole("button", { name: WORDS.connection.open }).first().click();
    const words = WORDS.connection;
    const form = owner.page.getByRole("dialog", { name: words.open });
    await form.getByLabel(words.name, { exact: true }).fill(words.title);
    await form.getByLabel(words.kind, { exact: true }).selectOption({ label: words.local });
    await form
      .getByLabel(words.baseUrl, { exact: true })
      .fill("http://host.docker.internal:11434/v1");
    await form.getByRole("radio", { name: words.noKey }).check();
    await form.getByLabel(words.models, { exact: true }).fill("qwen4:35b-a3b");
    await form.getByLabel(words.location, { exact: true }).selectOption({ label: words.local });
    await owner.shot("ai-connection-local", {
      ready: (p) => expect(p.getByRole("dialog", { name: words.open })).toBeVisible(),
      full: false,
    });
    await owner.page.keyboard.press("Escape");

    // --- The team's profiles, a space's files and one's own space, appended for the
    // same reason.
    const people = await call(anna.context, "GET", "/api/people?q=Ben");
    await anna.shot("team", {
      url: "/team",
      ready: (p) => expect(p.getByRole("main").getByText("Ben Berg")).toBeVisible(),
    });
    await anna.shot("team-profile", {
      url: `/team/${people.items[0].id}`,
      ready: (p) => expect(p.getByRole("heading", { name: "Ben Berg", level: 1 })).toBeVisible(),
    });
    await anna.shot("space-files", {
      url: `${spaceUrl}/files`,
      ready: (p) => expect(p.getByRole("main").getByRole("listitem")).toHaveCount(3),
    });
    const own = spaces.items.find((s) => s.kind === "personal");
    await anna.shot("own-space", { url: `/spaces/${own.id}` });

    // The model for the search by meaning, offered and not pressed (nothing is fetched).
    await owner.shot("search-model", {
      url: "/admin/ai/index",
      ready: (p) => expect(p.getByRole("button", { name: WORDS.installModel })).toBeEnabled(),
    });

    const boards = await call(anna.context, "GET", `/api/spaces/${space.id}/boards`);
    await anna.shot("whiteboard", {
      url: `${spaceUrl}/whiteboards/${boards.items[0].id}`,
      ready: (p) => expect(p.locator(".react-flow__edge")).toHaveCount(1),
      full: false,
    });
    await anna.page.getByRole("button", { name: WORDS.play }).click();
    await anna.shot("whiteboard-playing", {
      ready: (p) => expect(p.getByRole("dialog").locator(".board-note").first()).toBeVisible(),
      full: false,
    });

    // --- What the header, the board and the page tree offer since 1.6.0, the AI chat and
    // what a space's menu connects, appended for the same reason.
    const handbook = tree.items.find((p) => p.title === WORDS.handbook);
    await call(anna.context, "PUT", `/api/favorites/page/${handbook.id}`);
    await call(anna.context, "PUT", `/api/favorites/ticket/${figures.id}`);
    await anna.page.goto(`${spaceUrl}/p/${handbook.path}`);
    await anna.page.getByRole("button", { name: WORDS.quickMenu }).click();
    await anna.shot("quick-access", {
      ready: async (p) => {
        const menu = p.getByRole("menu");
        await expect(menu.getByText(WORDS.figures).first()).toBeVisible();
        await expect(
          menu.getByRole("group", { name: WORDS.recent }).getByRole("menuitem").nth(2),
        ).toBeVisible();
      },
      full: false,
    });
    await anna.page.keyboard.press("Escape");

    await anna.page.setViewportSize({ width: 1600, height: 900 });
    await anna.shot("ticket-beside-board", {
      url: `${spaceUrl}/board?ticket=${figures.number}`,
      ready: async (p) => {
        const panel = p.getByRole("complementary", { name: new RegExp(figures.key) });
        await expect(panel.getByRole("heading", { name: WORDS.figures })).toBeVisible();
      },
      full: false,
    });
    await anna.page.setViewportSize({ width: 1440, height: 900 });

    await anna.page.goto(`${spaceUrl}/p/${handbook.path}`);
    await anna.page.getByRole("button", { name: WORDS.newPage.open, exact: true }).click();
    await anna.page.getByRole("menuitem", { name: WORDS.newPage.page, exact: true }).click();
    const fresh = anna.page.getByRole("dialog", { name: WORDS.newPage.dialog });
    await fresh.getByLabel(WORDS.newPage.title, { exact: true }).fill(WORDS.newPageTitle);
    await fresh.getByLabel(WORDS.template.label).selectOption({ label: WORDS.template.choice });
    await anna.shot("page-template", { ready: () => expect(fresh).toBeVisible(), full: false });
    await anna.page.keyboard.press("Escape");

    await call(anna.context, "PUT", `/api/pages/${handbook.id}/watch`, { with_children: true });
    await anna.page.reload();
    await anna.page.getByRole("button", { name: WORDS.watch.on }).click();
    await anna.shot("page-watch", {
      ready: (p) =>
        expect(p.getByRole("menuitemradio", { name: WORDS.watch.branch })).toBeChecked(),
      full: false,
    });
    await anna.page.keyboard.press("Escape");

    // The stub cannot know the file's address, so the file is made in a chat of its own.
    const chat = WORDS.chat;
    const table = {
      name: chat.sheet,
      columns: [
        { title: chat.columns[0] },
        { title: chat.columns[1], format: "date" },
        { title: chat.columns[2], format: "integer", total: true },
      ],
      rows: [
        ["Anna", "2027-02-01", 5],
        ["Ben", "2027-03-15", 10],
      ],
      total_label: chat.total,
    };
    await scriptStub(anna.context.request, {
      replies: [
        {
          tool_calls: [
            { name: "create_spreadsheet", arguments: { title: chat.file, sheets: [table] } },
          ],
        },
        { content: chat.file },
      ],
    });
    const aside = await call(anna.context, "POST", "/api/assistant/chats");
    await post(anna.context, aside.id, chat.table);
    const sheet = await eventually(
      async () =>
        (
          await call(
            anna.context,
            "GET",
            `/api/spaces/${own.id}/files?q=${encodeURIComponent(chat.file)}`,
          )
        ).items[0],
      "the Excel file",
    );
    await scriptStub(anna.context.request, {
      replies: [
        { tool_calls: [{ name: "search", arguments: { query: WORDS.leave } }] },
        { content: chat.answer(leaveUrl) },
        { content: chat.made(`/api/attachments/${sheet.id}`) },
      ],
    });
    await anna.page.goto("/chat");
    const field = anna.page.getByRole("textbox", { name: chat.composer });
    await field.fill(chat.ask);
    await field.press("Enter");
    await expect(anna.page.getByRole("article").getByText(chat.said)).toBeVisible({
      timeout: 60_000,
    });
    await anna.page.getByRole("textbox", { name: chat.composer }).fill(chat.table);
    await anna.page.getByRole("textbox", { name: chat.composer }).press("Enter");
    await anna.shot("ai-chat", {
      ready: (p) =>
        expect(p.getByRole("link", { name: `${chat.file}.xlsx` })).toBeVisible({ timeout: 60_000 }),
      full: false,
    });

    const switches = await call(owner.context, "GET", "/api/admin/integration-settings");
    await call(owner.context, "PUT", "/api/admin/integration-settings", {
      obsidian_enabled: true,
      version: switches.version,
    });
    for (const [name, words] of [
      ["wiki-care", WORDS.care],
      ["obsidian", WORDS.obsidian],
    ]) {
      await anna.page.goto(`/spaces/${own.id}`);
      await anna.page.getByRole("button", { name: WORDS.spaceMenu }).click();
      await anna.page.getByRole("menuitem", { name: words.menu }).click();
      await anna.shot(name, {
        ready: (p) => expect(p.getByRole("dialog", { name: words.dialog })).toBeVisible(),
        full: false,
      });
    }
    await owner.shot("ai-chat-settings", { url: "/admin/assistant" });
  } finally {
    const out = findings.write();
    console.log(`tour: ${out.shots.length} pictures, ${out.findings.length} findings`);
    for (const f of out.findings) console.log(`  [${f.station}] ${f.kind}: ${f.detail}`);
    expect(out.findings, "nothing went wrong on the way").toEqual([]);
  }
});
