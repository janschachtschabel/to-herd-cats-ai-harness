# To Herd Cats

[English](README.md) · **Deutsch**

**Ein Ort für das, was ein kleines Team weiß und tut, mit KI-Agenten als Kolleginnen.**
Ein Arbeitssystem, das Sie selbst betreiben, für eine einzelne Person oder ein kleines
Team: ein Wiki, Tickets und Boards, Chat, ein Kalender, Ihre Postfächer und Google Drive,
alles in gemeinsamen Bereichen unter einem Rechtemodell. KI-Agenten arbeiten in
denselben Bereichen wie die Menschen, mit denselben Rechten, und
fragen, wenn Sie nichts anderes erlauben, bevor etwas das Haus verlässt. Auf Deutsch und Englisch, hell und dunkel, am Rechner und auf dem Handy.

![Das Board des Bereichs „Team Nord“ aus den Demo-Daten: Tickets in den Spalten von Neu bis Erledigt und Verworfen](docs/images/tour/de/15-board.webp)

## Funktionen

### Wissen und Dokumente

- Ein **Wiki** in jedem Bereich: Seiten in einem Baum, gemeinsam in einem visuellen Editor
  oder in Markdown geschrieben, mit Versionen, Papierkorb, Tags und einer Diskussion je
  Seite.
- **Ordnung ohne Mühe**: Seiten im Baum an ihren Platz ziehen, mit einer Vorlage beginnen,
  jede Seite zur Vorlage machen und eine Seite beobachten, um von Änderungen zu erfahren.
- **Anhänge werden durchsuchbarer Text**: PDF, Word, Excel, PowerPoint, Text,
  Markdown, CSV und HTML; auch Scans mit dem optionalen Umwandlungsdienst auf Ihrem
  eigenen Server. Aus einer umgewandelten Datei wird auf Wunsch eine eigene Seite.
- **Arbeitet mit Obsidian zusammen**: einen ganzen Vault hereinholen, einen Bereich als
  Vault mitnehmen oder einen Ordner Ihres Vaults und einen Bereich in beide Richtungen
  gleich halten, mit dem mitgelieferten Plugin.
- **Import und Export** ganzer Bereiche als Markdown oder im Open Knowledge Format (OKF),
  das andere KI-Werkzeuge lesen; Erinnerungen für Seiten, die aktuell
  bleiben sollen.

![Eine Seite im Wiki von „Team Nord“ mit dem Seitenbaum, einem verknüpften Ticket, Drive-Dateien und Anhängen](docs/images/tour/de/08-page.webp)

### Aufgaben und Projekte

- **Tickets** als Epics, Stories, Aufgaben und Fehler, mit Schlüsseln wie `HC-12`,
  Status je Bereich, zugewiesenen Personen, Tags, Fälligkeiten und einem Thread
  je Ticket.
- Ein **Board**, auf dem Sie Karten verschieben und von Hand ordnen; ein Ticket öffnet sich
  daneben, so bleibt das Board im Blick. **Sprints** mit Backlog, eine
  **Tagesansicht** mit dem, was sich seit dem letzten Arbeitstag geändert hat, und
  **mein Board** über alle Bereiche.
- **Whiteboards**, um gemeinsam Ideen zu sammeln: Notizzettel, Bilder, Rahmen und
  Pfeile, von mehreren zugleich live bearbeitet, mit Abstimmen und Rahmen für Rahmen als
  Präsentation; Agenten lesen sie und schlagen Notizen vor
  ([Whiteboards](docs/de/WHITEBOARDS.md)).

![Ein Ticket neben dem Board geöffnet, mit seinen Feldern und seinem Thread; das Board bleibt sichtbar](docs/images/tour/de/59-ticket-beside-board.webp)

### Kommunikation

- **Kanäle und Direktnachrichten** mit Threads, Erwähnungen, Reaktionen und
  Live-Zustellung; jede Seite und jedes Ticket hat eine eigene Diskussion.
- Eine **Aktivität** mit allem, was Sie betrifft: Erwähnungen, Einladungen, Antworten,
  Erinnerungen.

### Kalender

- Ein **Kalender je Bereich** und ein eigener: Serientermine, Einladungen mit Antworten,
  freie und belegte Zeiten, die Suche nach einem gemeinsamen Termin, Erinnerungen.
- **`.ics`-Import und -Export**, Feeds für andere Kalender-Apps, Abos fremder Kalender und
  **Abgleich in beide Richtungen** mit Google Kalender oder einem CalDAV-Server
  (Nextcloud, iCloud, Radicale …).

### E-Mail und Google Drive

