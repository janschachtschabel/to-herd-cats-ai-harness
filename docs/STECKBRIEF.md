# Steckbrief To Herd Cats

Stand: Version 1.7.0 (02.01.2027, vorbereitet bis zum Tag; Freigabehinweis
[`RELEASE-1.7.0.md`](RELEASE-1.7.0.md)): der Schnellzugriff oben, das Ticket neben dem Board und
der Seitenbaum mit Vorlagen und Beobachten auf 1.6.0 (Tag vom 01.01.2027,
[`RELEASE-1.6.0.md`](RELEASE-1.6.0.md)): Word- und Excel-Dateien durch die KI und Whiteboards
mit Abstimmung, Bildern und Abspielen auf 1.5.0 (Tag vom 31.12.2026,
[`RELEASE-1.5.0.md`](RELEASE-1.5.0.md)): Whiteboards, der KI-Chat von Anfang an mit PDF und
Office, Agenten, die selbstständig arbeiten, Wikis, die KI pflegt, das Open Knowledge Format
und eine Beispielfirma auf 1.4.0 (veröffentlicht am 26.12.2026,
[`RELEASE-1.4.0.md`](RELEASE-1.4.0.md)): der KI-Chat, Teams, die Agentenseite mit neuen
Auslösern, Obsidian, Agenten über MCP und Kopien in Google Drive auf 1.3.0
(veröffentlicht am 25.12.2026, [`RELEASE-1.3.0.md`](RELEASE-1.3.0.md)): das Wiki ohne Markdown mit Formeln, die Breite
großer Bildschirme und das Suchmodell per Knopf auf 1.2.0 (veröffentlicht am 25.12.2026,
[`RELEASE-1.2.0.md`](RELEASE-1.2.0.md)): durchsuchbare Anhänge, die Suche nach Bedeutung,
Profile fürs Team und die Dateien eines Bereichs auf 1.1.0 (veröffentlicht am 24.12.2026,
[`RELEASE-1.1.0.md`](RELEASE-1.1.0.md)): die Einrichtung im Browser (18.12.2026) und das
Schlusspaket (Demo-Daten aus der Verwaltung, Skill-Bibliothek, Hilfe und Systemseite,
Architektur, Rundgang) auf M11 (Google Drive und E-Mail; gebaut nach Version 1.0.0,
17.12.2026, beschrieben in [`DRIVE.md`](de/DRIVE.md) und [`MAIL.md`](de/MAIL.md)) auf M10
(Kalender, 03.12.2026, [`KALENDER.md`](de/KALENDER.md)) und M9 (Produktion) ganz: M9a
(Sicherung und Wiederherstellung, Anmeldung über OIDC mit Freigabe, Collab-Berechtigungen,
volles Chart, ASVS-Prüfung, Lasttest) und M9b (Einspielen im Betrieb und in der
Verwaltung, S3, mehrere Collab-Instanzen, TOTP, die ASVS-Lücken J7–J14, Docker-Server-Stack),
auf Meilenstein 8 (Öffnung: MCP), M7 (Automatisierung), M6 (Agenten als Mitarbeiter) und
M5 (KI-Grundlage), 19.11.2026, Version 1.0.0 (nie veröffentlicht; die erste
veröffentlichte ist 1.1.0, was nach 1.7.0 kommt: [`RELEASE-NEXT.md`](RELEASE-NEXT.md)). Der
Steckbrief wird mit jedem Meilenstein aktualisiert (Spezifikation 12.7). Die Messwerte aus
M2 (Image, Compose, `docker stats`) bleiben stehen. Ohne Docker, an Prozessen auf der
Maschine, sind gemessen: die Nachrichten aus M3, die Tickets aus M4, die Sprints und
Boards aus M4b, die Agenten aus M6, die Automatisierung aus M7 und der Endpunkt `/mcp` aus
M8 (Abschnitte [Gemessen: Nachrichten](#gemessen-nachrichten-m3-ohne-docker), [Tickets
(M4)](#tickets-m4), [Sprints und Boards (M4b)](#sprints-und-boards-m4b), [Agenten
(M6)](#agenten-m6), [Automatisierung (M7)](#automatisierung-m7) und [MCP (M8)](#mcp-m8)),
dazu aus M9 (Task 10, 16.11.2026) der Lasttest mit 200 Personen auf zwei API-Prozessen,
die tatsächlich genutzten Datenbankverbindungen, Sicherung und Wiederherstellung von
10.000 Seiten mit 1 GiB Anhängen und die Schreibgrenze durch `NOTIFY`
([Lasttest](#gemessen-lasttest-mit-200-personen-m9),
[Sicherung](#gemessen-sicherung-und-wiederherstellung-m9),
[NOTIFY](#gemessen-schreibgrenze-durch-notify-m9)), aus M9b die Live-Bearbeitung mit zwei
Collab-Instanzen und Sicherung und Wiederherstellung mit S3 ([zwei
Instanzen](#gemessen-live-bearbeitung-mit-40-editoren-und-zwei-instanzen-m9b),
[S3](#gemessen-sicherung-und-wiederherstellung-mit-s3-m9b)) und aus M10 (Task 3c,
19.11.2026) die Entfaltung der Kalenderserien beim Lesen
([Kalender](#kalender-m10-entfaltung)) und aus Task 23 (03.12.2026) der Kalender mit
Einladungen und Abgleich: Wochenansicht und „Meine Termine“, Verfügbarkeit, Erinnerungen
mit drei Workern, Abgleich von 200 CalDAV-Konten und Import ([Kalender
(M10)](#kalender-m10)) und aus M11 (Task 23, 17.12.2026) die E-Mail: Posteingang mit 20
Personen, Speicher bei Downloads, das Lesekind, hängende Server und der Eingang von 100
Postfächern ([E-Mail (M11)](#e-mail-m11)); nach 1.1.0 aus M5-Rest (Task 7, 18.12.2026) die
Umwandlung von 200 Anhängen auf einem Worker
([Umwandlung](#gemessen-umwandlung-von-anhängen-m5-rest)) und die Suche nach Bedeutung mit
dem echten Modell, dazu die Rolle `convert` mit echten PDFs (Tasks 8, 12 und 13,
24.12.2026, [Hybride Suche](#gemessen-hybride-suche-m5-rest)). Was nicht gemessen ist, steht unter [Nicht
gemessen](#nicht-gemessen-hier-nicht-möglich-oder-nicht-gemacht).

## Kurzbeschreibung

Selbst betriebenes Arbeitssystem für Teams: Wiki, Aufgaben und Kanäle in Bereichen mit
einem Rechtemodell, KI-Agenten als Teammitglieder. **Vorhanden (M1):** Anmeldung mit
Sitzungen, Personen, Gruppen, Bereiche (offen, Team, persönlich), Rollen und
Rechteprüfung, Audit, Verzeichnissuche, Oberfläche mit Navigation und Verwaltung.
**Vorhanden (M2):** Wiki je Bereich mit Seitenbaum, Markdown-Editor, Live-Bearbeitung
(Collab-Prozess, Generationen), Versionen mit Diff und Wiederherstellung, Papierkorb, Tags
(systemweit und je Bereich), Anhänge, Volltextsuche, Markdown-Import und -Export.
**Vorhanden (M3):** Kanäle je Bereich, Direktnachrichten, Threads, Erwähnungen,
Reaktionen, Lesestand, Diskussion je Wiki-Seite mit Systemmeldungen, Aktivität „Für mich“,
Suche in Nachrichten, Live-Zustellung über Server-Sent Events (auch über mehrere
API-Knoten), Outbox mit Worker, Einsicht der Verwaltung in Direktnachrichten mit
Begründung und Audit. **Vorhanden (M4):** Tickets je Bereich (Epic, Story, Aufgabe, Fehler
mit Hierarchie), Status-Workflow je Bereich nach Kategorien, Zuweisung, Liste und „Meine
Tickets“, Board, Epic-Übersicht, Ticket-Diskussion mit Systemmeldungen, Ticket-Karten in
Nachrichten, Verknüpfung mit Wiki-Seiten, Tags, Suche. **Vorhanden (M4b):** Sprints je
Bereich (höchstens einer läuft; Abschluss mit Bilanz), Vorrat, „Mein Board“ über alle
Bereiche nach Kategorie, Daily-Ansicht des Boards nach Person. **Vorhanden (M5):**
KI-Verbindungen zu Anbietern mit OpenAI-Protokoll (Schlüssel verschlüsselt oder als
Verweis auf eine Variable, ausgehende Aufrufe hinter einer SSRF-Sperre), Zuordnung von
Modellen zu Personen und Gruppen, Verbrauch je Aufruf, KI-Richtlinie je Bereich und
KI-Sperre für Seiten, Agenten mit Direktnachricht und Laufschleife im Worker. **Vorhanden
(M6):** Agenten als Mitarbeiter: Stufen 1 bis 3 mit Werkzeugfreigaben (damals 22
Werkzeuge; seit M10 hat der Katalog 30, seit M11 37), Erwähnung in Kanal und Thread,
Ticket-Zuweisung und Übergabe, Freigaben und Rückfragen, Laufansicht und Abbruch,
Wiederaufnahme nach Absturz aus dem Journal, Seiten- und Skill-Vorschläge, Skills
(SKILL.md), Gedächtnis je Bereich, persönliche Agenten. **Vorhanden (M7):** Aufgaben der
Agenten ohne Anstoß im Gespräch: einmal, wiederkehrend (Cron mit Zeitzone), als Heartbeat
mit Checkliste und aktiven Stunden und als Ereignis-Regel eines Bereichs (mit Ruhezeit und
Tiefengrenze); jede gehört einer Person und hat einen Ort; Tagesbudgets in Tokens und Euro
je Organisation, Person und Agent; Prüffrist für Wiki-Seiten mit täglichem Durchlauf.
**Vorhanden (M8):** der Endpunkt `/mcp` für externe KI-Clients (Claude Code, Codex) mit
persönlichen Zugangstoken (Umfang, Ablauf, nur gehasht gespeichert), lesenden und
schreibenden Werkzeugen im Rahmen der Rechte der Person und der KI-Richtlinie; externe
Agenten mit Agenten-Token und Ticket-Abholung; externe MCP-Server als Werkzeugquelle der
eigenen Agenten mit Freigabe je Werkzeug und Fingerabdruck (schreibende Werkzeuge auf
Stufe 4, immer mit Freigabe der fragenden Person), Konnektoren (Token oder OAuth mit PKCE,
geteilt oder persönlich) und ein Katalog mit GitHub und GitLab. **Vorhanden (M9a):**
Sicherung des ganzen Datenstands (Datenbank und Anhänge aus einem Snapshot) über die
Kommandozeile, nach Zeitplan mit Aufbewahrung, Offsite-Kopie mit restic und Alarmen;
Wiederherstellung in eine leere Installation mit Probe
([`SICHERUNG.md`](de/SICHERUNG.md)); Anmeldung über OpenID Connect (Google als Vorlage,
jeder andere Anbieter mit Discovery), Selbstregistrierung für erlaubte Domains nur mit
Freigabe durch einen Admin ([`ANMELDUNG.md`](de/ANMELDUNG.md)); der Collab-Prozess bekommt
kurzlebige, seitengebundene Berechtigungen statt des Sitzungs-Cookies; Autoskalierung und
PodDisruptionBudgets im Chart; Aufbewahrungsregel für jede Tabelle; Prüfung gegen OWASP
ASVS 5.0 Stufe 2 ([`SICHERHEIT.md`](de/SICHERHEIT.md)). **Vorhanden (M9b):** Wartungsmodus
und Ersetzen einer laufenden Installation aus einem Archiv, über die Kommandozeile und in
der Verwaltung (Sicherungen dort auch anlegen, herunter- und hochladen, prüfen;
[`SICHERUNG.md`](de/SICHERUNG.md)); Anhänge in S3-kompatiblem Speicher mit eigenem Client
und Kopie zwischen den Speichern; mehrere Collab-Instanzen, jede Seite in PostgreSQL an
eine gebunden (ohne Redis, [`WIKI.md`](de/WIKI.md)); optional TOTP für jedes
Passwortkonto, eigene Sitzungen, Leerlaufgrenze, erneute Anmeldung vor dem Verknüpfen
([`ANMELDUNG.md`](de/ANMELDUNG.md)); Schreibgrenzen je Person, optionaler Virenscan, TLS
zur Datenbank, Wechsel des internen Tokens, getrennte Datenbankrollen
([`SICHERHEIT.md`](de/SICHERHEIT.md)); der Stack für einen Server mit Docker
([`DOCKER-SERVER.md`](de/DOCKER-SERVER.md)). **Vorhanden (M10, nach Version 1.0.0;
[`KALENDER.md`](de/KALENDER.md)):** Kalender je Bereich mit eigenen Rechten und
Standardkalendern; Termine und Serien nach RFC 5545 (beim Lesen entfaltet, keine
Vorkommen-Tabelle), private Termine als „Belegt“; Einladungen an Personen, Agenten und
Adressen mit Antworten; Erinnerungen aus der Fälligkeits-Schleife; Verfügbarkeit und
Terminsuche ohne Inhalte; Import und Export von `.ics`, Feeds für andere Kalenderprogramme
(HTTP Basic) und Abos von `.ics`-Adressen; Überlagerungen für Fälligkeiten, Sprints und
Termine von Aufgaben; die Kalenderseite mit Monat, Woche, Tag und Agenda; verbundene
Kalender je Person bei Google und über CalDAV (in beide Richtungen, nur lesend oder nur
Verfügbarkeit; abgefragt, kein Push), Konflikte ohne stillen Verlust und Spiegelkopien der
eigenen Einladungen; acht Kalender-Werkzeuge für Agenten (lesen, freie Zeiten finden,
vorschlagen, schreiben, Adressen von außen nur mit Freigabe auf Stufe 4; der Katalog hat
damit 30 Werkzeuge), davon drei lesende über `/mcp`; Metriken und vier Alarme. Der
Abgleich mit Google ist nur gegen einen Stub geprüft ([Nicht
gemessen](#nicht-gemessen-hier-nicht-möglich-oder-nicht-gemacht)). **Vorhanden (M11, nach
Version 1.0.0; [`DRIVE.md`](de/DRIVE.md), [`MAIL.md`](de/MAIL.md)):** Google Drive und
Postfächer als Dienste Dritter, nur als Client angebunden und nichts gespiegelt; je ein
Schalter der Organisation (Standard aus) und eigene Google-Apps für Drive und Gmail;
Zugänge eines Bereichs neben persönlichen, IMAP-Passwörter nur verschlüsselt. Drive (nur
lesend): Verbindungen je Person und je Bereich, Verweise auf Dateien und Ordner an Seiten,
Tickets und Bereichen (Einzelheiten nur, wenn eine Verbindung die Datei bei Google
öffnet), Suche in verwiesenen Ordnern, Übernahme als Seite (Google Docs, Sheets, Slides,
Markdown, Text, HTML), KI-Sperre je Verweis. Mail: Postfächer über IMAP und SMTP oder
Gmail je Person und je Bereich, eine schlichte Ansicht zum Lesen, Suchen und Antworten
(HTML nur als Text, gelesen in einem Kindprozess unter Grenzen), Entwürfe und Senden nur
aus der Adresse des Postfachs, Übernahme einer Mail in ein Ticket oder einen Thread, der
Eingang eines Team-Postfachs macht aus jeder neuen Mail ein Ticket und hängt Antworten an.
Sieben Werkzeuge für Agenten (der Katalog hat damit 37): Drive-Verweise listen, suchen und
lesen, das eigene Postfach der fragenden Person suchen und lesen (nie ein Team-Postfach),
Entwürfe auf Stufe 2 und Senden nur mit Freigabe auf Stufe 4; die Marke „von außen“ hält
direkte Schreibzugriffe eines Laufs an, der Post von außen gelesen hat; nichts davon über
`/mcp`. Metriken und fünf Alarme. Drive und Gmail sind nur gegen Stubs geprüft ([Nicht
gemessen](#nicht-gemessen-hier-nicht-möglich-oder-nicht-gemacht)). **Vorhanden (M5-Rest,
nach 1.1.0):** Text aus Anhängen (Text, Markdown, CSV, HTML und, seit 1.5.0, PDF und Office
im Worker; Scans und Tabellen in PDFs in der wahlfreien Rolle `convert`) und die Suche nach Bedeutung mit einem
lokalen Modell, aus, bis es geladen ist ([Messung](#gemessen-hybride-suche-m5-rest)).
**Vorhanden (seit 1.5.0):** [Whiteboards](#whiteboards-seit-150) je Bereich.
**Vorhanden (seit 1.6.0):** Word- und Excel-Dateien durch KI-Chat und Agenten
([`CHAT.md`](de/CHAT.md#word--und-excel-dateien)).
**Vorhanden (seit 1.7.0):** der [Schnellzugriff](de/BENUTZUNG.md) oben auf jeder Seite, das Ticket
neben dem Board mit Karten, die man von Hand ordnet ([`TICKETS.md`](de/TICKETS.md)), und im Wiki
Seiten mit der Maus verschieben, Vorlagen und Beobachten ([`WIKI.md`](de/WIKI.md)).

| | |
|---|---|
| Dienst-ID | `to-herd-cats-ai` (Log-Feld `service`, `OTEL_SERVICE_NAME`, Image, Chart) |
| Image | `ghcr.io/<owner>/to-herd-cats-ai:X.Y.Z` und `:X.Y`, ein Image für alle Rollen (`HERD_ROLE=api\|migrate\|all\|worker\|collab`) |
| Chart | `oci://ghcr.io/<owner>/charts/to-herd-cats-ai`, `version` = `appVersion` = Dienstversion |
| Prozesse | API (Python, Uvicorn: öffentlicher und interner Server in einem Prozess); Collab-Prozess (Node 22, Hocuspocus) für die Live-Bearbeitung. `HERD_ROLE=all`: die API startet ihn als Kindprozess auf `127.0.0.1:1234`; im Chart ein eigenes Deployment (`HERD_ROLE=collab`, `collab.replicas`, Standard 1, mehrere seit M9b: jede Seite an eine Instanz gebunden). Worker (Python, Verteiler der Outbox und seit M5 die Läufe der Agenten, nur interner Port): in `HERD_ROLE=all` im API-Prozess, im Chart ein eigenes Deployment (`HERD_ROLE=worker`, Standard 1 Replika, mehrere sicher) |
| Ports | 8080 öffentlich (API, SPA, WebSocket `/collab/`, Server-Sent Events `/api/stream`, MCP `/mcp`); 9090 intern (`/health`, `/ready`, `/metrics`, `/internal/*`); 1234 Collab-Prozess (nur von der API erreichbar; mit mehreren Instanzen meldet jede ihre Adresse in `HERD_COLLAB_ADVERTISE_URL`) |
| Speicher | PostgreSQL (alle Daten, auch Seiten, Versionen, Yjs-Stände); Volume `/data` (`HERD_DATA_DIR`) für Anhänge und temporäre Dateien von Upload, Import und Export; seit M9 ein Volume für Sicherungsarchive (`HERD_BACKUP_DIR`, Standard `/backups`; seit M9b auch an API und Worker für die Verwaltung); seit M9b statt `/data` für Anhänge wahlweise ein S3-kompatibler Speicher (`HERD_STORAGE=s3`, `HERD_S3_*`) |
| Lizenz | Apache-2.0 |

## Aufbau

![Überblick: Browser und Reverse-Proxy vor der API; API, Worker und Collab mit PostgreSQL, Dateien und Sicherungen; Modellanbieter, MCP, Google, IMAP/SMTP und OIDC nur über den Egress-Schutz](architecture/overview.svg)

Weitere Diagramme: [`architektur/README.md`](de/architektur/README.md).

## Funktionen mit Laufzeit und Kosten

Gemessen gegen die Compose-Referenz (ein App-Container mit `HERD_ROLE=all`, also API und
Collab-Prozess, ein PostgreSQL), Maschine und Ablauf siehe [Messung](#messung). Laufzeit
ist die Antwortzeit am Client, inklusive Docker-Portweiterleitung; alle Antworten waren
200, Fehlerquote 0 %.

| Funktion | Endpunkt | P50 / P90, leicht (2 Clients) | P50 / P90, Last (20 Clients) | Durchsatz unter Last |
|---|---|---|---|---|
| Anmelden | `POST /api/auth/login` | nicht gemessen | 981 / 1119 ms | 10,1 Anmeldungen/s |
| Bereiche auflisten (gleichzeitig mit den Anmeldungen) | `GET /api/spaces?limit=50` (22 Bereiche) | nicht gemessen | 127 / 183 ms | 74/s |
| Seitenbaum (100 Seiten) | `GET /api/spaces/{id}/pages/tree?limit=100` | 25 / 31 ms | 307 / 396 ms | 63/s |
| Seite lesen | `GET /api/spaces/{id}/pages/by-path` | 19 / 25 ms | 171 / 219 ms | 112/s |
| Volltextsuche (100 Seiten à 2 KB, Wort in allen) | `GET /api/search?q=…&limit=20` | 23 / 31 ms | 174 / 224 ms | 109/s |
| Seite lesen, während 10 Personen live tippen | `GET /api/pages/{id}` (4/s, sequenziell) | 14 / 18 ms | – | – |
| Live-Bearbeitung: Änderung erscheint bei den anderen | WebSocket `/collab/` | 10 Editoren: 5 / 9 ms (P99 12 ms); 40 Editoren auf 8 Seiten, zwei Instanzen (M9b, ohne Docker): 24 / 38 ms (P90), P99 54 ms | – | 20 bzw. 79 Änderungen/s gesamt |
| Speichern im Markdown-Modus beendet die Live-Sitzung | `PATCH /api/pages/{id}` → Close-Code 4409 | 10 Editoren: 0,3 s und 4,4 s (zwei Läufe) | – | – |

Die Lastzeilen der Wiki-Endpunkte liefen einzeln (je 20 s, nur dieser Endpunkt); der
Durchsatz um 100 Anfragen/s ist vermutlich die Grenze eines Prozesses (ein Event-Loop,
Python); die CPU der Container wurde in diesen Läufen nicht aufgezeichnet. Mehr
Durchsatz gibt es über mehr API-Replikas. Die zweite Zeit beim Beenden der Live-Sitzung hängt davon ab, wann
der Collab-Prozess das nächste Mal prüft (alle 5 s) oder speichert.

### Nachrichten (M3)

Ohne Docker gemessen: zwei API-Prozesse (`HERD_ROLE=api`) und ein Worker an einem
lokalen PostgreSQL, 200 offene SSE-Verbindungen (40 Personen mit je 5, je zur Hälfte an
Knoten A und B), 20 Nachrichten je Sekunde über 60 s an Knoten A, alle in einem Kanal,
den alle 40 sehen (Ablauf unter [Messung](#messung)). Zahlen aus Lauf 3 (Lauf 2 in
Klammern).

| Funktion | Endpunkt | P50 / P90 / P99 | Durchsatz |
|---|---|---|---|
| Nachricht schreiben | `POST /api/conversations/{id}/messages` | 29 / 40 / 55 ms (23 / 36 / 61 ms) | 20/s, 0 Fehler |
| Zustellung: Senden bis Ereignis in jeder offenen Verbindung | `GET /api/stream` (`message.created`) | 55 / 72 / 111 ms, höchstens 216 ms (48 / 67 / 100, höchstens 191 ms) | 4.000 Ereignisse/s an 200 Verbindungen, keines fehlte |
| davon an Knoten A (schreibt) / Knoten B (nur liest) | | 56 / 74 / 106 ms und 54 / 69 / 112 ms | |
| 200 Verbindungen öffnen | `GET /api/stream` | alle offen nach 0,67 s (0,52 s) | |

Die Zustellzeit enthält den ganzen Weg: Commit, Worker (`publish_live`), `NOTIFY`, je
API-Prozess eine Abfrage, wer das Ereignis sehen darf, und das Schreiben in die
Verbindungen; gemessen vom Absenden der POST-Anfrage bis zur Zeile `event:` im Client.
Die Outbox stand dabei nie über 0 offenen Ereignissen bei den Abfragen alle 2 s
(`herd_outbox_pending`; in Lauf 1 höchstens 12, das älteste 0,75 s alt: der Worker war
auch dort nicht der Engpass). **Unter fremder Last:** Lauf 1 lief, während andere Prozesse die
Maschine auslasteten (Lastmittel 8–10 bei 4 Kernen): Alle 240.000 Ereignisse kamen an,
aber Knoten A (der zugleich die Schreibanfragen bediente) fiel zurück: P50 7,6 s, P90
16,0 s, höchstens 19 s; Knoten B blieb bei P50 0,47 s, P90 1,2 s; Schreiben P50 295 ms,
P90 933 ms. Die Ursache ist nicht gesondert gemessen; naheliegend ist, dass die
Zustellung eines Prozesses Ereignis für Ereignis nacheinander prüft und dafür mit den
Schreibanfragen um den Datenbank-Pool und die CPU konkurriert. Ein Knoten, der viele
Schreibanfragen und viele Verbindungen zugleich bedient, ist damit der erste Engpass.

**Nach der Überarbeitung der Zustellung (Stapel, 13.11.2026):** Ein API-Prozess prüft
jetzt alles, was angekommen ist (bis 200 Ereignisse), mit höchstens zwei Abfragen und
verwirft die Warteschlange mit `resync`, wenn sie mehr als 5 s nachhängt. Gemessen ohne
Docker: ein API-Prozess (`HERD_ROLE=api`) und ein Worker an einem lokalen PostgreSQL,
100 Personen mit je einer SSE-Verbindung am selben Prozess, eine von ihnen schreibt
50 Nachrichten je Sekunde über 20 s in einen Team-Kanal, den alle sehen (der Lastgenerator
lief auf derselben Maschine, Lastmittel 2–4,5 bei 4 Kernen):

| Lauf | Schreiben P50 / P95 / max | Zustellung (Senden bis `event:`) P50 / P99 / max | angekommen, `resync` |
|---|---|---|---|
| 1 | 237 / 571 / 741 ms | 408–423 / 1.076–1.100 / 1.262 ms | 1.000 von 1.000 je Verbindung, 0 |
| 2 | 41 / 116 / 389 ms | 109–117 / 431–442 / 541 ms | 1.000 von 1.000 je Verbindung, 0 |

Die Zahlen gelten für die erste und die letzte der 100 Verbindungen. Im Prozess
(`herd_live_delivery_lag_seconds`, vom `NOTIFY` bis zur Übergabe) lagen alle 2.000
Ereignisse unter 1 s, 1.812 unter 250 ms. Zum Vergleich der alte Stand (Ereignis für
Ereignis eine Abfrage) im selben Aufbau, aber unter fremder Last: P50 17,0 s, P99
21,2 s, höchstens 22,3 s, ohne Grenze nach oben. Der Rest der Zustellzeit im Lauf 1 ist
die CPU des API-Prozesses, der zugleich die Schreibanfragen bedient (Schreiben P50
237 ms); nicht profiliert. **Unter fremder Last** (andere Prozesse auf der Maschine,
Schreiben P50 0,5–1,9 s) lag die Zustellung des neuen Stands bei P50 1,0–3,7 s und P99
bis 9,7 s; in zwei Läufen griff die 5-s-Grenze (zweimal bzw. einmal `resync`; 798
bzw. 899 von 1.000 Ereignissen kamen einzeln an, der Rest über das Nachladen).

### Tickets (M4)

Ohne Docker gemessen: ein Prozess mit `HERD_ROLE=all` (API und Worker, ohne Collab-Prozess
in Benutzung) an einem lokalen PostgreSQL 16, **10.000 Tickets in einem Team-Bereich**
(50 Epics, der Rest Aufgaben, Fehler und Stories, über die fünf Standardstatus verteilt,
30 % der Admin-Person zugewiesen, 40 % mit Fälligkeit, die Hälfte unter einem Epic, je 30
Wörter Beschreibung), alle über die API angelegt. Ein Client misst je Endpunkt 200
Anfragen nacheinander nach 10 zum Aufwärmen, dann 10 Clients 20 s lang gleichzeitig.
Lastmittel der Maschine 0,9–1,6 (4 Kerne). „Abfragen“ sind die SQL-Anweisungen je
Aufruf, gezählt im Prozess an derselben Datenbank (davon 3 für Sitzung und Rechte, die
jeder angemeldete Aufruf hat); sie hängen nicht von der Zahl der Tickets ab.

| Funktion | Endpunkt | P50 / P95, 1 Client | Abfragen |
|---|---|---|---|
| Liste eines Bereichs, 50 je Seite (zuletzt geändert) | `GET /api/tickets?space_id=…&limit=50` | 30 / 44 ms | 4 |
| dieselbe nach Priorität / Fälligkeit | `…&sort=priority`, `…&sort=due` | 31 / 42 ms, 29 / 39 ms | 4 |
| dieselbe, 20. Seite über den Cursor | `…&cursor=…` | 28 / 38 ms | 4 |
| nur offene | `…&status_category=open` | 19 / 25 ms | 4 |
| Meine Tickets (der Admin-Person sind 30 % zugewiesen) | `GET /api/tickets?assignee=me&status_category=…` | 24 / 31 ms | 4 |
| Kinder eines Epics | `GET /api/tickets?parent=…` | 14 / 18 ms | 4 |
| Liste mit Volltext (ein Wort, das in fast jeder Beschreibung steht: 30 Wörter je Ticket aus 12) | `GET /api/tickets?space_id=…&q=…` | 34 / 62 ms | 4 |
| Board (5 Spalten zu je 50 Karten mit Anzahl, 151 KB) | `GET /api/spaces/{id}/board?limit=50` | 41 / 58 ms | 7 |
| Board, nächste 50 einer Spalte | `GET /api/spaces/{id}/board/{status_id}?cursor=…` | 19 / 25 ms | 6 |
| Epic-Übersicht (50 Epics mit Fortschritt) | `GET /api/spaces/{id}/epics?limit=50` | 23 / 30 ms | 6 |
| Zähler der Seitenleiste | `GET /api/tickets/counts` | 14 / 19 ms | 3 |
| Suche, nur Tickets | `GET /api/search?q=…&types=ticket&limit=20` | 70 / 102 ms | 3 |

Unter 10 gleichzeitigen Clients (eine Sitzung je Client, kein Fehler): Liste P50 117 ms,
P95 236 ms, 75 Anfragen/s; Board P50 249 ms, P95 524 ms, 34 Anfragen/s. Der Prozess
bediente dabei nur diese Anfragen; die Grenze ist ein Python-Prozess (ein Event-Loop),
mehr Durchsatz gibt es über mehr API-Replikas.

**Anlegen:** 300 Tickets nacheinander mit einem Client 41 je Sekunde (P50 23 ms, P95
32 ms); 9.650 mit 8 Clients gleichzeitig 54 je Sekunde (P50 126 ms, P95 302 ms). Mit
getrenntem API-Prozess und Worker (`HERD_ROLE=api` und `worker`, 3.000 Tickets) 49 je
Sekunde nacheinander und 60 je Sekunde mit 8 Clients (P50 116 ms, P95 261 ms).

**Worker unter Anlagelast:** Ein angelegtes Ticket ergibt 2 bis 3 Ereignisse
(`ticket.created` und je Systemmeldung ein `message.created`), bei 10.000 Tickets 23.054.
In `HERD_ROLE=all` stand die Outbox am Ende der Anlagen bei 9.681 offenen Ereignissen
(der Worker im selben Prozess kam neben der Anlagelast kaum voran) und war 182 s danach
leer. Mit eigenem Worker-Prozess stand sie bei 3.000 Tickets höchstens bei 1.396 und war
32 s nach der letzten Anlage leer; der Worker schaffte also rund 90 Ereignisse je
Sekunde, weniger als die gut 130 je Sekunde, die 60 Anlagen je Sekunde erzeugen.
Folge: Systemmeldungen und Live-Ereignisse kamen bei Massenanlagen über die API später
an; nichts ging verloren.

**Worker mit Bahnen (Review M4 P3, nach M4):** Seit jeder Handler eine eigene Bahn hat
und ein Stapel eine Transaktion ist, verteilt ein Worker deutlich mehr. Messung (ohne
Docker, lokales PostgreSQL 17, Lastmittel 5–9 durch andere Prozesse auf der Maschine):
1.200 Tickets ohne laufenden Worker angelegt (`HERD_ROLE=api`), dann eigene
Worker-Prozesse gestartet und die Zeit gemessen, bis die Outbox leer war (2.401
Ereignisse: die Tickets, ihre Systemmeldungen, ein `access.changed`).

| Worker | vorher (M4) | nachher |
|---|---|---|
| 1 | 96–99 Ereignisse/s | 427–488 Ereignisse/s |
| 2 | 572–613 Ereignisse/s¹ | 707 Ereignisse/s |

¹ Hier gemessen; im Review waren es 226/s. Warum zwei alte Worker hier mehr als das
Fünffache von einem schafften, ist nicht untersucht. Ein Worker braucht nun rund 2,8
Datenbankanweisungen je Ereignis (vorher 8,8) und ist durch die CPU begrenzt (rund
0,6 ms je Anweisung, überwiegend SQLAlchemy). Ein hängender Handler (Sperre auf
`notification` für 45 s) hält die Live-Zustellung nicht mehr auf: Nachrichten kamen nach
0,07–0,17 s im Stream an (vorher nach 30 s bzw. erst nach dem Ende der Sperre). Platz: `work_item` mit 10.000 Tickets 9,5 MB (mit Indizes), die ganze
Datenbank 53 MB (mit 13.054 Systemmeldungen und der Outbox).

### Sprints und Boards (M4b)

Ohne Docker gemessen, 14.11.2026: getrennte Prozesse `HERD_ROLE=migrate`, `api` und
`worker` aus dem Stand von Commit `7957f73` an einer Wegwerf-Datenbank auf dem lokalen
PostgreSQL, Python-Skript mit httpx auf derselben Maschine (nicht eingecheckt). Die
Maschine (4 Kerne) war von anderen Prozessen mitbenutzt, Lastmittel 3,4–5,7 während der
Messung; die Zahlen sind deshalb eher zu hoch als zu niedrig. **Daten**, alle über die
API angelegt: ein Team-Bereich mit **10.000 Tickets** (50 Epics, sonst wie in M4: Art,
Priorität und Status zufällig über die fünf Standardstatus, 40 % mit Fälligkeit, die
Hälfte unter einem Epic, 30 Wörter Beschreibung), 30 % der Admin-Person zugewiesen, 60 %
über 20 weitere Personen verteilt, 10 % niemandem; **3.000 davon im laufenden Sprint**,
ein zweiter Sprint geplant. Da alle Tickets am Messtag angelegt sind, ist in der
Daily-Ansicht jede Karte „geändert“, und „Erledigt“ auf „Mein Board“ zeigt alle
erledigten. Je Endpunkt 200 Anfragen nacheinander nach 10 zum Aufwärmen, dann 10
Clients 20 s lang gleichzeitig. Abfragen gezählt wie in M4 (im Prozess, an derselben
Datenbank, 3 davon für Sitzung und Rechte); sie hängen nicht von der Zahl der Tickets
ab.

| Funktion | Endpunkt | P50 / P95, 1 Client | Antwort | Abfragen |
|---|---|---|---|---|
| Mein Board (4 Spalten zu je 50 Karten mit Anzahl; der Admin-Person sind 3.000 zugewiesen) | `GET /api/tickets/my-board?limit=50` | 96 / 122 ms | 148 KB | 6 |
| Mein Board, nächste 50 einer Spalte | `GET /api/tickets/my-board/{category}?cursor=…` | 78 / 108 ms | 36 KB | 5 |
| Daily, ganzer Bereich (21 Zeilen × 5 Status, je Zelle 20 Karten) | `GET /api/spaces/{id}/board?group_by=assignee&limit=20` | 257 / 434 ms | 1,6 MB | 7 |
| Daily, laufender Sprint (wie die Oberfläche fragt) | `…&group_by=assignee&sprint=…&limit=20` | 207 / 366 ms | 1,4 MB | 7 |
| dasselbe mit 5 Karten je Zelle | `…&limit=5` | 92 / 225 ms | 0,4 MB | 7 |
| Board des Sprints (50 je Spalte) | `GET /api/spaces/{id}/board?sprint=…&limit=50` | 35 / 46 ms | 186 KB | 7 |
| Vorrat (unerledigt, nach Priorität, 50) | `GET /api/tickets?space_id=…&sprint=none&sort=priority&status_category=…&limit=50` | 24 / 32 ms | 35 KB | 4 |
| Sprint-Liste | `GET /api/spaces/{id}/sprints?limit=100` | 7 / 11 ms | 0,5 KB | 4 |

Unter 10 gleichzeitigen Clients (kein Fehler): Mein Board P50 314 ms, P95 621 ms, 29
Anfragen/s; **Daily des Sprints P50 2,2 s, P95 3,3 s, 5 Anfragen/s**. Die Daily-Ansicht
ist die teuerste Ansicht bisher: Ihre Zeit wächst mit der Zahl der gelieferten Karten
(Zeilen × Status × Karten je Zelle; mit 5 statt 20 Karten je Zelle rund ein Drittel der
Zeit und Größe), nicht mit der Zahl der Abfragen. Bei 100 Personenzeilen (der Grenze)
wären es rund fünfmal so viele Karten. Für ein Daily, das ein Team einmal am Tag
gemeinsam öffnet, reicht das; als Ansicht, die viele zugleich offen halten (jedes
Ticket-Ereignis des Bereichs lädt sie neu), wäre eine kleinere erste Seite je Zelle
günstiger.

**Ticket in den Sprint legen:** 3.000 Änderungen mit 8 Clients 58 je Sekunde (P50
133 ms, P95 192 ms); der Worker hielt mit (Outbox 0,3 s nach der letzten Änderung leer).

**Sprint abschließen** (3.000 Tickets im Sprint, 590 erledigt, 628 verworfen, **1.782
unerledigte in den nächsten Sprint**): Die Anfrage dauerte **2,9 s** (eine Transaktion;
die Tickets des Sprints sind so lange gesperrt). Nachbesserung nach dem Modul-Review:
Die Ereignisse gehen in einem INSERT (`emit_many`); 2.000 verschobene Tickets brauchten
im Test (ein Prozess, ASGI ohne Netz) **0,16 bis 0,21 s statt 2,9 bis 3,3 s**. Sie schreibt 1.783 Ereignisse (je
verschobenem Ticket ein `ticket.updated`, dazu `sprint.closed`); daraus schreibt der
Worker 1.782 Systemmeldungen, also noch einmal so viele `message.created`. **Ein
Worker-Prozess hatte alle rund 3.570 Ereignisse 8,5 s nach dem Ende der Anfrage
verteilt** (rund 420 je Sekunde, so viel wie mit Bahnen nach M4 gemessen). Während
dieser Zeit kam eine Erwähnung in einem Kanal nach **183 ms** in der Aktivität der
erwähnten Person an (andere Bahn, wartet nicht); die erste Systemmeldung eines in dieser
Zeit angelegten Tickets dagegen erst nach **7,9 s**, weil sie in derselben Bahn
(`ticket_timeline`) hinter den Systemmeldungen des Abschlusses stand. Platz: Tabelle
`sprint` 96 KB, `work_item` 12 MB, die ganze Datenbank 92 MB (mit rund 25.500
Systemmeldungen und der Outbox).

**Kosten:** Ohne KI-Verbindung ruft die Anwendung keine kostenpflichtigen Dienste auf
(kein externer Speicher). Es fallen nur die Ressourcen unten an, dazu der Platz der
Anhänge auf dem Volume (eine Datei je Inhalt und Organisation, höchstens 25 MiB je
Anhang). Mit KI kosten die Modellaufrufe beim Anbieter (siehe [Agenten (M6)](#agenten-m6)).

**Engpass Anmeldung:** Die Passwortprüfung ist argon2id (64 MiB, 3 Durchläufe,
4 Lanes) und läuft in Worker-Threads, höchstens `HERD_PASSWORD_HASH_CONCURRENCY`
(Standard 2) gleichzeitig je Prozess; höchstens `HERD_PASSWORD_HASH_QUEUE` (Standard
16) Anfragen je Prozess warten, weitere bekommen sofort 429 `server.busy` mit
`Retry-After: 1`. Eine wartende oder prüfende Anfrage hält weder eine
Datenbankverbindung noch eine Sperre; eine abgewiesene kostet keine Abfrage. Gemessen
hier: 10 Anmeldungen je Sekunde bei rund 3 Kernen. In M1 waren es 14–16 je Sekunde, als
argon2 noch im Event-Loop lief und dabei alle anderen Anfragen blockierte (die
Bereichsliste brauchte unter Anmeldelast damals 249 ms im Median, jetzt 127 ms). Dass
der geringere Anmeldedurchsatz an der Begrenzung auf zwei gleichzeitige Prüfungen
liegt, ist naheliegend, aber nicht gesondert gemessen. Je Client-Adresse (IPv6: je /64)
sind höchstens `HERD_LOGIN_IP_RATE_LIMIT_PER_MINUTE` (Standard 30) Anmeldeversuche je
Minute erlaubt, fehlgeschlagene je Adresse und E-Mail höchstens
`HERD_LOGIN_RATE_LIMIT_PER_MINUTE` (Standard 5); in der Messung waren beide
hochgesetzt. Ein Live-Test aus M1 (200 gleichzeitige Fehlanmeldungen von 200 Adressen:
18 × 401, 182 × 429 in 2,0 s, `/ready` höchstens 649 ms, kein 503) ist nicht wiederholt
worden.

### Agenten (M6)

Ohne Docker gemessen, 14.11.2026: getrennte Prozesse `HERD_ROLE=migrate`, `api` und ein
oder zwei `worker` aus dem Stand von Commit `c1e700a` an einer Wegwerf-Datenbank auf dem
lokalen PostgreSQL. Als Anbieter diente der Stub aus den Tests
(`backend/tests/support/openai_stub.py`, eigener Prozess, Verbindung der Art `local`).
Gemessen hat ein Python-Skript mit httpx und asyncpg auf derselben Maschine (nicht
eingecheckt). Die Maschine (4 vCPU) war von anderen Prozessen mitbenutzt: Lastmittel
0,4–2 zu Beginn, 5–6 während einiger Durchläufe.

**Daten**, über die API angelegt:

- 20 Agenten (Stufe 1, `HERD_RUN_CONCURRENCY` 4, Sperrfrist 30 s) und 10 Personen;
- 200 Direktnachrichten Person–Agent;
- 5 veröffentlichte Seiten in einem offenen Bereich, damit `search` etwas findet;
- eine Verbindung mit `max_concurrency` 100 und `requests_per_minute` 100.000, damit
  ihre Grenzen nicht bremsen.

Der Stub antwortet sofort (dann zeigt die Messung die Arbeit des Servers) oder nach 1 s
(ein langsamer Anbieter, ohne Netz). Die Zeit eines echten Modells kommt zu allen
Zahlen hinzu, ebenso seine Kosten.

**Antwortzeit**: je 30 Läufe nacheinander, ein Worker, Stub ohne Verzögerung. „Client“
misst vom Absenden der Nachricht, bis `GET /api/runs/{id}` „fertig“ meldet (Abfrage alle
20 ms). „Server“ ist `finished_at − created_at` des Laufs.

| Lauf | Client P50 / P95 / max | Server P50 / P95 / max |
|---|---|---|
| 1 Schritt (Antwort) | 194 / 254 / 552 ms | 143 / 175 / 462 ms |
| 5 Schritte (4 × `search`, dann Antwort) | 537 / 719 / 795 ms | 488 / 644 / 742 ms |

Jeder weitere Schritt kostet also rund 85 ms Arbeit des Servers: Antwort einspielen,
Journal schreiben, Rechte und Richtlinie prüfen, `search` ausführen.

**200 Läufe in der Warteschlange**: 200 Nachrichten in 200 Direktnachrichten, je 20
zugleich abgeschickt (4,7–7 s für alle 200), danach erst die Worker gestartet. Läufe je
Minute = 200 / (erster Start bis letztes Ende).

| Worker | Stub | Läufe zugleich | Läufe/min | Dauer | höchstens laufend | Laufdauer P50 / P95 (Start bis Ende) | Worker-RSS max |
|---|---|---|---|---|---|---|---|
| 1 | sofort | 4 | 581 und 538 (2 Durchläufe) | 20,7 / 22,3 s | 4 | 343 / 482 ms, 368 / 545 ms | 208 / 210 MiB |
| 2 | sofort | 4 je Worker | 1.055 und 1.052 | 11,4 s | 8 | rund 365 / 494 ms | 199–205 MiB je Worker |
| 1 | 1 s | 4 | 196 | 61,2 s | 4 | 1.163 / 1.325 ms | 234 MiB |
| 2 | 1 s | 4 je Worker | 366 | 32,8 s | 8 | 1.207 / 1.432 ms | 210 / 217 MiB |
| 1 | 1 s | 16 | 553 | 21,7 s | 16 | 1.502 / 1.796 ms | 249 MiB |

- In jedem Durchlauf endeten alle 200 Läufe mit genau einer Antwort, jeder im ersten
  Versuch.
- Vom Start des Workers bis zum ersten Lauf vergingen 2,2–2,4 s (Start des Prozesses).
- Ein zweiter Worker verdoppelt den Durchsatz fast. Bei einem langsamen Anbieter
  bestimmt `HERD_RUN_CONCURRENCY` den Durchsatz: 4 Läufe zugleich mit je 1 s ergeben
  3,3 je Sekunde, 16 zugleich fast das Dreifache.
- Die Grenzen der Verbindung (`max_concurrency`, `requests_per_minute`) bremsen hier
  nicht; im Betrieb tun sie es, und sie gelten über alle Worker.

**Neustart nach Absturz**: Worker 1 bearbeitet einen Lauf, Worker 2 läuft daneben.
Worker 1 wird mit SIGKILL beendet, während sein Anbieteraufruf unterwegs ist.

| Fall | Sperrfrist | Wiederaufnahme nach dem Kill | fertig nach dem Kill |
|---|---|---|---|
| 1 Schritt, 3 × | 30 s | 26,8–26,9 s | 27,2–27,3 s |
| 5 Schritte, Kill während Aufruf 3, 2 × | 30 s | 30,6–30,7 s | 31,3 s |
| 1 Schritt, 3 × | 6 s | 4,5–6,4 s | 5,1–6,9 s |

- In den Fällen mit 30 s endete jeder Lauf im zweiten Versuch (`recoveries` 1) mit genau
  einer Antwort; die Fälle mit 6 s zeigen nur, dass die Zeit mit der Sperrfrist sinkt.
- Im Fall mit 5 Schritten blieben die Journaleinträge des ersten Versuchs (`seq` 1–4)
  stehen, der zweite setzte mit `seq` 5–7 fort.
- Wiederholt wurde nur der verlorene Anbieteraufruf: im Fall mit einem Schritt 2
  Aufrufe statt 1. Im Fall mit 5 Schritten verbrauchte der verlorene Aufruf eine der
  vorbereiteten Antworten des Stubs; der Lauf hatte deshalb 4 Schritte mit 5 Aufrufen.
  Mit einem echten Anbieter wären es 5 Schritte mit 6 Aufrufen.
- Die Wiederaufnahme hängt an der Sperrfrist: Sie wird alle 10 s erneuert, also kommt
  ein anderer Worker 20 bis 30 s nach dem Absturz zum Zug, dazu eine Runde seiner
  Schleife.

**Journal**: über alle 2.668 Läufe der Messung (5.588 Einträge).

| Lauf | Einträge `run_event` | Byte je Lauf (Zeilen) | davon JSON-Inhalt |
|---|---|---|---|
| 1 Schritt | 2 (Modellaufruf, Stopp) | rund 440 | rund 190 |
| 5 Schritte | 10 | rund 3,7 KB | rund 2,1 KB |

- Die Tabelle `run_event` belegte mit Indizes 2,3 MB, rund 900 Byte je Lauf.
- Dazu je Modellaufruf ein Eintrag `usage_record` (über alle Läufe der Messung 1,05 je
  Lauf, die meisten mit einem Schritt).
- Echte Läufe sind größer: Antworten und Werkzeugergebnisse stehen vollständig im
  Journal, eine gelesene Seite also ganz. Ein Lauf braucht mindestens so viel Platz wie
  alle seine Werkzeugergebnisse zusammen.
- Läufe und Journal werden nicht automatisch gelöscht.

**Worker-Speicher**: im Leerlauf 173 MiB RSS (30 s nach `/ready`). In M3 waren es
104 MiB. Den Unterschied machen vermutlich die Bibliotheken der Laufschleife (Pydantic AI,
OpenAI-Client); einzeln gemessen ist das nicht. Unter Last mit 4 Läufen zugleich bis
234 MiB, mit 16 zugleich bis 249 MiB.

**Kosten**: Jeder Modellaufruf kostet beim Anbieter Token. Die Anwendung bucht sie je
Aufruf (`usage_record`, mit Preis, wenn an der Verbindung einer hinterlegt ist) und
zeigt sie unter `GET /api/ai/usage` ([`KI.md`](de/KI.md#verbrauch-apiaiusage)). Ein Lauf
mit n Schritten macht n Modellaufrufe; dazu kommt höchstens ein wiederholter Aufruf je
Absturz.

### Automatisierung (M7)

**Lokale Messung** ohne Docker, 14.11.2026: getrennte Prozesse `HERD_ROLE=migrate`,
`api` und ein oder drei `worker` aus dem Stand von Commit `90da855` an einer
Wegwerf-Datenbank auf dem lokalen PostgreSQL (Port 5433), der Stub aus den Tests als
Anbieter (eigener Prozess, Verbindung der Art `local`, antwortet sofort). Angelegt über
die API: die Inhaberin, die Verbindung als Standard, ein aktiver Agent und ihre
Direktnachricht mit ihm. Die Aufgaben, Seiten und Verbrauchszeilen der Messung hat ein
Python-Skript direkt in die Datenbank geschrieben (an der API vorbei, also auch an der
Obergrenze `HERD_AI_AUTOMATIONS_MAX`); dasselbe Skript hat gemessen (SQLAlchemy, httpx,
`/proc/<pid>/status` alle 0,25 s; nicht eingecheckt). Die Maschine (4 vCPU) war von
anderen Prozessen mitbenutzt; das Lastmittel steht bei jeder Zeile.

**1.000 Aufgaben zugleich fällig.** 1.000 wiederkehrende Aufgaben (täglich, Ort die
Direktnachricht, eine Eigentümerin, ein Agent), alle fällig zum selben Zeitpunkt T,
20 s nach dem Start der Worker. „Verzug“ ist `fired_at − due_at` des Termins im
Protokoll, „fertig“ das Ende des letzten Laufs nach T. Jeder Worker arbeitete die
gestarteten Läufe zugleich ab (`HERD_RUN_CONCURRENCY` 4).

| Worker | Verzug P50 / P95 / max | alle Läufe fertig | Gauge `herd_automations_oldest_due_seconds` max | Termine je Worker | Worker-RSS Leerlauf / max | Lastmittel |
|---|---|---|---|---|---|---|
| 1 | 52,1 / 98,4 / 103,6 s (ein zweiter Durchlauf: 102,6 s max) | 133,5 s | 101 s | 1.000 | 174 / 229 MiB | 1,1 → 1,6 |
| 3 | 26,0 / 45,6 / 47,9 s | 66,7 s | 40 s | 310 / 365 / 325 | 173–174 / 220–223 MiB | 1,6 → 4,5 |
| 3 | 32,3 / 62,5 / 65,4 s | 87,7 s | 61 s | 360 / 336 / 304 | 173–174 / 221–225 MiB | 4,5 → 8,2 |

- **Genau einmal**, in jedem der vier Durchläufe: 1.000 Termine im Protokoll für 1.000
  verschiedene Aufgaben, alle `started`; 1.000 Läufe, jeder genau einem Termin
  zugeordnet (`automation_firing.run_id`), keine Aufgabe mit mehr als einem Lauf, alle
  Läufe `completed`. Bei drei Workern summieren sich ihre Zähler
  `herd_automation_firings_total{outcome="started"}` auf genau 1.000.
- Der erste Termin wartete 0,3–0,6 s: Die Fälligkeits-Schleife schaut alle 5 s nach und
  arbeitet danach ohne Pause, solange sie volle Stapel (50) findet.
- **Wohin die Zeit geht:** Allein, ohne Laufschleife daneben (dieselbe
  Fälligkeits-Schleife in einem eigenen Prozess), feuert ein Worker einen Termin in
  21 ms (1.000 in 20,9 s): Rechte der Eigentümerin, Budgetprüfung, Lauf, Protokoll und
  nächster Termin in einer Transaktion. Im Worker teilt sie sich die Event-Loop mit der
  Laufschleife, die die eben gestarteten Läufe schon abarbeitet (der Stub antwortet
  sofort, die Läufe sind reine Rechenarbeit); dann sind es rund 100 ms je Termin. Mit
  einem echten Anbieter warten die Läufe meist auf das Netz, und die Schleife feuert
  schneller.
- Drei Worker teilen sich die Termine (`SKIP LOCKED`) und brauchen etwa die Hälfte der
  Zeit; die Maschine hatte für drei Worker, API und PostgreSQL nur 4 vCPU.
- Der Alarm `HerdAutomationsLagging` (ältester fälliger Termin über 3 Minuten, 5 Minuten
  lang) bleibt bei 1.000 Terminen auf einmal und einem Worker still; nach diesen Zahlen
  meldet er sich bei einem Worker ab etwa 2.000 zugleich fälligen Terminen, die länger
  als 5 Minuten anstehen.

**Kosten der Budgetprüfung je Modellaufruf.** `budget_exhausted` vor jedem Aufruf, im
Prozess gemessen (300 Aufrufe je Fall, je eine Transaktion), mit 100.000
Verbrauchszeilen des Tages und 100.000 des Vortags in der Organisation; Budgets so
hoch, dass keines erreicht ist (dann werden alle Summen gebildet).

| Fall | P50 / P95 / max | Lastmittel |
|---|---|---|
| kein Budget (eine Abfrage über `ai_budget`) | 1,3 / 1,9 / 25 ms | 6 |
| Budgets für Organisation, Person und Agent; alle 100.000 Zeilen des Tages von dieser Person und diesem Agenten | 83 / 203 / 258 ms (erster Durchlauf: 72 / 108 / 123 ms) | 6–7 |
| dieselben drei Budgets; die Zeilen verteilt (2 % der Person, 5 % des Agenten) | 63 / 94 / 116 ms | 6 |
| Budgets nur für Person und Agent, Zeilen verteilt | 14 / 18 / 84 ms | 6 |

- Die Summe der Organisation liest jede Zeile des Tages (Plan: paralleler Seq Scan,
  rund 25 ms für 100.000 Zeilen); die Summen von Person und Agent gehen über ihre
  Indizes (rund 5 ms für 6.000 Zeilen).
- **Bewertung:** Eine Summentabelle ist für M7 nicht nötig. Ohne Budget kostet die
  Prüfung eine indizierte Abfrage; mit Budgets für Personen und Agenten bleibt sie klein.
  Ein Budget der Organisation kostet mit jeder Zeile des Tages mehr: bei 100.000
  Modellaufrufen am Tag im Mittel des Tages rund 35 ms Datenbankzeit je Aufruf (gegen
  Sekunden für den Aufruf selbst). Wer deutlich mehr Aufrufe am Tag mit einem Budget der
  Organisation erwartet, braucht eine Tagessumme (Tabelle oder deckender Index); das
  ist ein Folgepunkt, nicht gebaut.

**Prüfdurchlauf über 10.000 fällige Seiten.** 10 Team-Bereiche mit Prüffrist 30 Tage,
die Inhaberin jeweils Admin (Moderatorin), je 1.000 veröffentlichte Seiten, zuletzt vor
31 Tagen geprüft. Ein Worker, danach gestartet.

| Was | Zeit |
|---|---|
| Durchlauf fertig (alle 10 Bereiche für heute geprüft, 10.000 Ereignisse `page.review_due`) | 8,8 s nach dem Start des Workers (darin rund 2,5 s Prozessstart); die Ereignisse entstanden in 6,0 s (erster Durchlauf: 5,1 s) |
| Outbox leer (je Seite ein Eintrag im Seiten-Thread und eine Aktivität, dazu der Blick der Ereignis-Regeln) | 172 s nach dem Start (Zustellung über 168 s; erster Durchlauf 167 s) |
| `herd_outbox_oldest_pending_seconds` max | 154 s |
| Worker-RSS max | 182 MiB |

- Ergebnis: 10.000 verschiedene Seiten erinnert, 10.000 Einträge in den Seiten-Threads,
  10.000 Aktivitäten, je Seite genau einmal. Lastmittel 4,7 → 1,5.
- Der Durchlauf selbst ist schnell (Stapel von 100 Seiten je Transaktion); die Arbeit
  liegt bei den Handlern der Outbox (rund 60 Ereignisse je Sekunde mit einem Worker).
  Bei 10.000 Seiten, die am selben Tag fällig werden, bleibt `HerdOutboxBacklog`
  (5 Minuten) still; ab etwa 20.000 am selben Tag würde er mit einem Worker kurz
  anschlagen. Mehr Worker teilen sich die Bahnen der Outbox.

**Worker-Speicher**: Leerlauf 173–174 MiB wie in M6; mit 1.000 Terminen und ihren
Läufen bis 229 MiB, beim Prüfdurchlauf bis 182 MiB. Die Empfehlung für den Worker
bleibt (Limit 384Mi).

**Platz**: je Termin eine Zeile `automation_firing` (mit dem Auftragstext, wenn ein Lauf
startete), je aufgenommenem Ereignis eine Zeile `automation_event` (nur IDs). Der Worker
löscht Ereignisse 7 Tage nach ihrem Termin und Termine nach 90 Tagen, nie solange ihr
Lauf noch offen ist ([`AGENTEN.md`](de/AGENTEN.md#aufbewahrung)). Läufe und ihr Journal
bleiben wie in M6.

**Zeitzonen**: Termine rechnet `zoneinfo` aus der Standardbibliothek. Das Basis-Image
(`python:3.13-slim` mit dem Digest aus dem `Dockerfile`) bringt die Zonendaten von
Debian mit (Paket `tzdata` 2026f, geprüft am 14.11.2026); das Python-Paket `tzdata`
(Laufzeitabhängigkeit, Apache-2.0) ist der Rückfall, wo ein System keine hat. Das Image
braucht nichts weiter; neue Zonenregeln kommen mit einem neuen Basis-Digest.

### MCP (M8)

**Lokale Messung** ohne Docker, 15.11.2026: ein Prozess `HERD_ROLE=all` (API und
Worker in einem Prozess, ohne Collab-Prozess) aus dem Stand von Commit `df90369` (der
Code von `/mcp` ist seit Task 4 von M8 unverändert) an einer Wegwerf-Datenbank auf dem
lokalen PostgreSQL 16.15 (Port 5433), `HERD_MCP_RATE_PER_MINUTE=10000`, damit die
Ratenbegrenzung nicht bremst (Standard 120 je Token und Minute). Angelegt über die API:
ein Team-Bereich mit 100 veröffentlichten Seiten (je rund 2 KB Text) und 50 Tickets,
der MCP-Schalter an, ein `read`-Token für „alle meine Bereiche“ (drei Bereiche).
Gemessen hat ein Python-Skript (httpx, ein Prozess, auf derselben Maschine; nicht
eingecheckt): je Fall 20 Aufrufe zum Aufwärmen, dann 500 Aufrufe nacheinander
(1 Client) bzw. 2.000 mit 10 gleichzeitigen Clients auf einem Token, jeder ein
`POST /mcp` mit einer JSON-RPC-Nachricht ohne `initialize` (zustandslos); `read_page`
reihum über die 100 Seiten, `search` reihum über 12 Wörter, die in vielen Seiten stehen.
CPU und RSS des App-Prozesses aus `/proc/<pid>/stat` und `/proc/<pid>/status`. Die
Maschine (4 vCPU Intel Xeon @ 2,10 GHz, 16 GB RAM) war von anderen Prozessen
mitbenutzt; das Lastmittel steht bei jedem Lauf. Zwei Läufe.

| Fall | Lauf 1 (Lastmittel 4–6): P50 / P95 / max | je s | CPU | Lauf 2 (Lastmittel 6–9): P50 / P95 / max | je s |
|---|---|---|---|---|---|
| `tools/list`, 1 Client | 22,6 / 35,9 / 57 ms | 42 | 68 % | 25,9 / 41,6 / 338 ms | 35 |
| `read_page`, 1 Client | 24,4 / 38,4 / 57 ms | 38 | 69 % | 31,5 / 47,6 / 68 ms | 30 |
| `search`, 1 Client | 33,2 / 46,0 / 345 ms | 28 | 64 % | 44,5 / 63,6 / 114 ms | 22 |
| `tools/list`, 10 Clients | 139 / 182 / 406 ms | 69 | 98 % | 176 / 244 / 622 ms | 54 |
| `read_page`, 10 Clients | 174 / 234 / 622 ms | 55 | 92 % | 177 / 241 / 485 ms | 54 |
| `search`, 10 Clients | 225 / 309 / 708 ms | 43 | 86 % | 205 / 287 / 505 ms | 46 |

100 % CPU = ein Kern (Lauf 2 ähnlich: 50–98 %). Zum Vergleich im selben Prozess:
`GET /api/spaces` mit Sitzung, nacheinander, P50 9,2 ms / P95 15,0 ms.

- **Wohin die Zeit geht:** Jeder Aufruf löst das Token neu auf (Suche nach dem Hash,
  Rechte und Umfang), zählt die Ratenbegrenzung in PostgreSQL (eine Schreibtransaktion
  mit Commit), baut einen Server des MCP-SDK für diese eine Anfrage, ruft das Werkzeug
  über dieselben Dienste wie die REST-API und schreibt die Zeile `mcp_call`. Ein Aufruf
  kostet so rund das 2,5-Fache eines gewöhnlichen lesenden REST-Aufrufs.
- **Mit 10 Clients ist der Prozess an einem Kern** (eine Event-Loop): Der Durchsatz
  liegt bei 45–70 Aufrufen je Sekunde, die Latenz wächst mit der Warteschlange.
  `/mcp` hält nichts im Prozess, mehr API-Pods teilen sich die Last also ohne
  Abstimmung; die Ratenbegrenzung zählt über alle Pods in PostgreSQL.
- **Ein Client wie Claude Code** ruft Werkzeuge nacheinander und selten (Sekunden
  zwischen den Aufrufen, während das Modell denkt); bei 120 Aufrufen je Token und
  Minute (2 je Sekunde) kostet ein solcher Client einen Bruchteil eines Kerns.
- **Speicher:** RSS des Prozesses 225–237 MiB vor den Läufen (nach dem Anlegen der
  Daten), höchstens 238 MiB unter Last: Die Aufrufe halten nichts fest.
- **Platz:** je Werkzeugaufruf eine Zeile `mcp_call` (nur IDs, Werkzeug, Ergebnisart,
  Dauer); nach beiden Läufen 10.164 Zeilen. Sie werden nicht automatisch gelöscht
  (wie das Audit); bei dauerhaft vielen Aufrufen wächst die Tabelle um eine kleine
  Zeile je Aufruf.
- **Externe MCP-Server** (die eigenen Agenten als Client) sind nicht gemessen: Ihre
  Dauer bestimmt der fremde Server (Zeitlimit 60 s je Aufruf); jeder Aufruf öffnet
  eine neue Verbindung, liest die Werkzeugliste und ruft dann auf (drei bis vier
  Anfragen je Aufruf, Task 6).

### Kalender (M10)

**Lokale Messung** ohne Docker (Plan M10, Task 23), 03.12.2026, die Anwendung auf dem
Stand `85037bd` (dazu kamen nur die Skripte von Task 23 und ihre Korrekturen nach der
Review, Stand `0092cde`; die Läufe der Fix-Welle am Nachmittag sind als solche
genannt): `backend/scripts/measure_calendar.py` mit den Unterbefehlen `window`,
`freebusy`, `reminders`, `sync` und `import`, je als Prozesse gegen eine eigene
Datenbank auf dem lokalen PostgreSQL 16.15 (Python 3.13), ausgewertet mit
`measure_calendar_report.py` (Tore und Prüfungen je Unterbefehl). Die Adresse der
Datenbank kommt nur aus `HERD_MEASURE_DATABASE_URL`, ihr Name muss `measure` enthalten
(sonst `--own-database`); die Unterbefehle laufen in beliebiger Reihenfolge auf
derselben Datenbank. Die Maschine (4 vCPU Intel Xeon @ 2,10 GHz) teilten andere
Arbeiten mit Testläufen; das Lastmittel (1 min) vor und nach jedem Lauf steht dabei,
es reichte von 0,8 bis 15,3. Jede Messung lief mindestens zweimal; angegeben ist die
Spanne. Wie Task 3c gemessen ist, steht unter
[Kalender (M10), Entfaltung](#kalender-m10-entfaltung).

**Wochenansicht und Verfügbarkeit (`window`, wie Task 3c).** Der Bestand aus Task 3c
(26.555 Zeilen, `BOUND_SERIES` 11.500), jetzt mit Eingeladenen: Jeder Termin der
Team- und persönlichen Kalender lädt bis zu vier der 20 Personen ein (23.635
Teilnehmerzeilen); die Betrachterin ist zu jedem zehnten Team-Termin eingeladen und zu
jedem dreißigsten Einzeltermin persönlicher Kalender, die sie nicht liest und die ihr
Fenster nur über die Einladung findet (730 Einladungen); dazu 25 Serien, deren Zahl je
Periode schwankt (monatlich am 31., jeder Montag des Monats, 29. Februar, fünfter
Freitag; mit `COUNT`), in einem eigenen Bereich „Wandernd“ einer zweiten Betrachterin. Je Fall 10
Aufwärmaufrufe, dann 200 (ganzes Monatsraster und Sonderfälle: 50). Drei Läufe
(Lastmittel vor/nach 1,7/1,1, 7,6/6,1 und 6,4/13,8).

| Fall | p50 ms | p95 ms | Abfragen je Aufruf | Zeilen / Kandidaten / Arbeit | Task 3c p95 (19.11.) |
|---|---|---|---|---|---|
| (1) Woche, `list_window`, eine Seite (100) | 62–68 | **89–103** | 2 | 417 / 1.208 / 17.888 | 53–58 |
| (1) Woche, echte Route `GET /api/calendar/events` | 75–77 | 93–117 | 5 | (wie oben) | 58–71 |
| (1) Woche, alle Seiten (3–4 Aufrufe) | 238–247 | **303–319** | 7,8 Ø | 1.545 / 4.074 / 65.874 | 216–259 |
| „Meine Termine“ (`mine=true`), Woche | 20–22 | **28–30** | 2 | 44 / 96 / 1.868 | – |
| „Meine Termine“, echte Route | 31 | 43–55 | 5 | (wie oben) | – |
| „Meine Termine“, alle Seiten (eine) | 20–23 | 28–34 | 2 | (wie oben), 23 Vorkommen | – |
| Woche mit schwankenden Serien, eine Seite | 56–63 | 79–86 | 2 | 435 / 1.491 / 18.871 | – |
| Woche mit schwankenden Serien, alle Seiten | 223–264 | 272–353 | 8 | 1.655 / 5.293 / 71.493 | – |
| (2) Monatsraster (42 Tage), eine Seite | 85–97 | 111–139 | 2 | 662 / 2.536 / 29.028 | 89–141 |
| (2) Monatsraster, echte Route | 95–118 | 124–183 | 5 | (wie oben) | 106–243 |
| (2) Monatsraster, alle Seiten (rund 20 Aufrufe) | 1.364–1.775 | 1.528–2.285 | 39,4 Ø | 10.170 / 32.844 / 439.640 | 1.260–1.377 |
| Monatsraster mit schwankenden Serien, eine Seite | 80–95 | 104–147 | 2 | 673 / 2.896 / 29.832 | – |
| (3) Verfügbarkeit, 20 Personen, 14 Tage | 45–59 | **58–96** | 2 | 387 / 1.159 / 16.639 | 35–40 |
| (3) Verfügbarkeit, 20 Personen, 62 Tage | 73–82 | 98–126 | 2 | 673 / 2.645 / 29.545 | 69–72 |
| 4.001 ruhende Jahresserien, Novemberwoche | 451–806 | 530–1.189 | 2 | 4.001 / 8.002 / 168.042 | 616–654 |
| Kalender nahe der Arbeitsgrenze (11.500 Serien) | 1.340–1.932 | 1.509–2.135 | 2 | 11.500 / 23.000 / 483.000 | 1.098 (ein Lauf) |

Kein Aufruf antwortete anders als 200. **Alter und neuer Stand abwechselnd**
(Fix-Welle der Review, 03.12.2026 14:48–14:58): der Stand, der am 19.11. gemessen
wurde (`4c4e3c0`, eigene Datenbank mit dessen Bestand: 27.030 Zeilen, ohne Eingeladene)
und der neue Stand (`0092cde`, Bestand wie oben) je dreimal im Wechsel, alt zuerst,
`--only week week_all_pages availability_14`, je 200 Aufrufe; Lastmittel vor/nach
zwischen 4,0 und 5,5 in allen sechs Läufen:

| Fall | `4c4e3c0` p50 ms | `4c4e3c0` p95 ms | `4c4e3c0` max ms | neu p50 ms | neu p95 ms | neu max ms |
|---|---|---|---|---|---|---|
| Woche, eine Seite | 63–74 | 89–104 | 334–563 | 62–68 | 80–95 | 105–133 |
| Woche, alle Seiten | 260–282 | **365–440** | 632–794 | 242–271 | **294–350** | 348–528 |
| Verfügbarkeit, 14 Tage | 50–57 | 68–76 | 338–351 | 47–51 | 65–69 | 81–107 |

Bei dieser Last war der neue Stand für die ganze Woche in jedem Paar schneller in p95
und max; eine Seite und die Verfügbarkeit liegen gleichauf (in einem Paar p95 0,7 ms
schlechter, sonst besser); die Mediane liegen nah beieinander. Woher der Abstand
in p95 und max kommt, ist nicht gemessen; dem alten Stand fehlt das Einfrieren des
Start-Heaps (`276309a`, nach `4c4e3c0`), ohne das volle Sammelläufe 200–300 ms kosten.
Ein Vergleich auf ruhiger Maschine fehlt: Der neue Stand allein lag bei Lastmittel
1,7/1,1 bei 303 ms (Tabelle oben), der alte am 19.11. bei 216–259 ms; ob der
Unterschied aus M10 oder von der Maschine kommt, zeigen diese Läufe nicht. Die
Kandidaten je Wochenseite zählt der alte Stand anders (755 statt 1.208; seit `502089a`
zählt der Kandidat hinter dem Fenster mit).

- **Urteil: Tor je Aufruf erfüllt, ganze Woche knapp verfehlt.** Erfüllt ist das Tor
  der Wochenansicht je Aufruf (p95 unter 300 ms): eine Seite p95 80–103 ms, über die
  echte Route 93–117 ms, „Meine Termine“ 28–30 ms, Verfügbarkeit über 14 Tage
  58–96 ms, in jedem Lauf. **Verfehlt** ist das zusätzliche Ziel aus Task 3c für die
  ganze Woche mit allen Seiten, die die Kalenderseite lädt (Seite um Seite): p95
  294–350 ms in sechs Läufen, nur einer darunter (294 ms), auch im ruhigsten Lauf
  (Lastmittel 1,7/1,1) 303 ms. `measure_calendar_report` sagt darum für jeden Lauf
  „gate FAILED“. Gebaut ist keine Abhilfe (so entschieden nach der Review); der Hebel steht
  im nächsten Punkt und unter [Nicht gemessen](#nicht-gemessen-hier-nicht-möglich-oder-nicht-gemacht).
- **Wohin die Zeit einer Wochenseite geht** (Profil, ganze Woche): rund 60 % die
  Entfaltung (Regeln von `dateutil`, das Mischen der Vorkommen, das Vorspringen),
  rund 20 % SQL. Im Statement der Termine kostet die Auswahl der Kalender, aus denen
  man listen darf (`sight.listed_calendars_sql`: Mitgliedsbereiche oder ein Kalender
  mit einem Termin, den man organisiert oder zu dem man eingeladen ist), 10–12 ms der
  rund 19 ms (EXPLAIN ANALYZE: ein Merge Join über `pk_calendar_event` für die 730
  Einladungen). Ein deckender Index `(id) INCLUDE (calendar_id)` und ein Plan ohne
  Merge Join brachten unter der fremden Last keinen messbaren Gewinn; ein Laden in
  einem Statement gibt es schon (Termine und Ausnahmen in zwei Statements je Seite).
  Was die ganze Woche unter 300 ms brächte, wäre weniger Entfaltung je Seite (eine
  Serie, die auf Seite 1 schon angesetzt war, auf Seite 2 nicht neu ansetzen): eine
  Änderung der Entfaltung, keine der in Task 23 vorgesehenen Abhilfen (Index, ein
  Statement); sie bleibt der Rücksprache vorbehalten.
- **Eingeladene kosten fast nichts:** Woche eine Seite 417 statt 415 Zeilen, zwei
  Statements wie zuvor. „Meine Termine“ ist billig (44 Zeilen, ein Viertel der Zeit
  der Wochenseite), weil nur eigene und eingeladene Termine geladen werden.
- **Schwankende Serien** (in Task 3c vorgemerkt): 25 solche Serien mit `COUNT` heben
  die Kandidaten einer Wochenseite von 1.208 auf 1.491 und kosten die ganze Woche
  p95 272–353 ms. Lagen sie zusätzlich in den Team-Kalendern (erster Versuch), kam das
  Monatsraster mit allen Seiten über 2.000 Vorkommen: 40 von 200 Aufrufen einer Seite
  antworteten 422 `calendar.window_too_dense`. Ein Monatsraster mit 20 dichten
  Kalendern liegt also an der Grenze (die Seite zeigt dann, was geladen ist, Task 10);
  ein Abo oder ein Import mit vielen Serien kann es auslösen.

**Verfügbarkeit über die echte Route (`freebusy`).** `POST /api/calendar/freebusy` im
selben Prozess (ASGI), Bestand wie oben, 14 Tage ab dem Stichtag, 3 bzw. 20 Personen
(belegt durch ihren persönlichen Kalender, die Team-Termine, die sie organisieren, und
die Einladungen, die sie nicht abgelehnt haben). Die Ratenbegrenzung (60 je Person in
10 Minuten) ist vor jedem Aufruf außerhalb der Zeit geleert (seit der Fix-Welle nur der
Schlüssel der fragenden Person, `long:freebusy:user:<id>`). 200 Aufrufe je Fall.

| Fall | Lauf 1 (Last 0,8/1,0): p50 / p95 / max | Lauf 2 (Last 13,8/14,6) | Lauf 3 (Last 6,9/6,8) | Abfragen | belegte Spannen |
|---|---|---|---|---|---|
| 3 Personen, 14 Tage | 81 / **102** / 137 ms | 106 / **178** / 269 ms | 88 / **127** / 194 ms | 13 | 199 |
| 20 Personen, 14 Tage | 154 / **193** / 239 ms | 209 / **307** / 432 ms | 165 / **250** / 296 ms | 13 | 1.366 |

13 Statements je Aufruf, für 3 wie für 20 Personen (Sitzung, Person und Rechte, die
Zählung der Ratenbegrenzung mit Commit, die genannten Personen, ein Statement für die
Termine aller Personen). Die Zeit wächst mit den Personen über die Entfaltung (je
Person mit eigenem Budget). Lesen soll p95 unter 300 ms bleiben (wie im Lasttest):
erfüllt in den Läufen 1 und 3, für 20 Personen bei Lastmittel 14 knapp verfehlt
(307 ms). Kein Aufruf antwortete anders als 200.

**1.000 zugleich fällige Erinnerungen (`reminders`).** 20 Personen, 1.000 Einzeltermine
in ihren persönlichen Kalendern, je eine Erinnerung 10 Minuten vorher. Die Erinnerungen
liegen zuerst zwei Stunden in der Zukunft; erst wenn jeder der drei Worker-Prozesse
(`HERD_ROLE=worker`, `python -m app.launch`) seine erste Messprobe gegeben hat, setzt
die Messung alle auf dieselbe Sekunde, 5 s voraus (in den Läufen 1 und 2 war das nicht
gesichert, Review R23-6; „bereit vor Fälligkeit“ zeigt, wie lange vorher der letzte
Worker bereitstand). Gezählt: Benachrichtigungen `event_reminder` in der
Datenbank, abgefeuerte Erinnerungen (`reminded_for` gesetzt) und je Worker
`herd_calendar_reminders_total{outcome="sent"}` aus `/metrics`; DB-Verbindungen: alle
zur Messdatenbank (die drei Worker und der Messprozess), alle 0,25 s.

| Lauf (Lastmittel) | fällig | Benachrichtigungen | gefeuert | gesendet je Worker | erste / p50 / p95 / letzte nach Fälligkeit | bereit vor Fälligkeit | RSS je Worker max | DB-Verbindungen max |
|---|---|---|---|---|---|---|---|---|
| 1 (1,0/3,2) | 1.000 | 1.000 | 1.000 | 324 / 331 / 345 | 0,1 / 7,7 / 17,2 / **18,5 s** | – | 229,5 MiB | 31 |
| 2 (14,2/14,4) | 1.000 | 1.000 | 1.000 | 343 / 334 / 323 | 1,4 / 33,5 / 55,8 / **57,9 s** | – | 229,2 MiB | 36 |
| 3 (5,0/5,0) | 1.000 | 1.000 | 1.000 | 300 / 358 / 342 | 1,9 / 12,8 / 21,8 / **23,0 s** | 5,0 s | 227,3 MiB | 29 |
| 4 (3,4/3,6) | 1.000 | 1.000 | 1.000 | 341 / 332 / 327 | 4,6 / 12,1 / 18,6 / **19,4 s** | 5,2 s | 229,4 MiB | 33 |

- **Genau einmal:** in jedem Lauf genau 1.000 Benachrichtigungen, 1.000 gefeuerte
  Erinnerungen und zusammen 1.000 gesendete über die drei Worker (keine doppelt, keine
  verloren); die Worker teilen sich die Arbeit gleichmäßig (`FOR UPDATE SKIP LOCKED`).
- **Dauer:** rund 54 Erinnerungen je Sekunde mit drei Workern bei ruhiger Maschine
  (eine Transaktion je Erinnerung: Zeile sperren, Termin und Person halten,
  Benachrichtigung schreiben), rund 17 je Sekunde bei Lastmittel 14, bei Lastmittel
  3–5 rund 47–68 je Sekunde ab der ersten. Die Fälligkeits-Schleife fragt alle 5 s
  (`POLL_SECONDS`), nimmt je Runde bis 50 (`BATCH`) und macht ohne Pause weiter,
  solange es mehr gibt; die erste Erinnerung kommt darum nach 0,1–4,6 s (je nachdem,
  wann die Schleife zuletzt gefragt hat), die letzte nach der Zeit, die alle zusammen
  brauchen.

**Eine Abgleich-Runde für 200 Verbindungen (`sync`).** Der CalDAV-Stub der Tests als
eigener Prozess (https für `localhost`, Zertifikat für den Lauf, `SSL_CERT_FILE`), sein
Kalender mit 51 Terminen (davon 10 wöchentliche Serien mit `COUNT=10`). 200 Personen mit
je einem CalDAV-Konto (Basic-Zugang als Konnektor `calendar`, `enc:`) und einer
Verknüpfung `two_way` ihres Kalenders `external` mit dem Kalender des Stubs; ein Worker
(`SYNC_AT_ONCE` 4 Konten zugleich, wie in Produktion). Drei Runden: alle Konten auf
einmal fällig, gewartet, bis jedes abgeglichen ist: `first` (erstes Lesen: jeder Termin
gespiegelt), `again` (nichts geändert: das Sync-Token antwortet leer) und `changed`
(5 Termine beim Stub umbenannt). Die Dauer einer Runde reicht vom ersten Zugriff
(das erste Konto genommen, `leased_until` − `LEASE`) bis zum letzten Abschluss
(`next_sync_at` − Abstand); die Zeit davor, in der die Schleife noch auf ihre nächste
Frage wartet (sie fragt nach einer leeren Runde erst nach 15 s wieder,
`calendar_sync.POLL_SECONDS`), steht als „gewartet“ daneben. In den Läufen 1 und 2
zählte die Dauer ab der Fälligkeit, also mit dieser Wartezeit (Review R23-2): Für
`first` macht das wenig aus, `again` und `changed` sind dort um bis zu 15 s zu lang;
die Läufe 3 und 4 der Fix-Welle messen wie beschrieben. DB-Verbindungen: alle zur
Messdatenbank (der Worker und der Messprozess) ohne die zählende, alle 0,25 s. Das RSS
des Workers enthält nicht die Kindprozesse, die die Seiten lesen; ihre eigene Spitze
(`VmHWM`) steht in den Läufen 3 und 4 daneben.

| Runde | Lauf 1 (Last 3,8/3,3) | Lauf 2 (Last 15,3/11,1) | Lauf 3 (Last 5,2/6,3): gewartet; Dauer, je Konto | Lauf 4 (Last 6,1/3,8): gewartet; Dauer, je Konto | Termine danach | DB-Verbindungen max (Lauf 1 / 2 / 3 / 4) | RSS des Workers, Beginn → max (Lauf 3 / 4) | Kindprozess max (Lauf 3 / 4) |
|---|---|---|---|---|---|---|---|---|
| `first` | 514 s | 642 s | 14,9 s; **510 s**, 2,5 s | 15,0 s; **499 s**, 2,5 s | 10.200 | 12 / 13 / 12 / 13 | 217 → 247 / 217 → 244 MiB | 24 / 24 MiB |
| `again` | 23 s (mit Warten) | 26 s (mit Warten) | 15,0 s; **9,4 s**, 47 ms | 14,8 s; **8,2 s**, 41 ms | 10.200 | 11 / 9 / 9 / 8 | 247 / 245 MiB | – |
| `changed` | 89 s (mit Warten) | 145 s (mit Warten) | 14,9 s; **84,5 s**, 0,42 s | 14,8 s; **72,4 s**, 0,36 s | 10.200 | 10 / 11 / 11 / 10 | 247 → 250 / 245 MiB | 23 / 23 MiB |

- Alle 200 Konten in jeder Runde abgeglichen, keines gescheitert.
- **Das erste Lesen ist teuer:** 49–63 ms je Termin. Jede Seite (hier eine je Konto)
  wird in einem Kindprozess gelesen (`parse_many_bounded`, wie der Import, höchstens
  zwei zugleich je Prozess, `import_gate`), und geschrieben wird hinter dem Import-Tor
  des Prozesses (eine Schreibphase zugleich): Vier Konten zugleich teilen sich eine
  Schreibphase. Ein Worker spiegelt so rund 950–1.230 neue Termine je Minute; 200
  Konten mit je 51 Terminen brauchten 8–11 Minuten. Mehr Worker teilen sich die Konten
  (`SKIP LOCKED`).
- **Danach ist eine Runde billig:** ohne Änderung 41–47 ms je Konto (eine Anfrage mit
  dem Sync-Token; 200 Konten in 8–9 s), mit fünf geänderten Terminen 0,36–0,42 s je
  Konto. Bei `HERD_CALENDAR_SYNC_MINUTES` 5 (Standard) kosten 200 ruhige Konten einen
  Worker rund 8–9 s je 5 Minuten.
- **Speicher und Verbindungen:** Der Worker wächst beim ersten Lesen um rund 30 MiB
  und bleibt dann stehen (244–251 MiB); dazu kommen beim Lesen bis zu zwei
  Kindprozesse mit je 23–24 MiB. Höchstens 12–13 Verbindungen zur Datenbank zusammen
  mit dem Messprozess, meist 8–9 (`SYNC_AT_ONCE` 4 plus die übrigen Schleifen des
  Workers).
- Kopien (Task 16) sind nicht gemessen (optional laut Plan): kein Konto nennt eine
  Kopie.

**Import einer `.ics` mit 5.000 Terminen (`import`).** Eine Datei von 1,4 MB (immer
dieselbe): 78 % Einzeltermine über ein Jahr (Europe/Berlin mit VTIMEZONE, einige in
UTC), 7 % ganztägig, 15 % wöchentliche Serien mit `COUNT`; jeder zehnte mit zwei
Eingeladenen (Adressen), jeder fünfte mit einem Alarm.
`POST /api/calendars/{id}/import` im selben Prozess (ASGI) in einen leeren Kalender
(`new`) und dieselbe Datei noch einmal (`again`: nach UID erkannt). Speicher: RSS des
Prozesses und die eigene Spitze (`VmHWM` aus `/proc`, nach dem `exec`) jedes
Kindprozesses, der liest, alle 20 ms; die Läufe 1–3 gaben als Kindprozess
`ru_maxrss` an, das ist aber das RSS des API-Prozesses, aus dem der Kindprozess
abgezweigt wird (Review R23-1): Ihre Spalte ist darum leer, gemessen ist sie in den
Läufen 4 und 5 der Fix-Welle.

| Lauf (Lastmittel) | `new`: Dauer, angelegt | `again`: Dauer, unverändert | übersprungen | RSS des API-Prozesses vorher → max | Kindprozess max |
|---|---|---|---|---|---|
| 1 (2,8/3,3) | **71,5 s**, 5.000 | 63,3 s, 5.000 | 0 | 224 → 245 MiB | – |
| 2 (11,0/11,3) | 85,7 s, 5.000 | 51,7 s, 5.000 | 0 | 222 → 245 MiB | – |
| 3 (11,1/7,1) | 65,5 s, 5.000 | 43,8 s, 5.000 | 0 | 222 → 244 MiB | – |
| 4 (5,1/5,2) | 78,4 s, 5.000 | 54,3 s, 5.000 | 0 | 222 → 244 MiB | 56 MiB |
| 5 (5,7/4,8) | 77,4 s, 5.000 | 56,2 s, 5.000 | 0 | 222 → 244 MiB | 56 MiB |

- **Alles drin:** jedes Mal 200, alle 5.000 angelegt bzw. als unverändert erkannt,
  nichts übersprungen.
- **Dauer:** 13–17 ms je neuem Termin, 9–13 ms je unverändertem.
- **Wohin die Zeit geht:** Das Lesen im Kindprozess dauert rund 1,1 s (allein gemessen);
  der Rest ist das Schreiben in einer Transaktion, jeder Termin in einem Savepoint mit
  rund 18 Statements (Suche nach der UID, Zeile, Eingeladene, Erinnerungen, Outbox).
  Die Zeit geht in die Rundreisen zur Datenbank (Profil eines Imports von 1.000
  Terminen: 35.688 Statements für zwei Importe), auch für unveränderte Termine.
- **Folge für den Betrieb:** Ein Import dieser Größe hält die Anfrage über eine Minute
  offen; ein Proxy mit 60 s Lesezeit (die Vorgabe von nginx) bricht ihn ab, und er wird
  ganz zurückgerollt. Für `/api/calendars/*/import` darum die Lesezeit des Proxys
  erhöhen ([`KALENDER.md`](de/KALENDER.md), etwa `proxy_read_timeout 300s;`).
- **Speicher:** Der API-Prozess wächst um rund 20 MiB (die Ergebnisse des Lesens), der
  Kindprozess erreicht selbst 55–56 MiB (`VmHWM`, die letzte Probe vor seinem Ende),
  weit unter seiner Grenze von 1 GiB (`RLIMIT_AS`). Auf der Maschine braucht ein Import
  also zusammen rund 300 MiB, solange er liest.

**Lasttest mit dem Kalender.** `deploy/compose/loadmix.py --scenario calendar` (mit
`loadsetup.py --events N`, [`deploy/compose/README.md`](../deploy/compose/README.md))
mischt für jede Person mit offenem Stream die Wochenansicht mit allen Seiten,
„Meine Termine“, Verfügbarkeit für drei aus dem Team über 14 Tage, neue Termine im
Team-Kalender und Nachrichten. Die Verfügbarkeit fragt eine Person nur in jeder
fünften Runde, sonst sieht sie die Woche: so bleibt sie unter der Grenze von 60 je
10 Minuten (bei Pause 2 s rund 300 Runden), und die Runden teilen sich rund 52 %
Woche, 15 % „Meine Termine“, 3 % Verfügbarkeit, 15 % neue Termine und 15 %
Nachrichten (eine kleinere `--think` überschreitet die Grenze; die 429 zählen dann
als Fehler). Gemacht ist nur ein kurzer Probelauf, nicht der Lauf mit 200 Personen,
und zwar noch mit der Verfügbarkeit in jeder zweiten Runde (Anteile darum 47,5 %
Woche, 7,5 % Verfügbarkeit; in 90 s blieb jede Person unter 60): 40 Personen in zwei
Teams mit je 60 Terminen (jeder fünfte eine wöchentliche Serie, drei Eingeladene je
Termin), 90 s, Pause 2 s, ein Prozess `HERD_ROLE=all` (Lastmittel 3,9/5,1), rund 25
Anfragen je Sekunde. Jede Seite der Woche ist eine eigene Probe (die Zeile misst eine
Seite, nicht die ganze Woche):

| Endpunkt | Ziel p95 | n | p50 / p95 / p99 ms |
|---|---|---|---|
| Woche, je Seite `GET /api/calendar/events` | 300 | 812 Seiten | 49 / **234** / 384 |
| „Meine Termine“ | 300 | 269 | 46 / **216** / 363 |
| Verfügbarkeit `POST /api/calendar/freebusy` | 300 | 129 | 81 / **344** / 442 |
| Neuer Termin `POST /api/calendars/{id}/events` | 500 | 258 | 108 / **375** / 739 |
| Nachricht schreiben | 500 | 249 | 110 / **352** / 557 |
| Live-Zustellung an 40 Streams | 2.000 | 4.980 (0 verloren) | 232 / **732** / 1.056 |

Keine Fehler (alle 200 bzw. 201). Die Verfügbarkeit verfehlt ihr Ziel in diesem einen
Lauf (344 ms): Sie wartet in der Schlange eines Prozesses hinter den übrigen Anfragen
(eine Event-Loop, wie unter [MCP (M8)](#mcp-m8) beschrieben); ihr Median liegt bei
81 ms. Mehr API-Prozesse teilen sich diese Last.

### E-Mail (M11)

**Lokale Messung** ohne Docker (Plan M11, Task 23), 17.12.2026. Die Rohläufe nennen
den ausgecheckten Stand: `child-1` und `memory-1` `4fccc81`, alle übrigen `95e32f6`.
Zwischen beiden (und bis `836e0ee`, das nur die Skripte des Eingangs ändert) ist die
Anwendung (`backend/app`) dieselbe; es unterscheiden sich nur die Skripte von Task 23
und der Stub als Prozess, die zum Teil noch nicht eingecheckt waren, als gemessen
wurde. Die ersten Läufe von `view` und `hanging` sind nicht aufbewahrt und nicht
gewertet: `hanging` wurde mit 8 hängenden Servern neu aufgesetzt, `view` danach
ebenfalls wiederholt (sein erster Lauf verfehlte das Ziel genauso: p95 579 ms, 8-mal
429); gewertet sind `view-2`/`view-3` und `hanging-2`/`hanging-3`.
`backend/scripts/measure_mail.py`
mit den Unterbefehlen `view`, `memory`, `hanging`, `child`, `intake` und
`intake_slow`, ausgewertet mit `measure_mail_report.py`. Die Ziele stehen vor dem
Lauf fest im Skript (`LATENCY_GATES`, `LIMITS`, `MIN_CALLS`; Tests
`tests/test_measure_mail_report.py`); ein verfehltes Ziel lässt den Bericht mit 1
enden. Die API und der Worker laufen als eigene Prozesse
(`measure_calendar_procs.start_worker`, `HERD_ROLE=api` bzw. `worker`) gegen eine
eigene Datenbank auf dem lokalen PostgreSQL 16.15 (Python 3.13.18); die Adresse kommt
nur aus `HERD_MEASURE_DATABASE_URL`, ihr Name muss `measure` enthalten (sonst
`--own-database`). Die Postfächer sind IMAP-Postfächer auf dem IMAP-Stub der Tests als
eigenem Prozess (`tests/support/imap_stub_process.py`, TLS mit eigener CA, je
Verbindung **200 ms Verzögerung** vor der Begrüßung, `STUB_DELAY_MS`); jeder Aufruf
öffnet eine eigene Verbindung (Anmeldung, `EXAMINE`, Befehle). Gmail ist nicht
gemessen. Die Maschine (4 vCPU Intel Xeon @ 2,30 GHz, 15 GiB) teilten andere Arbeiten
mit Testläufen; das Lastmittel (1 min) vor und nach jedem Lauf reichte von 0,7 bis
14,3. Jede Messung lief zweimal; angegeben ist die Spanne.

| Ziel (vorher festgelegt) | Gemessen | Urteil |
|---|---|---|
| Posteingang (50 Einträge) und eine Mail lesen, 20 Personen zugleich: p95 ≤ Verzögerung + 300 ms = 500 ms, keine Absage | Liste p95 **539–717 ms**, je Lauf 8 von 200 mit 429 `mail.busy`; Lesen p95 478–578 ms (192 je Lauf) | **verfehlt** |
| API-Speicher bei 8 Aufrufen zugleich mit Downloads aus 25-MiB-Mails: RSS wächst ≤ 150 MiB | +28–35 MiB (245 → 274–280 MiB), keine Absage; die Lesekinder zusammen höchstens 201 MiB | erfüllt |
| 2 MiB im Kindprozess lesen: p95 ≤ 1.000 ms, Kind ≤ 256 MiB | p95 **113–114 ms** (p50 96–100), Kind 26 MiB | erfüllt |
| Eingang, 100 Postfächer mit je 5 neuen Mails: Verzug < 2 Abfrageabstände | erster Durchgang 56–68 s, Verzug 0,19–0,23 Abstände (5 min), 500 Tickets | erfüllt |
| dasselbe mit 8 langsamen Servern (MB-7) | erster Durchgang **524 s**, Verzug 1,74–1,75 Abstände, 500 Tickets | erfüllt, knapp |
| 8 hängende Server neben 50 gewöhnlichen Aufrufen: die gewöhnlichen p95 ≤ 500 ms, keine Absage | 34 von 50 mit 429 `mail.busy`, p95 **10,1 s** | **verfehlt** |

**Ansicht (`view`).** 20 Personen mit je einem eigenen Postfach (60 Mails) beginnen
zugleich, dann je 10 Runden aus Liste (50 Einträge) und einer gelesenen Mail mit 0,5
bis 2 s Pause. Der gleichzeitige Start ist das Problem: Das Tor der Mail-Aufrufe hat
8 Plätze und 4 Wartende je Prozess (`mail/gate.py`), die übrigen 8 der ersten Runde
bekommen sofort 429; die Wartenden warten bis eine Runde frei wird (bis rund 1 s).
Ohne die ersten 20 Antworten liegt die Liste bei p95 378–457 ms, das Lesen bei
478–578 ms (es enthält den Start des Lesekinds, rund 100 ms; der höhere Wert im Lauf
mit Lastmittel 6,7, der niedrigere bei 14: die Last der anderen Arbeiten schwankte). Lesen zählt je Lauf nur 192 Aufrufe,
weil eine abgesagte erste Liste keine Mail zum Lesen hat.

**Speicher (`memory`).** Ein Postfach mit 10 Mails von 24,65 MiB (darin ein Anhang von
18 MiB), nach einem Aufwärmaufruf 5 Runden mit je 4 Anhang-Downloads, 2 gelesenen
Mails (2 MiB Text) und 2 Listen zugleich (8 Aufrufe). Der Download läuft über eine
Datei (`fetch_to`, dann das Kind schneidet den Teil aus), darum wächst die API kaum;
ein Download dauert p95 2,6–2,9 s.

**Hängende Server (`hanging`).** 8 Personen fragen je ein Postfach auf einem Server,
der die Verbindung annimmt und nie antwortet; 1 s später fragen 10 andere Personen je
5-mal ihr gewöhnliches Postfach. Die 8 hängenden Aufrufe halten alle 8 Plätze des Tors,
bis die Befehlsfrist (`COMMAND_SECONDS`, 15 s) sie mit 502 beendet (15,2–15,3 s). In
dieser Zeit wird jeder gewöhnliche Aufruf abgesagt: 30 sofort, 4 nach 10 s Warten in
der Schlange; erst die 16 Aufrufe danach gelingen (p50 rund 330 ms).

**Eingang (`intake`, `intake_slow`).** 100 Teampostfächer mit Eingang (3 je
Teambereich), je 5 neue Mails, ein Worker mit `HERD_MAIL_POLL_MINUTES=5`, alle sofort
fällig. Gemessen wird der Verzug der Messgröße `herd_mail_poll_lag_seconds` (das
älteste fällige Postfach) alle 0,5 s, bis 500 Tickets geschrieben und alle 100
abgefragt sind. Höchstens 18 Verbindungen zur Datenbank (Worker mit allen Schleifen
und Messprozess zusammen), Worker-RSS rund 251 MiB. Mit
8 langsamen Servern (10 s je Verbindung; ein Abruf braucht rund 6 Aufrufe und damit
seinen ganzen Anteil `SHARE` von 60 s) wartet jede Runde von 8 Postfächern auf ihr
langsamstes (MB-7: `MailPoll` sammelt die Runde mit `gather`): Der Durchgang dauert
statt rund einer Minute rund 9 Minuten, obwohl 92 Postfächer schnell sind. Bei 5
Minuten Abstand bleibt das unter zwei Abständen; mit 1 bis 4 Minuten Abstand oder mehr
langsamen Servern wäre das Ziel verfehlt.

**Abhilfen (nicht gebaut).**
- Ansicht: zuerst die im Plan genannte Zwischenablage der Köpfe je Sitzung (nur Kopf
  und Liste, nie Inhalte), die eine Liste ohne Verbindung beantwortet; dazu eine
  längere Warteschlange im Tor (heute 4: 20 Personen zugleich bekommen 8 Absagen).
- Hängende Server: eine kürzere Frist für Verbindung und Begrüßung (etwa 5 s statt
  15 s), eine Grenze je Server-Host neben der je Postfach, oder mehr Plätze (ein
  wartender Thread kostet wenig).
- Eingang (MB-7): einen Platz neu belegen, sobald ein Abruf endet, statt auf die ganze
  Runde zu warten.

### Demo-Daten, Skill-Bibliothek und Hilfe (Schlusspaket)

Seit dem Schlusspaket (17.12.2026, Version 1.1.0). Keine neue Laufzeit-Abhängigkeit,
keine neue Schleife im Worker.

- **Demo-Daten aus der Verwaltung:** eine Aufgabe im API-Prozess, höchstens eine je
  Prozess und eine je Organisation (die Zeile `demo_load` entscheidet über API-Knoten
  hinweg). Sie ruft die eigene API im selben Prozess auf (`httpx.ASGITransport`), legt
  sechs Personen, zwei Teams mit Seiten, Nachrichten, Aufgaben, Sprints und Kalendern
  und, mit Modell, drei Agenten ohne Lauf an. Vorher eine Sicherung, wo der
  Sicherungsordner da ist (der Worker macht sie; ohne Worker endet das Laden nach
  60 s mit `demo.worker_missing`). Gemessen (Task 11, ohne Docker, eine frische
  Installation): rund 8 s vom Klick bis „fertig“ (noch mit der kleineren Demo aus 1.1.0); die Docker-Server-Probe der CI wartet bis
  600 s. Kosten: keine Agentenläufe, keine Verbindung nach außen. Eine Zeile je
  Organisation, das gesparte Archiv vor dem Laden höchstens eines je Organisation neben
  der Aufbewahrungsregel.
- **Skill-Bibliothek:** 40 Skills im Image, je eine englische `SKILL.md` und eine deutsche
  `SKILL.de.md` (zusammen 327 KB und 390 KB; mit Manifest, `LICENSE` und `NOTICE` 770 KB), einmal je Prozess gelesen; übernommen wird über den
  Skill-Dienst, nichts läuft von selbst.
- **Systemseite** (`GET /api/admin/system`): liest nur die Einstellungen des
  antwortenden Prozesses, keine Datenbank außer der Rechteprüfung.
- **Dateigrenze:** kein Quelltext unter `backend/app`, `frontend/src` und `collab` über
  300 Zeilen (`tests/test_file_lengths.py`).
- **Dokumentation:** sieben Architekturdiagramme (`docs/architecture/`, englisch beschriftet), ein Rundgang
  mit 81 Stationen ([`demo/final.md`](demo/final.md)), der Rundgang in Bildern mit je 39
  Bildern auf Englisch und Deutsch in `docs/images/tour/` ([`TOUR.md`](TOUR.md),
  [`de/RUNDGANG.md`](de/RUNDGANG.md)).

### Einrichtung im Browser (1.1.0)

Seit dem 18.12.2026, Teil von 1.1.0. Keine neue Laufzeit-Abhängigkeit, keine neue
Schleife, kein neuer Prozess; eine Tabelle mit einer Zeile (`installation_setup`,
Migration `f9d5b3a7c1e4`) und die Einstellung `HERD_SETUP_ENABLED` (nur API).

- **Laufzeit:** Nur die Einrichtungsrouten fragen danach, keine gewöhnliche Anfrage
  (die Anmeldung mit Passwort und der Start einer Anmeldung über einen Anbieter nur in
  einem Prozess, der vor der Migration startete und noch wartet: sonst ein Merker im
  Prozess).
  Ist die Einrichtung zu, merkt sich das jeder API-Prozess, und `GET /api/setup/status`
  (die Anmeldeseite fragt bei jedem Aufruf) antwortet ohne Datenbank; solange sie offen
  ist, mit zwei kleinen Abfragen (die Zeile, ob es eine Person gibt). Ein Prozess, der
  vor der Migration startete, prüft dort zusätzlich mit `to_regclass`, bis die Tabellen
  da sind. Der Abschluss legt Organisation, Inhaberin,
  „Allgemein“ und die Sitzung in einer Transaktion an, wie der Start aus der Umgebung.
- **Kosten:** keine Verbindung nach außen; falsche Codes zählen in der Tabelle der
  Grenzen (`rate_limit_hit`) wie Anmeldeversuche. Gemessen ist nichts eigenes: die
  Einrichtung läuft einmal im Leben einer Installation.

### Anhänge als Markdown (M5-Rest, nach 1.1.0)

Text-, Markdown-, CSV- und HTML-Anhänge wandelt eine eigene Schleife des Workers in
Markdown um (Tabelle `attachment_conversion`), damit Suche und Agenten ihren Text lesen;
Vorschau und „Als Seite anlegen“ in der Anhangsliste. Keine neue Laufzeit-Abhängigkeit.

- **Laufzeit:** ein Kindprozess je Datei, einer zur Zeit je Worker, ohne
  Datenbankverbindung während er läuft; geweckt vom Upload, sonst alle 15 s.
- **Kosten:** 200 Dateien zu 200 KiB in rund 26 s auf einem Worker, der dabei um
  2–3 MiB wächst; ein Kind rund 16 MiB, bei 5 MiB teuren HTMLs bis 151 MiB
  (siehe „Gemessen: Umwandlung von Anhängen“ und „Empfehlung Request und Limit“).

### Whiteboards (seit 1.5.0)

Notizen, Text, Rahmen und Verbindungen je Bereich ([`WHITEBOARDS.md`](de/WHITEBOARDS.md));
Tabellen `board`, `board_item`, `board_setting` (Migration `e8c4a2f6d1b3`), keine neue
Einstellung, kein neuer Prozess, keine Verbindung nach außen. Im Frontend `@xyflow/react`
(MIT) in einem eigenen Teil des Bündels, den nur lädt, wer ein Whiteboard öffnet.

- **Laufzeit:** Jede Änderung geht nach höchstens 1 s als ein Aufruf mit bis zu 200
  Elementen an die API, zählt als ein Schreibzugriff und meldet sich über die Outbox als ein
  `board.changed` mit Kennungen; die anderen Browser lesen nur, was seit ihrer Revision kam.
- **Kosten:** Ein volles Whiteboard (1.000 Notizen) ist im Browsertest auf dieser Maschine
  in 1,3 s offen, 20 Schritte eines Ziehens dauern 0,6 s. Gelöschtes räumt der Worker nach
  30 Tagen weg.

## Abhängigkeiten

| Dienst | Pflicht | Hinweis |
|---|---|---|
| PostgreSQL ≥ 16 | ja | Zustandsablage (Daten, Sitzungen, Ratenlimits, Sperren, Volltextindex, Yjs-Stände der Live-Bearbeitung). Compose und Chart nutzen `pgvector/pgvector:pg17` per Digest. Seit M5-Rest mit der Erweiterung `vector` im Schema `herd_vector` (auch ohne Modell, sonst bricht die Migration ab; 0.8 oder neuer empfohlen) |
| Embedding-Modell (seit M5-Rest) | nein | `Snowflake/snowflake-arctic-embed-m-v2.0` in fester Fassung mit 8-Bit-Gewichten (Apache-2.0, rund 313 MB), in der Rolle `all` per Knopf in der Verwaltung installiert (Datenverzeichnis), sonst per Kommando in ein Volume (`HERD_MODEL_DIR`); von huggingface.co geholt und an seinen Prüfsummen geprüft, nie im Image. Danach fragt niemand mehr nach außen. Ohne Modell sucht alles nach Wörtern |
| Rolle `convert` (seit M5-Rest) | nein | Scans und Tabellen in PDFs, dazu DOCX, XLSX und PPTX, gründlicher als der Worker (Docling, Tesseract), in einem eigenen Image und Prozess; braucht zwei Modelle (rund 365 MiB) in einem Volume, etwa 5 GiB Speicher und keinen Weg ins Netz. Ohne sie liest der Worker den Text dieser Dateien, Scans bleiben ohne Text |
| Volume für `/data` | ja (mit Anhängen) | Anhänge und temporäre Dateien von Upload, Import und Export. Compose: Volume `app-data`; Chart: PVC `<release>-data`, voreingestellt **ReadWriteMany** (alle API-Replikas schreiben); ohne RWX-Speicherklasse `api.replicas=1` und `persistence.accessModes={ReadWriteOnce}` |
| Worker | für Live-Zustellung, Benachrichtigungen, Systemmeldungen | im selben Image (`HERD_ROLE=worker`, in `all` enthalten); nur Datenbank, keine eingehenden Anfragen außer 9090. Ohne Worker gehen keine Nachrichten verloren, aber nichts kommt live an, bis einer läuft |
| Collab-Prozess | für Live-Bearbeitung | im selben Image (Node 22, Hocuspocus); spricht nur mit der API (`/internal/collab/*` auf 9090, Token `HERD_INTERNAL_TOKEN` und seit M9 je Verbindung eine kurzlebige Berechtigung `herd_cg_…` für genau eine Seite und Generation statt des Sitzungs-Cookies), speichert nie selbst in die Datenbank. Ohne Token ist die Live-Bearbeitung aus, der Markdown-Editor geht weiter |
| Volume für Sicherungen (seit M9) | für Sicherungen | Archive von `python -m app.ops backup …`; Compose: Volume `backups` des Dienstes `backup`; Chart: PVC `<release>-backups` des CronJobs (`backup.persistence.*`, bleibt beim Deinstallieren). Archive sind unverschlüsselt: wie die Datenbank schützen |
| restic-Repository (seit M9) | nein | Offsite-Kopie der Archive (`HERD_BACKUP_OFFSITE_REPOSITORY`, S3, B2, SFTP …), clientseitig verschlüsselt; ausgehend nur vom Sicherungsdienst bzw. -Job; Chart: `backup.offsite.egress` |
| OIDC-Anbieter (seit M9) | nein | Anmeldung über Google oder einen eigenen Anbieter (Keycloak, Entra ID …); ausgehend nur von der API (Discovery, Token-Endpunkt, JWKS) über die SSRF-Sperre, nie über den KI-Proxy; private Hosts nur aus `HERD_OIDC_ALLOWED_HOSTS`; Chart: `oidc.egress`. Ohne Anbieter gilt die Anmeldung mit Passwort |
| S3-kompatibler Speicher (seit M9b) | nein | Anhänge statt auf `/data` (`HERD_STORAGE=s3`, Endpunkt, Bucket, Präfix, Schlüssel; eigener Client mit SigV4, Pfad-Adressen). Ausgehend von API, Worker und Sicherung, durch die SSRF-Sperre mit dem Host des Endpunkts als einziger privater Ausnahme; Chart: `s3.*` mit eigener Egress-Regel. Fällt er aus, antworten Anhänge 503 `storage.unavailable`. Erprobt mit SeaweedFS (Apache-2.0; `compose.s3.yml`, `SMOKE_S3=1`) |
| clamd (seit M9b) | nein | Virenscan von Anhängen und Importen vor dem Speichern (`HERD_CLAMAV_ADDRESS`, nur API; Chart: `virusScan.*`). Nicht erreichbar: 503 `attachment.scan_unavailable` (schließt ab). Ohne Adresse kein Scan |
| OTLP-Collector | nein | Tracing nur, wenn `OTEL_EXPORTER_OTLP_ENDPOINT` gesetzt ist (Chart: `tracing.otlpEndpoint`) |
| Prometheus | nein | scrapt `/metrics` auf 9090; ServiceMonitor und PrometheusRule im Chart |
| kube-state-metrics | nur für Alarm | `HerdNotReady` braucht es |
| KI-Anbieter (OpenAI-Protokoll) | nein (nur für KI) | ausgehend von API (Verbindungstest, Modellliste) und Worker (Läufe), nur zu Verbindungen, die ein Admin anlegt, über die SSRF-Sperre oder `HERD_AI_EGRESS_PROXY`; Chart: `networkPolicy.aiEgress`. Ohne Anbieter läuft alles außer KI |
| Externe MCP-Server und OAuth-Anbieter (seit M8) | nein | ausgehend von API (Werkzeuglisten, Test, OAuth-Code und -Erneuerung) und Worker (Werkzeugaufrufe in Läufen, Erneuerung), nur zu Servern und OAuth-Clients, die ein Admin anlegt, nur https, über die SSRF-Sperre oder `HERD_AI_EGRESS_PROXY`; private Hosts nur aus `HERD_MCP_ALLOWED_HOSTS` (direkt, nicht über den Proxy); Chart: `networkPolicy.aiEgress`. Ohne sie läuft alles außer den externen Werkzeugen |
| MCP-Clients (seit M8) | nein | eingehend auf `/mcp` (Port 8080, Bearer-Token); nichts davon nötig für den Betrieb |
| Kalenderdienste (seit M10) | nein | Abos von `.ics`-Adressen (Worker), Google Calendar (API: OAuth und Kalenderliste; Worker: Abgleich) und CalDAV-Server (API: Suche und Prüfung beim Verbinden; Worker: Abgleich); ausgehend nur https über die SSRF-Sperre oder `HERD_AI_EGRESS_PROXY`, private oder `http://`-Hosts nur aus `HERD_CALENDAR_ALLOWED_HOSTS` (direkt, nicht über den Proxy); Chart: `networkPolicy.aiEgress`. Ohne sie läuft alles außer Abos und verknüpften Kalendern |
| Kalenderprogramme (seit M10) | nein | eingehend `GET /api/calendar/feeds/{id}.ics` (Port 8080, HTTP Basic mit dem Token des Feeds) |
| Google Drive und Gmail (seit M11) | nein | ausgehend von API (Zustimmung, Verweise, Ordner, Suche, Übernahme; Posteingang, Senden über Gmail) und Worker (Werkzeuge der Agenten, Eingang von Gmail-Postfächern), nur https zu Googles Adressen, über die SSRF-Sperre oder `HERD_AI_EGRESS_PROXY`; Chart: `networkPolicy.aiEgress`. Je eine Google-App für Drive und für Gmail (Rückruf-Adresse je App). Ohne sie läuft alles außer Drive und Gmail |
| Mailserver über IMAP und SMTP (seit M11) | nein | ausgehend von API (Prüfen, Posteingang, Senden) und Worker (Eingang der Team-Postfächer, Werkzeuge der Agenten) direkt über TCP mit TLS (`core/egress_tcp.py`), nur auf 993, 143, 465 und 587 und nie zu privaten Adressen, außer `HERD_MAIL_ALLOWED_HOSTS` nennt den Host; nie über den KI-Proxy; Chart: `mail.egress` (NetworkPolicy `<fullname>-mail-egress`). Microsoft 365 und Outlook.com gehen nicht (kein IMAP-Passwort). Ohne sie läuft alles außer IMAP-Postfächern |

Keine ausgehenden Verbindungen zu Dritten außer zu angelegten KI-Verbindungen (siehe
[`KI.md`](de/KI.md#ausgehende-aufrufe-ssrf-sperre)), seit M8 zu angelegten MCP-Servern
und OAuth-Anbietern ([`MCP.md`](de/MCP.md#betrieb)) und seit M10 zu den Adressen von
Kalender-Abos und verknüpften Kalendern ([`KALENDER.md`](de/KALENDER.md)), seit M11 zu
Google Drive, Gmail und den Mailservern verbundener Postfächer
([`DRIVE.md`](de/DRIVE.md#betrieb), [`MAIL.md`](de/MAIL.md#betrieb)); keine
Drittanbieter-Anfragen im Browser (der Link „Bei Google öffnen“ ist ein gewöhnlicher
Link, den die Person selbst öffnet).
Die API-Dokumentation `/api/docs` (Swagger UI, lädt ihre Skripte von einem CDN) gibt
es deshalb nur außerhalb von `HERD_ENVIRONMENT=production`; das Image setzt
`production`. Das OpenAPI-Dokument `/api/openapi.json` bleibt immer erreichbar.

## Clusterfähigkeit

- **Zustandslos:** Sitzungen, Login-Ratenlimit und Sperren liegen in PostgreSQL; jede
  Replika kann jede Anfrage bedienen. Chart-Standard: 2 API-Replikas. Anhänge liegen
  auf einem Volume (`/data`), das alle API-Replikas teilen (Chart: PVC mit
  `ReadWriteMany`).
- **Autoskalierung und Wartungen (M9):** Auf Wunsch je ein HorizontalPodAutoscaler
  (`autoscaling/v2`, CPU-Ziel 70 % des Requests) für API (2 bis 6 Pods) und Worker
  (1 bis 3), Standard aus; herunter höchstens ein Pod je 2 Minuten. PodDisruptionBudgets
  (`maxUnavailable: 1`, nicht bereite Pods dürfen immer gehen) für API und Worker ab
  zwei Pods, für den Collab-Prozess ab zwei Replikas (seit M9b). Die Grenzen (API 2 bis 6,
  Worker 1 bis 3) bleiben nach dem Lasttest: Zwei API-Prozesse tragen die Referenz
  (200 Personen, 95 Anfragen/s) an der Grenze der Ziele, sechs also rund das Dreifache
  (im Cluster nicht gemessen). **Datenbankverbindungen (gemessen, M9):** je API- oder
  Worker-Prozess ein Pool von 5, unter Last bis 15 (SQLAlchemy: `pool_size` 5,
  `max_overflow` 10), dazu eine für LISTEN, also höchstens 16. Gemessen in
  `pg_stat_activity` mit 2 API und 1 Worker ([Lasttest](#gemessen-lasttest-mit-200-personen-m9)):
  10 nach dem Start (API je 2, Worker 6), 18 mit 200 angemeldeten Personen und offenen
  Streams (API je 6), unter Last bis 33 (API je 16: der Pool war in Spitzen ausgeschöpft;
  Worker 6, ohne Agenten-Läufe). Die 16 je API-Pod werden also wirklich erreicht. Mit den
  Obergrenzen 6 API + 3 Worker: in Ruhe rund 54, in der Spitze bis 144, mit Backup-Job
  (Engine und `pg_dump`) und Migrations-Job rund 150. PostgreSQL erlaubt ab Werk 100:
  Für die vollen Grenzen `max_connections` ≥ 160 oder kleinere `maxReplicas`. Das
  mitgelieferte PostgreSQL des Charts läuft mit `postgresql.maxConnections` (Standard
  200, als Serverargument); das Chart rendert nicht, wenn 16 × (höchste Zahl der API-
  und Worker-Pods) + 10 darüber liegt (Chart-Regel in `chart-rules-scaling.sh`). Bei
  einer externen Datenbank kennt das Chart die Grenze nicht. Kein
  PgBouncer im Chart (`HERD_DB_PGBOUNCER` aus 12.4 entsteht erst mit einem Leser).
- **Collab-Prozess (Live-Bearbeitung, seit M9b mehrere Instanzen):** `collab.replicas`
  (Standard 1 mit `strategy: Recreate`; ab 2 `RollingUpdate` mit `maxUnavailable: 0`
  und ein PodDisruptionBudget). Ein Live-Dokument liegt im Speicher genau einer
  Instanz: Jede Instanz meldet sich alle 5 s bei der API (`HERD_COLLAB_ADVERTISE_URL`,
  im Chart die Pod-IP), die API bindet jede Seite in PostgreSQL an eine lebende Instanz
  (die mit den wenigsten Seiten; `collab_page_owner`, mit Epoche) und leitet jede
  Verbindung der Seite dorthin; ohne Redis/Valkey (Plan M9, Entscheidung 17; Abweichung
  von Spezifikation 12.4). Speichern und Prüfen nennen Instanz und Epoche; eine
  abgelöste Instanz wird mit 409 `collab.not_owner` abgewiesen und verwirft ihr Dokument
  (Close-Code 4409). Beim Beenden (SIGTERM) nimmt eine Instanz keine neuen Seiten mehr,
  speichert alles, schließt mit 1012 und gibt ihre Seiten frei; die Browser verbinden
  sich selbst neu, zu einer anderen Instanz (gemessen: 1,5 s, nichts verloren, siehe
  [Messung](#gemessen-live-bearbeitung-mit-40-editoren-und-zwei-instanzen-m9b)). Stürzt
  eine Instanz ab, gehen ihre Seiten nach 15 s ohne Lebenszeichen an andere;
  Ungespeichertes der letzten Sekunden (höchstens 10 s) geht dann verloren, sofern kein
  Browser es wieder einspielt. Der Zustand wird über die API in PostgreSQL gespeichert
  (spätestens 10 s nach einer Änderung und beim Beenden).
- **Mehrere API-Knoten und Live-Zustellung (M3):** Eine Nachricht, die an einem Knoten
  geschrieben wird, kommt an den SSE-Verbindungen jedes Knotens an (`NOTIFY herd_live`,
  jeder API-Prozess lauscht mit einer eigenen Datenbankverbindung außerhalb des Pools);
  Sticky Sessions sind nicht nötig. Geprüft mit zwei echten Prozessen
  (`tests/test_live_two_nodes.py`, `docs/demo/m3.md`) und in der CI mit
  `SMOKE_NODES=1 bash deploy/compose/smoke.sh`. Die Grenze von 5 Verbindungen je
  Anmeldung gilt je API-Prozess. Bei SIGTERM schließt die API ihre Verbindungen zuerst;
  die Browser verbinden sich nach 5 s mit einem anderen Pod und laden nach.
- **Worker (M3, Bahnen seit Review M4 P3):** beliebig viele Replikas (getrennte Zeilen
  per `SKIP LOCKED`, Zustellung mindestens einmal, Wirkung genau einmal, Handler
  idempotent; geprüft mit zwei Verteilern, auch mit scheiternden Nachbarn im Stapel, und
  mit einem Verteiler, der mitten im Handler abgeschossen wird). Je Worker bis zu eine
  Datenbankverbindung je Handler (zurzeit fünf), eine fürs Verteilen, eine für die
  Metriken und eine für LISTEN. **Läufe der Agenten (M6):** Jeder Worker beansprucht
  Läufe per `SKIP LOCKED` mit einer Sperrfrist (`HERD_RUN_LEASE_SECONDS`, alle Drittel
  erneuert), höchstens `HERD_RUN_CONCURRENCY` zugleich, dafür bis zu so vielen
  Datenbankverbindungen mehr plus drei. Stirbt ein Worker, nimmt ein anderer seine Läufe
  nach Ablauf der Sperrfrist auf und setzt sie aus dem Journal fort (gemessen
  27–31 s bei 30 s Sperrfrist). Je Thread höchstens ein offener Lauf, gesichert durch
  eindeutige Teilindizes, nicht durch eine Sperre im Speicher. **Aufgaben (M7):** Jeder
  Worker feuert fällige Termine per `SKIP LOCKED`, je Termin eine Transaktion (Lauf oder
  Vermerk, Protokoll, nächster Termin); ein eindeutiger Index je Aufgabe und Termin sichert
  es zusätzlich. Gemessen: drei Worker, 1.000 zugleich fällige Termine, genau 1.000
  Läufe, keiner doppelt ([Automatisierung (M7)](#automatisierung-m7)). Der tägliche
  Prüfdurchlauf der Wiki-Seiten beansprucht Bereiche ebenso. Kein DBOS, kein
  Leader-Prozess.
- **MCP (M8):** `/mcp` ist zustandslos (keine Sitzungen, keine Streams, je `POST` eine
  Antwort); jeder API-Knoten beantwortet jede Anfrage, Sticky Sessions sind nicht
  nötig. Token, Ratenbegrenzung, OAuth-`state` und PKCE-Prüfwerte liegen in
  PostgreSQL; die Erneuerung eines OAuth-Tokens sperrt die Zeile des Konnektors, sodass
  von zwei Workern nur einer den Anbieter fragt (geprüft mit echten Commits).
- **Erststart:** Das Anlegen der Organisation und der ersten Person ist über eine
  Advisory-Sperre gegen gleichzeitig startende Replikas geschützt.
- **Migrationen:** Im Cluster ein Job (`HERD_ROLE=migrate`); mit externer Datenbank als
  `pre-install,pre-upgrade`-Hook. `/ready` bleibt während eines Upgrades bereit, wenn
  die Datenbank schon neuer ist als der Code (Migrationen nach expand/contract).
- **Ein Prozess je Pod** (zwei Uvicorn-Server in einer Event-Loop). Mehrere Uvicorn-
  Worker würden `PROMETHEUS_MULTIPROC_DIR` brauchen; das Chart nutzt keine.
- **Pod Security „restricted“:** uid 10001, nur lesbares Root-Dateisystem (`/tmp` als
  `emptyDir`), keine Capabilities. SIGTERM über tini, geordnetes Herunterfahren
  (gemessen in M1/Task 11: `docker compose stop app` in 0,7 s).

## Zeitpläne

Ein CronJob im Chart: die Sicherung (M9, `backup.schedule`, Standard 02:30 UTC; in
Compose der Dienst `backup`, [`SICHERUNG.md`](de/SICHERUNG.md)). Die **Fälligkeits-Schleife** jedes Workers (M7) schaut alle 5 s nach
fälligen Terminen der Aufgaben (bis 50 je Durchlauf, ohne Pause weiter, solange es mehr
gibt), geht in jeder Runde bis zu 20 Schritte des täglichen Prüfdurchlaufs der
Wiki-Seiten (ein Bereich je Schritt, höchstens einmal je UTC-Tag) und löscht einmal je
Minute Protokollzeilen der Aufgaben, die niemand mehr braucht (höchstens 1.000 je
Transaktion). Die **Laufschleife** der Agenten (M5, M6) wacht bei jedem Commit mit
Ereignissen auf (über das `NOTIFY` der Outbox), sonst jede Sekunde, und beendet in jeder
Runde wartende Läufe, deren Frist abgelaufen ist; jeder laufende Lauf erneuert seine Sperrfrist alle
`HERD_RUN_LEASE_SECONDS` / 3. Seit M3 läuft der **Worker** als Schleife: Er wacht bei jedem Commit
mit Ereignissen auf (`NOTIFY herd_outbox`), sonst alle 2 s, verteilt neue Ereignisse
auf die Bahnen der Handler (bis 500 je Durchlauf), und jede Bahn arbeitet bis 100
Ereignisse je Stapel ab; einmal je Minute löscht er verteilte Ereignisse, die älter als
7 Tage sind (höchstens 1.000 auf einmal). Jeder API-Prozess mit offenen SSE-Verbindungen
prüft alle 30 s, ob deren Anmeldungen noch gelten, und schickt nach 15 s Ruhe einen
Heartbeat. Der Collab-Prozess
prüft alle 5 s für jedes offene Dokument Generation und Rechte über die API (kein
Zeitplan, nur solange jemand live bearbeitet). Beim Start entfernt die API liegen
gebliebene temporäre Dateien unter `HERD_DATA_DIR/tmp`, die älter als 24 Stunden sind. Abgelaufene und beendete Sitzungen (jeder
Person), die seit mehr als einer Stunde abgelaufen sind, löscht jede Anmeldung mit, höchstens 500 auf einmal. Alte Ratenlimit-Einträge (jedes
Schlüssels) löscht jede Anmeldeprüfung mit, höchstens 500 auf einmal. Seit M9 räumt die
Fälligkeits-Schleife einmal je Minute außerdem alles Abgelaufene nach dem
Aufbewahrungskatalog (`backend/app/core/retention.py`) auf: Sitzungen, OAuth- und
OIDC-Abläufe, Collab-Berechtigungen, Ratenlimit-Einträge, KI-Ratenfenster, Grabsteine
gelöschter Dateien (nach 48 h) und Sicherungsläufe, deren Prozess starb
([`SICHERUNG.md`](de/SICHERUNG.md#aufbewahrung-je-tabelle)).

Seit M10 (Kalender, [`KALENDER.md`](de/KALENDER.md)): Die Fälligkeits-Schleife feuert in
jeder Runde auch fällige Erinnerungen an Termine (bis 50 je Durchgang, ohne Pause
weiter, solange es mehr gibt; gemessen: 1.000 auf einmal mit drei Workern in 18,5 s,
[Kalender (M10)](#kalender-m10)) und löscht höchstens einmal je Stunde
Erinnerungs-Benachrichtigungen 30 Tage nach ihrem Termin; die Aufbewahrung löscht
Grabsteine gelöschter Termine, widerrufene Feeds, Konflikte und vermerkte Löschungen
des Abgleichs nach 30 Tagen. Dazu zwei eigene Schleifen jedes Workers, beide alle 15 s
(ohne Pause weiter, solange alle Plätze belegt waren), über Leases in PostgreSQL
(`SKIP LOCKED`, 10 min): die **Abos** von `.ics`-Adressen (bis 2 zugleich, jedes Abo
alle `HERD_CALENDAR_SUBSCRIPTION_MINUTES`, Standard 60, nach Fehlern 5 min doppelnd)
und der **Abgleich verknüpfter Kalender** (Google, CalDAV; bis 4 Konten zugleich, jedes
alle `HERD_CALENDAR_SYNC_MINUTES`, Standard 5, nach Fehlern 1 min doppelnd bis 1 h).

Seit M11 (E-Mail, [`MAIL.md`](de/MAIL.md#betrieb)): eine dritte eigene Schleife jedes
Workers, der **Eingang der Team-Postfächer** (`worker/mail_poll.py`, alle 15 s, ohne
Pause weiter, solange alle Plätze belegt waren; Leases wie oben): bis 8 Postfächer mit
eingeschaltetem Eingang zugleich, jedes alle `HERD_MAIL_POLL_MINUTES` (Standard 5), je
Abruf höchstens 60 s und 50 Mails, nach Fehlern 5 min doppelnd bis zum längeren von
Abstand und 1 h, nach fünf Fehlern in Folge angehalten; eine Runde wartet auf ihr
langsamstes Postfach (gemessen in [E-Mail (M11)](#e-mail-m11)). In der Wartung ruht
sie. Die Aufbewahrung löscht gesendete und verworfene Entwürfe 30 Tage nach ihrem Ende
und die Sendeversuche (für die Tagesgrenze) nach 2 Tagen. Drive hat keine Schleife.

## Ressourcen

### Messung

- **Maschine:** Sandbox-VM, 4 vCPU Intel Xeon @ 2,10 GHz, 16 GB RAM, Linux 6.18,
  Docker 29.9.2, Compose 5.6.1. Lastgenerator und Container liefen auf derselben
  Maschine und teilten sich die CPUs.
- **Image:** `to-herd-cats-ai:local`, gebaut aus Commit `6fee158` mit einer Variante
  des Dockerfiles, die nur in den drei Build-Stufen (Frontend, Collab, Python) die
  TLS-Zertifizierungsstelle der Sandbox ergänzt; die Laufzeitstufe ist unverändert, bis
  auf die Debian-Updates, die hier nicht eingespielt werden konnten (siehe
  [Image-Größe](#image-größe)).
- **Allgemeine Last** (`deploy/compose/load.sh`, eigenes Compose-Projekt mit
  Wegwerf-Volumes und `HERD_INTERNAL_TOKEN`, also mit laufendem Collab-Prozess): Start,
  30 s Ruhe, 5 Stichproben `docker stats` (**Leerlauf**); Anmeldung, 20 Team-Bereiche
  anlegen, 10 s Aufwärmen mit 2 Clients, 10 s Ruhe, 5 Stichproben (**warm**); dann 60 s
  **Last** mit 20 parallelen Clients (`hey` 0.1.4: 10 melden sich an, 10 listen
  Bereiche), Stichprobe etwa alle 2 s. Das Login-Ratenlimit ist nur in diesem
  Wegwerf-Projekt hochgesetzt, damit jede Anmeldung eine echte argon2-Prüfung ist.
- **Wiki-Endpunkte:** eigenes Compose-Projekt, ein Team-Bereich mit 100
  veröffentlichten Seiten (je rund 2 KB Text aus 15 Wörtern, Baum mit 10 Ästen), je
  Endpunkt `hey` 20 s mit 2 und mit 20 Clients und einer Sitzung.
- **Tickets (M4), ohne Docker:** eine Wegwerf-Datenbank auf dem lokalen PostgreSQL 16,
  daran ein Prozess `HERD_ROLE=all` aus dem Arbeitsstand nach Commit `2d277cb` (der
  Anwendungscode ist seit `6cb34d7` unverändert), Python-Skript mit httpx auf derselben
  Maschine (nicht eingecheckt; Ablauf oben unter [Tickets (M4)](#tickets-m4)). Die
  Abfragezahl zählt ein Ereignis-Listener der Datenbankanbindung (`before_cursor_execute`)
  an der öffentlichen App im selben Python-Prozess wie das Skript, an derselben
  Datenbank, jeder Aufruf einmal nach einem Aufruf zum Aufwärmen. Zum Vergleich der
  Anlagen ein zweiter Lauf mit getrennten Prozessen (`migrate`, `api`, `worker`) auf
  einer zweiten Wegwerf-Datenbank.
- **Sprints und Boards (M4b), ohne Docker:** eine Wegwerf-Datenbank auf dem lokalen
  PostgreSQL, daran `HERD_ROLE=migrate`, dann je ein Prozess `api` und `worker` aus dem
  Stand von Commit `7957f73`; Python-Skript mit httpx auf derselben Maschine (nicht
  eingecheckt; Ablauf oben unter [Sprints und Boards (M4b)](#sprints-und-boards-m4b)).
  Die Outbox zählt das Skript direkt in der Datenbank (Ereignisse ohne
  `dispatched_at` und `failed_at`, alle 0,25 s), die Zeitpunkte der Verteilung stehen in
  `event_outbox.dispatched_at`. Abfragen gezählt wie bei den Tickets (M4).
- **Nachrichten (M3), ohne Docker:** eine Wegwerf-Datenbank auf dem lokalen
  PostgreSQL 16 (auf derselben Maschine, von anderen Prozessen mitbenutzt), daran
  `HERD_ROLE=migrate`, dann Knoten A und B (`HERD_ROLE=api`) und ein Worker
  (`HERD_ROLE=worker`), Code-Stand von Commit `d24ad9b` (der Anwendungscode ist seit
  `7c99087` unverändert), ohne Collab-Prozess. Ein
  Python-Skript (httpx, ein Prozess) legt 40 Personen (Rolle `editor`) in einem
  Team-Bereich mit einem Kanal an, öffnet je Person 5 Verbindungen `/api/stream`
  (gerade Personen an A, ungerade an B), wartet 20 s und schickt dann 60 s lang 20
  Nachrichten je Sekunde von 4 Personen an Knoten A (Lauf 2: an Knoten B). Gemessen:
  Zeit vom Absenden jeder POST-Anfrage bis zum Ereignis `message.created` mit ihrer ID
  in jeder der 200 Verbindungen; CPU (aus `/proc/<pid>/stat`) und RSS (`VmRSS`) der drei
  Prozesse alle 2 s; `herd_outbox_pending` und `herd_outbox_oldest_pending_seconds` am
  Worker. Drei Läufe; Lastmittel der Maschine durch andere Prozesse 8–10 (Lauf 1)
  bzw. 3–4 (Läufe 2 und 3). Das Leerlauf-RSS von `HERD_ROLE=all` (ohne Collab-Prozess)
  ist ein eigener Start, 30 s nach `/ready`.
- **Agenten (M6), ohne Docker:** eine Wegwerf-Datenbank auf dem lokalen PostgreSQL,
  daran `HERD_ROLE=migrate`, dann ein Prozess `api`, ein oder zwei `worker` und der
  Stub-Anbieter als eigener Prozess, alles aus dem Stand von Commit `c1e700a`;
  Python-Skript mit httpx und asyncpg (nicht eingecheckt; Ablauf oben unter
  [Agenten (M6)](#agenten-m6)). RSS aus `/proc/<pid>/status` (`VmRSS`) während der
  Durchläufe, Zeiten des Servers aus `run.created_at`, `started_at` und `finished_at`,
  Größen mit `pg_column_size` und `pg_total_relation_size`.
- **Lasttest 200 Personen (M9), ohne Docker:** eine Wegwerf-Datenbank auf dem lokalen
  PostgreSQL 16 (`max_connections` 100, `shared_buffers` 128 MB, `fsync` an), daran
  `HERD_ROLE=migrate`, dann zwei API-Prozesse (`api`, A und B, mit dem gebauten SPA über
  `HERD_STATIC_DIR`), ein Worker und ein Collab-Prozess (`collab`), Code-Stand
  `709d006`. Das Login-Ratenlimit ist nur in dieser Wegwerf-Installation hochgesetzt.
  Daten über die öffentliche API (`deploy/compose/loadsetup.py`): 200 Personen in 4
  Team-Bereichen zu je 50 (Rolle `editor`), je Bereich 250 veröffentlichte Seiten (rund
  2 KB), ein Kanal und 250 Tickets. Szenario `deploy/compose/loadmix.py`: Jede Person
  meldet sich an Knoten A oder B an (abwechselnd), öffnet dort `/api/stream`; nach 20 s
  Ruhe wiederholt sie 180 s lang ihre Tätigkeit mit einer Pause von 2 s × 0,5…1,5
  (Läufe 1 und 2) bzw. 4 s (Lauf 3). Mischung nach Entscheidung 20 (je Person): Seite
  lesen 40 %, Suchen 10 %, Nachricht schreiben 15 %, Ticket in den nächsten Status
  ziehen 10 %, Board und „meine Tickets“ im Wechsel 15 %, eigene Seite speichern 10 %;
  SSE offen 100 %. Live-Zustellung: vom Absenden einer Nachricht bis `message.created`
  mit ihrer ID in jedem der 50 Streams ihres Bereichs. Ausgewertet mit
  `deploy/compose/loadreport.py` (P95 je Endpunkt gegen sein Ziel, getestet in
  `backend/tests/test_loadgen_report.py`). Alle 2 s `deploy/scripts/measure-processes.sh`:
  CPU und RSS je Prozess aus `/proc`, seine TCP-Verbindungen zur Datenbank, die
  Backends der Datenbank aus `pg_stat_activity` (Zahl, CPU, Pss) und die Auslastung der
  Maschine. Lastgenerator (ein Python-Prozess mit httpx), Datenbank und App teilten sich
  die 4 vCPU; das Lastmittel steht bei jedem Lauf.
- **Live-Bearbeitung:** eigenes Compose-Projekt, eine Seite, 10 Personen (Rolle
  `editor`, je eigene Sitzung). Statt 10 Browsern 10 Yjs-Clients
  (`@hocuspocus/provider` wie im Browser, Node-Skript auf derselben Maschine) über
  `/collab/` am öffentlichen Port, also durch die Weiterleitung der API und mit allen
  Prüfungen. Jede Person tippt alle 500 ms ein Wort (20 Änderungen/s insgesamt), 60 s
  lang; dabei liest eine weitere Sitzung die Seite viermal je Sekunde per REST. Gemessen:
  `docker stats` fortlaufend, die Zeit, bis ein Wort bei jeder der 9 anderen ankommt
  (Zeitstempel beim Senden bis zum Yjs-Update beim Empfänger, ohne Darstellung im
  Browser), Speicherungen, Versionen, Markdown-Speichern mit allen 10 verbunden. Zwei
  Läufe auf je frischer Installation.

### Gemessen: allgemeine Last

| Phase | Container | CPU Ø | CPU max | Speicher Ø | Speicher max |
|---|---|---|---|---|---|
| Leerlauf | app | 0,2 % | 0,2 % | 108 MiB | 108 MiB |
| Leerlauf | db | 3,2 % | 9,8 % | 37 MiB | 38 MiB |
| warm | app | 0,4 % | 0,5 % | 111 MiB | 111 MiB |
| warm | db | 0,9 % | 4,2 % | 44 MiB | 45 MiB |
| Last | app | 309 % | 322 % | 218 MiB | 253 MiB |
| Last | db | 32 % | 41 % | 71 MiB | 76 MiB |

100 % CPU = ein Kern. Der App-Container enthält seit M2 den Collab-Prozess: Im Leerlauf
sind das rund 35 MiB mehr als in M1 (108 statt 73 MiB). Unter Anmeldelast braucht er
mehr Speicher als in M1 gemessen (Spitze 253 statt 156 MiB), weil jetzt zwei
argon2-Prüfungen (je 64 MiB) gleichzeitig laufen.

### Gemessen: Live-Bearbeitung mit 10 Editoren

| Phase | Container | CPU Ø | CPU max | Speicher Ø | Speicher max |
|---|---|---|---|---|---|
| vor dem Verbinden | app | 0,2 % | 0,2 % | 112 MiB | 112 MiB |
| 10 verbunden, Ruhe | app | 1,7 % | 6,8 % | 119 MiB | 120 MiB |
| 10 tippen (60 s) | app | 12,4 % | 39,8 % | 124 MiB | 127 MiB |
| danach | app | 8,1 % | 34,4 % | 126 MiB | 127 MiB |
| 10 tippen (60 s) | db | 1,7 % | 7,4 % | 56 MiB | 57 MiB |

(Lauf 2; Lauf 1: tippen app 16,7 % Ø / 55,8 % max, 121 / 129 MiB; db 2,6 % / 9,6 %.)

- **Verbinden:** 10 Editoren verbunden und synchronisiert in 0,38 s (Lauf 1: 0,48 s);
  `herd_collab_connections` = 10.
- **Ankunft einer Änderung bei den anderen:** 10.827 Messpunkte, P50 5 ms, P90 9 ms,
  P99 12 ms, höchstens 18 ms (Lauf 1: 7 / 11 / 16 / 28 ms). Jede Änderung kam bei allen
  9 anderen an.
- **REST nebenbei:** `GET /api/pages/{id}` P50 14 ms, P90 18 ms (Lauf 1: 19 / 23 ms).
- **Gespeichert:** 1.203 Wörter in 60 s; 1,6 s nach dem letzten Wort stand jedes davon
  im Markdown der Seite, alle 10 Dokumente waren gleich. 8 Speicherungen
  (`herd_collab_saves_total{result="saved"}`), daraus 2 Versionen mit Quelle `collab`
  (Versionen derselben Sitzung werden über 60 s zusammengefasst). In Lauf 1 enthielten
  die Wörter eckige Klammern, die der Markdown-Serializer maskiert (`\[`); die Prüfung
  „jedes Wort im Markdown“ schlug deshalb fehl, obwohl nichts fehlte (die Dokumente waren
  gleich, die Länge passte; die Maskierung ist mit einem Einzeltest bestätigt). Lauf 2
  nutzt Wörter ohne Sonderzeichen.
- **Speichern im Markdown-Modus** bei 10 offenen Verbindungen: alle 10 bekamen 4409
  nach 4,4 s (Lauf 1: 0,3 s); der gespeicherte Stand blieb danach unverändert.
- **Prozesse im App-Container** beim Tippen (`VmRSS`): API (Python) 103 MiB,
  Collab-Prozess (Node) 92 MiB. Die Summe liegt über dem Wert von `docker stats`, weil
  RSS gemeinsam genutzte Seiten (Bibliotheken) je Prozess zählt, die cgroup sie einmal.
  Im Cluster läuft der Collab-Prozess als eigener Pod; ihn allein hat hier niemand
  gemessen, sein RSS ist der beste Anhaltspunkt.

### Gemessen: Live-Bearbeitung mit 40 Editoren und zwei Instanzen (M9b)

Ohne Docker auf der Maschine der übrigen Messungen (4 vCPU, Lastmittel vorher 0,2–0,6):
ein API-Prozess (`HERD_ROLE=api`), ein Worker, zwei Collab-Prozesse (`HERD_ROLE=collab`,
je mit eigener `HERD_COLLAB_ADVERTISE_URL`) und das lokale PostgreSQL 16, Code-Stand
`a5b7727` (Branch `m9b-task15`). Daten mit `deploy/compose/loadsetup.py --people 40
--teams 1 --pages 8 --tickets 0`; Last mit `collab/scripts/live-load.mjs`: 40 Personen
mit eigener Sitzung, je 5 auf einer der 8 Seiten, verbunden wie der Browser
(`@hocuspocus/provider` über die Weiterleitung `/collab/` der API); jede tippt alle
500 ms ein Wort, 60 s lang. Gemessen wird die Zeit vom Tippen bis zur Ankunft bei jeder
anderen Person derselben Seite. CPU und Speicher mit `deploy/scripts/measure-processes.sh`
(100 % = ein Kern).

| Lauf | Wörter (Ankünfte) | Zustellung P50 / P90 / P99 / max | verloren | gespeichert nach dem Tippen | Dokumente gleich |
|---|---|---|---|---|---|
| 1: beide Instanzen laufen | 4.760 (19.040) | 24 / 38 / 54 / 63 ms | 0 | 2,0 s | ja |
| 2: eine Instanz nach 31 s beendet (SIGTERM) | 4.760 (19.040) | 25 / 43 / 464 / 1.497 ms | 0 | 0,1 s | ja |

- **Verteilung:** Die 8 Seiten lagen je zur Hälfte auf den zwei Instanzen (4 und 4,
  Epoche 1), alle 5 Personen einer Seite auf derselben Instanz. Verbunden und
  synchronisiert waren alle 40 nach 1,2–1,4 s.
- **Beenden einer Instanz (Lauf 2):** Die 20 Personen ihrer 4 Seiten bekamen Close-Code
  1012 und waren nach 1,47 s (P50; höchstens 1,49 s) über die Weiterleitung bei der
  anderen Instanz wieder verbunden; die 4 Seiten trugen danach Epoche 2, alle 8 lagen
  auf der verbliebenen Instanz. Was in der Lücke getippt wurde, kam nach dem
  Wiederverbinden an (daher P99 464 ms und max 1,5 s); kein Wort ging verloren, und jedes
  stand danach im Markdown der Seite. Die Lücke ist im Wesentlichen die Wartezeit des
  Providers vor dem nächsten Versuch.
- **Prozesse** (Ø / max CPU, RSS max):

| Phase | API | Worker | Collab A | Collab B | Datenbank | Lastgenerator |
|---|---|---|---|---|---|---|
| Leerlauf | 0,3 / 0,5 %, 215 MiB | 2,6 / 3,4 %, 202 MiB | 0,3 / 1,2 %, 126 MiB | 0,3 / 1,2 %, 107 MiB | 0,5 / 0,7 %, 81 MiB (Pss), 11 Verb. | – |
| Lauf 1 | 9,7 / 19 %, 232 MiB | 2,9 / 8,1 %, 203 MiB | 3,6 / 8,7 %, 150 MiB | 3,4 / 8,5 %, 149 MiB | 1,5 / 2,6 %, 92 MiB, 12 Verb. | 11 / 15 %, 124 MiB |
| Lauf 2 | 10,7 / 25 %, 237 MiB | 2,6 / 3,3 %, 203 MiB | beendet | 4,8 / 13 %, 189 MiB | 1,7 / 3,1 %, 86 MiB, 12 Verb. | 14 / 23 %, 135 MiB |

- **Ergebnis:** Zwei Instanzen teilen sich die Seiten gleichmäßig; die Zustellung bleibt
  bei 79 Änderungen/s weit unter dem Ziel (2 s), und die meiste CPU kostet die
  Weiterleitung in der API (rund 0,1 Kerne), nicht der Collab-Prozess (unter 0,04 Kernen
  je Instanz). Absturz einer Instanz ohne Last (Demo `docs/demo/m9.md`, Abschluss M9b,
  19.11.2026): SIGKILL 3,9 s nach dem letzten Herzschlag, die Seite war 11,7 s später
  an die andere Instanz gebunden (15,6 s nach dem Herzschlag; Grenze 15 s plus die
  Wartezeit des Browsers bis zum nächsten Versuch), der Tab nach 11,7 s synchron, nichts
  Gespeichertes verloren; ein Probelauf brauchte 17,7 s. Nach einem Absturz dauert der
  Umzug also je nach Zeitpunkt rund 10 bis 18 s. In derselben Demo nach SIGTERM: Prozess
  nach 76 ms fertig, Seite nach 1,1 s neu gebunden. Nicht gemessen: Absturz unter Last,
  Pods im Cluster.

### Gemessen: Nachrichten (M3, ohne Docker)

Lauf 3 (Schreiben an Knoten A, Lastmittel der Maschine 3):

| Phase | Prozess | CPU Ø | CPU max | RSS Ø | RSS max |
|---|---|---|---|---|---|
| Leerlauf | API A / API B | 0,1 % / 0,4 % | 0,5 % | 109 / 107 MiB | 109 / 107 MiB |
| Leerlauf | Worker | 0,6 % | 1,0 % | 104 MiB | 104 MiB |
| 200 Verbindungen offen, Ruhe (20 s) | API A / API B | 1,6 % / 2,1 % | 14 % / 20 % | 122 / 122 MiB | 122 / 122 MiB |
| 20 Nachrichten/s an 200 Verbindungen (60 s) | API A (schreibt und liefert 100 Verbindungen) | 45 % | 50 % | 123 MiB | 124 MiB |
| 20 Nachrichten/s | API B (liefert 100 Verbindungen) | 16 % | 18 % | 122 MiB | 122 MiB |
| 20 Nachrichten/s | Worker | 20 % | 24 % | 106 MiB | 107 MiB |
| danach (15 s) | API A / API B / Worker | 0,8 / 0,4 / 0,6 % | 4,5 % | 124 / 122 / 107 MiB | |

100 % CPU = ein Kern. Lauf 2 (Schreiben an Knoten B) spiegelbildlich: schreibender
Knoten 44 % Ø, nur liefernder 15 %, Worker 20 %, RSS gleich. Lauf 1 unter fremder Last:
API A 42 % Ø / 76 % max, 130 / 132 MiB; B 14 %; Worker 16 %.

- **Leerlauf je Rolle** (RSS 30 s nach `/ready`, ohne Verbindungen): API 107–109 MiB,
  Worker 104 MiB, `HERD_ROLE=all` (API und Worker in einem Prozess, ohne
  Collab-Prozess) 107 MiB. Ein eigener Worker-Prozess kostet also gut 100 MiB, im
  Prozess der API fast nichts.
- **Je offene SSE-Verbindung** rund 0,14 MiB im API-Prozess (100 Verbindungen: +14 MiB).
- **Datenbank:** nicht getrennt gemessen (die PostgreSQL-Instanz teilten sich andere
  Prozesse). Seit der Überarbeitung je Stapel angekommener Ereignisse (bis 200)
  höchstens zwei Abfragen je API-Prozess mit passenden Verbindungen (Lauf oben: eine
  Abfrage je Ereignis), dazu die Arbeit des Workers (Zustellnachweis je Handler) und
  alle 10 s je Worker das Zählen der offenen und aufgegebenen Ereignisse.

### Gemessen: Speicherprüfung und Größenmessung der Live-Bearbeitung

Im Prozess (Node 22, 4 Kerne, ohne Image; Fix-Welle 2 der Prüfung M2), die Wiki-Seite
`collab/test/corpus/it-handbuch.md` so oft hintereinander, bis die Größe erreicht ist:

| Seite (Zeichen Markdown) | Speicherprüfung je Speicherung (Median / max) |
|---|---|
| 980 | 14 ms / 17 ms |
| 20.620 | 142 ms / 154 ms |
| 150.244 | 1.110 ms / 1.310 ms |

- Die Speicherprüfung (Markdown schreiben, mit dem Parser der Seitenansicht wieder
  lesen, vergleichen, Prüfung wie beim Öffnen) läuft bei jeder Live-Speicherung, also
  höchstens alle 2 s je Seite, auf der Event-Loop des Collab-Prozesses; solange sie
  läuft, wartet jede andere Nachricht. Vor einer Optimierung in derselben Welle waren es
  43 ms / 371 ms / 3,2 s.
- Die genaue Größenmessung nahe der Grenze (Kopie des Dokuments und Markdown) kostet
  bei 150.000 Zeichen etwa 130 ms (Kopie) plus 90–120 ms (Markdown), höchstens einmal je
  Sekunde und Seite, und nur, wenn die Seite höchstens ein paar hundert Zeichen unter
  der Grenze liegt.
- Die Messung mit 10 Editoren oben stammt von vor Fix-Welle 2 (Image, `docker stats`);
  sie ist mit der Speicherprüfung nicht wiederholt (`docker build` geht in dieser
  Sandbox nicht).

### Gemessen: Lasttest mit 200 Personen (M9)

Je Lauf 200 Personen mit offenem Stream; Antwortzeiten am Client in ms (P50 / P95 /
P99), Ziele nach Entscheidung 20: Lesen P95 ≤ 300 ms, Schreiben ≤ 500 ms, Live-Zustellung
≤ 2 s, keine 5xx.

| Endpunkt | Ziel P95 | Lauf 1: Pause 2 s | Lauf 2: Pause 2 s | Lauf 3: Pause 4 s |
|---|---|---|---|---|
| Seite lesen `GET /api/pages/{id}` | 300 | 26 / **228** / 430 | 31 / **307** / 545 | 13 / **34** / 123 |
| Suchen `GET /api/search` | 300 | 66 / **277** / 507 | 76 / **361** / 553 | 51 / **80** / 256 |
| Board `GET /api/spaces/{id}/board` | 300 | 43 / **292** / 493 | 53 / **401** / 586 | 25 / **51** / 352 |
| Meine Tickets `GET /api/tickets?assignee=me` | 300 | 29 / **192** / 407 | 34 / **285** / 451 | 16 / **32** / 216 |
| Nachricht schreiben `POST …/messages` | 500 | 43 / **300** / 585 | 54 / **441** / 704 | 24 / **62** / 307 |
| Ticket ziehen `PATCH /api/tickets/{n}` | 500 | 38 / **282** / 483 | 45 / **392** / 597 | 21 / **53** / 226 |
| Seite speichern `PATCH /api/pages/{id}` | 500 | 38 / **301** / 512 | 47 / **381** / 615 | 21 / **55** / 356 |
| Live-Zustellung an 50 Streams | 2.000 | 98 / **456** / 749 | 122 / **643** / 964 | 62 / **144** / 415 |
| Anfragen/s (alle Endpunkte) | | 95 | 94 | 48 |
| Zustellungen (verloren) | | 129.150 (0) | 127.050 (0) | 66.600 (0) |
| Fehler (5xx, Abbrüche) | 0 | 0 | 0 | 0 |
| Ergebnis | | alle Ziele erreicht | Lesen verfehlt (307, 361, 401) | alle Ziele erreicht |
| Lastmittel vor / während | | 0,5 / 3,1 | 1,7 / 3,0 | 1,6 / 1,7 |

**Ergebnis:** Bei 95 Anfragen/s auf zwei API-Prozessen (jede Person alle 2 s eine
Aktion, weit mehr als im Alltag) liegen die Ziele an der Grenze: Lauf 1 erreichte alle,
Lauf 2 verfehlte drei Leseziele um 7 bis 101 ms; Schreiben, Live-Zustellung und
Fehlerfreiheit hielten in beiden. Bei 48 Anfragen/s (Pause 4 s) liegt jedes P95 unter
100 ms. **Engpass:** die CPU der Maschine, nicht ein einzelner Prozess. Die 4 vCPU
trugen alles zugleich (zwei API-Prozesse je 0,6 Kerne, Datenbank 0,5, Worker 0,3,
Lastgenerator 0,16, Messung) und waren zu 65–95 % belegt; jeder API-Prozess blieb unter
0,9 Kernen. Dazu war der Pool jedes API-Prozesses in Spitzen ausgeschöpft (16
Verbindungen), Anfragen warteten dann auf eine Verbindung. **Folgeaufgabe:** der
Lasttest im Cluster (Pods mit eigenen Kernen, Ingress, Autoscaler; `load.sh` mit
`docker stats` bzw. `loadmix.py` gegen den Ingress). Erst wenn dort das Lese-P95 bei
95 Anfragen/s auf zwei Pods über 300 ms bleibt: die Poolgröße als Einstellung und ein
Profil der Leseendpunkte. Bis dahin hält der Autoscaler mit dem gemessenen Request
(siehe [Empfehlung](#empfehlung-request-und-limit)) die Last je Pod im Bereich von
Lauf 3.

Prozesse (Lauf 1; 100 % CPU = ein Kern; Datenbank: alle Backends der Datenbank, Pss
statt RSS, die Verbindungen aus `pg_stat_activity`):

| Phase | Prozess | CPU Ø | CPU max | RSS Ø | RSS max | DB-Verbindungen Ø / max |
|---|---|---|---|---|---|---|
| Leerlauf (nach dem Start) | API A / API B | 0,2 % / 0,2 % | 0,5 % | 203 / 198 MiB | 203 / 198 MiB | 2 / 2 |
| Leerlauf | Worker | 2,4 % | 3,7 % | 200 MiB | 201 MiB | 6 / 6 |
| Leerlauf | Collab | 0,1 % | 0,5 % | 98 MiB | 98 MiB | 0 |
| Leerlauf | Datenbank | 0,6 % | 2,0 % | 51 MiB | 53 MiB | 10 / 10 |
| warm (200 angemeldet, 200 Streams, Ruhe) | API A / API B | 0,2 % / 0,3 % | 0,9 % | 221 / 218 MiB | 221 / 218 MiB | 6 / 6 |
| warm | Worker | 1,9 % | 3,0 % | 201 MiB | 201 MiB | 6 / 6 |
| warm | Datenbank | 0,5 % | 1,5 % | 87 MiB | 87 MiB | 18 / 18 |
| Last (180 s) | API A | 61 % | 75 % | 240 MiB | 242 MiB | 6,7 / 16 |
| Last | API B | 61 % | 74 % | 238 MiB | 242 MiB | 6,9 / 16 |
| Last | Worker | 32 % | 45 % | 209 MiB | 213 MiB | 6 / 6 |
| Last | Collab | 0 % | 0 % | 98 MiB | 98 MiB | 0 |
| Last | Datenbank | 51 % | 68 % | 165 MiB | 222 MiB | 20 / 32 |
| Last | Lastgenerator | 16 % | 19 % | 332 MiB | 336 MiB | – |

- **Lauf 2** (Pause 2 s): API 61 % Ø, 77 % / 86 % max, RSS 245 MiB; Worker 31 % Ø,
  39 % max; Datenbank 48 % Ø, 67 % max, bis 33 Verbindungen. **Lauf 3** (Pause 4 s):
  API je 33 % Ø, 52–54 % max, RSS 249 MiB, höchstens 7 Verbindungen je Prozess; Worker
  18 % Ø, 25 % max, 217 MiB; Datenbank 32 % Ø, 54 % max, 184 MiB, 18–19 Verbindungen.
- **Höchster Speicher** (`VmHWM`): API 340–377 MiB, erreicht beim Anmelden der 200
  Personen vor dem Lauf (zwei argon2-Prüfungen zugleich, je 64 MiB) und nach dem Lauf
  nicht wieder freigegeben (RSS im nächsten Leerlauf 242–249 MiB); Worker 213–217 MiB;
  Collab 131 MiB (beim Start).
- **Leerlauf je Rolle** ist seit M3 um rund 90 MiB gewachsen (API 107 → 198–203 MiB,
  Worker 104 → 200 MiB): Seither laden die Prozesse die Module von KI, Agenten, MCP,
  OIDC und Sicherung.
- Der Collab-Prozess war im Szenario unbeteiligt (keine Live-Bearbeitung; Messung mit
  10 Editoren siehe oben).

### Gemessen: Sicherung und Wiederherstellung (M9)

Wegwerf-Datenbank mit 10.000 Seiten (über die API angelegt, Datenbank 67 MB) und 64
Anhängen zu 16 MiB (zufällige Bytes, nicht komprimierbar; zusammen 1.073.736.320 Bytes =
1 GiB) auf dem lokalen Datenträger, ohne laufende App, mit `python -m app.ops` aus dem
Code-Stand `709d006`; Lastmittel 0,7–0,9. Spitze RSS: der größte Prozess (Python oder
`pg_dump`/`pg_restore`).

| Schritt | Dauer | Spitze RSS |
|---|---|---|
| `backup create` | 10,1–11,3 s (vier Läufe; der erste nach einem Neustart der VM 33,1 s) | 119 MiB |
| `backup verify` | 2,8–2,9 s | 100 MiB |
| `restore check` (leere Datenbank, leere Ablage) | 2,8 s | 108 MiB |
| `restore apply` (69 Tabellen, 64 Dateien) | 8,4–8,7 s (einmal nach dem Leeren des Seitencaches der VM) | 121 MiB |

- **Archivgröße:** 1.081.149.440 Bytes (1,007 GiB): die Anhänge unverändert (das Archiv
  komprimiert nicht) plus 7,4 MB für Datenbank-Dump und Manifest; das Manifest daneben
  18 KB. Der Dump ist hier 11 % der Datenbankgröße (Indizes werden nicht gesichert,
  Seitentext komprimiert gut).
- Die Dauer hängt am Lesen der Anhänge: Der erste Lauf nach dem Neustart las von einem
  kalten Datenträger (rund 32 MB/s), die übrigen aus dem Cache des Hosts. Auf
  Netzspeicher ist mit der Lesegeschwindigkeit des Volumes zu rechnen.

### Gemessen: Sicherung und Wiederherstellung mit S3 (M9b)

Ohne Docker, Code-Stand `c5d287b` (Branch `m9b-task17`), 19.11.2026: eine
Wegwerf-Datenbank A mit einer Seite und 32 Anhängen zu 16 MiB (je eine ZIP-Datei mit
zufälligen, nicht komprimierbaren Bytes; zusammen 536.874.688 Bytes = 512 MiB), über die
API einer App in Rolle `all` hochgeladen, die vor dem Messen beendet wurde. S3 ist ein
SeaweedFS 4.53 (aus den Quellen gebaut, `weed server -s3`) **auf derselben Maschine**
über Loopback, also ohne Netz dazwischen. Gemessen mit `python -m app.ops` ohne
laufende App, je Schritt ein Lauf; Spitze RSS des größten Prozesses (Python oder
`pg_dump`/`pg_restore`). Die Maschine war von anderen Läufen belegt (Lastmittel 3,3–3,7
bei 4 vCPU), die Zeiten sind also eher zu hoch.

| Schritt | Dauer | Spitze RSS | Ausgabe |
|---|---|---|---|
| `backup create` (lokal) | 5,9 s | 115 MiB | Archiv |
| `backup verify` (lokales Archiv) | 2,0 s | 101 MiB | `ok` |
| `storage copy --to s3` | 6,7 s | 108 MiB | `copied 32, present 0, gone 0, 536874688 bytes` |
| `storage copy --to s3` (zweites Mal) | 1,0 s | 103 MiB | `copied 0, present 32, gone 0, 0 bytes` |
| `storage check` (S3) | 1,1 s | 103 MiB | `ok s3` |
| `backup create` (aus S3) | 6,6 s | 117 MiB | Archiv |
| `backup verify` (S3-Archiv) | 2,0 s | 101 MiB | `ok` |
| `restore check` (leere Datenbank B, leeres S3-Präfix) | 2,2 s | 110 MiB | `ok` |
| `restore apply` (nach S3, 77 Tabellen, 32 Dateien) | 6,9 s | 116 MiB | `restored …` |
| `restore apply` (lokal in leeres C, 77 Tabellen, 32 Dateien) | 4,5 s | 112 MiB | `restored …` |

- **Archivgröße:** beide Archive 537.251.840 Bytes: Das Archiv aus S3 ist so groß wie das
  lokale; der Speicher ändert am Format nichts.
- **Durchsatz:** Kopieren nach S3 rund 80 MB/s, Sichern aus S3 rund 81 MB/s,
  Einspielen nach S3 rund 78 MB/s, lokal rund 120 MB/s. Der Speicher bleibt flach
  (unter 120 MiB): Dateien gehen als Strom durch, nicht als Ganzes in den Speicher.
- Die Kopie ist idempotent: Der zweite Lauf vergleicht nur die Listen beider Seiten
  (Schlüssel und Größe; die Schlüssel folgen dem Inhalt) und schreibt nichts.
- Messskript: nicht eingecheckt (Wegwerf-Datenbanken, eigene Ports); es startet
  SeaweedFS, lädt über die API hoch und misst je Schritt einen eigenen Kindprozess.

### Gemessen: Schreibgrenze durch NOTIFY (M9)

Ein Python-Skript (asyncpg, nicht eingecheckt) an einer eigenen Datenbank desselben
PostgreSQL 16: N Verbindungen schreiben je 10 s in einer Schleife eine Transaktion aus
einem `INSERT` (100 Bytes) und, im zweiten Fall, einem `pg_notify` mit eigener Nutzlast
(rund 180 Bytes, wie ein Live-Ereignis), während eine Verbindung lauscht (sie bekam
jedes). Lastmittel vorher 0,7.

| Verbindungen | Commits/s ohne NOTIFY | Commits/s mit NOTIFY |
|---|---|---|
| 1 | 2.487 | 1.749 |
| 4 | 5.865 | 4.138 |
| 16 | 8.487 | 4.686 |
| 32 | 7.724 | 4.487 |

PostgreSQL reiht die Commits mit `NOTIFY` hintereinander (eine Sperre auf die
Benachrichtigungswarteschlange beim Commit); ab etwa vier Verbindungen bleibt es hier bei
4.100–4.700 je Sekunde. In der App schickt jede schreibende Transaktion mit Ereignissen
ein `NOTIFY herd_outbox` (in einer Transaktion zusammengefasst); der Worker schickt je
Live-Ereignis ein `NOTIFY herd_live`, committet aber einen Stapel einer Bahn (bis 100
Ereignisse) auf einmal. Jede schreibende Aktion kostet also einen solchen Commit an der
API und einen Anteil an einem Stapel des Workers: **Schreibgrenze** auf dieser
Datenbank rund 2.000 bis 4.000 schreibende Aktionen je Sekunde. Der Lasttest schrieb
33 je Sekunde (Seiten, Nachrichten, Tickets), mehr als 60-mal weniger; vorher ist die
CPU der API-Prozesse die Grenze.

### Kalender (M10), Entfaltung

Tor für M10 Tasks 4 bis 9 (Plan M10, Task 3c, Entscheidung 6: Serien werden beim Lesen
entfaltet, keine Vorkommen-Tabelle). Gemessen am 19.11.2026 mit
`backend/scripts/measure_calendar.py window` als Prozess gegen eine eigene Datenbank
(PostgreSQL 16.15, Python 3.13), ausgewertet mit `measure_calendar_report.py`. Bestand
(direkt geschrieben, jeder Termin durch `event_times.check` wie über die API): 20
Kalender in vier Team-Bereichen mit 500 Serien (gemischte Regeln von werktäglich bis
jährlich, ein Drittel endlos, ein Drittel mit `UNTIL`, ein Drittel mit `COUNT`, Beginn
bis fünf Jahre zurück, einige `EXDATE`s und verschobene Vorkommen) und 5.000
Einzelterminen (ein Jahr um den Stichtag, 8 % ganztägig, 10 % privat, einige vorläufig
oder abgesagt); dazu 20 persönliche Kalender mit derselben Mischung (zusammen noch
einmal 500 und 5.000), 4.001 Geburtstage und 12.000 Jahresserien für die Sonderfälle;
27.030 Zeilen. Die Betrachterin ist Mitglied der vier Team-Bereiche (Zone
Europe/Berlin). Je Fall 10 Aufwärmaufrufe, dann 200 Aufrufe (Monatsraster mit allen
Seiten und Sonderfälle: 50), reihum über zehn Fenster um Montag, 23.11.2026.
**Abfragen** zählt der Engine-Zähler (jedes SQL-Statement); **Arbeit** ist die gezählte
Arbeit der Entfaltung (`expansion.Budget`: Zeilen × 40 plus erzeugte Kandidaten der
Regeln). Die Maschine (4 vCPU) teilten andere Arbeiten mit Testläufen; darum je drei
Läufe hintereinander, angegeben ist die Spanne über die drei Läufe.

**Nach den Abhilfen** (Code-Stand `4c4e3c0`): (a) eine spätere Seite lädt und entfaltet
nur ab dem Anfang ihres Cursors, nicht das ganze Fenster neu; (b) Serien mit `COUNT`
springen vor, wo jede Periode gleich viele Vorkommen hat (`recurrence_count.per_block`),
und zählen die übersprungenen; sonst laufen sie weiter ab ihrem Beginn. Lastmittel
vor/nach den Läufen 0,8/1,4, 1,3/4,0 und 4,2/2,9.

| Fall | p50 ms | p95 ms | Abfragen je Aufruf | Zeilen / Kandidaten / Arbeit je Aufruf | Vorkommen |
|---|---|---|---|---|---|
| (1) Woche, `list_window`, eine Seite (100) | 41–46 | **53–58** | 2 | 415 / 755 / 17.371 | – |
| (1) Woche, echte Route `GET /api/calendar/events` | 47–51 | 58–71 | 5 | (wie oben) | – |
| (1) Woche, alle Seiten (3–4 Aufrufe) | 158–174 | **216–259** | 7,8 Ø | 1.541 / 2.305 / 63.941 | 327 Ø, 360 max |
| (2) Monatsraster (42 Tage), eine Seite | 59–61 | 89–141 | 2 | 654 / 2.089 / 28.241 | – |
| (2) Monatsraster, echte Route | 70–71 | 106–243 | 5 | (wie oben) | – |
| (2) Monatsraster, alle Seiten (rund 20 Aufrufe) | 1.075–1.188 | 1.260–1.377 | 39,2 Ø | 10.035 / 23.926 / 425.322 | 1.908 Ø, 1.965 max |
| (3) Verfügbarkeit, 20 Personen, 14 Tage | 31,5–32,8 | **35–40** | 2 | 387 / 781 / 16.261 | 448 |
| (3) Verfügbarkeit, 20 Personen, 62 Tage | 48–51 | 69–72 | 2 | 673 / 2.269 / 29.169 | 1.982 |
| 4.001 ruhende Jahresserien (März), Novemberwoche | 355–371 | 616–654 | 2 | 4.001 / 4.001 / 164.041 | 0 |
| Kalender nahe der Arbeitsgrenze (12.000 Serien) | 1.219–1.352 | 1.323–1.543 | 2 | 12.000 / 12.000 / 492.000 | 0 |

Ein vierter Lauf unter starker fremder Last (Lastmittel 8,3/6,4, nur die drei Ziele):
Woche eine Seite p95 71 ms, ganze Woche p50 181 ms und p95 262 ms, Verfügbarkeit 14
Tage p95 47 ms. Zum Vergleich der Code-Stand vor den Abhilfen (`0f846d1`) direkt davor
gemessen (Lastmittel 2,6/9,5): Woche eine Seite p95 73 ms, ganze Woche p50 222 ms und
p95 317 ms, Monatsraster alle Seiten p50 1.789 ms, Verfügbarkeit 14 Tage p95 76 ms.

**Vor den Abhilfen** (Code-Stand `2717bce`, erste Messung; Lastmittel 6,3/7,2, 7,3/5,3
und 5,3/4,4; „alle Seiten“ mit 50 Aufrufen):

| Fall | p50 ms | p95 ms | Abfragen je Aufruf | Zeilen / Kandidaten / Arbeit je Aufruf | Vorkommen |
|---|---|---|---|---|---|
| (1) Woche, `list_window`, eine Seite (100) | 58–68 | 79–107 | 2 | 415 / 4.837 / 21.453 | – |
| (1) Woche, echte Route | 63–73 | 78–101 | 5 | (wie oben) | – |
| (1) Woche, alle Seiten (3–4 Aufrufe) | 217–271 | 259–505 | 7,8 Ø | 1.621 / 18.833 / 83.673 | 327 Ø, 360 max |
| (2) Monatsraster (42 Tage), eine Seite | 72–82 | 104–144 | 2 | 654 / 6.142 / 32.294 | – |
| (2) Monatsraster, echte Route | 83–92 | 111–314 | 5 | (wie oben) | – |
| (2) Monatsraster, alle Seiten (rund 20 Aufrufe) | 1.717–1.940 | 1.998–2.316 | 39,2 Ø | 12.824 / 120.350 / 633.290 | 1.908 Ø, 1.965 max |
| (3) Verfügbarkeit, 20 Personen, 14 Tage | 47–57 | 62–79 | 2 | 387 / 5.644 / 21.124 | 448 |
| (3) Verfügbarkeit, 20 Personen, 62 Tage | 63–77 | 83–106 | 2 | 673 / 7.132 / 34.032 | 1.982 |
| 4.001 ruhende Jahresserien (März), Novemberwoche | 373–458 | 673–837 | 2 | 4.001 / 4.001 / 164.041 | 0 |
| Kalender nahe der Arbeitsgrenze (12.000 Serien) | 1.311–1.575 | 1.481–1.748 | 2 | 12.000 / 12.000 / 492.000 | 0 |

Kein Aufruf antwortete anders als 200. Einzelne Aufrufe bis rund 450 ms (max) kommen
in jedem Fall mit einer Seite vor, auch bei 32 ms Median; sie gehen auf die fremde Last
zurück.

- **Urteil: Tor erfüllt, auch das Ziel für die ganze Woche.** Wochenansicht p95
  53–58 ms je Aufruf, Verfügbarkeit über 14 Tage p95 35–40 ms (Tor: je unter 300 ms);
  die ganze Woche mit allen Seiten p95 216–259 ms (Ziel unter 300 ms; unter starker Last
  262 ms), in jedem Lauf. Schon vor den Abhilfen hielt das Tor je Aufruf (p95 79–107 und
  62–79 ms); die ganze Woche lag damals bei p95 259–505 ms.
- **Wirkung der Abhilfen:** (b) senkt die Kandidaten einer Wochenseite von 4.837 auf
  755 (−84 %) und der Verfügbarkeit über 14 Tage von 5.644 auf 781; (a) dazu die der
  ganzen Woche auf 2.305 statt rund 3.000 (vier Seiten zu je 755) und ihre Zeilen von
  1.621 auf 1.541. Die Arbeit der ganzen Woche sinkt von 83.673 auf 63.941 (−24 %), die
  des Monatsrasters mit allen Seiten von 633.290 auf 425.322; dessen Zeit von rund 1,9 s
  auf rund 1,1 s. **Das ist der günstigste Fall für (b):** Jede Regel der Mischung
  (`measure_calendar_events.RULES`) ist eine, mit der eine Serie mit `COUNT` vorspringt;
  Regeln mit schwankender Zahl je Periode (etwa monatlich am 31.) enthält der Bestand
  nicht. Sie laufen ab ihrem Beginn und kosten je Aufruf ihre Kandidaten seit dem Beginn
  (monatlich am 31. über fünf Jahre rund 60, eine Zeile kostet 40); im Alltag sind sie
  selten und dünn. Für die Messung in Task 23 ist eine solche Art in der Mischung
  vorgemerkt.
- **Wofür die Zeit jetzt geht:** vor allem die Zeilen. Jede noch laufende Serie wird auf
  jeder Seite geladen und angesetzt (vor den Abhilfen gemessen: Laden der rund 400
  Zeilen samt Ausnahmen 24 ms, Entfalten 38 ms, rund 95 µs je Zeile), denn (a) spart nur
  Zeilen, die vor dem Cursor enden. Die Regel wird schon gecacht geparst (`parse_rule`,
  `lru_cache`). Serien mit `COUNT`, deren Zahl je Periode schwankt (der 31., jeder
  Montag eines Monats, der 20. Montag eines Jahres, `BYSETPOS` in Wochen, ein Tag, den
  nicht jeder Monat hat), laufen weiter ab ihrem Beginn.
- **Seiten:** höchstens 100 Vorkommen je Seite; eine Woche mit rund 330 Vorkommen
  braucht vier Aufrufe, das Monatsraster mit 20 Kalendern und rund 1.900 Vorkommen
  braucht 20 (zusammen rund 1,1 s). Die erste Seite steht nach unter 60 ms (p95).
- **Grenze von 2.000 Vorkommen:** Das Monatsraster dieses Bestands kommt mit bis zu
  1.965 Vorkommen nahe an die Grenze (darüber 422 `calendar.window_too_dense`); ein
  dichterer Monat mit 20 Kalendern bekäme die Antwort. Die Verfügbarkeit entfaltet je
  Person mit eigenem Budget (62 Tage: rund 100 Vorkommen je Person); mit einem Budget für
  alle 20 Personen läge sie mit 1.998 knapp unter der Grenze.
- **Sonderfälle der Prüfung (R3a-2):** 4.001 endlose Geburtstage im März lesen sich in
  einer Novemberwoche leer, kosten aber jeden Aufruf 0,35–0,37 s (p50; p95 bis 0,65 s),
  weil jede Zeile geladen und angesetzt wird. Ein Kalender mit 12.000 solcher Serien
  (Arbeit 492.000 von 500.000, `expansion.MAX_WORK`) braucht 1,2–1,4 s je Aufruf (p50;
  max 1,7 s): So lange dauert ein Aufruf an der Arbeitsgrenze auf dieser Maschine,
  darüber bricht er mit 422 ab. Beide ändern die Abhilfen nicht (endlose Serien sprangen
  schon, die Kosten sind die der Zeilen).
- **Arbeitsgrenze neu angesetzt (Prüfung M10 Task 4, R4-6):** Seit `502089a` zählt die
  Entfaltung auch den Kandidaten, an dem eine Regel hinter dem Fenster endet (der
  nächste März; vorher erzeugte `dateutil` ihn ungezählt). Jede dieser Serien kostet in
  der Novemberwoche damit 42 statt 41: 12.000 ergäben 504.000 und antworten 422
  `calendar.window_too_dense`, höchstens 11.904 passen. Der Bestand hat darum
  11.500 solcher Serien (`BOUND_SERIES`, Arbeit 483.000; insgesamt 26.530 Zeilen),
  `MAX_WORK` bleibt. Gemessen am 19.11.2026 (`b29d055` mit 11.500, nur dieser Fall, 50
  Aufrufe, Lastmittel 1,0): p50 1.037 ms, p95 1.098 ms, max 1.182 ms, alle 200.
- **Abfragen:** `list_window` stellt zwei Statements (Termine, Ausnahmen), die Route
  fünf (dazu Sitzung, Person und Mitgliedschaften); unabhängig von der Zahl der Kalender
  und Zeilen.

### Gemessen: Umwandlung von Anhängen (M5-Rest)

`backend/scripts/measure_conversion.py` (eigene Datenbank, `HERD_MEASURE_DATABASE_URL`,
der Name muss `measure` enthalten). Die Ziele standen vor dem ersten Lauf in der Datei
(`TARGETS`, die des Plans): 200 Dateien zu je 200 KiB (je ein Viertel Text, Markdown,
CSV, HTML) in höchstens 120 s auf einem Worker umgewandelt, der Speicher (RSS) des
Workers wächst dabei um höchstens 50 MiB über seinen Leerlauf, ein Kindprozess höchstens
300 MiB, keine Datei fehlgeschlagen. Die Dateien liegen wie hochgeladen in der Ablage
(`AttachmentService.add`, ohne Virenscan), ihre Umwandlungen werden zugleich fällig und
der Kanal der Outbox wird benachrichtigt wie beim Upload; gemessen bis zum letzten
`converted_at`. Die Spitze eines Kindes wird für jede Art einmal eigens gemessen
(`RUSAGE_CHILDREN` in einem Prozess, dessen einziges Kind es ist), weil die Abtastung
alle 0,25 s ein kurzes Kind verpasst.

Gemessen am 18.12.2026 (`071b3d2`, 4 vCPU geteilt, PostgreSQL 16.15, Lastmittel
0,6–0,8, zwei Läufe): **alle Ziele erreicht.**

| Wert | Ziel | Lauf 1 | Lauf 2 |
| --- | --- | --- | --- |
| 200 Dateien umgewandelt | ≤ 120 s | 25,5 s | 26,2 s |
| fertig / fehlgeschlagen | 200 / 0 | 200 / 0 | 200 / 0 |
| RSS des Workers im Leerlauf | – | 231 MiB | 231 MiB |
| Zuwachs beim Umwandeln | ≤ 50 MiB | 3,1 MiB | 2,0 MiB |
| Spitze eines Kindes (größte Art) | ≤ 300 MiB | 16,3 MiB | 16,3 MiB |
| Verbindungen zur Datenbank (alle Prozesse) | – | 9 | 9 |

Rund 0,13 s je Datei, fast ganz der Start des Kindprozesses (ein Kind zur Zeit,
`AT_ONCE` 1); ein Worker schafft so rund 470 solcher Dateien in der Minute. Die Kinder
aller vier Arten lagen bei 16,0–16,3 MiB (ein Python-Interpreter mit dem Register);
teurere Formen bis 5 MiB (151 MiB) stehen unter „Empfehlung Request und Limit“. Nicht
gemessen: S3 als Ablage (das Lesen einer Datei kostet dort eine Anfrage mehr) und
mehrere Worker zugleich.

### Gemessen: Hybride Suche (M5 Rest)

`backend/scripts/measure_search.py` (eigene Datenbank, `HERD_MEASURE_DATABASE_URL`, der
Name muss `measure` enthalten). Die Ziele standen vor dem ersten Lauf in
`measure_search_report.py`: p95 höchstens 150 ms über der reinen Volltextsuche bei rund
10.000 sichtbaren Stücken, recall@20 mindestens 0,9 für eine Person, die 5 bis 10 % der
Stücke sieht, je mindestens 200 Suchen; dazu muss der Plan oberhalb der Grenze vom
HNSW-Index angeführt sein. Der Bestand ist erfunden: rund 20.000 Stücke, **nur Seiten,
mit künstlichen Vektoren**.

Gemessen am 24.12.2026 (4 vCPU, geteilt mit einem Testlauf, PostgreSQL 16.15, pgvector
0.6.0): **alle Ziele erreicht.**

| Person sieht | Weg | Volltext p50 / p95 | Zusammen p50 / p95 | p95 dazu | recall@20 |
| --- | --- | --- | --- | --- | --- |
| 17.001 Stücke (84,5 %) | HNSW | 22,9 / 30,5 ms | 102,1 / 121,9 ms | 91,4 ms | 1,000 |
| 9.967 Stücke (49,5 %) | exakt | 21,1 / 28,8 ms | 106,2 / 127,2 ms | 98,4 ms | 1,000 |
| 1.679 Stücke (8,3 %) | exakt | 21,4 / 27,5 ms | 75,8 / 88,9 ms | 61,5 ms | 1,000 |

Nur über den Index fände die dritte Person 0,969 und bekäme 40 bis 120 statt 200
Zeilen; darum rechnet die Suche bis 10.000 sichtbare Stücke exakt. PostgreSQL wählte den
Index von sich aus nicht (es schätzt die sichtbaren Zeilen viel zu niedrig); die Suche
schaltet darum für diese eine Anweisung `enable_sort` und `jit` aus. Der erste Lauf davor
verfehlte das Planziel (127,3 ms dazu statt 91,4 ms). Nach dem Modulreview (MC5-4: höchstens
drei Stücke je Quelle) lag p95 zusammen bei 98, 89 und 58 ms, recall@20 weiter bei 1,000.

Das Modell selbst, volle Gewichte gegen 8 Bit, gemessen am 25.12.2026 im Workflow Models
(4 vCPU, 166 Fragen, 901 Stücke, `variants.py` im Commit `de7d88e`):

| | Volle Gewichte (1.2.0) | 8 Bit, je ein Text |
| --- | --- | --- |
| Datei | 1.226 MB | 311 MB |
| Speicher gehalten, nach dem Laden | 1.662 MiB | 780 MiB |
| Spitze beim Laden | 2.037 MiB | 788 MiB |
| Spitze bei zwei langen Fragen zugleich | 1.743 MiB | 860 MiB |
| Spitze beim Indexieren | 2.941 MiB (Stapel von 8) | 997 MiB |
| Frage in Vektor, p50/p95 | 28/34 ms | 11/14 ms |
| 901 Stücke | 565 s (1,6 je s) | 198 s (4,6 je s) |
| Recall@10 | 91,6 % | 89,8 % |
| MRR | 0,702 | 0,687 |
| Schwelle für Personen | 0,26: 4,2 % der Antworten verloren, 12,3 % Rauschen | 0,24: 4,8 % verloren, 19,1 % Rauschen |
| Schwelle für Agenten, 0,30 | 10,8 % verloren, 6,2 % Rauschen | 11,4 % verloren, 4,9 % Rauschen |
| Kosinus zu den vollen Gewichten | – | im schlechtesten Fall 0,933, im Mittel 0,950 (Stücke) |

Die Speicherwerte gelten für den ganzen Messprozess, der ohne Modell 89 MiB belegt. Je ein
Text statt acht auf einmal ist mit 8 Bit sparsamer (997 statt 2.024 MiB) und schneller
(4,6 statt 2,9 Stücke je Sekunde). Recall und MRR gelten für die Suche allein nach
Bedeutung; die App sucht zusätzlich nach Wörtern. Die Schwelle der Personen sank von
0,26 auf 0,24, weil 8 Bit bei 0,26 6,6 % der Antworten verlieren (Ziel höchstens 5 %;
Workflow „Models“ auf `bb93494`).

Mit den vollen Gewichten der Version 1.2.0 (Workflow „Models“, 24.12.2026, Lauf 51495468484 auf `6a00632`,
4 vCPU, sonst frei; `backend/scripts/embedding_eval/query_times.py`; der Lauf davor,
51486575247, lag bei den Zeiten höchstens 9 ms, beim Laden 0,3 s und beim Speicher 6 MiB
daneben):

| Was | Gemessen |
| --- | --- |
| Frage zu Vektor, 166 Fragen einzeln | p50 28 ms, p95 37 ms, höchstens 47 ms (Ziel ≤ 200 ms) |
| dasselbe neben einem laufenden Indexstapel (8 Stücke) | p50 53 ms, p95 74 ms, höchstens 88 ms |
| zwei Anfragen mit je 1.000 Zeichen zugleich | p50 521 ms, p95 607 ms, höchstens 613 ms: länger als die 200 ms, solche Suchen gehen nach Wörtern |
| Modell laden | 2,7 s (aus dem Netz holen: rund 6 s) |
| Speicher des Prozesses (nur das Modell, ohne API) | 81 MiB vorher, 1.651 geladen, 1.656 nach den Fragen; Spitze mit Textstücken bis 2.000 Zeichen und mit zwei langen Anfragen zugleich 2.026 MiB |
| Kosinus zu den Antworten | p5 0,264, p50 0,427, p95 0,603 |
| Kosinus zu Texten einer anderen Frage | p5 0,018, p50 0,151, p95 0,306 |
| Schwelle 0,20 (nicht benutzt) | 2,4 % der Antworten verloren, 32,1 % Rauschen |
| Schwelle 0,26 (Personen) | 4,2 % verloren, 12,3 % Rauschen |
| Schwelle 0,30 (Agenten) | 10,8 % verloren, 6,2 % Rauschen |
| Indexieren: 321 Texte (166 Fragen, 155 Stücke), Stapel 8 | 107,1 s (davor 92,4 s), Spitze 2.828 MiB; mit PyTorch 119,5 s und 3.751 MiB |
| ONNX gegen PyTorch | Kosinus im schlechtesten Fall 1,000000, Anfragen wie Stücke |

Der Durchsatz des Workers mit den vollen Gewichten (1.2.0) ist daraus nur **gerechnet**: mindestens 155 Stücke in 107 s,
also rund 1,4 Stücke je Sekunde (die kurzen Fragen sind mitgezählt, das
Schreiben in die Datenbank nicht). 10.000 Stücke wären damit rund zwei Stunden.

Mit den 8-Bit-Gewichten braucht eine API mit dem Modell gerechnet 770 MiB und ihren
eigenen Bedarf (240 bis 377 MiB): Limit 2 GiB, das Chart lehnt unter 1,5 GiB ab. Ein
eigener Worker bekommt 2 GiB.

**Die Rolle `convert`, gemessen** mit den echten Modellen von Docling und mit Tesseract
(Workflow „Models“, 24.12.2026, drei Läufe auf `5d20705`, `a29a8ee` und `942f5bc`, je
4 vCPU, Container mit 5 GiB, ohne Netz; `backend/scripts/convert_check.py`):

| Was | Gemessen (drei Läufe) |
| --- | --- |
| PDF mit Text und Tabelle (`bericht.pdf`) | 24,8, 22,8 und 37,4 Seiten je Minute |
| gescannte PDF mit Texterkennung (`scan.pdf`) | 18,9, 16,5 und 22,7 Seiten je Minute |
| DOCX, XLSX, PPTX (je eine kleine Datei) | 2,5 bis 3,6 s, fast ganz der Start des Kindprozesses |
| größter Kindprozess | 1.628 bis 1.727 MiB (RSS), 2.661 bis 2.822 MiB Adressraum (Grenze 4.096 MiB) |
| Container insgesamt | höchstens 1,43 GB von 5 GiB |
| Image | 1,76 GB (ohne die Modelle, rund 365 MiB) |
| Trivy auf dem Image | nichts der Stufen HIGH und CRITICAL |

Seit `a29a8ee` stimmt der Text aller acht Beispieldateien, auch der eines Scans mit
Stempel; ein Smoke-Lauf wandelt im ausgelieferten Aufbau eine gescannte PDF um. Die
Beispiele sind klein und erfunden: Bei langen oder dichten Seiten sind die Zeiten länger.
Eine gescannte PDF mit 100 Seiten braucht danach gerechnet 4 bis 6 Minuten und kann damit
über die 300 Sekunden kommen, die eine Datei bekommt (`HERD_CONVERT_DOCLING_SECONDS`).

Nicht gemessen: ein ganzer API- oder Worker-Prozess mit dem Modell und der Aufbau eines
ganzen Index mit ihm, Bestände mit vielen Tickets und Dateien (jede Art mit rund 10.000
sichtbaren Stücken bringt ihre eigene exakte Rechnung mit, die drei zusammen könnten das
Ziel verfehlen), pgvector ab 0.8 mit fortgesetztem Indexlauf und mehrere Suchen zugleich.

### Nicht gemessen (hier nicht möglich oder nicht gemacht)

- Echte Browser als Editoren in dieser Zahl (Last und Darstellung im Browser); die
  Demo (`docs/demo/m2.md`) lief mit zwei echten Chromium-Instanzen, ohne Zeitmessung.
- Betrieb hinter einem echten Ingress-Controller (WebSocket-Upgrade, Leerlauf-Timeouts),
  mehrere API-Replikas, Collab-Instanzen als eigene Pods (ohne Cluster gemessen: zwei
  Instanzen, eine unter Last mit SIGTERM beendet, M9b), Absturz einer Instanz unter
  Last. Kein Kubernetes in der Sandbox.
- Große Seiten unter Live-Last (nahe 200.000
  Zeichen oder 5 MiB Yjs-Zustand), Uploads und Importe unter Last. Die Dauer eines
  großen Imports ist nur ohne Image gemessen (Review M2 R19, im Prozess gegen das lokale
  PostgreSQL, 2.000 Seiten in einem Ordner mit Tags): vorher 80 s, jetzt 11 s
  (6,7 statt 28,6 SQL-Anweisungen je Seite).
- Das Image mit Debian-Updates (siehe unten), Trivy.
- **M3 ohne Image:** Für die Nachrichten gibt es keine Messung mit `docker stats`,
  keine eigene Image-Größe von M3 (keine neuen Abhängigkeiten; Task 11 baute für seine
  Compose-Prüfung eine Variante mit der CA der Sandbox und ohne `apt-get upgrade` und
  nennt 544 MB, M2 hatte 537 MB ebenfalls ohne eingespielte Updates) und
  keinen Lauf von `deploy/compose/load.sh`. `docker build` geht in dieser Sandbox nicht
  unverändert, und das Docker der Sandbox war für diese Messung aus.
- **Tickets (M4):** keine Messung mit `docker stats` und kein Lauf von `load.sh`;
  CPU und Speicher von App und Datenbank während der Ticket-Messung nicht aufgezeichnet;
  echte Browser mit einem Board von 10.000 Tickets (geladen werden je Spalte 50; die
  Darstellung und das Ziehen bei vielen Karten sind nicht gemessen); viele Bereiche oder
  Organisationen mit Tickets zugleich (die Messung hat einen Bereich); 20 Status je
  Bereich; Epics mit sehr vielen Kindern; gleichzeitige Änderungen desselben Tickets unter
  Last (Wettläufe sind nur als Tests mit echten Commits geprüft); die Suche über Seiten,
  Nachrichten und Tickets zusammen bei großen Mengen; ein zweiter Worker unter
  Anlagelast; Ticket-Ereignisse über zwei API-Knoten unter Last (die Demo
  `docs/demo/m4.md` prüft den Weg A → B mit zwei Knoten, ohne Last).
- **Sprints und Boards (M4b):** CPU und Speicher während der Messung; die Daily-Ansicht
  mit 100 Personenzeilen (gemessen sind 21) und in einem echten Browser mit 1,4 MB
  Antwort; ein Abschluss mit mehr als 1.782 verschobenen Tickets und mehrere Abschlüsse
  zugleich; zwei Worker beim Abschluss; „Mein Board“ einer Person mit Tickets in vielen
  Bereichen (gemessen ist ein Bereich); eine Daily-Ansicht, in der nur ein Teil der
  Karten seit dem letzten Arbeitstag geändert ist (hier alle).
- **Lasttest und Sicherung (M9):** im Container und im Cluster (`load.sh` mit `docker
  stats`, Pods mit eigenen Kernen, Ingress, der Autoscaler beim Hoch- und
  Herunterskalieren), mehr als zwei API-Prozesse, eine Datenbank auf eigener Maschine,
  echte Browser (SPA-Dateien, Neuladen), Live-Bearbeitung, Hochladen und Importe im Mix,
  Agenten-Läufe und Aufgaben unter dieser Last, die Dauer der 200 Anmeldungen vor dem
  Lauf (nur ihr Speicher), eine Sicherung während des Lasttests, Sicherung auf
  Netzspeicher, S3 über ein echtes Netz (gemessen: SeaweedFS auf derselben Maschine,
  M9b) oder mit vielen kleinen Dateien (gemessen: 64 bzw. 32 große), Offsite-Kopie
  mit restic, Wiederherstellung einer Datenbank mit Millionen Zeilen, die
  Schreibgrenze mit der App selbst (gemessen: PostgreSQL allein).
- Nachrichten: Speicher und CPU der Datenbank für Nachrichten allein (seit M9 nur im
  ganzen Mix des Lasttests), echte Browser statt eines Skripts als
  Empfänger, mehr als ein Kanal oder viele Organisationen, Direktnachrichten und Threads
  unter Last, die Suche über viele Nachrichten, die Wirkung eines Proxys vor
  `/api/stream`, der Verlust der LISTEN-Verbindung unter Last (`resync`) und ein
  Neustart eines API-Pods mit 100 offenen Verbindungen.
- **M9b:** das Ersetzen einer laufenden Installation mit großem Archiv (vorgeführt mit
  rund 350 KB; die Wartungszeit wächst mit Dump und Dateien, siehe die Zeiten von
  `restore apply` oben) und unter Last; die Kosten der Schutzschichten aus Task 18 unter
  Last (der Lasttest mit 200 Personen lief davor): das Vermerken der letzten Nutzung je
  Anfrage, die Zählzeile der Schreibgrenze je Schreibvorgang, der Virenscan (eigener
  clamd), TLS zur Datenbank; die Anmeldung mit TOTP unter Last; der Docker-Server-Stack auf
  einem echten VPS (in der CI startet `docker-server-smoke.sh` ihn mit Docker); zwei
  Collab-Pods im Cluster.
- **Agenten (M6):** ein echter Anbieter (Netz, Latenz, Token-Zahlen, Kosten); der
  Worker im Image und mit `docker stats`; CPU von Worker, API und Datenbank während der
  Durchläufe; der Speicher der API; große Gesprächsverläufe, Werkzeugergebnisse und
  Gedächtnisseiten (der Stub antwortet kurz); Freigaben unter Last; die Grenzen einer
  Verbindung (`max_concurrency`, `requests_per_minute`) als Bremse; Erwähnungen in
  vielen Threads zugleich; Übergabeketten; mehr als zwei Worker; ein Rollout mit
  SIGTERM während laufender Läufe (gemessen ist nur SIGKILL).
- **Automatisierung (M7):** Termine in Kanälen und Ticket-Threads (gemessen ist die
  Direktnachricht: im Kanal kommt je Termin ein Systemeintrag dazu); Heartbeats und
  Ereignis-Regeln unter Last (die Ruhezeit ist nur als Test mit drei Workern geprüft);
  viele Eigentümerinnen und Agenten (gemessen: eine, einer); ein echter Anbieter; CPU von
  Worker und Datenbank; die Budgetprüfung unter gleichzeitigen Läufen (gemessen im
  Prozess, nacheinander); die Löschung alter Protokollzeilen bei großen Mengen; der
  Prüfdurchlauf mit mehreren Workern unter Last (geprüft als Test).
- **MCP (M8):** `/mcp` mit mehreren API-Prozessen, hinter einem Proxy und mit vielen
  Token zugleich (gemessen: ein Prozess, ein Token); schreibende Werkzeuge über `/mcp`
  unter Last; echte Clients (Claude Code, Codex) gegen die Installation; Aufrufe
  externer MCP-Server und OAuth-Erneuerungen unter Last (nur als Tests gegen Stubs);
  CPU und Speicher der Datenbank; das Image mit dem MCP-SDK (keine Image-Größe von M8:
  `docker build` geht in dieser Sandbox nicht, der Docker-Dienst läuft nicht).
- **Kalender (M10):** der Abgleich mit Google (nur als Tests gegen den Stub) und mit
  einem echten CalDAV-Server unter Last (Radicale nur in der CI, ein Konto);
  Spiegelkopien (Task 16); Abos von `.ics`-Adressen unter Last; mehrere Worker beim
  Abgleich; die Wochenansicht über mehrere API-Prozesse; die Kalenderseite im Browser;
  CPU und Speicher der Datenbank; der Lasttest mit 200 Personen und dem Kalender (nur
  ein Probelauf mit 40). Offen ist die ganze Woche mit allen Seiten (p95 knapp über
  300 ms, [Kalender (M10)](#kalender-m10)); eine Abhilfe ist nicht gebaut. Der Hebel
  wäre, die Serien nicht auf jeder Seite neu zu entfalten: Eine Serie, die schon auf
  Seite 1 angesetzt war, setzt Seite 2 heute wieder vom Fensteranfang an
  (`expansion.effective` je Seite); rund 60 % der Zeit einer Seite ist Entfaltung.
- **E-Mail (M11):** Gmail (nur als Tests gegen den Stub); echte IMAP- und
  SMTP-Server und ihre Latenz (gemessen: der Stub mit fester Verzögerung); das Senden
  unter Last; mehrere API-Prozesse (das Tor gilt je Prozess) und mehrere Worker beim
  Eingang; CPU und Speicher der Datenbank; Agenten, die Mail lesen. Offen sind die
  Ansicht mit 20 Personen zugleich und die hängenden Server
  ([E-Mail (M11)](#e-mail-m11)).
- **Google Drive (M11):** nichts gemessen. Drive speichert keine Inhalte und hat keine
  Schleife; jede Ansicht, Suche und Übernahme fragt Google, begrenzt je Person (60
  Anfragen in 10 Minuten), je Suche (8 Anfragen) und je Datei
  (`HERD_DRIVE_READ_MAX_BYTES`). Echtes Google (Latenz, Quoten) wartet auf den
  OAuth-Client (J1); geprüft ist nur gegen den Stub.

### Empfehlung Request und Limit

Seit M9 aus dem [Lasttest](#gemessen-lasttest-mit-200-personen-m9) (ohne Docker, RSS
statt cgroup-Speicher); das Chart setzt diese Werte als Standard (`values.yaml`, geprüft
in `deploy/helm/scripts/chart-rules-scaling.sh`):

| Container | CPU Request | CPU Limit | Speicher Request | Speicher Limit | Chart-Standard |
|---|---|---|---|---|---|
| api (je Pod, ohne Collab-Prozess) | 500m | keins | 320Mi | 512Mi | gleich (bis M9: 100m / 256Mi) |
| worker (je Replika) | 250m | keins | 320Mi | 512Mi | gleich (bis M5-Rest: 256Mi / 384Mi; bis M9: 50m / 192Mi) |
| collab (je Replika) | 50m | keins | 128Mi | 1Gi | gleich |
| db (mitgeliefert) | 250m | keins | 256Mi | 1Gi | gleich (bis M9: 100m) |
| Sicherungs-Job | 50m | keins | 128Mi | 512Mi | gleich |

- **api CPU:** je Prozess 0,2 % im Leerlauf, 33 % Ø / 54 % max bei 48 Anfragen/s auf
  zwei Prozessen (P95 ≤ 80 ms) und 61 % Ø / 75–86 % max bei 95 Anfragen/s (P95 an der
  Grenze der Ziele). Mit dem Ziel des Autoscalers (70 %) bekommt ein Pod ab 350m Hilfe,
  also zwischen der bequemen und der knappen Messung; ohne Autoscaler reserviert der
  Request, was ein Pod bei der halben Referenzlast braucht. Kein CPU-Limit: Anmeldungen
  (argon2) brauchen kurz mehrere Kerne (M2: 3,2 Kerne bei 20 gleichzeitigen
  Anmeldungen), ein Limit würde nur drosseln.
- **api Speicher:** RSS 198–203 MiB nach dem Start, 238–249 MiB unter Last und danach,
  höchstens 340–377 MiB beim Anmelden von 200 Personen (zwei argon2-Prüfungen zu
  64 MiB zugleich). Request = Last 246 MiB + 20 % ≈ 300 → 320Mi; Limit 512Mi = Spitze
  377 MiB + 35 %.
- **worker:** CPU 2 % im Leerlauf (Fälligkeits-Schleife, Metriken), 18 % Ø bei 48 und
  31–32 % Ø / 39–45 % max bei 95 Anfragen/s; Request 250m (der Autoscaler hilft ab
  175m, der Last von Lauf 3). Speicher: RSS 200–217 MiB ohne Agenten-Läufe, in M6 bis
  249 MiB mit 16 Läufen zugleich. Seit M5-Rest wandelt der Worker Textanhänge in einem
  Kindprozess um, einen zur Zeit (Prüfung M5 RA3-4); dessen Spitze (RSS) gemessen am
  18.12.2026 mit den Formen von `tests/support/conversion_hostile.py`: bei der
  Voreinstellung `HERD_CONVERT_MAX_BYTES` 5 MiB höchstens 151 MiB (HTML als ein einziger
  Absatz; Text mit kurzen Zeilen 71 MiB), bei 25 MiB höchstens 701 MiB (Text 293 MiB,
  CSV 289 MiB). Request 320Mi, Limit 512Mi = 249 MiB + 151 MiB + 25 %. Wer
  `HERD_RUN_CONCURRENCY` oder `HERD_CONVERT_MAX_BYTES` erhöht, gibt dem Worker mehr
  Speicher (bei 25 MiB ein Limit von mindestens 1Gi).
- **collab:** CPU beim Tippen von 10 Personen bis 0,4 Kerne für den ganzen Container
  (API, Weiterleitung und Collab-Prozess zusammen), Speicher (RSS) 92 MiB mit einem
  kleinen Dokument. Große Seiten kosten viel mehr (Prüfung M4-1 P12, gemessen im
  Browser über die Weiterleitung, RSS des Collab-Prozesses): 8 Seiten mit je 4.998
  Tabellenzellen zugleich geöffnet 438 MB, 8 Textseiten mit 190.000 Zeichen 401 MB, 16
  Tabellen-Seiten 508 MB (11 geöffnet, 5 abgewiesen als „ausgelastet“), 20 Textseiten
  521 MB (17 geöffnet, 3 abgewiesen), 8 Tabellen-Seiten mit Tippen und Speichern 493 MB;
  20 s nach dem Verlassen 113–136 MB. Der Collab-Prozess hält seine geladenen Dokumente
  unter `HERD_COLLAB_MEMORY_BUDGET_MB` (400, Schätzung, `docs/WIKI.md`); Faustregel
  Limit ≥ (130 MB + 250 MB je Prüf-Thread + Budget) / 0,8 = 975 MB. Das Chart setzt
  128Mi/1Gi (vorher 512Mi: drei bis fünf große Tabellen-Seiten brachten ihn darüber).
- **db:** 32 Backends, CPU 48–51 % Ø / 67–68 % max bei 95 Anfragen/s, 32 % Ø bei 48;
  Pss aller Backends 165–184 MiB Ø, höchstens 222 MiB (`shared_buffers` 128 MB anteilig
  gezählt). Request 250m (die halbe Referenzlast), Speicher 256Mi/1Gi wie bisher; mit
  echten Daten wächst der Bedarf. Produktiv ist die Datenbank ohnehin extern; das
  mitgelieferte PostgreSQL hat `max_connections` 200 (`postgresql.maxConnections`, siehe
  [Clusterfähigkeit](#clusterfähigkeit)).
- **Sicherungs-Job:** gemessen höchstens 119–121 MiB RSS je Prozess
  ([Sicherung](#gemessen-sicherung-und-wiederherstellung-m9)); 128Mi/512Mi bleiben.
- **Autoscaler-Grenzen:** API 2 bis 6, Worker 1 bis 3 bleiben. Zwei API-Pods trugen die
  Referenz knapp, sechs tragen rund das Dreifache (nicht im Cluster gemessen); die
  Datenbankverbindungen der vollen Grenzen (bis 144) stehen unter
  [Clusterfähigkeit](#clusterfähigkeit).
- **Volume `/data`:** Anhänge (je Inhalt einmal) und temporäre Dateien von Upload,
  Import und Export (bis 100 MiB je laufendem Import). Das Chart legt 10Gi an.

## Image-Größe

| | |
|---|---|
| entpackt | 537 MB (537.145.299 Byte), M1: 333 MB |
| komprimiert | 125,7 MB (`docker save \| gzip`), M1: 76,0 MB |
| Plattform | linux/amd64 |
| Basis | `python:3.13-slim` per Digest; tini 0.19.0 mit Prüfsumme; Node 22 nur als Binärdatei aus `node:22-slim` (per Digest) für den Collab-Prozess |

Gemessen am Image aus Commit `6fee158`. **M4:** Das Image aus dem Stand nach `6687a74`
(gebaut mit der Variante mit der CA der Sandbox, ohne `apt-get upgrade`, für `smoke.sh`
und die Demo) ist entpackt 545 MB (545.020.933 Byte), komprimiert 126,5 MB; M4 bringt
keine neue Laufzeitabhängigkeit im Backend, im Frontend `@dnd-kit/core` (im
SPA-Bündel). Den Zuwachs gegenüber M1 machen die
Node-Binärdatei (rund 120 MB) und `collab/` mit seinen Produktionsabhängigkeiten
(26 MB) aus. Die Laufzeitstufe spielt Debian-Sicherheitsupdates ein (`apt-get
upgrade`); hier mit 0 eingespielten Paketen, weil die Sandbox `deb.debian.org` nicht
auflösen kann. Die Größe mit Updates steht im Build-Protokoll der CI.

## Ansprechperson und Vertretung

| | |
|---|---|
| Ansprechperson | T4 (Jans Antwort J5, 15.11.2026) |
| Vertretung | nicht benannt |

## Sicherheitshinweise

Die Sicherheitshinweise (Vertrauensbereich des Collab-Prozesses, Anmeldung, Sitzungen,
Kryptografie, Verbindungen, Datenklassen, Protokolle) und die Prüfung gegen OWASP ASVS
5.0 Stufe 2 mit den offenen Lücken, ihrer Planung (M9b Tasks 16 und 18) und den
dokumentierten Abweichungen (MFA für lokale Passwortkonten, TLS zwischen API und
Collab-Prozess) stehen in [`SICHERHEIT.md`](de/SICHERHEIT.md).

## Betriebshinweise

Die bekannten Grenzen (mitgeliefertes PostgreSQL, Migrations-Job, `/ready` und
expand/contract, kube-state-metrics, NetworkPolicy, amd64, Trivy, CI-Werkzeuge, CSP,
Datenbank-Passwort, Anmeldelast, seit M2: internes Token, Live-Bearbeitung und
WebSocket hinter einem Ingress, `/data` und ReadWriteMany, Größen von Anfragen,
Anhängen und Importen) stehen in
[`BETRIEB.md`](de/BETRIEB.md#betriebshinweise), die Bedienung und der Betrieb des
Wikis in [`WIKI.md`](de/WIKI.md), der Nachrichten (Worker, Outbox, SSE hinter einem Proxy)
in [`NACHRICHTEN.md`](de/NACHRICHTEN.md), der KI-Anbindung in [`KI.md`](de/KI.md), der Agenten
(Worker, Läufe, Alarme, Rolling Update) in [`AGENTEN.md`](de/AGENTEN.md), von MCP
(`/mcp` hinter einem Proxy, Token, externe Server, Konnektoren, Katalog) in
[`MCP.md`](de/MCP.md#betrieb), seit M9 Sicherung, Wiederherstellung und Aufbewahrung in
[`SICHERUNG.md`](de/SICHERUNG.md) und die Anmeldung über OIDC mit Freigabe in
[`ANMELDUNG.md`](de/ANMELDUNG.md).

## Metriken und Alarme (seit M3)

| Metrik | Art | Bedeutung |
|---|---|---|
| `herd_outbox_pending` | Gauge (nur Prozesse mit Worker, alle 10 s) | offene Ereignisse der Outbox |
| `herd_outbox_oldest_pending_seconds` | Gauge (nur mit Worker) | Alter des ältesten offenen Ereignisses |
| `herd_outbox_failed` | Gauge (nur mit Worker) | aufgegebene Ereignisse in der Datenbank |
| `herd_worker_last_pass_timestamp_seconds` | Gauge (nur mit Worker) | Unix-Zeit des letzten abgeschlossenen Durchlaufs |
| `herd_outbox_dispatch_total{handler,result}` | Zähler | Zustellungen je Handler: `ok`, `duplicate`, `error`, `timeout`, `failed` (aufgegeben) |
| `herd_sse_connections` | Gauge (API) | offene SSE-Verbindungen |
| `herd_live_events_total{type}` | Zähler (API) | empfangene Live-Ereignisse je Typ |
| `herd_live_queue_depth` | Gauge (API) | empfangene, noch nicht verteilte Live-Ereignisse |
| `herd_live_delivery_lag_seconds` | Histogramm (API) | Eintreffen des `NOTIFY` bis Übergabe an die Verbindungen |
| `herd_live_resyncs_total{reason}` | Zähler (API) | `resync` an Verbindungen: `lag`, `overflow`, `reconnect`, `check_failed` |
| `herd_runs_total{reason}` | Zähler (nur mit Worker) | beendete Läufe dieses Workers je Stopgrund |
| `herd_run_duration_seconds` | Histogramm (nur mit Worker) | Dauer einer Aufnahme eines Laufs |
| `herd_runs_queued` | Gauge (nur mit Worker, alle 10 s) | Läufe in der Warteschlange |
| `herd_runs_oldest_queued_seconds` | Gauge (nur mit Worker) | Alter des ältesten wartenden Laufs |
| `herd_runs_stuck` | Gauge (nur mit Worker) | laufende Läufe mit abgelaufener Sperrfrist oder länger als jeder Lauf darf (zählt auch einen Lauf, der nach langem Warten wieder läuft; [`AGENTEN.md`](de/AGENTEN.md#bekannte-grenzen)) |
| `herd_runs_waiting` | Gauge (nur mit Worker) | Läufe, die auf eine Freigabe oder Antwort warten |
| `herd_automation_firings_total{outcome}` | Zähler (nur mit Worker) | gefeuerte Termine (Fälligkeits-Schleife und Ereignis-Regeln) je Ergebnis: `started`, `skipped_*`, `paused_owner` |
| `herd_automations_due` | Gauge (nur mit Worker, alle 10 s) | fällige, noch nicht gefeuerte Aufgaben |
| `herd_automations_oldest_due_seconds` | Gauge (nur mit Worker) | Wartezeit des ältesten fälligen Termins |
| `herd_automations_paused{reason}` | Gauge (nur mit Worker) | angehaltene Aufgaben je Grund: `manual`, `owner`, `failing` |
| `herd_budget_stops_total{scope}` | Zähler (nur mit Worker) | Läufe, die ein Tagesbudget beendet hat, je Geltung: `user`, `agent`, `organisation` |
| `herd_wiki_review_reminders_total` | Zähler (nur mit Worker) | Seiten, deren Prüffrist der Durchlauf gemeldet hat |
| `herd_wiki_review_spaces_unchecked` | Gauge (nur mit Worker) | Bereiche mit Prüffrist, die der Durchlauf heute (UTC) noch nicht gesehen hat |
| `herd_mcp_calls_total{tool,outcome}` | Zähler (API) | Werkzeugaufrufe über `/mcp` je eingebautem Werkzeug und Ergebnis (`ok`, `refused`, `invalid`, `failed`) |
| `herd_external_tool_calls_total{outcome,effect}` | Zähler (nur mit Worker) | Aufrufe externer MCP-Werkzeuge in Läufen: `ok`, `error`, `refused`, `limited`, `failed`, `timeout`, `unknown`; `read` oder `write` |
| `herd_external_tool_definitions_left_out_total` | Zähler (nur mit Worker) | Externe Werkzeuge, die die Grenze aller Werkzeugbeschreibungen eines Modellaufrufs (100.000 Zeichen) weglässt; ohne Namen |
| `herd_oauth_refreshes_total{status}` | Zähler (API und Worker) | Erneuerungen von OAuth-Token je Antwort des Anbieters |
| `herd_mcp_catalog_problems` | Gauge (API) | übersprungene Katalog-Dateien |
| `herd_calendar_window_too_dense_total` | Zähler (API; Läufe: Worker) | Fenster des Kalenders, die mit 422 `calendar.window_too_dense` abgelehnt wurden (mehr Vorkommen oder Arbeit, als ein Aufruf entfaltet) |
| `herd_calendar_freebusy_limited_total` | Zähler (API; Läufe: Worker) | Anfragen an Verfügbarkeit und freie Zeiten, die die Grenze (60 je Person in 10 Minuten, die Läufe ihrer Agenten zusammen 30) mit 429 abgelehnt hat |
| `herd_calendar_reminders_total{outcome}` | Zähler (nur mit Worker) | gefeuerte Erinnerungen: `sent`, `past`, `gone`, `set_aside` |
| `herd_calendar_subscription_fetches_total{outcome}` | Zähler (nur mit Worker) | Abrufe von Kalender-Abos: `fetched`, `not_modified`, `unchanged`, `failed`, `paused`, `busy` |
| `herd_calendar_sync_rounds_total{provider,outcome}` | Zähler (nur mit Worker) | Abgleichsrunden verknüpfter Konten je Anbieter (`google`, `caldav`): `synced`, `failed`, `failing`, `needs_reconnect`, `throttled`, `busy`, `lost` |
| `herd_calendar_sync_events_total{kind}` | Zähler (nur mit Worker) | was der Abgleich mit Terminen tat (Entscheidungen beim Lesen und Senden, übersprungene je Grund); nie Inhalte |
| `herd_calendar_feed_requests_total{outcome}` | Zähler (API) | Abrufe von Feeds: `served`, `denied`, `limited`, `unavailable` |
| `herd_calendar_import_skipped_total{code}` | Zähler (API) | ausgelassene Termine eines Imports je Code (`ical.*`) |
| `herd_calendar_reminder_lag_seconds` | Gauge (nur mit Worker, alle 10 s) | Wartezeit der ältesten fälligen Erinnerung |
| `herd_calendar_sync_lag_seconds` | Gauge (nur mit Worker, alle 10 s) | Wartezeit des ältesten fälligen Kontos, das ein Worker nehmen könnte |
| `herd_calendar_accounts{provider,state}` | Gauge (nur mit Worker, alle 10 s) | verbundene Konten je Anbieter und Zustand: `active`, `needs_reconnect`, `failing`, `paused` |
| `herd_calendar_links_too_large` | Gauge (nur mit Worker, alle 10 s) | verknüpfte Kalender, die zu groß sind und nicht mehr gelesen werden |
| `herd_drive_calls_total{op,outcome}` | Zähler (API und Worker) | Anfragen an Google Drive (`op` `about`, `get`, `list`, `export`, `download`; `outcome` `ok`, `missing`, `http_4xx`, `http_5xx` oder Googles Code ohne `google.`) |
| `herd_drive_accounts{state}` | Gauge (nur mit Worker, alle 10 s) | Drive-Verbindungen je Zustand: `active`, `needs_reconnect`, `paused` |
| `herd_mail_provider_calls_total{provider,op,outcome}` | Zähler (API und Worker) | Aufrufe eines Mailservers (`provider` `imap`/`gmail`; `op` `list`, `search`, `fetch_text`, `fetch_to`, `send`, `file_sent`, `news`; `outcome` `ok`, `busy` oder der Code ohne `mail.`) |
| `herd_mail_parse_total{outcome}` | Zähler (API und Worker) | Mails, die ein Lesekind las: `read`, `partial`, `head`, `attachment`, `attachment_missing`, `too_costly`, `busy` |
| `herd_mail_sends_total{outcome}` | Zähler (API und Worker) | Sendungen: `sent`, `failed`, `unknown`, `limited` |
| `herd_mail_intake_total{outcome}` | Zähler (nur mit Worker) | was der Eingang mit einer Mail tat: `ticket`, `reply`, `own`, `duplicate`, `id_reused`, `limited`, `skipped`, `failed`, `paused`, `throttled`, `busy` |
| `herd_mailboxes{state}` | Gauge (nur mit Worker, alle 10 s) | Postfächer je Zustand: `active`, `failing`, `needs_reconnect`, `paused` |
| `herd_mail_poll_lag_seconds` | Gauge (nur mit Worker, alle 10 s) | Wartezeit des ältesten fälligen Team-Postfachs mit Eingang, das kein Worker nimmt (in der Wartung 0) |
| `herd_mail_gate_waiting` | Gauge (API und Worker, Summe) | Aufrufe, die auf einen Platz im Tor zu den Mailservern warten |

Alarme in der PrometheusRule des Charts: `HerdOutboxBacklog` (ältestes offenes
Ereignis älter als 5 Minuten, kritisch), `HerdOutboxFailed` (Zahl der aufgegebenen
Ereignisse gestiegen, Warnung), `HerdWorkerStalled` (ein Worker seit über 3 Minuten
ohne abgeschlossenen Durchlauf, Warnung), `HerdWorkerAbsent` (API-Pods ohne Worker
ihres Releases, 5 Minuten, kritisch), dazu wie bisher `HerdNotReady` (deckt die
Worker-Pods mit ab). Seit M6 für die Läufe der Agenten, je als Warnung: `HerdRunsStuck` (Läufe hängen,
5 Minuten), `HerdRunsQueued` (ältester wartender Lauf älter als 5 Minuten) und
`HerdRunsFailing` (mehr als die Hälfte der Läufe der letzten 15 Minuten, mindestens 3,
endete mit `provider_refused` oder `error`, 5 Minuten lang). Seit M7 für die Aufgaben,
je als Warnung: `HerdAutomationsLagging` (ältester fälliger Termin über 3 Minuten,
5 Minuten lang) und `HerdAutomationsFailing` (mindestens 5 Aufgaben mehr binnen einer
Stunde wegen Fehlschlägen angehalten). Seit M8, je als Warnung:
`HerdExternalToolsFailing` (mehr als die Hälfte der gesendeten externen Aufrufe von
15 Minuten, mindestens 3, gescheitert oder im Zeitlimit, 5 Minuten lang),
`HerdOAuthRefreshFailing` (mindestens 3 gescheiterte Erneuerungen in 30 Minuten außer
`invalid_grant`), `HerdMcpAuthFailures` (mehr als 50 Antworten 401 an `/mcp` in
5 Minuten, 10 Minuten lang; aus `herd_http_requests_total{route="/mcp"}`) und
`HerdMcpCatalogProblems` (übersprungene Katalog-Dateien, 15 Minuten). Bedeutung und
Abhilfe in [`AGENTEN.md`](de/AGENTEN.md#metriken-und-alarme) und
[`MCP.md`](de/MCP.md#metriken-und-alarme). Seit M9: `HerdBackupTooOld`,
`HerdBackupFailing`, `HerdOffsiteBackupFailing`, `HerdBackupNeverRan`
([`SICHERUNG.md`](de/SICHERUNG.md)), `HerdOidcFailing` ([`ANMELDUNG.md`](de/ANMELDUNG.md))
und `HerdAutoscalerAtMax` (ein Autoscaler des Charts 30 Minuten am Maximum, Warnung;
braucht kube-state-metrics). Seit M10 für den Kalender, je als Warnung:
`HerdCalendarSyncFailing` (mehr als die Hälfte der Abgleichsrunden eines Anbieters in
30 Minuten, mindestens 5, gescheitert, oder mindestens die Hälfte seiner Konten,
mindestens 3, seit 15 Minuten „scheitert“; je 15 Minuten lang), `HerdCalendarSyncLag` (ein
Konto wartet über 15 Minuten, 15 Minuten lang), `HerdCalendarRemindersLate` (eine
Erinnerung wartet über 5 Minuten, 5 Minuten lang) und
`HerdCalendarSubscriptionsFailing` (mehr als die Hälfte der Abrufe von Abos in einer
Stunde, mindestens 10, gescheitert, 15 Minuten lang); einzelne Abos und Konten melden
sich außerdem den Betroffenen in der Aktivität ([`KALENDER.md`](de/KALENDER.md#betrieb)).
Seit M11 für Drive und Mail, je als Warnung: `HerdMailPollLagging` (ein Team-Postfach
wartet über 30 Minuten auf den Eingang, 10 Minuten lang), `HerdMailboxesFailing`
(mindestens 3 Postfächer `failing` oder mindestens die Hälfte der laufenden, 30 Minuten
lang), `HerdMailSendUnknown` (in 24 Stunden ein Senden mit unklarem Ausgang),
`HerdMailIntakeSkipping` (der Eingang übersprang in der letzten Stunde eine Mail) und
`HerdDriveAccountsFailing` (mehr als die Hälfte der Anfragen an Google in 30 Minuten,
mindestens 10, gescheitert, oder mindestens die Hälfte der Verbindungen, mindestens 3,
seit 30 Minuten „neu verbinden“; 15 Minuten lang); Postfächer und Verbindungen melden
sich außerdem der Besitzerin oder den Moderierenden in der Aktivität
([`MAIL.md`](de/MAIL.md#betrieb), [`DRIVE.md`](de/DRIVE.md#betrieb)). Mail- und Dateiinhalte,
Adressen und Namen stehen nie in Labels.
Alle mit promtool-Tests (`tests/rules-test.yaml`). Nachrichteninhalte stehen nie in Labels.

## Tests (Stand 1.1.0; ältere Zeilen zum Vergleich)

| Paket | Tests | Stand |
|---|---|---|
| Alles vor der Freigabe 1.1.0 (Schlusspaket Task 14) | Backend in zwölf Teilen auf zwei eigenen Datenbanken; Frontend 1.419 in 270 Dateien; Collab 287 und Integration 2; Browser 114 | 17.12.2026, lokal (Protokoll im Bericht zu Task 14): Backend 6.725 grün, 80 übersprungen, 1 Warnung; 2 rot (`test_backup_code_texts.py`, de und en: das neue Protokollwort `backup.retention_skipped`, behoben), 1 Fehler beim Abbau (`test_restore_checks.py`, geteilte Sandbox, die Datei allein grün). Frontend 1.419 grün; Collab 285 grün, 2 rot (die bekannten Heap-Tests im Container), Integration 2 grün; Browser 113 grün, 1 rot (`mail.spec.mjs`, ein Locator traf zwei Status, behoben, danach `mail` und `mail-agent` 7 grün), 14,0 min. ruff, ruff format, mypy (strict, 1.136 Dateien), `check_migrations` (auch `--require-released-head`), Lizenzen, `pip-audit`, `npm audit`, promtool und `check_values.py` sauber. Nicht hier: Helm, kubeconform, Image, Smokes, Trivy, Probe mit Ersetzen (die Rolle darf keine Rollen anlegen) |
| Backend und Browser, M11 Task 22 | Backend in zwei Teilen auf eigenen Datenbanken; Browser 107 in der ganzen Suite | 17.12.2026, lokal (Protokoll in [`demo/m11.md`](demo/m11.md)): Backend 3.323 grün, 27 übersprungen und 3.174 grün, 53 übersprungen, je ein Fehler beim Abbau durch die geteilte Datenbank der Sandbox (beide Dateien allein grün); Browser 107 grün, 24,1 min. Nicht in der CI gelaufen; die Fixes des Reviews M11c kamen danach |
| Alle Jobs der CI, M9b | Lauf 44428037881 auf `94e4c3a` (GitHub Actions) | 19.11.2026: alle grün. Backend 3.174 grün, 5 übersprungen, 1 Warnung, 37:42 min; Frontend 664 in 122 Dateien; Collab 288 (286 grün, 2 übersprungen: die Integration läuft eigens) und Integration 2 grün; Browser 76 grün, 11,0 min; dazu `restore` (Probe mit Ersetzen), Image mit `smoke.sh` (einfach, `SMOKE_NODES=1`, `SMOKE_S3=1`), Docker-Server-Stack, Trivy, Chart und Lizenzen. Hier lokal nicht neu gezählt |
| Backend (`pytest`, echtes PostgreSQL), Fix-Welle M9a | 2.832 (mit dem Test gegen echtes restic 0.18.1) | 16.11.2026: 2.832 grün, 1 Warnung (SADeprecationWarning); 41:14 min. ruff, ruff format, mypy (strict, 561 Dateien) sauber, `check_migrations` grün |
| Frontend (`vitest`), Fix-Welle M9a | 633 in 113 Dateien | 16.11.2026: 633 grün im ersten Lauf |
| Backend (`pytest`, echtes PostgreSQL), M9a | 2.813 (Backend-Stand von Commit `2f5207f`, Abschluss M9a) | 16.11.2026: 2.813 grün, 1 Warnung (SADeprecationWarning); 41:27 min. ruff, ruff format, mypy (strict, 560 Dateien) sauber, `check_migrations` grün |
| Frontend (`vitest`), M9a | 632 in 113 Dateien | 16.11.2026: 632 grün im ersten Lauf |
| Collab (`node --test`), M9a | 280 | 16.11.2026: 279 grün, 1 übersprungen |
| Browser (`e2e/`, Playwright, echte App in Rolle `all`), M9a | 73 in 22 Dateien | 16.11.2026: erster Lauf 72 grün, 1 rot: `oidc.spec.mjs` „a person links an account…“ legte dora@e2e.example an, die `ai-agents.spec.mjs` schon mit anderem Passwort angelegt hatte (401 bei der Anmeldung; nur im ganzen Lauf, behoben mit einer eigenen Person). Danach 73 grün, 9,8 min |
| Backend (`pytest`, echtes PostgreSQL), M7 | 2.037 (Backend-Stand von Commit `51d3dc5`) | 14.11.2026: 2.034 grün, 3 rot: `test_wiki_review_pass.py::test_a_due_page_is_reminded_once_per_interval` (der Test rechnete „später am Tag“ als jetzt + 3 h und lief nach 21 Uhr UTC; behoben in `4631d15`), `test_run_cancel_races.py::test_a_cancel_before_the_finish_wins` (409 `conflict.retry` der kurzen Sperrgrenze unter Last, danach ein Deadlock beim Leeren der Tabellen) und als Folge `::test_a_cancel_during_the_finish_waits_and_finds_it_done` (Reste des vorigen Tests); die Datei allein dreimal grün; 33:06 min. ruff, ruff format, mypy (strict, 413 Dateien) sauber |
| Backend (`pytest`, echtes PostgreSQL), M6 | 1.716 (Backend-Stand von Commit `c1e700a`, gleich dem von `aab401b`) | 14.11.2026: 1.715 grün, 1 rot: `test_run_replay.py::test_a_run_goes_on_after_its_last_recorded_step` (der Stub gab die zweite vorbereitete Antwort nicht zurück; unter Last der Maschine, danach die Datei allein dreimal grün); 27:40 min. ruff, ruff format, mypy (strict, 363 Dateien) sauber. Ein später hinzugekommener Test (`95f8273`) ist hier nicht mitgezählt |
| Frontend (`vitest`) | 412 in 71 Dateien (Stand `aab401b`) | 14.11.2026: 411 grün, 1 rot unter Last (`SkillProposals.test.tsx`, „a space's moderators find them beside the skills“: die Navigation „Skills und Vorschläge“ nicht gefunden), die Datei allein grün (10 von 10) |
| Browser (`e2e/`, Playwright, echte App in Rolle `all`) | 60 in 17 Dateien (Stand `60aa00c`, gezählt mit `playwright test --list`): 18 Live-Bearbeitung, 5 Nachrichten, 13 Tickets, 15 KI und Agenten, 9 Aufgaben (M7, mit der Uhr des Testgeschirrs) | 14.11.2026: 60 grün, 9,8 min (Stand `5c1a25b`) |
| Compose (`smoke.sh`) | einfach und `SMOKE_NODES=1` | beide `SMOKE OK` mit dem Image der Demo (13.11.2026); für M6 nicht wiederholt (`docker build` geht in dieser Sandbox nicht) |
