# to-herd-cats-ai

[English](README.md) · **Deutsch**

Ein selbst betriebenes Arbeitssystem für Teams: Wissen im Wiki, Arbeit in Aufgaben,
Austausch in Kanälen, und KI-Agenten als Teammitglieder mit denselben Rechten wie
Menschen. Die Spezifikation steht in
[`docs/superpowers/specs/2026-11-12-to-herd-cats-ai-design.md`](docs/superpowers/specs/2026-11-12-to-herd-cats-ai-design.md).

![Das Board des Bereichs „Team Nord“ aus den Demo-Daten: Tickets in den Spalten Neu, In Arbeit, Blockiert und Zur Prüfung](docs/images/tour/de/15-board.webp)

Was die App kann, auf einer Seite: [`docs/FUNKTIONEN.md`](docs/de/FUNKTIONEN.md); die
ganze App in 49 Bildern: [`docs/RUNDGANG.md`](docs/de/RUNDGANG.md).

**Version 1.1.0**, die erste veröffentlichte Freigabe (vorbereitet; den Tag `v1.1.0`
setzt nur Jan): was sie enthält, das Aktualisieren von einem 1.0.0-Build und bekannte
Grenzen in [`docs/RELEASE-1.1.0.md`](docs/RELEASE-1.1.0.md); der Stand 1.0.0, nie
veröffentlicht, in [`docs/RELEASE-1.0.0.md`](docs/RELEASE-1.0.0.md). Was nach 1.1.0
dazukommt, sammelt [`docs/RELEASE-NEXT.md`](docs/RELEASE-NEXT.md).

## Installation

Drei Wege führen zu einer laufenden Installation. Welcher zu Ihnen passt, erklärt
[`docs/INSTALLATION.md`](docs/de/INSTALLATION.md).