- **Ihre Postfächer** über IMAP und SMTP oder Gmail: lesen, suchen, schreiben und
  antworten in der App. Ein **Team-Postfach** macht aus eingehenden Mails Tickets; jede
  Mail kann ein Ticket oder eine Nachricht in einem Thread werden.
- **Google Drive**: Dateien und Ordner mit Seiten, Tickets und Bereichen verknüpfen, aus
  der App durchsuchen, ein Dokument als Seite übernehmen.

![Ein Ticket, das der E-Mail-Eingang aus der Mail einer Kundin gemacht hat, mit dem Original unter „Aus E-Mail“](docs/images/tour/de/27-ticket-from-mail.webp)

### Suche und Schnellzugriff

- **Eine Suche** (Strg+K) über Seiten, Tickets, Nachrichten, umgewandelte Dateien und
  übernommene Mails, immer nur in dem, was Sie lesen dürfen. Mit dem optionalen lokalen
  Suchmodell findet eine Frage in eigenen Worten auch, was es anders sagt.
- **Oben auf jeder Seite**: die Suche, „Neu“ für Ticket, Seite, Termin, Nachricht oder
  Whiteboard und ein Stern mit dem, was Sie sich gemerkt und zuletzt geöffnet haben.

### KI-Agenten als Kolleginnen

- **Jedes Sprachmodell mit dem OpenAI-Protokoll**: OpenAI, ein Anbieter in der EU oder
  ein Modell auf dem eigenen Rechner mit Ollama oder LM Studio. Die Verwaltung bestimmt,
  wer welches Modell nutzen darf; wer keine KI hat, arbeitet wie bisher.
- **Ein KI-Chat für alle**: nach Wissen, Dokumenten, Tickets, Kalendern und E-Mails fragen,
  ohne etwas einzurichten, und sich Word- und Excel-Dateien erstellen lassen. Was er darf, ist je Gebiet einstellbar; Bereiche, Seiten und
  Dateien lassen sich für KI sperren ([KI-Chat](docs/de/CHAT.md)).
- **Agenten sind Mitglieder von Bereichen** wie Menschen: Sie erwähnen sie in einem
  Kanal, weisen ihnen ein Ticket zu oder übergeben ein Gespräch. Sie lesen und schreiben
  Seiten, Tickets, Nachrichten, Termine und Mail-Entwürfe, jeder Schritt in den Rechten
  der Person, die gefragt hat.
- **Sie behalten die Kontrolle**: Jeder Agent hat eine Stufe (lesen, vorschlagen,
  schreiben) und eine Liste erlaubter Werkzeuge; Außenstehende einladen
  und fremde Werkzeuge aufrufen, die etwas ändern, wartet immer auf Ihre Freigabe, eine Mail
  senden auch, wenn Sie es für Ihr Postfach nicht anders erlauben. Jeder Bereich
  legt fest, welche Daten zu welcher Art von Anbieter dürfen, und einzelne Seiten und
  Dateien lassen sich für KI sperren.
- **Skills und Gedächtnis**: Anleitungen im SKILL.md-Format, eine Bibliothek mit 40
  fertigen Skills, Gedächtnisseiten je Agent und Bereich und ein persönlicher Agent für
  jede Person.
