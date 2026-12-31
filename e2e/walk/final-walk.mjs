// The walk through the whole app with the demo data (plan Schlusspaket Task 12, A1):
// a fresh installation, the owner loads the demo data through the administration
// (the password from HERD_WALK_PASSWORD only; the field is empty in every picture), then
// the owner, Anna (moderator), Ben (editor) and Clara (reader) go through every area,
// each station a picture once a named element shows. A few views again in English, in
// the dark theme and 390 px wide. What goes wrong on the way (console errors, failed
// requests) lands in `walk-findings.json` beside the pictures; the read probe as Clara
// must find nothing of a space she does not read. Started with `npm run walk`.
import { expect, test } from "@playwright/test";
import { standardAssignment, stubConnection } from "../tests/ai-helpers.mjs";
import { call, OWNER, signIn } from "../tests/helpers.mjs";
import { mcpSwitch } from "../tests/mcp-helpers.mjs";
import { Findings, station, walkPassword, watch } from "./walk-helpers.mjs";

const DEMO = {
  anna: "anna.nord@demo.example",
  ben: "ben.berg@demo.example",
  clara: "clara.klein@demo.example",
};
// The read probe: a space Clara is no member of, with a word nothing else holds.
const SECRET_SPACE = "Vorstand";
const SECRET_WORD = "Zitronenfalter";
const NOT_FOUND = (pattern) => [[404, pattern]];

// The demo's calendar week begins next Monday (`app/demo/calendar.next_monday`).
const DEMO_WEEK = (() => {
  const today = new Date();
  const day = new Date(Date.UTC(today.getFullYear(), today.getMonth(), today.getDate()));
  day.setUTCDate(day.getUTCDate() + (8 - (day.getUTCDay() || 7)));
  return day.toISOString().slice(0, 10);
})();

let n = 0;
const next = (name) => `${String(++n).padStart(2, "0")}-${name}`;

/** The signed-in person's language, as the profile saves it. */
async function chooseLocale(context, locale) {
  const me = await call(context, "GET", "/api/auth/me");
  await call(context, "PATCH", "/api/auth/me", { locale, version: me.user.version });
}

/** A person's own browser context, page and watcher. */
async function person(browser, findings, who, credentials, options = {}) {
  const { english: _english, ...contextOptions } = options;
  const context = await browser.newContext(contextOptions);
  if (credentials) await signIn(context, credentials);
  // The profile's language wins over the browser's stored one, so English is chosen there.
  if (options.english) await chooseLocale(context, "en");
  const page = await context.newPage();
  const state = watch(page, findings, who);
  const shot = (name, opts) => station(page, state, findings, next(name), opts);
  return { context, page, state, shot };
}

async function ids(context) {
  const spaces = await call(context, "GET", "/api/spaces?limit=100");
  const space = spaces.items.find((s) => s.name === "Team Nord");
  expect(space, "Team Nord is listed").toBeTruthy();
  const tree = await call(context, "GET", `/api/spaces/${space.id}/pages/tree?limit=100`);
  const leave = tree.items.find((p) => p.title === "Urlaub");
  const channels = await call(context, "GET", `/api/spaces/${space.id}/channels?limit=100`);
  const kranich = channels.items.find((c) => c.name === "projekt-kranich");
  const ticket = async (title) =>
    (await call(context, "GET", `/api/tickets?space_id=${space.id}&q=${encodeURIComponent(title)}`))
      .items[0];
  return { space, leave, kranich, ticket };
}

async function threadRoot(context, conversationId) {
  const page = await call(
    context,
    "GET",
    `/api/conversations/${conversationId}/messages?limit=100`,
  );
  return page.items.find((m) => (m.reply_count ?? 0) > 0) ?? page.items[0];
}