| Weg | Passt für | Anleitung |
|---|---|---|
| **Hostinger-VPS** | den einfachsten Start: Domain eintragen, dann im Browser einrichten, keine Kommandozeile | [`docs/HOSTINGER.md`](docs/de/HOSTINGER.md) |
| **Docker Compose** | einen eigenen Server mit Docker | [`docs/INSTALLATION.md`](docs/de/INSTALLATION.md#docker-compose-auf-einem-eigenen-server) |
| **Helm** | einen Kubernetes-Cluster | [Chart-README](deploy/helm/to-herd-cats-ai/README.de.md) |

Alle Einstellungen mit Standardwert stehen in
[`docs/KONFIGURATION.md`](docs/de/KONFIGURATION.md), Hinweise für den Betrieb in
[`docs/BETRIEB.md`](docs/de/BETRIEB.md).

## Erste Schritte nach der Installation

1. **Einrichten oder anmelden.** Öffnen Sie die Adresse der Installation. Gibt es noch
   niemanden, zeigt sie die **Einrichtung**: Einrichtungscode aus der Ausgabe des
   Containers `app` (Hostinger) bzw. des API-Prozesses eingeben, Organisation und
   eigenes Konto anlegen, danach sind Sie angemeldet; ihre letzte Seite „Erste
   Schritte“ führt zu den Demo-Daten und den Anleitungen
   ([`docs/ANMELDUNG.md`](docs/de/ANMELDUNG.md#die-erste-person)). Wurde die erste
   Inhaberin über die Umgebung angelegt (Hostinger: `ADMIN_EMAIL` und `ADMIN_PASSWORD`;
   Compose und Helm: `HERD_BOOTSTRAP_ADMIN_EMAIL` und `HERD_BOOTSTRAP_ADMIN_PASSWORD`),
   melden Sie sich mit ihr an und ändern das Kennwort danach im Menü oben rechts unter
   „Profil und Einstellungen“.
2. **Demo-Daten laden (nur zum Ausprobieren).** Unter **Verwaltung → Sicherung** legt
   „Demo-Daten“ drei Beispielpersonen und den Bereich „Team Nord“ mit Seiten,
   Nachrichten, Aufgaben und Kalender an
   ([`docs/SICHERUNG.md`](docs/de/SICHERUNG.md#demo-daten)). Auf einer Installation mit
   echten Daten lassen Sie das weg.

   ![Der Abschnitt „Demo-Daten“ unter Verwaltung → Sicherung nach dem Laden: die Sicherung davor und die drei Demo-Personen](docs/images/tour/de/05-demo-loaded.webp)
3. **Die erste Person anlegen.** Unter **Verwaltung → Personen** legen Sie Kolleginnen
   und Kollegen mit Name, E-Mail-Adresse, Kennwort und Rolle an („Person anlegen“),
   Gruppen unter **Verwaltung → Gruppen**. Einen Bereich für ein Team legen Sie in der
   Seitenleiste unter „Bereiche“ an („Bereich anlegen“). Anmelden über Google oder einen anderen Anbieter
   beschreibt [`docs/ANMELDUNG.md`](docs/de/ANMELDUNG.md).
4. **KI verbinden.** Unter **Verwaltung → KI** richten Sie eine Verbindung zu einem
   KI-Anbieter ein, rufen die Modelle ab und wählen eines als „Standard der
   Organisation“ ([`docs/KI.md`](docs/de/KI.md)). Danach lassen sich Agenten als
   Kolleginnen anlegen ([`docs/AGENTEN.md`](docs/de/AGENTEN.md)).
5. **Die Verwaltung einmal durchgehen.** Die ganze Einrichtung für ein Team, Schritt für
   Schritt mit Bildern (Personen, Anmeldung, Bereiche, KI, Kalender, Drive und E-Mail,
   Sicherungen), steht in [`docs/VERWALTUNG.md`](docs/de/VERWALTUNG.md); die Schritte bei
   Google für Anmeldung, Kalender, Drive und Gmail in [`docs/GOOGLE.md`](docs/de/GOOGLE.md).

Einen Rundgang durch alles, was die App kann, für alle, die sie benutzen, bietet
[`docs/BENUTZUNG.md`](docs/de/BENUTZUNG.md).

## Was die App kann

**Stand: M11 (Google Drive und E-Mail) ist gebaut, auf M10 (Kalender), M9 (Produktion, M9a
und M9b), Meilenstein 8 (Öffnung: MCP), M7, M6 und M5 (KI-Grundlage, Suche nach
Bedeutung): Drive-Dateien an Seiten, Tickets und Bereichen, Postfächer über IMAP/SMTP und
Gmail, Mail als Ticket, Agenten lesen Drive und das eigene Postfach und senden nur nach
Freigabe ([`docs/DRIVE.md`](docs/de/DRIVE.md), [`docs/MAIL.md`](docs/de/MAIL.md), [Demo
M11](docs/demo/m11.md)). Davor M10: Kalender je Bereich, Serien, Einladungen,
Erinnerungen, Verfügbarkeit, Import und Export, Feeds, Abos, verbundene Kalender bei
Google und über CalDAV, Agenten lesen Kalender, schlagen Termine vor und schreiben sie,
`/mcp` liest Kalender, dazu Metriken, Alarme, Messung und Vorführung
([`docs/KALENDER.md`](docs/de/KALENDER.md), [Demo M10](docs/demo/m10.md)). Der Abgleich
mit Google ist bisher nur gegen einen Stub belegt, nicht gegen echtes Google; dasselbe
gilt für Drive und Gmail. Die Suche nach Bedeutung neben den Wörtern gibt es mit einem
lokalen Modell, aus, bis es geladen ist
([`docs/KI.md`](docs/de/KI.md#der-semantische-index)).** Aus M1: Anmeldung, Personen,
Gruppen, Bereiche (offen, Team, persönlich), Rollen, die eine Rechteprüfung, Audit, die
Oberfläche mit Navigation und Verwaltung, Image, Compose, Helm-Chart und CI. Aus M2 ein
Wiki in jedem Bereich:

- **Seiten** in einem Baum (verschieben und sortieren per Dialog, per Tastatur
  bedienbar), Entwurf oder veröffentlicht, Wiki-Links `[[Titel]]`, Inhaltsverzeichnis.
  Markdown ist das gespeicherte Format; rohes HTML wird nie ausgeführt.
- **Zwei Editoren:** Markdown mit Vorschau (mit Konfliktdialog, wenn jemand
  dazwischen gespeichert hat) und „Gemeinsam bearbeiten“ (live, mit Anwesenheit und
  Cursorn der anderen). Speichern im Markdown-Modus, Wiederherstellen, Verschieben und
  Papierkorb beenden eine laufende Live-Sitzung sauber (Generationen).
- **Versionen** jeder Speicherung mit Quelle, Diff zweier Versionen, Benennen,
  Wiederherstellen als neue Version. **Papierkorb** statt Löschen; endgültig löschen
  nur Admins.
- **Tags** systemweit (Verwaltung → Tags, Recht `tag.manage`) und je Bereich
  (Moderatoren, in den Einstellungen des Bereichs); der Seitenbaum filtert danach.
- **Anhänge** (Bilder inline, alles andere als Download; HTML nur als Download, SVG
  abgelehnt, am Inhalt erkannt), **Suche** (Volltext, mit einem lokalen Modell auch nach Bedeutung; Strg+K, findet nur, was man lesen darf),
  **Import und Export** als Markdown-ZIP, jede Seite einzeln als `.md`.

Aus M3 Nachrichten:

- **Kanäle** je Bereich (lesen und schreiben, wer den Bereich lesen darf; anlegen ab
  Moderator), **Direktnachrichten** mit 2 bis 9 Personen, **Threads**, **Erwähnungen**
  mit Personenauswahl, **Reaktionen**, Ungelesen-Zähler und Lesestand.
- **Seiten-Diskussion** an jeder Wiki-Seite, mit grauen Systemmeldungen (angelegt,
  veröffentlicht, verschoben, Papierkorb, Version wiederhergestellt), ausblendbar.
- **Aktivität „Für mich“** (Erwähnungen und Antworten) mit Zähler in Seitenleiste und
  Fenstertitel; die **Suche** findet auch Nachrichten, nur aus sichtbaren Gesprächen.
- **Live-Zustellung** über Server-Sent Events (`/api/stream`), auch über mehrere
  API-Knoten; ein **Worker** (`HERD_ROLE=worker`, in `all` enthalten) verteilt die
  Ereignisse der Outbox.
- **Einsicht in Direktnachrichten** für Administratoren: nur lesend, mit Begründung,
  60 Minuten, im Audit, und die Teilnehmenden sehen, dass eingesehen wurde.

Aus M4 Tickets:

- **Tickets** je Bereich mit Schlüssel (`HC-42`): Epic, Story, Aufgabe, Fehler in einer
  Hierarchie von höchstens drei Ebenen, Priorität, Fälligkeit, zugewiesene Person
  („Übernehmen“, „Abgeben“, zuweisen ab Moderator), Markdown-Beschreibung.
- **Status-Workflow je Bereich** (Standard: Neu, In Arbeit, Zur Prüfung, Erledigt,
  Verworfen; anlegen, umbenennen, ordnen, löschen mit Ersatz); was zählt, ist die
  Kategorie des Status, nie sein Name.
- **Ansichten:** Liste über alle sichtbaren Bereiche mit Filtern in der Adresse und
  „Meine Tickets“ (mit Zähler in der Seitenleiste), **Board** je Bereich (ziehen, per
  Tastatur oder über das Menü, live bei allen), **Epic-Übersicht** mit Fortschritt.
- **Ticket-Diskussion** mit grauen Systemmeldungen je Änderung, ausblendbar;
  Zuweisungen und Kommentare zu eigenen Tickets in der Aktivität. **Kanäle bleiben frei
  von Ticketmeldungen:** Ein Schlüssel oder Link in einer Nachricht zeigt nur eine Karte,
  die sich selbst aktualisiert, und nur, wer das Ticket sehen darf.
- **Verknüpfte Seiten** (von beiden Seiten, auch über Bereichsgrenzen; sichtbar nur, wer
  beide Enden sieht), **Tags** und **Suche** (Strg+K findet Tickets, auch über
  `HC-42`).

Aus M4b Boards und Sprints:

- **Sprints je Bereich** (Reiter „Sprints“): anlegen, starten (höchstens einer läuft),
  abschließen mit der Wahl, ob Unerledigtes in den nächsten Sprint oder zurück in den
  Vorrat geht; die Bilanz (geplant, erledigt, übertragen) bleibt am Sprint. Der Wechsel
  des Sprints steht als Systemmeldung in der Ticket-Diskussion, nie in einem Kanal.
- **Vorrat** (Reiter „Vorrat“): Tickets ohne Sprint, mehrere auf einmal „in Sprint
  legen“. Am Ticket das Feld „Sprint“.
- **Mein Board** (Seitenleiste): alle mir zugewiesenen Tickets aller Bereiche, Spalten
  nach Kategorie; Ziehen setzt den ersten Status dieser Kategorie im Bereich des Tickets.
- **Daily-Ansicht:** das Board eines Bereichs „nach Person gruppiert“, voreingestellt
  auf den laufenden Sprint, mit Hervorhebung dessen, was seit dem letzten Arbeitstag den
  Status gewechselt hat; ein Klick auf eine Person filtert auf sie.

Aus M5 die KI-Grundlage:

- **KI-Verbindungen** zu Anbietern mit OpenAI-Protokoll (auch kompatible und lokale),
  Schlüssel verschlüsselt oder als Verweis auf eine Umgebungsvariable, Verbindungstest,
  Modellliste; ausgehende Aufrufe nur über eine SSRF-Sperre oder einen Proxy.
- **Wer welches Modell nutzt**: Zuordnung je Person, Gruppe oder als Standard; daraus
  das Recht `ai.use`. **Verbrauch** je Aufruf (Token, Kosten) nach Tag, Person, Agent,
  Bereich oder Verbindung.
- **KI-Richtlinie je Bereich** (alle, nur bestimmte Datenorte, keine KI) und
  **KI-Sperre** für einzelne Seiten und Dateien.
- **Suche nach Bedeutung** mit einem lokalen Modell (aus, bis es geladen ist): Eine Frage
  mit anderen Wörtern findet Seiten, Tickets und Dateien, jede nur für die, die sie lesen
  dürfen; dafür verlässt nichts den Server
  ([`docs/KI.md`](docs/de/KI.md#der-semantische-index)).
- **Text aus Anhängen**: Text-, Markdown-, CSV- und HTML-Dateien werden von selbst
  durchsuchbar; PDF, Word, Excel und PowerPoint, auch gescannt, mit der wahlfreien Rolle
  `convert` ([`docs/WIKI.md`](docs/de/WIKI.md#pdf--und-office-dateien-die-rolle-convert)).

Aus M6 Agenten als Mitarbeiter:

- **Agenten** mit Stufe (1 lesen, 2 vorschlagen, 3 intern schreiben) und
  Werkzeugfreigaben je Werkzeug („wie die Stufe“, „nur nach Freigabe“, „gesperrt“);
  sie sind Mitglied in Bereichen wie Personen und lesen nie mehr als die fragende
  Person, ihr eigenes Mitglied-Sein und das Publikum des Ortes erlauben.
- **Ansprechen**: Direktnachricht, `@`-Erwähnung in Kanal, Seiten- oder
  Ticket-Diskussion (Antwort im Thread), **Ticket-Zuweisung** mit Übergabe an andere
  Agenten; erledigt setzt immer ein Mensch.
- **Freigaben und Rückfragen** als Karten im Gespräch, Liste „Freigaben“;
  **Laufansicht** mit jedem Schritt, **Abbruch**; nach einem Absturz des Workers setzt
  ein anderer den Lauf aus seinem Journal fort, ohne eine Wirkung doppelt auszuführen.
- **Vorschläge** von Seiten und Skills mit Annehmen, Ablehnen und Zusammenführen;
  **Skills** (SKILL.md, organisationsweit oder je Bereich, mit Versionen, Import und
  Export); **Gedächtnis** je Agent und Bereich als normale Wiki-Seite; **persönliche
  Agenten** je Person; alles, was ein Agent schreibt, trägt das KI-Kennzeichen.

Aus M7 Automatisierung:

- **Aufgaben**: Ein Agent arbeitet ohne Anstoß, einmalig zu einem Zeitpunkt,
  wiederkehrend nach Zeitplan (in der Zeitzone der Aufgabe), als **Herzschlag** (meldet
  sich nur, wenn es etwas zu sagen gibt) oder als **Ereignisregel** (etwa „Ticket
  angelegt“, mit Ruhezeit und Ketten-Tiefe). Jede Aufgabe gehört einer Person und
  einem Ort, schreibt einen Verlauf jedes Termins und pausiert nach wiederholten
  Fehlschlägen; „Jetzt ausführen“, Pausieren und Übernehmen in der Oberfläche.
- **Budgets** je Organisation, Person oder Agent (Token oder Euro je UTC-Tag); ein Lauf
  über dem Budget endet mit dem Grund `budget`.
- **Prüffrist** je Bereich: Seiten, die zu lange nicht geprüft wurden, tragen „Prüfung
  fällig“; die Verantwortlichen bekommen eine Erinnerung.

Aus M8 die Öffnung über MCP:

- **`/mcp` für externe KI-Clients** (Claude Code, Codex): persönliche Zugangstoken
  (einmal angezeigt, nur gehasht gespeichert, mit Umfang und Ablauf), lesende und mit
  `write` schreibende Werkzeuge, nie mehr als die Person darf, nie Entwürfe oder
  KI-gesperrte Inhalte; was ein Token schreibt, trägt das KI-Kennzeichen.
- **Externe Agenten** als Teammitglieder mit Agenten-Token: holen zugewiesene Tickets
  ab und bringen sie bis „Zur Prüfung“.
- **Externe MCP-Server** als Werkzeugquelle der eigenen Agenten: jedes Werkzeug einzeln
  freigegeben (gesperrt, wenn der Server es ändert), schreibende nur mit Freigabe der
  fragenden Person; **Konnektoren** (Token oder OAuth, geteilt oder persönlich) und ein
  **Katalog** mit GitHub und GitLab, erweiterbar ohne Codeänderung.

Aus M9a der Betrieb in Produktion:

- **Sicherung** des ganzen Datenstands (Datenbank und Anhänge aus einem Snapshot) als
  geprüftes Archiv, über die Kommandozeile (`python -m app.ops backup …`) und nach
  Zeitplan (Compose-Dienst `backup`, CronJob im Chart) mit Aufbewahrung
  (Großvater-Vater-Sohn), verschlüsselter Offsite-Kopie mit restic und Alarmen;
  **Wiederherstellung** in eine leere Installation (`python -m app.ops restore …`), als
  Probe durchgespielt; seit M9b auch **im laufenden Betrieb** (`restore apply …
  --replace --confirm "<Organisation>"`): erst ein Sicherheitsarchiv, dann der
  **Wartungsmodus** (die API antwortet 503, der Worker pausiert), der Tausch in einer
  Transaktion (scheitert er, bleibt der alte Stand ganz), danach ist jede Person
  abgemeldet. Inhaber erledigen das alles auch in **Verwaltung → Sicherung**: sichern auf
  Knopfdruck, Archive herunter- und hochladen, gegen die Installation prüfen und
  einspielen (Bestätigung mit dem Namen der Organisation, danach die Wartungsseite).
- **Anmeldung über OpenID Connect**: Google als Vorlage (nur Client-ID und Secret
  eintragen), jeder andere Anbieter mit Discovery (Keycloak, Entra ID …); Konten
  verknüpfen im Profil. **Selbstregistrierung** für erlaubte Domains: das neue Konto
  wartet, bis ein Admin es freigibt („ohne Freigabe kommt niemand ins System“), und hat
  keine KI, bis ein Admin sie zuordnet.
- **Härtung**: Der Collab-Prozess bekommt kurzlebige, an eine Seite gebundene
  Berechtigungen statt des Sitzungs-Cookies; häufige und geleakte Passwörter werden
  abgelehnt; Cookies unter https mit `__Host-`; Admins melden eine Person überall ab;
  jede Tabelle hat eine Aufbewahrungsregel. Geprüft gegen OWASP ASVS 5.0 Stufe 2
  ([`docs/SICHERHEIT.md`](docs/de/SICHERHEIT.md)).
- **Chart** mit Autoskalierung (HPA) für API und Worker, PodDisruptionBudgets,
  Sicherungs-CronJob und gemessenen Requests; **Lasttest** mit 200 Personen
  ([Steckbrief](docs/STECKBRIEF.md#gemessen-lasttest-mit-200-personen-m9)).

Aus M9b der Rest des Betriebs:

- **Anhänge in S3** (`HERD_STORAGE=s3`, eigener S3-Client, Umzug mit `python -m app.ops
  storage copy --to s3`) und **mehrere Collab-Instanzen** (jede Seite in PostgreSQL an
  eine gebunden, ohne Redis; ein Rollout schickt die Browser ohne Verlust auf eine andere
  Instanz).
- **Zweiter Faktor mit TOTP**, freiwillig für jedes Konto mit Passwort (QR-Code,
  Wiederherstellungscodes, Zurücksetzen durch Admins); **„Angemeldete Geräte“** im
  Profil (einzelne oder alle anderen abmelden); Sitzungen enden nach 24 Stunden ohne
  Nutzung; erneute Anmeldung vor dem Verknüpfen eines Anbieters.
- **Härtung nach ASVS J7 bis J14:** Schreibgrenze je Person und Minute, optionaler
  Virenscan (clamd), TLS zur Datenbank, wechselbares internes Token, eigener Rückruf je
  OAuth-App mit Prüfung von `iss`, optional getrennte Datenbankrollen.

Aus M10 der Kalender (seit Version 1.1.0, siehe
[`docs/RELEASE-1.1.0.md`](docs/RELEASE-1.1.0.md)):

- **Kalender in jedem Bereich** (persönlich, Team, offen; bis 20 je Bereich) mit
  denselben Rollen wie Wiki und Tickets: lesen ab Leser, Termine schreiben ab Autor,
  Kalender anlegen, importieren und abonnieren ab Moderator. Je ein Standardkalender im
  eigenen Bereich und in „Allgemein“. Die Seite **Kalender** zeigt Monat, Woche, Tag und
  Agenda, per Tastatur bedienbar, in der Zeitzone der Person; dazu als Überlagerung
  Fälligkeiten von Tickets, Sprints und die nächsten Termine von Aufgaben.
- **Termine und Serien** (täglich bis jährlich, nach RFC 5545), ändern für „nur
  diesen“, „diesen und folgende“ oder „alle“; **private Termine** zeigen anderen nur
  „Belegt“. **Einladungen** an Personen, Agenten und Adressen mit Zusage, „vielleicht“
  und Absage, in der Aktivität zu beantworten; Eingeladene sehen ihren Termin auch ohne
  Zugang zum Bereich, sonst ist ein Termin eines Team-Bereichs für Außenstehende nicht
  vorhanden. **Erinnerungen** in der Aktivität; **Verfügbarkeit** und **Terminsuche**
  für bis zu 50 Personen, ohne je zu zeigen, womit jemand belegt ist.
- **iCalendar:** Import und Export von `.ics`, **Feeds** eines Kalenders oder von
  „Meine Termine“ für andere Kalenderprogramme (Abruf mit HTTP Basic und einem Token,
  das einmal gezeigt wird) und **Abos** von `.ics`-Adressen als nur lesbare Kalender
  (Feiertage, Vereinskalender).
- **Verbundene Kalender:** Jede Person verbindet eigene Kalender bei **Google** (OAuth)
  oder über **CalDAV** (etwa Nextcloud, mit App-Passwort), je Kalender in beide
  Richtungen, nur lesend oder nur als Verfügbarkeit. Abgeglichen wird im Standard alle
  fünf Minuten und gleich nach eigenen Änderungen; ändern sich beide Seiten, gilt der Stand des
  Anbieters, und die eigene Fassung bleibt 30 Tage unter „Konflikte“ lesbar. Auf Wunsch
  gehen Kopien der eigenen Einladungen in einen verbundenen Kalender; Einladungen an
  Adressen von außen verschickt nur ein verbundener Google-Kalender, sonst gibt man die
  `.ics` des Termins weiter. Abgleich und Feeds schaltet die Verwaltung ein (beide
  Standard aus).
- **Agenten und Kalender:** Agenten lesen Kalender im Rahmen ihrer Rechte und finden
  freie Zeiten (`find_free_time`), die eigenen Termine der fragenden Person nur in der
  Direktnachricht allein mit ihr; sie **schlagen Termine vor** (die Person nimmt an oder
  lehnt ab), schreiben ab Stufe 3 direkt, wo der Bereich das zulässt, und laden Adressen
  von außen nur mit Freigabe ein (Stufe 4). Termine, die ein Agent angelegt hat, tragen
  das KI-Kennzeichen. Über `/mcp` lesen externe Clients Kalender, ohne Schreiben und
  ohne Terminsuche.
- **Admins** haben fremde Team- und persönliche Kalender nicht in ihren Listen; sie
  erreichen sie nur über den Bereich, und das steht im Audit. Wer einen Kalender
  archiviert, löscht seine Termine für alle, auch für Eingeladene.
- **Betrieb:** keine Pflichteinstellung, drei Schleifen im Worker (Erinnerungen, Abos,
  Abgleich), Metriken und vier Alarme, gemessen im
  [Steckbrief](docs/STECKBRIEF.md#kalender-m10), vorgeführt in
  [Demo M10](docs/demo/m10.md).

Aus M11 Google Drive und E-Mail (ebenfalls seit Version 1.1.0). Beides bindet Dienste
Dritter nur als Client an: gespeichert sind Verbindungen, Verweise, Entwürfe und was
jemand übernimmt; gelesen und gesucht wird bei jeder Anfrage beim Anbieter. Die
Verwaltung schaltet Drive und Mail je einzeln ein (beide Standard aus) und richtet für
Google eine App ein; eine IMAP-Verbindung braucht keine.

- **Google Drive** (nur lesend, auch geteilte Ablagen): eine Verbindung je Person (bis
  3) oder je Team- oder offenem Bereich (eine, durch Moderierende). Dateien und Ordner
  hängen als **Verweis** an Seiten, Tickets und Bereichen; wer das Ziel liest, sieht
  Titel und Link, die Einzelheiten nur, wenn eine eigene Verbindung oder die des
  Bereichs die Datei bei Google öffnet. **Suche** in den verwiesenen Ordnern, **als
  Seite übernehmen** (Google Docs, Sheets, Slides, Markdown, Text, HTML; PDF und Office
  als Anhänge), eine **KI-Sperre** je Verweis.
- **Postfächer** über **IMAP und SMTP** (mit App-Passwort; Microsoft-Postfächer gehen
  nicht) oder **Gmail**: je Person bis 3 und je Team- oder offenem Bereich bis 3. Eine
  schlichte **Ansicht** des Posteingangs zum Lesen, Suchen und Antworten (HTML nur als
  Text, Anhänge nur als Download nach dem Virenscan), **Entwürfe** im System, Senden
  nur aus der Adresse des Postfachs, ohne Anhänge und Bcc, mit Grenzen je Postfach.
  Das System ändert nichts im Postfach außer dem Senden und der Kopie in „Gesendet“.
- **Mail in Tickets:** eine Mail von Hand **als Ticket** oder **in einen Thread**
  übernehmen; der **Eingang** eines Team-Postfachs (Schalter durch Moderierende, Standard
  aus) macht aus jeder neuen Mail ein Ticket, gemeldet von „E-Mail-Eingang“, und hängt
  Antworten in dessen Thread. Diese Tickets lesen alle Leser des Bereichs.
- **Agenten mit Drive und Mail:** Sie lesen Drive-Verweise, suchen und lesen Dateien im
  Rahmen ihrer Rechte und der KI-Richtlinie; sie lesen nur das **eigene Postfach** der
  fragenden Person, wenn sie es geöffnet hat, und nur für sie allein (nie ein
  Team-Postfach); Entwürfe schreiben sie ab Stufe 2, **gesendet wird nur nach Freigabe**
  (Stufe 4). Wer Post von außen liest, trägt die Marke „von außen“: direkte
  Schreibzugriffe warten dann auf Freigabe. `/mcp` bietet nichts aus Drive und Mail.
- **Admins** sehen von persönlichen Verbindungen und Postfächern nur, dass es sie gibt,
  und können sie trennen; den Inhalt lesen sie nie.
- **Betrieb:** keine Pflichteinstellung, eine Schleife im Worker (Eingang der
  Team-Postfächer), Metriken und fünf Alarme, gemessen im
  [Steckbrief](docs/STECKBRIEF.md#e-mail-m11), vorgeführt in
  [Demo M11](docs/demo/m11.md). Gegen echtes Google ist das noch nicht geprüft.

## Aufbau

Ein Bild der Teile und wohin sie verbinden:

![Überblick: Browser und Reverse-Proxy vor der API; API, Worker und Collab mit PostgreSQL, Dateien und Sicherungen; Modellanbieter, MCP, Google, IMAP/SMTP und OIDC nur über den Egress-Schutz](docs/architecture/overview.svg)

Im Code: Router → Service → Repository; Ereignisse gehen über die Outbox an die
Handler des Workers und über NOTIFY und SSE in den Browser; nur `app/runtime/` spricht
mit Pydantic AI.

![Schichten: Router, Service, Repository und PostgreSQL; Outbox, Worker-Handler, NOTIFY und SSE zurück zum Browser; die Laufschleife ruft Modelle nur über app/runtime/](docs/architecture/layers.svg)

Drive, Mail, Kalender und MCP: was bei uns liegt und was beim Anbieter bleibt.

![Integrationen: Drive-Dateien und Mails bleiben beim Anbieter und werden bei jedem Abruf gefragt, gespeichert werden nur Verknüpfungen und Übernommenes; Kalender werden gespiegelt; MCP-Ergebnisse stehen im Journal](docs/architecture/integrations.svg)

Alle sieben Diagramme und wie sie entstehen: [`docs/architektur/README.md`](docs/de/architektur/README.md).

## Dokumentation

Alle Dokumente unten gibt es auch als Website mit Suche, auf Deutsch und Englisch:
[janschachtschabel.github.io/to-herd-cats-ai-harness/de/](https://janschachtschabel.github.io/to-herd-cats-ai-harness/de/) (aus diesen Dateien gebaut von
[`docs/site/build.py`](docs/site/build.py) bei jeder Änderung auf `main`).

Zum Einstieg: [`docs/BENUTZUNG.md`](docs/de/BENUTZUNG.md) (Rundgang für alle, die die App
benutzen), [`docs/FUNKTIONEN.md`](docs/de/FUNKTIONEN.md) (was die App kann, auf einer Seite), [`docs/RUNDGANG.md`](docs/de/RUNDGANG.md) (die App in 49 Bildern), [`docs/INSTALLATION.md`](docs/de/INSTALLATION.md) (welcher Installationsweg),
[`docs/VERWALTUNG.md`](docs/de/VERWALTUNG.md) (die App für ein Team einrichten, Schritt für Schritt),
[`docs/GOOGLE.md`](docs/de/GOOGLE.md) (ein Google-Projekt für Anmeldung, Kalender, Drive und Gmail),
[`docs/KONFIGURATION.md`](docs/de/KONFIGURATION.md) (jede Einstellung mit Standardwert) und
[`docs/BETRIEB.md`](docs/de/BETRIEB.md) (Hinweise für den Betrieb, Freigaben und Updates).

Bedienung und Betrieb des Wikis: [`docs/WIKI.md`](docs/de/WIKI.md), der Nachrichten:
[`docs/NACHRICHTEN.md`](docs/de/NACHRICHTEN.md), der Tickets:
[`docs/TICKETS.md`](docs/de/TICKETS.md), des Kalenders (drei Teile: für Personen, für
die Verwaltung und für den Betrieb, danach die Regeln zum Nachschlagen):
[`docs/KALENDER.md`](docs/de/KALENDER.md), von Google Drive (Verbindungen, Verweise,
Suche, Übernahme als Seite): [`docs/DRIVE.md`](docs/de/DRIVE.md), der Postfächer
(IMAP und Gmail, Posteingang, Entwürfe, Senden, Übernahme, Eingang):
[`docs/MAIL.md`](docs/de/MAIL.md),
der KI-Anbindung (Verbindungen, Schlüssel,
Zuordnung, Verbrauch, Richtlinie): [`docs/KI.md`](docs/de/KI.md), der Agenten (Bedienung,
Verwaltung, Worker, Metriken) und der Aufgaben: [`docs/AGENTEN.md`](docs/de/AGENTEN.md), von
MCP (Token, `/mcp` mit Claude Code und Codex, externe Agenten, Server, Konnektoren,
Katalog, Betrieb): [`docs/MCP.md`](docs/de/MCP.md), von Sicherung und Wiederherstellung:
[`docs/SICHERUNG.md`](docs/de/SICHERUNG.md), der Anmeldung (Passwort, OIDC, Freigabe):
[`docs/ANMELDUNG.md`](docs/de/ANMELDUNG.md), die Installation auf einem Hostinger-VPS:
[`docs/HOSTINGER.md`](docs/de/HOSTINGER.md), die Sicherheitsprüfung:
[`docs/SICHERHEIT.md`](docs/de/SICHERHEIT.md).

Weitere Dokumente: [Steckbrief](docs/STECKBRIEF.md) (Betriebsdaten, gemessene
Ressourcen), [Demo M1](docs/demo/m1.md), [Demo M2](docs/demo/m2.md),
[Demo M3](docs/demo/m3.md), [Demo M4](docs/demo/m4.md), [Demo M6](docs/demo/m6.md),
[Demo M7](docs/demo/m7.md), [Demo M8](docs/demo/m8.md), [Demo M9](docs/demo/m9.md), [Demo M10](docs/demo/m10.md),
[Demo M11](docs/demo/m11.md),
[Compose-Referenz](deploy/compose/README.md),
[Helm-Chart](deploy/helm/to-herd-cats-ai/values.yaml).

## Entwicklung

Voraussetzungen: Python 3.13 mit [`uv`](https://docs.astral.sh/uv/), Node 22 mit npm,
PostgreSQL 16 oder neuer mit [pgvector](https://github.com/pgvector/pgvector). Die
Standard-URLs erwarten die Rolle `herd` (Passwort `herd`) auf `localhost:5433` mit den
Datenbanken `herd` und `herd_test`. In beiden legt ein Superuser die Erweiterung einmal
an, sonst bricht der erste Start mit `migrate.vector_missing` ab:

```sql
CREATE SCHEMA IF NOT EXISTS herd_vector;
CREATE EXTENSION IF NOT EXISTS vector SCHEMA herd_vector;
GRANT USAGE ON SCHEMA herd_vector TO PUBLIC;
```

```bash
cd backend && uv sync
cd backend && HERD_BOOTSTRAP_ADMIN_EMAIL=admin@example.com \
  HERD_BOOTSTRAP_ADMIN_PASSWORD=lantern-orbit-73-q HERD_LOG_FORMAT=text \
  uv run python -m app.launch          # migriert, dann API auf :8080, Proben auf :9090

cd frontend && npm ci && npm run dev   # Vite; leitet /api und /collab an http://localhost:8080 weiter
```

`HERD_ROLE` wählt, was der Prozess tut: `all` (Standard: migrieren, dann bedienen),
`api`, `migrate`, `worker` (der Verteiler der Outbox, die Läufe der Agenten, die
fälligen Aufgaben und der
interne Port 9090; mehrere Worker nebeneinander sind sicher) oder `collab` (nur der
Live-Bearbeitungsprozess, `node collab/server.mjs`). `all` enthält den Worker. In
`all` startet die API den Collab-Prozess als Kindprozess auf
`127.0.0.1:${HERD_COLLAB_PORT}`, wenn `HERD_INTERNAL_TOKEN` gesetzt ist (dafür
`cd collab && npm ci`); ohne Token bleibt die Live-Bearbeitung aus. Alle
Einstellungen sind `HERD_*`-Variablen (`backend/app/core/config.py`); jede steht mit
Standardwert in [`docs/KONFIGURATION.md`](docs/de/KONFIGURATION.md), die Zusammenhänge in
den Dokumenten ihres Bereichs. Grundeinstellungen der Prozesse, die selten
zu ändern sind:

| Variable | Standard | Wirkung |
|---|---|---|
| `HERD_PUBLIC_PORT` | `8080` | Port der API und der Weboberfläche (`/api`, `/mcp`, `/collab`) |
| `HERD_INTERNAL_PORT` | `9090` | Port für Proben (`/health`, `/ready`), Metriken (`/metrics`) und die Rückrufe des Collab-Prozesses (`/internal/*`); nie nach außen freigeben |
| `HERD_BOOTSTRAP_ORG_NAME` | `Meine Organisation` | Name der Organisation, die der allererste Start aus der Umgebung anlegt (die Einrichtung im Browser fragt selbst danach; die Oberfläche ändert ihn danach nicht; `restore apply --replace` verlangt ihn als Bestätigung); ein Wort daraus darf nicht im Passwort der ersten Inhaberin stehen |
| `HERD_SESSION_COOKIE_NAME` | `herd_session` | Name des Sitzungs-Cookies; über https mit dem Präfix `__Host-` ([`docs/ANMELDUNG.md`](docs/de/ANMELDUNG.md)) |
| `HERD_COLLAB_API_URL` | `http://127.0.0.1:<HERD_INTERNAL_PORT>` | Wo der Collab-Prozess die API erreicht (ihren internen Port); nur für die Rolle `collab` in einem eigenen Container oder Pod nötig (Compose und Chart setzen sie) |
| `HERD_COLLAB_SCRIPT` | `collab/server.mjs` des Quellstands (im Image `/app/collab/server.mjs`) | Das Skript, das `node` als Collab-Prozess startet; nur für eigene Pfade |
| `HERD_COLLAB_ADVERTISE_URL` | in Rolle `all` `ws://127.0.0.1:<HERD_COLLAB_PORT>` | Wo die API eine Collab-Instanz erreicht (`ws://host:port`); Pflicht für die Rolle `collab` (ohne startet sie nicht; Chart: Pod-IP, Compose: Containername); in Rolle `all` setzt die App sie selbst ([`docs/WIKI.md`](docs/de/WIKI.md), „Mehrere Collab-Instanzen“) |

Nach Änderungen an der API `npm run generate:api` im Frontend ausführen.

Demodaten für eine frische Test-Installation (drei Personen, der Bereich „Team Nord“
mit zwei Seiten, Kanäle mit Threads, Erwähnungen und Reaktionen, eine Direktnachricht,
eine Seiten-Diskussion mit Systemmeldungen, dazu elf Tickets: ein Epic mit Stories,
Aufgaben und einem Fehler in mehreren Status samt einem eigenen Status „Blockiert“,
Zuweisungen, Tags, eine verknüpfte Seite, Kommentare und ein Ticket-Schlüssel im Kanal;
drei Sprints: „Sprint 45“ abgeschlossen mit Bilanz, „Sprint 46“ laufend, „Sprint 47“
geplant, und ein Vorrat; der Worker muss laufen). Das Kommando ist
`backend/scripts/demo_seed.py`; die Bausteine der Demo liegen in `backend/app/demo/`
(im Image, damit die Verwaltung sie später auch laden kann):

```bash
cd backend && HERD_DEMO_ADMIN_PASSWORD=lantern-orbit-73-q HERD_DEMO_PASSWORD=seed-people-pw-123 \
  uv run python -m scripts.demo_seed --base http://127.0.0.1:8080 --admin admin@example.com
```

Mit einem Modell legt dasselbe Skript auch Agenten bei der Arbeit an (Hilda und Otto in
„Team Nord“, ein Gespräch, ein Ticket bis „Zur Prüfung“, ein offener Vorschlag, eine
Gedächtnisseite und eine wartende Freigabe): `HERD_DEMO_AI_KIND` schaltet das ein
(`local`, `openai` oder `openai_compatible`, dazu `HERD_DEMO_AI_URL`; mit dem Stub
außerdem `HERD_DEMO_AI_STUB`, damit die Demo seine Antworten vorgibt). Einzelheiten in
`backend/app/demo/ai.py` (das Modell: `ai_model.py`). Mit `--mcp-stub <URL>`
kommt ein MCP-Server auf dem MCP-Stub dazu, mit `--oidc-stub <Issuer>` ein
Anmeldeanbieter „Demo-Anmeldung“ auf dem OIDC-Stub (`backend/tests/support/oidc_stub.py`;
Selbstregistrierung für `demo.example`, Konten warten auf Freigabe). Dafür braucht die
App `HERD_PUBLIC_URL`, den Host des Stubs in `HERD_OIDC_ALLOWED_HOSTS`, das Secret des
Stubs als `HERD_OIDC_STUB_SECRET` und sein Zertifikat in `SSL_CERT_FILE`
([Demo M9](docs/demo/m9.md)). Ohne diese Schalter erreicht die Demo kein fremdes Netz.
Mit `--totp-file <Datei>` meldet sich Ben mit zweitem Faktor an: Das Skript richtet TOTP
für ihn über die API ein und schreibt den Schlüssel (für eine Authenticator-App) und
seine zehn Wiederherstellungscodes in die neue Datei (nur für ihre Besitzerin lesbar,
Modus 0600; eine vorhandene Datei überschreibt es nie). Ausgegeben wird davon nichts.
Kalender legt das Skript immer an (den Kalender „Team Nord“ mit einer Wochenrunde,
einen Kick-off, einen ganztägigen Ausflug und Bens private Termine); mit
`--calendar-stub <URL>` verbindet Anna außerdem den CalDAV-Stub der Tests
(`python -m tests.support.caldav_stub_process`; die App braucht dessen Host in
`HERD_CALENDAR_ALLOWED_HOSTS`, sein Zertifikat in `SSL_CERT_FILE` und
`HERD_SECRET_KEY`), Einzelheiten in [Demo M10](docs/demo/m10.md).
Mit `--drive-stub <URL>` (der OAuth-Stub der Tests) verbindet Anna „Team Nord“ mit dem
Drive-Stub und hängt einen Ordner und ein Dokument an; mit `--mail-stub <URL>` (die
Steuerung des Mail-Stubs, `python -m tests.support.mail_stub_process`) verbindet sie das
Team-Postfach „Team Nord Post“ mit Eingang, eine Kundenmail kommt an, ein Angebot bleibt
Entwurf. Beides nur gegen Stubs (echtes Google: Frage J1), Einzelheiten und nötige
Einstellungen in [Demo M11](docs/demo/m11.md).

### KI ausprobieren

Ohne echten Anbieter geht es mit dem Stub aus den Tests (`backend/tests/support/openai_stub.py`;
Testcode, nicht im Image):

```bash
cd backend && uv run python -m tests.support.openai_stub --port 8099
```

Dann in der App (Verwaltung → KI): eine Verbindung der Art `local` mit
`http://127.0.0.1:8099/v1` einrichten (ohne Schlüssel), „Modelle abrufen“ oder das
Modell `gpt-6-luna` eintragen, testen und unter der Zuordnung als „Standard der
Organisation“ wählen. Danach unter
Verwaltung → Agenten einen Agenten anlegen (aktiv, mit verantwortlicher Person) und ihm
eine Direktnachricht schreiben; der Worker muss laufen (`HERD_ROLE=all` oder ein
eigener `worker`). Der Stub antwortet „stub reply“; was er sagen oder welche Werkzeuge
er aufrufen soll, legt `POST /_stub/script` fest ([`docs/KI.md`](docs/de/KI.md#testen-ohne-anbieter)).
In Compose läuft der Stub nicht mit; die Verbindung braucht dort eine Adresse, unter der
der App-Container den Stub erreicht (Stub mit `--host 0.0.0.0`). Diesen Weg hat hier
niemand geprüft.

Regeln für Beiträge: [`CLAUDE.md`](CLAUDE.md) (Schichten, `org_id`, Paginierung,
Fehlerform, i18n, Lizenzen, Commit-Format). Neue Funktionen beginnen mit einem
fehlschlagenden Test.

## Prüfbefehle

Die Tests brauchen PostgreSQL (`HERD_TEST_DATABASE_URL`, Standard
`postgresql+asyncpg://herd:herd@localhost:5433/herd_test`). Der Zwei-Knoten-Test der
Live-Zustellung (`backend/tests/test_live_two_nodes.py`) legt eine Wegwerf-Datenbank an
und braucht dafür CREATEDB für die Rolle `herd` (einmal als Superuser:
`ALTER ROLE herd CREATEDB`; in der CI ist `herd` Superuser).

```bash
cd backend && uv run pytest && uv run ruff check . && uv run ruff format --check . \
  && uv run mypy app scripts && uv run python -m scripts.check_migrations
cd frontend && npm run lint && npm run typecheck && npm test && npm run build \
  && node scripts/check-i18n.mjs && npm run check:api
cd collab && npm run lint && npm test && npm run test:integration   # Integration: echte API,
                                       # Wegwerf-Datenbank (psql, uv nötig), zwei Yjs-Clients
cd e2e && npm ci && npx playwright install chromium && npx playwright test
                                       # Browser: Live-Bearbeitung, Nachrichten, Tickets und Agenten mit zwei
                                       # Personen in der echten App (Rolle all mit Worker,
                                       # Wegwerf-Datenbank); vorher
                                       # `npm run build` in frontend/. Ein vorhandenes Chromium
                                       # nimmt PLAYWRIGHT_CHROMIUM_EXECUTABLE.
docker build -t to-herd-cats-ai:local . && bash deploy/compose/smoke.sh   # endet mit SMOKE OK
SMOKE_NODES=1 bash deploy/compose/smoke.sh   # zwei API-Knoten und Worker: Nachricht an A,
                                       # live über /api/stream an B; beide Läufe legen
                                       # ein Ticket an und warten auf die Systemmeldungen;
                                       # zuletzt Demo-Daten auf A, Fortschritt auf B
bash deploy/compose/load.sh            # Ressourcen und Laufzeiten für den Steckbrief
```

Helm-Chart, Lizenzprüfung und Release stehen in `CLAUDE.md`. Die CI
(`.github/workflows/ci.yml`) führt für jeden Pull Request, jeden Push auf `main` und
(über `release.yml`) jedes Release-Tag alles davon aus, dazu `pip-audit`,
`npm audit`, `kubeconform`, `promtool` und Trivy.

## Lizenz

Apache-2.0, siehe [`LICENSE`](LICENSE) und [`NOTICE`](NOTICE).

Die mitgelieferte Skill-Bibliothek (`backend/app/skill_library/`) ist aus
[knowledge-work-plugins](https://github.com/anthropics/knowledge-work-plugins) von
Anthropic abgeleitet, fest auf einem Commit, ebenfalls unter Apache-2.0. Jede Datei
ist geändert und nennt am Ende ihre Quelle; die Liste mit Quellpfaden steht in
[`backend/app/skill_library/NOTICE`](backend/app/skill_library/NOTICE).
`backend/scripts/check_skill_library.py` prüft Lizenz, Herkunft und Prüfsummen (CI-Job
`licenses`).