- **Automatische Aufgaben**: einmalige und wiederkehrende Aufgaben für Agenten, Regeln auf
  Ereignisse, mit Budgets je Organisation, Person und Agent. Mit einem eigenen Schalter
  [arbeitet ein Agent selbstständig](docs/de/AGENTEN.md#agenten-die-selbstständig-arbeiten)
  und fragt nicht jedes Mal.
- **Ein Wiki, das KI pflegt**: Sie legen Quellen in einen Bereich, und ein Agent schreibt
  daraus verknüpfte Seiten oder schlägt sie vor und prüft das Wiki jede Woche
  ([KI-Pflege](docs/de/WIKI-PFLEGE.md)).
- **MCP** in beide Richtungen: Claude Code, Codex und andere Programme nutzen die App mit
  einem Zugangstoken, und Agenten nutzen die Werkzeuge fremder MCP-Server wie GitHub oder
  GitLab.

![Die Agentin Hilda: Anweisungen, Wissensbereiche, Skills, Autonomiestufe und wie viele Werkzeuge sie nutzen darf](docs/images/tour/de/32-agent.webp)

![Der KI-Chat: eine Antwort, die ihre Seite nennt, und eine auf Wunsch erstellte Excel-Datei](docs/images/tour/de/62-ai-chat.webp)

### Personen und ihr eigener Bereich

- **Profile**: Jede Person stellt sich dem Team mit Bild, Name, Position und ein paar
  Sätzen vor; die Seite „Personen“ zeigt alle, und ein Klick auf den Namen an einer Nachricht
  führt zum Profil.
- **Ein eigener Bereich**: Jede Person hat „Mein Bereich“ für Notizen, Seiten und
  Dateien. Nur sie und die Administratoren können ihn sehen.
- **Alle Dateien eines Bereichs in einer Liste**, die neuesten zuerst, mit Suche nach
  Namen; neue Dateien legen Sie gleich dort ab.

![Bens Profil, wie das Team es sieht: Name, Position und Vorstellung](docs/images/tour/de/52-team-profile.webp)

### Sicherheit und Betrieb

- **Rollen** in der Installation (Eigentümer, Administrator, Mitglied, Gast) und in jedem
  Bereich (Leser, Autor, Moderator, Verwalter); persönliche, Team- und offene Bereiche.
- **Teams** wie „IT“ oder „Marketing“: Personen und ihr Bereich in einem Schritt.
- **Anmeldung** mit Passwort, optionalem zweitem Faktor, Google oder jedem OIDC-Anbieter;
  Selbstregistrierung nur mit Freigabe durch die Verwaltung.
- **Sicherungen** nach Zeitplan, verschlüsselte Kopien in Google Drive oder an einem
  anderen Ort, Wiederherstellen aus der Verwaltung;
  ein **Protokoll**; **Demo-Daten** zum Ausprobieren.

![Die Übersicht der Verwaltung: eine Karte für jeden Bereich, den eine Person öffnen darf](docs/images/tour/de/34-administration.webp)

Jede Ansicht in 65 Bildern: [der Rundgang](docs/de/RUNDGANG.md); die App auf einen Blick:
[`docs/de/FUNKTIONEN.md`](docs/de/FUNKTIONEN.md).

## Installation

### Auf dem eigenen Rechner ausprobieren

Sie brauchen Docker mit Compose, mindestens 2 GB Arbeitsspeicher, besser 4 GB, und ein paar GB
Platz:

```bash
git clone https://github.com/janschachtschabel/to-herd-cats-ai-harness.git
cd to-herd-cats-ai-harness/deploy/compose
cp .env.example .env        # jeden Wert ersetzen, z. B. mit `openssl rand -hex 24`
cp ai.env.example ai.env    # HERD_SECRET_KEY setzen, z. B. mit `openssl rand -hex 32`
docker compose up -d --build --wait
```

Öffnen Sie <http://127.0.0.1:8080> und melden Sie sich mit `HERD_BOOTSTRAP_ADMIN_EMAIL`
und `HERD_BOOTSTRAP_ADMIN_PASSWORD` aus der `.env` an. Schritt für Schritt:
[Auf dem eigenen Rechner ausprobieren](docs/de/INSTALLATION.md#auf-dem-eigenen-rechner-ausprobieren).

### Auf einem Server

| Weg | Passt für | Anleitung |
|---|---|---|
| **Ein Server mit Docker** | den einfachsten Start: das fertige Image, eine Domain, die Einrichtung im Browser | [`docs/de/DOCKER-SERVER.md`](docs/de/DOCKER-SERVER.md) |
| **Docker Compose, selbst gebaut** | ein eigenes Image, mehrere Knoten, Sicherungen außer Haus | [`docs/de/INSTALLATION.md`](docs/de/INSTALLATION.md#eigener-server-mit-docker) |
| **Kubernetes (Helm)** | einen Cluster | [Chart-README](deploy/helm/to-herd-cats-ai/README.de.md) |

Welcher Weg passt: [`docs/de/INSTALLATION.md`](docs/de/INSTALLATION.md); jede Einstellung:
[`docs/de/KONFIGURATION.md`](docs/de/KONFIGURATION.md).

## Erste Einrichtung

### Die erste Administratorin

Eine frische Installation öffnet im Browser die **Einrichtung**. Sie geben den
Einrichtungscode aus der Ausgabe beim Start (dem Log des Containers `app`), den Namen der
Organisation und Ihr eigenes Konto ein und sind dann Eigentümer. Sobald es jemanden gibt,
ist die Einrichtung für immer geschlossen, und ihre Adresse antwortet „nicht gefunden“
([Die erste Person](docs/de/ANMELDUNG.md#die-erste-person)).

![Die Einrichtung: die Sprache und der Einrichtungscode aus der Ausgabe beim Start](docs/images/tour/de/01-setup-code.webp)

### Weitere Personen und ihre Rollen

Unter **Verwaltung → Personen** legen Sie Kolleginnen und Kollegen an und geben jeder
Person eine Rolle in der Installation:

| Rolle | Darf |
|---|---|
| **Administrator** | alles außer Sicherungen und Demo-Daten: Personen, Bereiche, KI, Anmeldung, Integrationen |
| **Mitglied** | in seinen Bereichen arbeiten, offene Bereiche lesen, eigene Bereiche anlegen |
| **Gast** | nur die Bereiche, in die er eingeladen ist |

In jedem Bereich bekommt eine Person außerdem eine eigene Rolle: **Leser** liest und
schreibt im Chat, **Autor** schreibt Seiten und Tickets, **Moderator** veröffentlicht und
ordnet, **Verwalter** verwaltet den Bereich und seine Mitglieder. Einzelheiten:
[Wer was darf](docs/de/VERWALTUNG.md#wer-was-darf).

### Das eigene Profil

Jede Person richtet ihr Profil unter **Profil und Einstellungen** (Menü oben rechts)
selbst ein: zuoberst Bild, Name, Position und Vorstellung, die das Team sieht, darunter
Sprache, Zeitzone, Passwort und zweiter Faktor, Sitzungen, verknüpfte Anmeldekonten,
Kalender, Drive, Postfächer und Zugangstoken. E-Mail-Adresse und Rolle setzt eine
Administratorin ([Dein Profil](docs/de/BENUTZUNG.md#dein-profil)).

### Ein Sprachmodell

Unter **Verwaltung → KI-Einstellungen** richten Sie eine Verbindung ein, rufen ihre Modelle ab und
wählen eines als „Standard der Organisation“. OpenAI mit `gpt-6-luna` oder Ollama und
LM Studio auf dem eigenen Rechner, Schritt für Schritt:
[Ein Sprachmodell anbinden](docs/de/KI.md#ein-sprachmodell-anbinden).

### Demo-Daten

Zum Ausprobieren legt **Verwaltung → Sicherung → Demo-Daten** eine kleine Beispielfirma
an: sechs Personen und zwei Teams mit Seiten, Tickets, Nachrichten und Kalender
([Demo-Daten](docs/de/SICHERUNG.md#demo-daten)).

Die ganze Einrichtung für ein Team, Bereich für Bereich mit Bildern:
[Die App für ein Team einrichten](docs/de/VERWALTUNG.md).

## Dokumentation

Die Dokumente gibt es auch als Website:
[janschachtschabel.github.io/to-herd-cats-ai-harness/de/](https://janschachtschabel.github.io/to-herd-cats-ai-harness/de/).

- **Benutzen:** [die App benutzen](docs/de/BENUTZUNG.md), [Wiki](docs/de/WIKI.md),
  [Obsidian](docs/de/OBSIDIAN.md), [Open Knowledge Format](docs/de/OKF.md),
  [ein Wiki, das KI pflegt](docs/de/WIKI-PFLEGE.md),
  [Nachrichten](docs/de/NACHRICHTEN.md), [Tickets](docs/de/TICKETS.md),
  [Whiteboards](docs/de/WHITEBOARDS.md), [Kalender](docs/de/KALENDER.md), [Google Drive](docs/de/DRIVE.md), [E-Mail](docs/de/MAIL.md),
  [KI-Verbindungen](docs/de/KI.md), [KI-Chat](docs/de/CHAT.md),
  [Agenten und Automatisierungen](docs/de/AGENTEN.md),
  [MCP](docs/de/MCP.md).
- **Betreiben:** [Installation](docs/de/INSTALLATION.md),
  [ein Server mit Docker](docs/de/DOCKER-SERVER.md),
  [die App für ein Team einrichten](docs/de/VERWALTUNG.md), [Anmeldung](docs/de/ANMELDUNG.md),
  [Google](docs/de/GOOGLE.md), [Konfiguration](docs/de/KONFIGURATION.md),
  [Betrieb, Versionen und Updates](docs/de/BETRIEB.md),
  [Sichern und Wiederherstellen](docs/de/SICHERUNG.md), [Sicherheit](docs/de/SICHERHEIT.md).
- **Entwickeln:** [Entwicklung und Architektur](docs/de/ENTWICKLUNG.md).

## Lizenz

Apache-2.0, siehe [`LICENSE`](LICENSE) und [`NOTICE`](NOTICE). Die mitgelieferte
Skill-Bibliothek stammt aus
[knowledge-work-plugins](https://github.com/anthropics/knowledge-work-plugins) von
Anthropic, ebenfalls unter Apache-2.0; jede Datei nennt ihre Quelle
([`backend/app/skill_library/NOTICE`](backend/app/skill_library/NOTICE)).