test("the whole app with the demo data", async ({ browser }) => {
  const password = walkPassword();
  const findings = new Findings();
  try {
    // --- The owner: a model for everyone, then the demo data from the administration.
    const owner = await person(browser, findings, "owner");
    await owner.shot("anmeldung-formular", {
      url: "/login",
      ready: (p) => expect(p.getByLabel(/E-Mail/).first()).toBeVisible(),
    });
    await signIn(owner.context, OWNER);
    await standardAssignment(owner.context, await stubConnection(owner.context, "Stub"));
    // Access tokens are offered only while the organisation allows them (profile station).
    await mcpSwitch(owner.context, true);

    const section = owner.page.getByRole("region", { name: "Demo-Daten" });
    await owner.shot("sicherung-demo-frisch", {
      url: "/admin/backup",
      ready: () =>
        expect(section.getByRole("button", { name: "Demo-Daten laden …" })).toBeVisible(),
    });
    await section.getByRole("button", { name: "Demo-Daten laden …" }).click();
    const dialog = owner.page.getByRole("dialog", { name: "Demo-Daten laden" });
    await owner.shot("sicherung-demo-dialog", {
      ready: () => expect(dialog.getByLabel("Passwort der Demo-Personen")).toHaveValue(""),
      full: false,
    });
    await dialog.getByLabel("Passwort der Demo-Personen").fill(password);
    await dialog.getByRole("button", { name: "Demo-Daten laden" }).click();
    await expect(dialog).toBeHidden();
    await owner.shot("sicherung-demo-laeuft", {
      ready: () =>
        expect(section.getByText(/Die Demo-Daten werden geladen|enthält Demo-Daten/)).toBeVisible(),
    });
    await expect(section.getByText(/Diese Installation enthält Demo-Daten/)).toBeVisible({
      timeout: 600_000,
    });
    await owner.shot("sicherung-demo-fertig", {
      ready: () => expect(section.getByText(DEMO.anna)).toBeVisible(),
    });

    // The read probe's space: the owner's, without Clara.
    const secret = await call(owner.context, "POST", "/api/spaces", {
      name: SECRET_SPACE,
      kind: "team",
    });
    const draft = await call(owner.context, "POST", `/api/spaces/${secret.id}/pages`, {
      title: `Gehaltsrunde ${SECRET_WORD}`,
      content_md: `Vertraulich: ${SECRET_WORD}.`,
    });
    await call(owner.context, "POST", `/api/pages/${draft.id}/publish`, { version: draft.version });
    const secretTicket = await call(owner.context, "POST", `/api/spaces/${secret.id}/tickets`, {
      title: `Budget ${SECRET_WORD}`,
    });

    // --- Anna, moderator of „Team Nord“.
    const anna = await person(browser, findings, "anna", { email: DEMO.anna, password });
    const at = await ids(anna.context);
    const spaceUrl = `/spaces/${at.space.id}`;
    const leaveUrl = `${spaceUrl}/p/${at.leave.path}`;
    await anna.shot("bereiche-liste", {
      url: "/spaces",
      ready: (p) => expect(p.getByRole("link", { name: /Team Nord/ }).first()).toBeVisible(),
    });
    await anna.shot("team-nord-seiten", {
      url: spaceUrl,
      ready: (p) => expect(p.getByText("Handbuch").filter({ visible: true }).first()).toBeVisible(),
    });
    await anna.shot("team-nord-seite", {
      url: leaveUrl,
      ready: (p) => expect(p.getByRole("heading", { name: "Urlaub" }).first()).toBeVisible(),
    });
    await anna.shot("team-nord-anhang-vorschau", {
      url: leaveUrl,
      ready: async (p) => {
        // The demo's files are converted by the worker within a round or two.
        const done = p
          .getByText("Text ist lesbar und durchsuchbar")
          .filter({ visible: true })
          .first();
        await expect(done).toBeVisible({ timeout: 90_000 });
        await p.getByRole("button", { name: "Vorschau von urlaubsplan.csv" }).click();
        const dialog = p.getByRole("dialog", { name: "Vorschau: urlaubsplan.csv" });
        await expect(dialog.getByRole("table")).toBeVisible();
      },
      full: false,
    });
    await anna.page.keyboard.press("Escape");
    await anna.shot("team-nord-bearbeiten", {
      url: `${leaveUrl}?view=edit`,
      ready: (p) => expect(p.getByRole("textbox").first()).toBeVisible(),
    });
    await anna.shot("team-nord-live-bearbeiten", {
      url: `${leaveUrl}?view=live`,
      ready: (p) => expect(p.locator(".ProseMirror").first()).toBeVisible(),
    });
    await anna.shot("team-nord-versionen", {
      url: `${leaveUrl}?view=versions`,
      ready: (p) =>
        expect(
          p
            .getByText(/Version/)
            .filter({ visible: true })
            .first(),
        ).toBeVisible(),
    });
    await anna.shot("team-nord-seitendiskussion", {
      url: `${leaveUrl}?discussion=true`,
      ready: (p) =>
        expect(
          p
            .getByText(/gilt die Regel auch für Teilzeit/)
            .filter({ visible: true })
            .first(),
        ).toBeVisible(),
      full: false, // the panel is as tall as the window: a taller window only stretches it
    });
    await anna.shot("team-nord-mitglieder", {
      url: `${spaceUrl}/settings`,
      ready: (p) =>
        expect(p.getByText("Clara Klein").filter({ visible: true }).first()).toBeVisible(),
      allow: NOT_FOUND(/\/drive-account$/), // „no connection“ answers 404 by design
    });
    const root = await threadRoot(anna.context, at.kranich.id);
    await anna.shot("kanal-mit-thread", {
      url: `/c/${at.kranich.id}?thread=${root.id}`,
      ready: (p) =>
        expect(
          p
            .getByText(/Regel für uns: Es zählt immer der Tag/)
            .filter({ visible: true })
            .first(),
        ).toBeVisible(),
    });
    const dms = await call(anna.context, "GET", "/api/dms?limit=100");
    const withBen = dms.items.find((dm) => dm.participants.length <= 2);
    await anna.shot("direktnachricht", {
      url: `/c/${withBen.id}`,
      ready: (p) =>
        expect(
          p
            .getByText(/wegen des Budgets/)
            .filter({ visible: true })
            .first(),
        ).toBeVisible(),
    });
    await anna.shot("aktivitaet", { url: "/activity" });
    await anna.shot("tickets-liste", {
      url: `/tickets?space=${at.space.id}&who=all`,
      ready: (p) =>
        expect(p.getByText("Kick-off vorbereiten").filter({ visible: true }).first()).toBeVisible(),
    });
    await anna.shot("tickets-board", {
      url: `${spaceUrl}/board`,
      ready: (p) =>
        expect(
          p.getByText("Protokollvorlage anlegen").filter({ visible: true }).first(),
        ).toBeVisible(),
    });
    await anna.shot("tickets-tagesansicht", {
      url: `${spaceUrl}/board?group=assignee`,
      ready: (p) => expect(p.getByText("Ben Berg").filter({ visible: true }).first()).toBeVisible(),
    });
    await anna.shot("tickets-sprints", {
      url: `${spaceUrl}/sprints`,
      ready: (p) =>
        expect(p.getByText("Sprint 46").filter({ visible: true }).first()).toBeVisible(),
    });
    await anna.shot("tickets-vorrat", {
      url: `${spaceUrl}/backlog`,
      ready: (p) =>
        expect(
          p
            .getByText(/Folien für den Kick-off/)
            .filter({ visible: true })
            .first(),
        ).toBeVisible(),
    });
    await anna.shot("tickets-epics", {
      url: `${spaceUrl}/epics`,
      ready: (p) =>
        expect(p.getByText("Projekt Kranich").filter({ visible: true }).first()).toBeVisible(),
    });
    const figures = await at.ticket("Zahlen für das erste Quartal sammeln");
    await anna.shot("ticket-mit-thread", {
      url: `/tickets/${figures.number}`,
      ready: (p) =>
        expect(
          p.getByRole("heading", { name: /Zahlen für das erste Quartal/ }).first(),
        ).toBeVisible(),
    });
    await anna.shot("mein-board", { url: "/my-board" });
    await anna.shot("kalender-monat", {
      url: `/calendar?view=month&date=${DEMO_WEEK}`,
      ready: (p) =>
        expect(p.getByText("Wochenrunde").filter({ visible: true }).first()).toBeVisible(),
    });
    await anna.shot("kalender-woche", {
      url: `/calendar?view=week&date=${DEMO_WEEK}`,
      ready: (p) =>
        expect(p.getByText("Wochenrunde").filter({ visible: true }).first()).toBeVisible(),
    });
    await anna.shot("kalender-agenda", {
      url: "/calendar?view=agenda",
      ready: (p) =>
        expect(p.getByText("Wochenrunde").filter({ visible: true }).first()).toBeVisible(),
    });
    await anna.page
      .getByRole("button", { name: /Wochenrunde/ })
      .first()
      .click();
    const event = anna.page.getByRole("dialog");
    await anna.shot("kalender-termin", {
      ready: () =>
        expect(event.getByRole("button", { name: "Bearbeiten", exact: true })).toBeVisible(),
      full: false,
    });
    await event.getByRole("button", { name: "Bearbeiten", exact: true }).click();
    await anna.shot("kalender-serie-bearbeiten", {
      ready: () => expect(event.getByRole("button", { name: /Speichern/ })).toBeVisible(),
      full: false,
    });
    await anna.page.keyboard.press("Escape");
    await anna.page.goto(spaceUrl);
    await expect(anna.page.getByText("Handbuch").filter({ visible: true }).first()).toBeVisible();
    await anna.page.keyboard.press("Control+k");
    const palette = anna.page.getByRole("dialog");
    await palette.getByRole("combobox").or(palette.getByRole("textbox")).first().fill("Kranich");
    await anna.shot("suche", {
      ready: () =>
        expect(
          palette
            .getByText(/Projekt Kranich/)
            .filter({ visible: true })
            .first(),
        ).toBeVisible(),
      full: false,
    });
    await anna.page.keyboard.press("Escape");
    await anna.shot("profil", { url: "/profile" });
    await anna.shot("team", {
      url: "/team",
      ready: (p) => expect(p.getByRole("main").getByText("Ben Berg")).toBeVisible(),
    });
    await anna.page
      .getByRole("main")
      .getByRole("link", { name: /Ben Berg/ })
      .click();
    await anna.shot("team-profil", {
      ready: (p) => expect(p.getByRole("heading", { name: "Ben Berg", level: 1 })).toBeVisible(),
    });
    await anna.shot("bereich-dateien", {
      url: `${spaceUrl}/files`,
      ready: (p) => expect(p.getByRole("main").getByRole("listitem")).toHaveCount(3),
    });
    await anna.shot("profil-zugangstoken", { url: "/profile/tokens" });

    // --- Ben, editor.
    const ben = await person(browser, findings, "ben", { email: DEMO.ben, password });
    await ben.shot("ben-mein-board", {
      url: "/my-board",
      ready: (p) =>
        expect(
          p
            .getByText(/Protokollvorlage anlegen|Zahlen für das erste Quartal/)
            .filter({ visible: true })
            .first(),
        ).toBeVisible(),
    });
    await ben.shot("ben-tickets", { url: "/tickets" });
    await ben.shot("ben-seite-bearbeiten", {
      url: `${leaveUrl}?view=edit`,
      ready: (p) => expect(p.getByRole("textbox").first()).toBeVisible(),
    });
    await ben.shot("ben-aktivitaet", { url: "/activity" });

    // --- Clara, reader: what she reads, and nothing of „Vorstand“.
    const clara = await person(browser, findings, "clara", { email: DEMO.clara, password });
    await clara.shot("clara-bereiche", {
      url: "/spaces",
      ready: (p) => expect(p.getByRole("link", { name: /Team Nord/ }).first()).toBeVisible(),
    });
    await expect(clara.page.getByText(SECRET_SPACE)).toHaveCount(0);
    await clara.shot("clara-seite-lesen", {
      url: leaveUrl,
      ready: (p) => expect(p.getByRole("heading", { name: "Urlaub" }).first()).toBeVisible(),
    });
    await clara.shot("clara-tickets", {
      url: "/tickets?who=all",
      ready: (p) =>
        expect(p.getByText("Kick-off vorbereiten").filter({ visible: true }).first()).toBeVisible(),
    });
    await expect(clara.page.getByText(SECRET_WORD)).toHaveCount(0);
    await clara.page.keyboard.press("Control+k");
    const claraPalette = clara.page.getByRole("dialog");
    await claraPalette
      .getByRole("combobox")
      .or(claraPalette.getByRole("textbox"))
      .first()
      .fill(SECRET_WORD);
    await clara.shot("clara-leseprobe-suche", {
      ready: () =>
        expect(
          claraPalette.getByText(/Keine Treffer|Nichts gefunden|keine/i).first(),
        ).toBeVisible(),
      full: false,
    });
    // Only her own input holds the word; no hit names it.
    await expect(claraPalette.getByText(SECRET_WORD, { exact: false })).toHaveCount(0);
    await clara.page.keyboard.press("Escape");
    const search = await call(clara.context, "GET", `/api/search?q=${SECRET_WORD}`);
    expect(search.items, "Clara's search finds nothing of Vorstand").toHaveLength(0);
    const tickets = await call(clara.context, "GET", `/api/tickets?q=${SECRET_WORD}`);
    expect(tickets.items).toHaveLength(0);
    const unseen = await clara.context.request.get(`/api/tickets/${secretTicket.number}`);
    expect(unseen.status()).toBe(404);
    const unseenSpace = await clara.context.request.get(`/api/spaces/${secret.id}`);
    expect(unseenSpace.status()).toBe(404);
    await clara.shot("clara-fremdes-ticket", {
      hidden: true,
      url: `/tickets/${secretTicket.number}`,
      ready: (p) =>
        expect(
          p
            .getByText(/nicht gefunden|gibt es nicht/i)
            .filter({ visible: true })
            .first(),
        ).toBeVisible(),
      allow: NOT_FOUND(/^\/api\/tickets\/\d+/),
    });
    await clara.shot("clara-verwaltung-verborgen", {
      hidden: true,
      url: "/admin",
      ready: (p) =>
        expect(
          p
            .getByText(/nicht gefunden|gibt es nicht/i)
            .filter({ visible: true })
            .first(),
        ).toBeVisible(),
    });

    // --- The owner: agents, skills, automations and every page of the administration.
    const agents = await call(owner.context, "GET", "/api/agents?limit=100");
    const hilda = agents.items.find((a) => a.name === "Hilda");
    await owner.shot("agenten-liste", {
      url: "/admin/agents",
      ready: (p) => expect(p.getByText("Hilda").filter({ visible: true }).first()).toBeVisible(),
    });
    await owner.shot("agent-mit-skills", {
      url: `/admin/agents/${hilda.id}`,
      ready: (p) =>
        expect(p.getByText("policy-lookup").filter({ visible: true }).first()).toBeVisible(),
    });
    await owner.shot("skills-verwaltung", { url: "/admin/skills" });
    await owner.page.getByRole("button", { name: "Aus Bibliothek …" }).first().click();
    await owner.shot("skill-bibliothek", {
      ready: (p) => expect(p.getByRole("dialog", { name: "Skill-Bibliothek" })).toBeVisible(),
      full: false,
    });
    await owner.page.keyboard.press("Escape");
    await owner.shot("automationen", { url: "/automations" });
    await owner.shot("freigaben", { url: "/approvals" });
    await owner.shot("laeufe", { url: "/runs" });
    for (const [name, url] of [
      ["verwaltung-uebersicht", "/admin"],
      ["verwaltung-personen", "/admin/users"],
      ["verwaltung-anmeldung", "/admin/sign-in"],
      ["verwaltung-gruppen", "/admin/groups"],
      ["verwaltung-tags", "/admin/tags"],
      ["verwaltung-protokoll", "/admin/audit"],
      ["verwaltung-dm-einsicht", "/admin/dm-inspect"],
      ["verwaltung-integrationen", "/admin/integrations"],
      ["verwaltung-kalender", "/admin/calendar"],
      ["verwaltung-ki-verbindungen", "/admin/ai"],
      ["verwaltung-ki-zuweisung", "/admin/ai/assignments"],
      ["verwaltung-ki-nutzung", "/admin/ai/usage"],
      ["verwaltung-ki-budgets", "/admin/ai/budgets"],
      ["verwaltung-mcp", "/admin/ai/mcp"],
      ["verwaltung-mcp-server", "/admin/ai/mcp-servers"],
      ["verwaltung-konnektoren", "/admin/ai/connectors"],
      ["verwaltung-katalog", "/admin/ai/catalog"],
      ["verwaltung-system", "/admin/system"],
      ["verwaltung-sicherung", "/admin/backup"],
    ]) {
      await owner.shot(name, { url });
    }

    // --- Five views in English, five in the dark theme, three 390 px wide (Anna).
    const english = await person(
      browser,
      findings,
      "anna-en",
      { email: DEMO.anna, password },
      {
        english: true,
        locale: "en-GB",
      },
    );
    for (const [name, url] of [
      ["en-bereiche", "/spaces"],
      ["en-tickets-board", `${spaceUrl}/board`],
      ["en-kalender-woche", `/calendar?view=week&date=${DEMO_WEEK}`],
      ["en-aktivitaet", "/activity"],
      ["en-profil", "/profile"],
    ]) {
      await english.shot(name, { url });
    }
    await chooseLocale(english.context, "de");
    const dark = await person(
      browser,
      findings,
      "anna-dark",
      { email: DEMO.anna, password },
      {
        colorScheme: "dark",
      },
    );
    for (const [name, url] of [
      ["dunkel-seite", leaveUrl],
      ["dunkel-kanal", `/c/${at.kranich.id}`],
      ["dunkel-board", `${spaceUrl}/board`],
      ["dunkel-kalender-monat", `/calendar?view=month&date=${DEMO_WEEK}`],
    ]) {
      await dark.shot(name, { url });
    }
    // The backup page is the owner's alone.
    const ownerDark = await person(browser, findings, "owner-dark", OWNER, { colorScheme: "dark" });
    await ownerDark.shot("dunkel-sicherung", { url: "/admin/backup" });
    const narrow = await person(
      browser,
      findings,
      "anna-390",
      { email: DEMO.anna, password },
      {
        viewport: { width: 390, height: 844 },
        isMobile: true,
        hasTouch: true,
      },
    );
    for (const [name, url] of [
      ["schmal-bereich", spaceUrl],
      ["schmal-aufgabe", `/tickets/${figures.number}`],
      ["schmal-kalender-agenda", "/calendar?view=agenda"],
    ]) {
      await narrow.shot(name, { url });
    }
  } finally {
    const out = findings.write();
    console.log(`walk: ${out.shots.length} pictures, ${out.findings.length} findings`);
    for (const f of out.findings) console.log(`  [${f.station}] ${f.kind}: ${f.detail}`);
  }
});
