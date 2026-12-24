# to-herd-cats-ai

[English](README.md) · **Deutsch**

**Ein Ort für das, was ein kleines Team weiß und tut, mit KI-Agenten als Kolleginnen.**
to-herd-cats-ai ist ein Arbeitssystem, das Sie selbst betreiben, für eine einzelne Person
oder ein kleines Team: ein Wiki, Tickets und Boards, Kanäle und Direktnachrichten, ein
Kalender, Ihre Postfächer und Google Drive, alles in gemeinsamen Bereichen unter einem
Rechtemodell. KI-Agenten arbeiten in denselben Bereichen wie die Menschen, mit denselben
Rechten und mit Ihrer Freigabe, bevor etwas das Haus verlässt. Die App läuft auf einem
Server mit Docker, auf Deutsch und Englisch.

![Das Board des Bereichs „Team Nord“ aus den Demo-Daten: Tickets in den Spalten Neu, In Arbeit, Blockiert und Zur Prüfung](docs/images/tour/de/15-board.webp)

Die App auf einen Blick: [`docs/FUNKTIONEN.md`](docs/de/FUNKTIONEN.md); jede Ansicht in
49 Bildern: [`docs/RUNDGANG.md`](docs/de/RUNDGANG.md). Die Dokumente gibt es auch als
Website:
[janschachtschabel.github.io/to-herd-cats-ai-harness/de/](https://janschachtschabel.github.io/to-herd-cats-ai-harness/de/).

## Was die App kann

### Wissen im Wiki

Jeder Bereich hat ein Wiki: Seiten in einem Baum, in Markdown geschrieben oder live
gemeinsam bearbeitet, mit Versionen, Papierkorb, Schlagwörtern und einer Diskussion je
Seite. Angehängte Dateien werden zu Text, den die Suche findet: Text, Markdown, CSV und
HTML immer, **PDF, Word, Excel und PowerPoint** mit der zuschaltbaren Umwandlungsrolle
(Docling, mit Texterkennung für Scans, auf dem eigenen Server). Eine Datei aus Google
Drive lässt sich als Seite übernehmen oder als Anhang kopieren.

![Eine Seite im Wiki von „Team Nord“ mit Seitenbaum, verknüpftem Ticket, Drive-Dateien und Anhängen](docs/images/tour/de/08-page.webp)

### Tickets, Boards und Sprints

Epics, Storys, Aufgaben und Fehler mit Schlüsseln wie `HC-12`, Status je Bereich, ein
Board zum Verschieben der Karten, Sprints mit Backlog, eine Tagesansicht, wer seit dem
letzten Arbeitstag was geändert hat, und „Mein Board“ über alle Bereiche. Ein Ticket hat
seinen eigenen Thread; über ein Ticket wird nie etwas in einen Kanal geschrieben.

### Nachrichten, Kalender, E-Mail und Drive

- **Kanäle und Direktnachrichten** mit Threads, Erwähnungen, Reaktionen und
  Live-Zustellung; jede Seite und jedes Ticket hat seine Diskussion.
- **Ein Kalender je Bereich** mit Serienterminen, Einladungen und Antworten, freien und
  belegten Zeiten, Erinnerungen, `.ics`-Import und -Export, Feeds und Abos und
  beidseitigem Abgleich mit Google Kalender oder jedem CalDAV-Server (Nextcloud,
  iCloud, Radicale …).
- **Die eigenen Postfächer** über IMAP und SMTP oder Gmail: lesen, suchen, schreiben und
  antworten in der App; ein Team-Postfach kann eingehende Mail zu Tickets machen. Von
  einer Mail wird nichts kopiert, die App fragt das Postfach jedes Mal.
- **Google Drive**: Dateien und Ordner an Seiten, Tickets und Bereichen, aus der App
  durchsuchbar, ohne sie zu kopieren.

![Ein Ticket, das der E-Mail-Eingang aus der Mail einer Kundin gemacht hat, mit dem Original unter „Aus E-Mail“](docs/images/tour/de/27-ticket-from-mail.webp)

### Eine Suche

Strg+K durchsucht Seiten, Tickets, Nachrichten, umgewandelte Dateien und übernommene
Mail, nur in dem, was Sie lesen dürfen. Mit dem zuschaltbaren lokalen Suchmodell (keine
Cloud) findet eine Frage in eigenen Worten auch, was es anders sagt.

### KI-Agenten als Kolleginnen und Kollegen

- **Jedes Sprachmodell mit dem OpenAI-Protokoll:** OpenAI, ein Anbieter in der EU oder
  ein Modell auf dem eigenen Rechner mit Ollama oder LM Studio. Die Verwaltung legt fest,
  wer welches Modell nutzt; wer keine KI hat, arbeitet wie bisher.
- **Agenten** sind Mitglieder von Bereichen wie Menschen. Sie erwähnen sie in einem
  Kanal, weisen ihnen ein Ticket zu oder übergeben einen Thread. Jeder hat eine Stufe
  (lesen, vorschlagen, schreiben) und eine Liste von Werkzeugen: 38, vom Lesen von Seiten
  und Tickets bis zum Eintragen von Terminen und Mail-Entwürfen. Eine Mail senden,
  Externe einladen und Werkzeuge von außen aufrufen warten immer auf die Freigabe der
  Person, die gefragt hat.
- **Skills** (Anleitungen im Format SKILL.md) und eine **Bibliothek mit 40 fertigen
  Skills**, Gedächtnisseiten je Agent und Bereich und persönliche Agenten für jede
  Person.
- **Automationen:** einmalige und wiederkehrende Aufgaben, Herzschläge und Regeln auf
  Ereignisse, mit Budgets je Organisation, Person und Agent.
- **Die KI-Richtlinie je Bereich** entscheidet, welche Daten zu welcher Art Anbieter
  dürfen (extern, EU, lokal); einzelne Seiten und Dateien lassen sich für KI sperren.
- **MCP:** Claude Code, Codex und andere Programme nutzen die Werkzeuge der App mit einem
  Zugangstoken, und Agenten nutzen die Werkzeuge fremder MCP-Server (GitHub, GitLab und
  andere).

![Die Agentin Hilda: ihre Stufe der Selbstständigkeit und darunter jedes Werkzeug mit dem, was es darf](docs/images/tour/de/32-agent.webp)

### Betrieb

Ein Einrichtungsassistent im Browser für die erste Person; Rollen für Eigentümer,
Administratoren, Mitglieder und Gäste und je Bereich; Anmeldung mit Kennwort, optionalem
zweitem Faktor und Google oder jedem OIDC-Anbieter; Sicherungen mit Zeitplan,
Kopie außer Haus und Wiederherstellen aus der Verwaltung; Demo-Daten zum Ausprobieren; ein
Protokoll; Docker Compose, ein Hostinger-VPS oder Kubernetes (Helm). Hell und dunkel, auch
auf dem Telefon.

![Die Übersicht der Verwaltung: eine Karte für jeden Bereich, den eine Person öffnen darf](docs/images/tour/de/34-administration.webp)

## Auf dem eigenen Rechner ausprobieren

Sie brauchen Docker mit Compose, 4 GB Arbeitsspeicher (2 GB reichen) und ein paar GB
Platz. Das Image wird aus diesem Repository gebaut:

```bash
git clone https://github.com/janschachtschabel/to-herd-cats-ai-harness.git
cd to-herd-cats-ai-harness/deploy/compose
cp .env.example .env        # jeden Wert ersetzen, z. B. mit `openssl rand -hex 24`
cp ai.env.example ai.env    # HERD_SECRET_KEY setzen, z. B. mit `openssl rand -hex 32`
docker compose up -d --build --wait
```

Öffnen Sie <http://127.0.0.1:8080> und melden Sie sich mit `HERD_BOOTSTRAP_ADMIN_EMAIL`
und `HERD_BOOTSTRAP_ADMIN_PASSWORD` aus der `.env` an. Laden Sie dann die Demo-Daten
unter **Verwaltung → Sicherung** und verbinden Sie ein Sprachmodell. Schritt für Schritt,
mit einem Modell auf demselben Rechner:
[Auf dem eigenen Rechner ausprobieren](docs/de/INSTALLATION.md#auf-dem-eigenen-rechner-ausprobieren).

## Auf einem Server installieren

| Weg | Passt für | Anleitung |
|---|---|---|
| **Hostinger-VPS** | den einfachsten Start: eine Domain eintragen, dann im Browser einrichten, ohne Kommandozeile | [`docs/HOSTINGER.md`](docs/de/HOSTINGER.md) |
| **Docker Compose** | einen eigenen Server mit Docker | [`docs/INSTALLATION.md`](docs/de/INSTALLATION.md#eigener-server-mit-docker) |
| **Helm** | einen Kubernetes-Cluster | [Chart-README](deploy/helm/to-herd-cats-ai/README.de.md) |

Welcher Weg passt und was jeder braucht: [`docs/INSTALLATION.md`](docs/de/INSTALLATION.md).
Jede Einstellung mit Standardwert: [`docs/KONFIGURATION.md`](docs/de/KONFIGURATION.md).

## Erste Schritte

1. **Die erste Person.** Eine frische Installation öffnet im Browser die
   **Einrichtung**: der Einrichtungscode aus der Ausgabe beim Start, der Name der
   Organisation und das eigene Konto. Sie sind dann Eigentümer. Sobald es jemanden gibt,
   ist die Einrichtung für immer geschlossen, und ihre Adresse antwortet „nicht gefunden“
   ([`docs/ANMELDUNG.md`](docs/de/ANMELDUNG.md#die-erste-person)).
2. **Das eigene Profil.** Jede Person stellt unter **Profil und Einstellungen** (Menü oben
   rechts) selbst Sprache, Zeitzone, Kennwort, zweiten Faktor, Sitzungen, verknüpfte
   Anmeldekonten, Kalender, Drive, Postfächer und Zugangstoken ein. Name, E-Mail-Adresse
   und Rolle setzt eine Administratorin.
3. **Weitere Personen und ihre Rollen.** Unter **Verwaltung → Personen** legen Sie
   Kolleginnen und Kollegen mit einer Rolle in der Installation an (**Administrator**,
   **Mitglied** oder **Gast**); in jedem Bereich bekommen sie eine eigene Rolle
   (**Leser**, **Autor**, **Moderator** oder **Verwalter**). Was jede darf:
   [Wer was darf](docs/de/VERWALTUNG.md#wer-was-darf).
4. **Ein Sprachmodell.** Unter **Verwaltung → KI** richten Sie eine Verbindung ein, rufen
   ihre Modelle ab und wählen eines als „Standard der Organisation“. OpenAI mit
   `gpt-6-luna`, Ollama und LM Studio Schritt für Schritt:
   [Ein Sprachmodell anbinden](docs/de/KI.md#ein-sprachmodell-anbinden).
5. **Demo-Daten** (nur zum Ausprobieren): **Verwaltung → Sicherung → Demo-Daten** legt
   drei Beispielpersonen und den Bereich „Team Nord“ mit Seiten, Tickets, Nachrichten und
   Kalender an ([`docs/SICHERUNG.md`](docs/de/SICHERUNG.md#demo-daten)).

Die ganze Einrichtung für ein Team, Bereich für Bereich mit Bildern:
[`docs/VERWALTUNG.md`](docs/de/VERWALTUNG.md); ein Rundgang für alle, die die App
benutzen: [`docs/BENUTZUNG.md`](docs/de/BENUTZUNG.md).

## Versionen

**1.1.0** ist die erste veröffentlichte Version, als Image
`ghcr.io/janschachtschabel/to-herd-cats-ai:1.1.0` (auch `1.1` und `latest`): was sie
enthält und ihre bekannten Grenzen in [`docs/RELEASE-1.1.0.md`](docs/RELEASE-1.1.0.md).
Die Umwandlung von PDF- und Office-Dateien und die Suche nach Bedeutung kamen danach und
liegen auf `main`, bisher nur in einem selbst gebauten Image; sie sind bis zur nächsten
Version in [`docs/RELEASE-NEXT.md`](docs/RELEASE-NEXT.md) gesammelt. Kalender, Drive und
Gmail sind gegen Nachbildungen von Google belegt; eine Prüfung mit echten Google-Konten
steht noch aus.

## Dokumentation

- **Einstieg:** [auf einen Blick](docs/de/FUNKTIONEN.md), [der Rundgang in
  Bildern](docs/de/RUNDGANG.md), [die App benutzen](docs/de/BENUTZUNG.md),
  [Installation](docs/de/INSTALLATION.md), [Hostinger](docs/de/HOSTINGER.md), [für ein
  Team einrichten](docs/de/VERWALTUNG.md).
- **Benutzen:** [Wiki](docs/de/WIKI.md), [Nachrichten](docs/de/NACHRICHTEN.md),
  [Tickets](docs/de/TICKETS.md), [Kalender](docs/de/KALENDER.md), [Google
  Drive](docs/de/DRIVE.md), [E-Mail](docs/de/MAIL.md), [KI-Verbindungen](docs/de/KI.md),
  [Agenten und Automationen](docs/de/AGENTEN.md), [MCP](docs/de/MCP.md).
- **Betreiben:** [Anmeldung](docs/de/ANMELDUNG.md), [Google](docs/de/GOOGLE.md),
  [Konfiguration](docs/de/KONFIGURATION.md), [Betrieb und
  Updates](docs/de/BETRIEB.md), [Sicherung und Wiederherstellung](docs/de/SICHERUNG.md),
  [Sicherheit](docs/de/SICHERHEIT.md), [Aufbau](docs/de/architektur/README.md),
  [Entwicklung](docs/de/ENTWICKLUNG.md).
- **Mehr:** der [Steckbrief](docs/STECKBRIEF.md) mit gemessenen Ressourcen, die
  [Compose-Referenz](deploy/compose/README.md) (Englisch), die Demos je Meilenstein in
  [`docs/demo/`](docs/demo/) und die
  [Spezifikation](docs/superpowers/specs/2026-11-12-to-herd-cats-ai-design.md).

## Aufbau

Ein modularer Monolith auf PostgreSQL: Ein Image führt die API, den Worker (Outbox,
Agentenläufe, Zeitpläne, Abgleich und E-Mail-Eingang) und den Live-Editor aus, als ein
Prozess oder als getrennte Rollen. Alles, was nach außen geht, passiert eine Sperre.

![Überblick: Browser und Reverse-Proxy vor der API; API, Worker und Collab mit PostgreSQL, Dateien und Sicherungen; Modellanbieter, MCP, Google, IMAP/SMTP und OIDC nur über die Egress-Sperre](docs/architecture/overview.svg)

Im Code: Router → Service → Repository; Ereignisse gehen über die Outbox zu den Handlern
des Workers und über NOTIFY und SSE in den Browser; nur `app/runtime/` spricht mit
Pydantic AI.

![Schichten: Router, Service, Repository und PostgreSQL; Outbox, Worker-Handler, NOTIFY und SSE zurück zum Browser; die Laufschleife ruft Modelle nur über app/runtime/](docs/architecture/layers.svg)

Drive, E-Mail, Kalender und MCP: was bei uns liegt und was beim Anbieter bleibt.

![Integrationen: Drive-Dateien und Mails bleiben beim Anbieter und werden bei jeder Anfrage gefragt, gespeichert werden nur Verknüpfungen und Übernommenes; Kalender werden gespiegelt; MCP-Ergebnisse stehen im Journal](docs/architecture/integrations.svg)

Alle sieben Diagramme (englisch beschriftet) und wie sie entstehen:
[`docs/architektur/README.md`](docs/de/architektur/README.md).

## Entwicklung

Python 3.13 mit FastAPI und SQLAlchemy, React 19 mit TypeScript, ein Node-Prozess für das
Live-Bearbeiten. Aus einem Checkout starten, die Demo-Daten, KI ohne Anbieter ausprobieren
und alle Prüfbefehle: [`docs/ENTWICKLUNG.md`](docs/de/ENTWICKLUNG.md). Regeln für
Beiträge: [`CLAUDE.md`](CLAUDE.md).

## Lizenz

Apache-2.0, siehe [`LICENSE`](LICENSE) und [`NOTICE`](NOTICE).

Die mitgelieferte Skill-Bibliothek (`backend/app/skill_library/`) ist aus
[knowledge-work-plugins](https://github.com/anthropics/knowledge-work-plugins) von
Anthropic abgeleitet, fest auf einem Commit, ebenfalls unter Apache-2.0. Jede Datei
ist geändert und nennt am Ende ihre Quelle; die Liste mit Quellpfaden steht in
[`backend/app/skill_library/NOTICE`](backend/app/skill_library/NOTICE).
