# to-herd-cats-ai 1.1.0 (vorbereitet, nicht veröffentlicht)

**Diese Notiz ist vorbereitet. Eine Freigabe ist sie nicht.** Version und Tag setzt
nur Jan:

- `backend/pyproject.toml`, `version` und `appVersion` des Charts stehen weiter auf
  **1.0.0**. Es gibt kein Image und kein Chart mit der Nummer 1.1.0.
- `backend/alembic/RELEASED` nennt weiter `9e4b6d2f8a17`. Erst beim Taggen wird die
  Datei auf den dann aktuellen Head gesetzt (heute `e7c3a1f5b9d2`); `release.yml` bricht
  ab, wenn sie es nicht ist ([`BETRIEB.md`](BETRIEB.md#freigaben-und-updates)).
- Auch der Tag `v1.0.0` ist nie veröffentlicht worden: Jan hat am 18.11.2026
  entschieden, dass getaggt wird, wenn die ganze App fertig ist. Der Stand 1.0.0 wurde
  nach Wissen des Projekts nirgends betrieben, nur in Entwicklung und Tests gebaut. Die
  Hinweise unten beschreiben, was ein selbst gebauter Stand von 1.0.0 beim Wechsel
  träfe.
- Die Notiz ist aus [`RELEASE-NEXT.md`](RELEASE-NEXT.md) gebaut, die jede Aufgabe
  einzeln nachführt. Dort stehen die Einzelheiten je Aufgabe; hier steht, was der
  Betrieb wissen muss. Kommt bis zum Tag noch etwas dazu, wird es dort gesammelt und
  hier nachgetragen.

Die Notiz beschreibt, was nach [`RELEASE-1.0.0.md`](RELEASE-1.0.0.md) (Alembic-Revision
`9e4b6d2f8a17`) dazugekommen ist: der zweite Teil von M9 (M9b: Betrieb und Sicherheit),
M10, der Kalender, und M11, Google Drive und E-Mail.

## Zwei Dinge vorweg

- **Abnahme (a) von M10 ist nur gegen einen Google-Stub belegt.** Die Abnahme von M10
  verlangt: „Ein Serientermin mit Einladung erscheint bei allen Eingeladenen und im
  verbundenen Google Kalender“. Der erste Teil ist durch Backend- und Browsertests
  belegt. Der zweite Teil, der verbundene Google Kalender, ist bisher nur gegen einen
  Stub belegt, der Googles Antworten nachbildet, nicht gegen echtes Google. Die Probe
  mit einem echten Google-Konto steht aus, bis Jan sie mit einem OAuth-Client von
  Google gemacht hat (Frage J6); sie wird dann in [`demo/m10.md`](demo/m10.md)
  nachgetragen. Bis dahin gilt der Abgleich mit Google als ungeprüft gegen den echten
  Dienst. **Ebenso M11:** Google Drive und Gmail sind nur gegen Stubs geprüft (Frage
  J1, [`demo/m11.md`](demo/m11.md)); IMAP und SMTP gegen Stubs der Tests, nicht gegen
  einen echten Mailserver.
- **Erst alle Pods aktualisieren, dann den Kalender nutzen.** Die Migrationen sind
  rückwärtsverträglich: Ein API-Pod von 1.0.0 läuft gegen die neue Datenbank weiter,
  bis er ersetzt ist. Er kennt aber die neuen Gründe von Benachrichtigungen nicht
  (`invitation`, `invite_reply`, `event_reminder`, `event_proposal`, `calendar_sync`,
  `calendar_paused` aus M10 und `totp_locked` aus M9b). Hat eine Person eine solche
  Benachrichtigung, kann ein älterer Pod ihre Aktivität nicht anzeigen: Er antwortet
  mit einem Fehler 500. Während eines rollenden Updates von 1.0.0 also erst alle
  API-Pods ersetzen, und erst danach einladen, Erinnerungen setzen, Kalender verbinden
  oder TOTP einschalten. Nach dem Update gibt es noch keine Termine, und Abgleich und
  Feeds sind ausgeschaltet; wer wartet, bis alle Pods neu sind, trifft die Lücke
  nicht. Ab
  diesem Stand lässt die Aktivität Gründe aus, die sie nicht kennt, damit ein späterer
  Stand neben ihm laufen kann. **Drive und Mail erst einschalten, wenn alle Prozesse
  neu sind**, API **und** Worker: Ein Prozess von 1.0.0 kennt die Zugänge eines
  Bereichs und die Passwort-Zugänge nicht (seine Listen der Zugänge antworten dann mit
  500), ein Worker von 1.0.0 lässt die Ereignisse von Drive und Mail fallen und kennt
  den Eingang und die neuen Werkzeuge nicht. Beide Schalter stehen nach dem Update auf
  aus. **Vor einem Zurückgehen auf 1.0.0** beide Schalter ausschalten und alle Zugänge
  von Bereichen und mit Passwort trennen, oder unter `b5d9e3a7c1f4` zurückmigrieren
  (das löscht diese Zeilen; unter `f1c5a9e3d7b4` auch jede Mail-Nachricht und jede vom
  System gemeldete Aufgabe).

## Was 1.1.0 enthält

### Betrieb und Sicherheit (M9b)

- **Wartungsmodus und Einspielen in eine laufende Installation:**
  `python -m app.ops restore apply ARCHIV --replace --confirm "<Name der Organisation>"`
  sichert zuerst den jetzigen Stand, schaltet die Wartung ein (API und `/mcp` antworten
  503 `maintenance.active` mit `Retry-After: 30`, der Worker pausiert, Live-Bearbeitung
  schließt), tauscht die Datenbank in einer Transaktion, migriert und meldet alle ab.
  Scheitert der Tausch, bleibt der alte Stand ganz. `python -m app.ops maintenance
  status|off` ist der Ausweg nach einem Abbruch
  ([`SICHERUNG.md`](SICHERUNG.md#einspielen-in-eine-laufende-installation-wartungsmodus)).
- **Sicherung in der Verwaltung:** Verwaltung → Sicherung, nur für Inhaber: Läufe
  live, „Jetzt sichern“, Archive herunter- und hochladen, „Prüfen“ und „Einspielen …“
  mit Bestätigung durch den Namen der Organisation
  ([`SICHERUNG.md`](SICHERUNG.md#in-der-verwaltung)).
- **Anhänge in S3:** `HERD_STORAGE=s3` mit eigenem S3-Client (SigV4, kein SDK),
  Sicherung und Wiederherstellung über den Speicher, `python -m app.ops storage copy
  --to s3|local` und `storage check` ([`SICHERUNG.md`](SICHERUNG.md#anhänge-in-s3)).
- **Mehrere Collab-Instanzen:** Jede Seite ist in PostgreSQL an genau eine Instanz
  gebunden, ohne Redis; ein Prozess, der endet, speichert, gibt frei und schickt die
  Browser auf eine andere Instanz
  ([`WIKI.md`](WIKI.md#mehrere-collab-instanzen-seit-m9b)).
- **Zweiter Faktor mit TOTP:** freiwillig für jedes Konto mit Passwort, mit
  Wiederherstellungscodes; Anmeldung in zwei Schritten, auch nach OIDC; ein Code beim
  Anlegen von Zugangstoken ([`ANMELDUNG.md`](ANMELDUNG.md#zweiter-faktor-totp)).
- **ASVS-Lücken J7 bis J14:** Inaktivitätsgrenze der Sitzung, „Angemeldete Geräte“ im
  Profil, erneute Anmeldung vor dem Verknüpfen eines Anbieters, Schreibgrenze je
  Person und Minute, optionaler Virenscan (clamd), TLS zur Datenbank, wechselbares
  internes Token, Rückruf je OAuth-App mit Prüfung von `iss`, optional getrennte
  Datenbankrollen. ASVS 5.0: 198 erfüllt, 51 nicht anwendbar, 4 Lücken als
  dokumentierte Abweichungen ([`SICHERHEIT.md`](SICHERHEIT.md)).
- **Kein Superuser mehr für die App:** Jeder mitgelieferte Stack mit eigenem
  PostgreSQL verbindet App, Migration und Sicherung als `herd_owner` (nur `LOGIN`).
  Ein Dienst `db-owner` legt die Rolle bei jedem Start an bzw. zieht sie nach. Das
  Einspielen als Superuser wird abgelehnt
  ([das Risiko](SICHERUNG.md#was-ein-archiv-ausführen-darf)).
- **Hostinger-Stack:** `app` hängt das Volume `backups` ein und kennt
  `HERD_BACKUP_UPLOAD_MAX_BYTES` ([`HOSTINGER.md`](HOSTINGER.md)).

### Kalender (M10)

Bedienung, Verwaltung und Betrieb: [`KALENDER.md`](KALENDER.md); gemessen im
[Steckbrief](STECKBRIEF.md#kalender-m10); vorgeführt in [`demo/m10.md`](demo/m10.md).

- **Kalender in jedem Bereich** (persönlich, Team, offen; höchstens 20 je Bereich) mit
  den Rollen des Bereichs. Je ein Standardkalender im eigenen Bereich und in
  „Allgemein“. Die Seite „Kalender“ mit Monat, Woche, Tag und Agenda.
- **Termine und Serien**, zu ändern für „nur diesen“, „diesen und folgende“ oder
  „alle“; private Termine zeigen anderen nur „Belegt“. Einladungen an Personen,
  Agenten und Adressen, Antworten, Erinnerungen in der Aktivität, Verfügbarkeit und
  Terminsuche.
- **iCalendar:** Import und Export von `.ics`-Dateien, Feeds für andere
  Kalenderprogramme (Abruf mit HTTP Basic und einem Token, das einmal gezeigt wird)
  und Abos von `.ics`-Adressen als nur lesbare Kalender.
- **Verbundene Kalender:** Jede Person verbindet eigene Kalender bei Google (OAuth)
  oder über CalDAV (App-Passwort): in beide Richtungen, nur lesend oder nur als
  Verfügbarkeit. Ändern sich beide Seiten, gilt der Stand des Anbieters; die eigene
  Fassung bleibt 30 Tage unter „Konflikte“ lesbar. Auf Wunsch gehen Kopien der eigenen
  Einladungen in einen verbundenen Kalender. Einladungen an Adressen von außen
  verschickt nur ein verbundener Google-Kalender.
- **Agenten und Kalender:** vier lesende Werkzeuge (`list_calendars`, `list_events`,
  `read_event`, `find_free_time`, Stufe 1), `propose_event` (Stufe 2), `create_event`
  und `update_event` (Stufe 3) und `invite_external` (Stufe 4, immer mit Freigabe).
  Der Werkzeugkatalog hat damit 30 Werkzeuge statt 22. Über `/mcp` gibt es
  `list_calendars`, `list_events` und `read_event`, nur lesend
  ([`AGENTEN.md`](AGENTEN.md#kalender-lesen-seit-m10),
  [`MCP.md`](MCP.md#kalender-nur-lesend)).
- **Verwaltung:** Die Seite „Kalender-Einstellungen“ mit den Schaltern „Eigene
  Kalender verbinden“ und „Feeds für andere Kalender-Apps“ (beide im Standard aus),
  den Google-Apps und einer Übersicht der verbundenen Konten ohne Inhalte.

### Google Drive und E-Mail (M11)

Bedienung, Verwaltung und Betrieb: [`DRIVE.md`](DRIVE.md) und [`MAIL.md`](MAIL.md);
gemessen im [Steckbrief](STECKBRIEF.md#e-mail-m11); vorgeführt in
[`demo/m11.md`](demo/m11.md). Beides bindet Dienste Dritter nur als Client an:
gespeichert sind Verbindungen, Verweise, Entwürfe und was jemand übernimmt; gelesen
und gesucht wird bei jeder Anfrage beim Anbieter.

- **Zwei Schalter der Organisation** unter Verwaltung → Integrationen, Drive und Mail,
  beide im Standard aus; je Zweck eigene Google-Apps (Drive: `drive.readonly`; Gmail:
  `gmail.readonly` und `gmail.send`), jede mit ihrer eigenen Rückrufadresse.
- **Google Drive** (nur lesend): Verbindungen je Person (bis 3) und je Team- oder
  offenem Bereich (eine, durch die Moderation). Dateien und Ordner hängen als Verweis
  an Seiten, Aufgaben und Bereichen; wer das Ziel liest, sieht Titel und Link, mehr nur,
  wenn eine Verbindung die Datei bei Google öffnet. Suche in verwiesenen Ordnern, „Als
  Seite übernehmen“ (Google Docs, Sheets, Slides, Markdown, Text, HTML), KI-Sperre je
  Verweis.
- **Postfächer** über IMAP und SMTP (Passwort, meist ein App-Passwort) oder Gmail, je
  Person bis 3 und je Team- oder offenem Bereich bis 3: eine schlichte Ansicht des
  Posteingangs (lesen, suchen, antworten; HTML nur als Text; Anhänge nur als Download
  nach dem Virenscan), Entwürfe und Senden aus der Adresse des Postfachs (ohne
  Anhänge, ohne Bcc; 10 in 10 Minuten und `HERD_MAIL_SEND_PER_DAY` am Tag je Postfach).
  Das System ändert im Postfach nichts außer dem Senden und der Kopie in „Gesendet“.
- **Mail in Aufgaben:** eine Mail von Hand als Aufgabe oder in einen Faden übernehmen;
  der **Eingang** eines Team-Postfachs (Schalter der Moderation, Standard aus) macht aus
  jeder neuen Mail eine Aufgabe, gemeldet von „E-Mail-Eingang“, und hängt Antworten als
  Nachricht der Art `mail` an ihren Faden (höchstens 60 je Postfach und Stunde).
- **Agenten:** sieben neue Werkzeuge (`list_drive_links`, `search_drive`,
  `read_drive_file`, `search_mail`, `read_mail` auf Stufe 1, `draft_mail` auf Stufe 2,
  `send_mail` auf Stufe 4, immer mit Freigabe); der Katalog hat damit 37. Agenten lesen
  nur das eigene Postfach der fragenden Person, wenn sie es geöffnet hat, nie ein
  Team-Postfach. Die Marke „von außen“ lässt direkte Schreibzugriffe eines Laufs, der
  Post von außen gelesen hat, auf Freigabe warten
  ([`AGENTEN.md`](AGENTEN.md#mail-entwerfen-und-senden-seit-m11)). Über `/mcp` gibt es
  nichts aus Drive und Mail.
- **Admins** sehen von persönlichen Verbindungen und Postfächern nur, dass es sie gibt
  (Verwaltung → Integrationen), und können sie trennen; den Inhalt lesen sie nie.

### Demo-Daten (Schlusspaket)

- **Demo-Daten aus der Verwaltung:** Die Eigentümerin lädt unter Verwaltung →
  Sicherung drei Demo-Personen (`…@demo.example`, ihr Passwort tippt sie im Dialog)
  und den Bereich „Team Nord“ mit Seiten, Nachrichten, Aufgaben, Sprints und Kalender;
  ist ein Modell zugewiesen, zwei Agenten ohne Lauf. Nichts geht nach außen. Auf einer
  Installation, die schon lebt, nur mit getipptem `demo.example` und einer Sicherung
  davor; zurück über das Archiv von davor oder „Demo-Personen sperren“. Betreiber
  nehmen die Möglichkeit mit `HERD_DEMO_ENABLED=false` weg
  ([`SICHERUNG.md`](SICHERUNG.md#demo-daten)).
- **In der Oberfläche:** Der Abschnitt „Demo-Daten“ unter Verwaltung → Sicherung sagt
  vor dem Laden, was entsteht, was als frisch gilt (keine Aufgabe, keine Nachricht
  einer Person, kein weiterer Bereich, keine Seite außerhalb persönlicher Bereiche,
  keine Person außer der ersten Eigentümerin, kein Agent) und ob vorher gesichert
  wird; ohne vorhandenen, beschreibbaren Sicherungsordner (`HERD_BACKUP_DIR`; im Chart
  mit der ReadWriteOnce-PVC hängt die API ihn nicht ein) gibt es auf einer frischen
  Installation keinen automatischen Weg zurück, und eine mit Inhalten lädt nicht. Danach zeigt er den Schritt, die drei Konten, „Demo-Personen
  sperren“ und den Weg zurück zum Archiv von davor. Die beiden Demo-Agenten tragen je
  zwei Skills aus der mitgelieferten Skill-Bibliothek.
- **Auf Hostinger ausprobieren:** [`HOSTINGER.md`](HOSTINGER.md#ausprobieren-mit-demo-daten)
  führt durch das Laden (drei Klicks und ein Passwort, vorher gesichert) und die drei
  Anmeldungen; die CI spielt genau das auf dem Hostinger-Stack durch, und über zwei
  API-Knoten mit dem Fortschritt auf dem zweiten.

### Hilfe und Dokumentation (Schlusspaket)

- **Verwaltung:** `/admin` ist eine Übersicht der Bereiche, die man verwalten darf;
  jedes Feld und jeder Schalter erklärt sich mit einem Hilfetext. Verwaltung → System
  zeigt die Einstellungen des Betreibers (Geheimnisse und Adressen mit Zugangsdaten nur
  als „gesetzt“; 34 nicht, etwa Dateipfade von Geheimnissen, Ports und was nur Tests
  oder der erste Start lesen) und bei
  jeder, wer sie liest; einen Wert nur für das, was die API liest, sonst „wird im Worker
  eingestellt“ usw.
- **Dokumente:** [`KONFIGURATION.md`](KONFIGURATION.md) (jede Einstellung an einer
  Stelle), [`INSTALLATION.md`](INSTALLATION.md), [`BENUTZUNG.md`](BENUTZUNG.md) und
  [`BETRIEB.md`](BETRIEB.md); die README ist neu geordnet.

## Hinweise zum Update

Vorher sichern ([`BETRIEB.md`](BETRIEB.md#freigaben-und-updates), „Update einer Installation“). Dann in dieser Reihenfolge:

1. **Vor dem Update prüfen**, was unter „Was sich am Verhalten ändert“ und
   „Einstellungen“ steht; besonders die Rückrufadressen der OAuth-Apps, eigene
   Collab-Prozesse und eigene Compose-Dateien oder Manifeste.
2. **Migrieren.** Wie bei jedem Update läuft die Migration vor den neuen Prozessen
   (Compose: beim Start; Chart: der Migrations-Job). Mit eigenem PostgreSQL legt
   `db-owner` dabei die Rolle `herd_owner` an (unten).
3. **Alle Prozesse ersetzen:** API, Worker und Collab gehören zur selben Version.
   Erst wenn kein API-Pod von 1.0.0 mehr läuft, den Kalender nutzen („Zwei Dinge
   vorweg“).
4. **Danach, wer will:** In der Verwaltung unter „Kalender-Einstellungen“ den Abgleich
   und die Feeds einschalten, für Google eine Google-App einrichten
   ([`KALENDER.md`](KALENDER.md#für-die-verwaltung-eine-google-app-einrichten)); unter
   „Integrationen“ Drive und Mail einschalten und für Drive und Gmail je eine Google-App
   anlegen ([`DRIVE.md`](DRIVE.md), [`MAIL.md`](MAIL.md)).

### Migrationen

Zweiundvierzig neue Revisionen nach `9e4b6d2f8a17`, alle erweiternd (neue Tabellen,
neue Spalten, neue Indizes); der Head ist `e7c3a1f5b9d2`.

| Revision | Was sie bringt |
|---|---|
| `a3c5e7f9b2d4` | Wartung |
| `c4d8e1f7a2b9` | TOTP |
| `daa60bc7c565` | Collab-Instanzen |
| `e1f4a7c2b9d3`, `f2a5b8c3d6e9`, `a6c9d2e5f8b1` | Sitzungen: letzte Nutzung, Gerät und Anmeldezeit, erneute Anmeldung |
| `b7d0e3f6a9c2` | Aussteller der OAuth-Apps |
| `e4b6c8d0f2a3` | TOTP-Sperre, Grund `totp_locked` (`contract_of` `7c2e9a4f1b86`) |
| `c8e1f4a7b0d3` | frische Anmeldung beim Anbieter |
| `b1c4e7a90d23` | Kalender |
| `c5e8a1d4f7b2` | Termine |
| `d5f8a1c3e7b9` | Zweck der Zugänge und OAuth-Apps |
| `e2c7a9f4b6d1` | Einladungen; die fünf Kalendergründe und ihr Ziel, der Termin (`contract_of` `9e4b6d2f8a17`) |
| `f3a9c6e1d8b4` | Erinnerungen; der eindeutige Index der Benachrichtigungen zu Terminen um das Vorkommen erweitert, der neue wird vor dem Entfernen des alten gebaut (`contract_of` `9e4b6d2f8a17`) |
| `f3a9c1e5b7d2` | Zeitzone der Person |
| `a7c2e4f6b8d1` | ein Teilindex der Zähltabelle der Grenzen |
| `b4d6f8a2c9e3` | `sequence` und der Organisator von außen an einem Termin (Import, Export) |
| `c5e8a2f4d6b1` | Feeds und der Schalter dafür (Standard aus) |
| `c8e1f5a3d7b2` | Abos, die Art eines Kalenders (Standard `local`); Grund `calendar_paused` mit seinem Ziel, Organisator `system` (`contract_of` `9e4b6d2f8a17`) |
| `d9f2b4c6e8a1` | Prüfsumme der letzten Antwort eines Abos |
| `e3a7c9d1f5b2` | Abgleich verbundener Kalender: Konten, Verknüpfungen, Termin-Verknüpfungen, Konflikte |
| `f4b8d2e6a1c9` | Grund `calendar_sync` mit seinem Ziel, dem Konto (`contract_of` `9e4b6d2f8a17`) |
| `a7c3e9f1b5d4` | Fingerabdruck des Anbieter-Kontos, Stand je Termin; Zustand `gone` einer Verknüpfung (`contract_of` `9e4b6d2f8a17`) |
| `b8d4f2a6c1e3` | Ziel für Einladungen, Kopien, gemerkte Löschungen beim Anbieter |
| `c3f7a9e1d5b8` | der zuletzt gelesene Text eines CalDAV-Termins |
| `d6e1a3f7b9c2` | Vorschläge von Agenten, KI-Kennzeichen und `copy_out` am Termin; Ziel einer Benachrichtigung um den Vorschlag (`contract_of` `9e4b6d2f8a17`) |
| `b5d9e3a7c1f4` | Zwecke `drive` und `mail`, Zugänge eines Bereichs (`connector.space_id`), Passwort-Zugänge; die Schalter `integration_setting` (`contract_of` `9e4b6d2f8a17`) |
| `c7e2a4f9d1b3` | Drive-Verbindungen; Grund `drive_reconnect` mit seinem Ziel (`contract_of` `9e4b6d2f8a17`) |
| `d8f3b1a6c4e9` | Drive-Verweise |
| `e8b4d2f6a9c1` | Postfächer |
| `f2a6c8e4b1d7` | eingelesene Unterordner eines verwiesenen Ordners |
| `a3d7f1c9e5b2` | Pause eines Postfachs nach Zeitüberschreitungen |
| `b9e4c2a7d5f1` | Entwürfe |
| `c4f8a2d6e1b9` | Zustand `unknown` eines Entwurfs, Sendeversuche für die Tagesgrenze (`contract_of` `9e4b6d2f8a17`) |
| `d7a3f9c1b5e2` | übernommene Mails (`mail_ref`) |
| `f1c5a9e3d7b4` | Meldender `system`, Nachrichtenart `mail`, Grund `mail_paused` mit seinem Ziel; die Prüfungen erst `NOT VALID` (`contract_of` `9e4b6d2f8a17`) |
| `b6f2d8a4c1e7` | Eingang der Team-Postfächer |
| `c2e8a4f6b9d3` | Suchindex über Nachrichten von Personen und Mails, **gebaut mit `CONCURRENTLY`** außerhalb der Transaktion der Migration; validiert die Prüfungen aus `f1c5a9e3d7b4` |
| `e5b1c7d3f9a2` | ein Index der Übernahmen, übersprungene Mails eines Abrufs |
| `a9d4e2f6c8b1` | `mailbox.ai_access` (Standard aus) |
| `c5e7a9b1d3f6` | der Lauf eines Entwurfs (`mail_draft.run_id`) |
| `e7c3a1f5b9d2` | ob die Demo-Daten geladen wurden (`demo_load`, eine Zeile je Organisation) |

Elf davon ersetzen Bedingungen und tragen darum `contract_of` (in der Tabelle
genannt). Sie erweitern nur, was erlaubt ist: Jede Zeile, die vorher galt, gilt weiter,
und der alte Code schreibt weiter nur erlaubte Werte. `scripts/check_migrations.py`
prüft das gegen `RELEASED`.

Nicht auf 1.0.0 zurückgehen, sobald jemand TOTP eingeschaltet hat: 1.0.0 kennt die
TOTP-Tabellen nicht und meldet diese Personen nur mit dem Passwort an.

Archive aus 1.0.0 lassen sich einspielen, auch in eine laufende Installation; die
Migration hebt sie an.

### Einstellungen

Neu, alle optional und mit Standard; in beiden Compose-Dateien und im Chart, soweit
nicht anders gesagt:

| Einstellung | Standard | Wofür | Chart |
|---|---|---|---|
| `HERD_SESSION_IDLE_HOURS` | `24` (`0` = aus) | Sitzung endet nach so vielen Stunden ohne Nutzung | `api.sessionIdleHours` |
| `HERD_WRITE_RATE_PER_MINUTE` | `120` | Schreibaktionen je Person bzw. Agent und Minute, darüber 429 `rate.limited` | `writeLimit.perMinute` |
| `HERD_UPLOAD_RATE_PER_MINUTE` | `30` | Uploads (Anhänge, Importe) je Person und Minute | `writeLimit.uploadsPerMinute` |
| `HERD_CLAMAV_ADDRESS` | leer (aus) | `host:port` eines clamd; dann werden Anhänge und Importe vorher gescannt | `virusScan.clamavAddress`, `virusScan.egress` |
| `HERD_DATABASE_SSLMODE` | leer | `disable` … `verify-full`, gewinnt über `sslmode` in der URL | `database.sslMode` |
| `HERD_DATABASE_SSLROOTCERT` | leer | CA-Datei für `verify-ca`/`verify-full` (`verify-ca` ohne sie ist ein Startfehler) | `database.caSecret` |
| `HERD_INTERNAL_TOKEN_PREVIOUS` (`_FILE`) | leer | das alte interne Token während eines Wechsels (nur die API) | Schlüssel `previous` im Token-Secret |
| `HERD_MIGRATE_DATABASE_URL`, `HERD_MIGRATE_DATABASE_PASSWORD` (`_FILE`) | leer | Migrationsrolle (besitzt das Schema) | `database.migrate.url`, `database.migrate.existingSecret` |
| `HERD_DATABASE_RUNTIME_ROLE` | leer | Laufzeitrolle; Pflicht zusammen mit `HERD_MIGRATE_DATABASE_URL` | `database.migrate.runtimeRole` |
| `HERD_STORAGE` | `local` | `local` oder `s3` | `s3.enabled` |
| `HERD_S3_ENDPOINT`, `HERD_S3_REGION` (`us-east-1`), `HERD_S3_BUCKET`, `HERD_S3_PREFIX`, `HERD_S3_ACCESS_KEY_ID`, `HERD_S3_SECRET_ACCESS_KEY` (`_FILE`) | – | der S3-Speicher | `s3.endpoint`, `s3.region`, `s3.bucket`, `s3.prefix`, `s3.existingSecret` |
| `HERD_COLLAB_ADVERTISE_URL` | – | Adresse, unter der die API einen Collab-Prozess erreicht; **Pflicht für jeden Collab-Prozess**, in Rolle `all` und im Chart gesetzt | aus der Pod-IP |
| `HERD_BACKUP_UPLOAD_MAX_BYTES` | `2147483648` | größtes Archiv, das ein Inhaber hochlädt (nur API) | `backup.uploadMaxBytes` |
| `HERD_CALENDAR_IMPORT_MAX_BYTES` | `5242880` (5 MiB) | API und Worker: größte `.ics`-Datei eines Imports und größte Antwort eines Abos (1 KiB bis 100 MiB) | `calendar.importMaxBytes` |
| `HERD_CALENDAR_PARSE_CPU_SECONDS` | `20` | API und Worker: CPU-Sekunden des Kindprozesses, der eine Datei liest (Import, Abo, eine Seite CalDAV; 1 bis 300) | `calendar.parseCpuSeconds` |
| `HERD_CALENDAR_ALLOWED_HOSTS` | leer | API und Worker: private Hosts (Namen oder CIDR, kommagetrennt), die ein Abo oder ein CalDAV-Konto nennen darf; ein CalDAV-Server darunter auch über `http://` | `calendar.allowedHosts` |
| `HERD_CALENDAR_SUBSCRIPTION_MINUTES` | `60` | nur Worker: Minuten zwischen zwei Abrufen eines Abos (15 bis 1.440) | `calendar.subscriptionMinutes` |
| `HERD_CALENDAR_SYNC_MINUTES` | `5` | nur Worker: Minuten zwischen zwei Abgleichen eines verbundenen Kontos (1 bis 1.440) | `calendar.syncMinutes` |
| `HERD_DRIVE_READ_MAX_BYTES` | `5242880` (5 MiB) | API und (seit M11 Task 17) Worker: das meiste einer Drive-Datei, das für eine Übernahme als Seite oder von `read_drive_file` gelesen wird (Googles Export oder die Datei, entpackt gezählt; 64 KiB bis 25 MiB, darüber 413 `drive.file_too_large`) | `drive.readMaxBytes` |
| `HERD_DRIVE_MAX_READS_PER_RUN` | `30` | nur Worker: so viele Aufrufe von `search_drive` und `read_drive_file`, die Google gefragt haben, macht ein Lauf eines Agenten höchstens (Werkzeugaufrufe, nicht Anfragen an Google) (1 bis 1.000; danach `drive.reads_exhausted`, M11 Task 17) | `drive.maxReadsPerRun` |
| `HERD_MAIL_MAX_READS_PER_RUN` | `50` | nur Worker: so oft fragt ein Lauf eines Agenten ein Postfach mit `search_mail` und `read_mail` höchstens (1 bis 1.000; danach `mail.reads_exhausted`, M11 Task 18) | `mail.maxReadsPerRun` |
| `HERD_MAIL_MAX_BYTES` | `26214400` (25 MiB) | größter Anhang, den der Kindprozess aus einer Mail herausschreibt, und größte Mail (1 MiB bis 30 MiB: bis dahin liest der Kindprozess jede Mail, die er annimmt, auch eine aus lauter kurzen Zeilen, in seinen CPU-Sekunden und seinem Speicher; gemessen höchstens gut 3 CPU-Sekunden und 180 MiB bei 30 MiB); seit M11 Task 12 auch die größte Mail, die API und Worker lesen und deren Anhang die API lädt (darüber 422 `mail.too_large`) | `mail.maxBytes` |
| `HERD_MAIL_PARSE_CPU_SECONDS` | `10` | CPU-Sekunden des Kindprozesses, der eine Mail liest oder einen Anhang herausschreibt (1 bis 300, darüber 422 `mail.too_costly`); API und Worker lesen sie seit M11 Task 12 bzw. 15b beim Lesen einer Mail | `mail.parseCpuSeconds` |
| `HERD_MAIL_TEXT_FETCH_BYTES` | `2097152` (2 MiB) | API und Worker: so viel einer Mail wird geholt, um sie zu zeigen (64 KiB bis 8 MiB); eine größere erscheint gekürzt, ihre Anhänge vielleicht nicht alle (M11 Task 12) | `mail.textFetchBytes` |
| `HERD_MAIL_SEND_PER_DAY` | `200` | API und (seit M11 Task 19) Worker: so viele Mails sendet ein Postfach in 24 Stunden, von Personen und Agenten zusammen (1 bis 10.000; darüber 429 `mail.send_limited`); daneben fest 10 in 10 Minuten (M11 Task 13) | `mail.sendPerDay` |
| `HERD_MAIL_MAX_SENDS_PER_RUN` | `5` | nur Worker: so viele Mails sendet ein Lauf eines Agenten mit `send_mail` höchstens (1 bis 100; danach `mail.sends_exhausted`, M11 Task 19) | `mail.maxSendsPerRun` |
| `HERD_MAIL_POLL_MINUTES` | `5` | nur Worker: Minuten zwischen zwei Abrufen eines Team-Postfachs mit eingeschaltetem Eingang (1 bis 1.440; M11 Task 15b) | `mail.pollMinutes` |
| `HERD_MAIL_ALLOWED_HOSTS` | leer | API und Worker: Mailserver im eigenen Netz oder auf einem anderen Port als 993, 143, 465 und 587 (Namen oder private Netze in CIDR, kommagetrennt), die ein IMAP- oder SMTP-Host sein oder auflösen darf; leer: nur öffentliche Adressen auf diesen vier Ports. Metadaten- und Link-local-Adressen nie. IMAP und SMTP gehen nicht über `HERD_AI_EGRESS_PROXY`; die API liest sie seit M11 Task 11 beim Verbinden, Ändern und Prüfen eines Postfachs | `mail.allowedHosts`, `mail.egress` |
| `HERD_DEMO_ENABLED` | `true` | nur API: ob die Eigentümerin unter Verwaltung → Sicherung die Demo-Daten laden darf; `false`: der Abschnitt fehlt, die Routen antworten 404 (Schlusspaket Task 3) | `demo.enabled` |

- **Entfernt: `HERD_COLLAB_URL`.** Die API wählt die Collab-Instanz je Seite aus den
  angemeldeten Instanzen. Wer Collab-Prozesse selbst startet, setzt bei jedem
  `HERD_COLLAB_ADVERTISE_URL`; ohne sie endet der Prozess mit Exit-Status 2.
- **Der Kalender braucht keine Pflichteinstellung.** Er nutzt, was es schon gibt:
  `HERD_SECRET_KEY` (ohne ihn kein Abo, kein verbundenes Konto, kein Feed „nur
  belegt“), `HERD_PUBLIC_URL` (Weiterleitungs-URI der Google-App, Verweis in Kopien)
  und `HERD_AI_EGRESS_PROXY` (der Weg nach außen).
- **Der Worker braucht die Kalender-Einstellungen auch**, nicht nur die API: Abos und
  verbundene Kalender laufen dort. Der getrennte Worker (`compose.nodes.yml`, Chart)
  bekommt außerdem `HERD_PUBLIC_URL`. Wer eigene Compose-Dateien oder Manifeste
  pflegt, trägt beides nach. Collab liest keine davon.
- **Eine Freigabe in `HERD_CALENDAR_ALLOWED_HOSTS` gilt für Abos und CalDAV zugleich:**
  Jede Person mit dem Recht, Kalender zu verbinden, darf einen dort gelisteten Host als
  CalDAV-Server nennen, lesend und schreibend, auch über `http`
  ([`SICHERHEIT.md`](SICHERHEIT.md)).
- **Drive und Mail brauchen keine Pflichteinstellung.** Sie nutzen `HERD_SECRET_KEY`
  (ohne ihn keine Verbindung und kein Postfach) und `HERD_PUBLIC_URL` (Rückrufadressen
  der Google-Apps). Die Grenzen des Lesens und Sendens, `HERD_MAIL_ALLOWED_HOSTS` und
  `HERD_DRIVE_READ_MAX_BYTES` brauchen API **und** Worker mit denselben Werten, den
  Abstand des Eingangs und die Grenzen je Lauf nur der Worker; Collab liest keine.
- Ein leerer Wert von `HERD_DATABASE_PASSWORD_FILE` gilt jetzt als nicht gesetzt,
  ein leerer Wert von `HERD_BACKUP_DIR` als `/backups`.
- **Die API bekommt jetzt auch `HERD_BACKUP_SCHEDULE` und die drei `HERD_BACKUP_KEEP_*`**
  (beide Compose-Dateien, der Hostinger-Stack, im Chart aus `backup.schedule` und
  `backup.keep*`), damit Verwaltung → Sicherung den Plan zeigt, der gilt. Wer eigene
  Manifeste pflegt, gibt sie der API mit denselben Werten wie dem Sicherungsdienst.
- Der Hostinger-Stack reicht von den neuen Einstellungen nur
  `HERD_BACKUP_UPLOAD_MAX_BYTES` durch; für die übrigen gelten dort die Standards
  ([`HOSTINGER.md`](HOSTINGER.md#kalender)).

### Netz und Proxy

- **Ausgehende Verbindungen:** Für Abos, Google und CalDAV brauchen Worker und API
  den Weg nach außen (oder zum Proxy). Im Chart mit `networkPolicy.enabled` gibt
  `networkPolicy.aiEgress` ihn frei.
- **Mailserver:** API und Worker erreichen IMAP und SMTP direkt über TCP auf 993, 143,
  465 und 587, nie über `HERD_AI_EGRESS_PROXY`; private Adressen und andere Ports nur,
  wenn `HERD_MAIL_ALLOWED_HOSTS` sie nennt. Im Chart mit `networkPolicy.enabled` gibt
  `mail.egress` diese Ports frei (eine eigene NetworkPolicy; eng fassen oder `[]`).
  Google Drive und Gmail gehen wie der Kalender über `networkPolicy.aiEgress`.
- **Feeds:** Ein Reverse-Proxy vor der App muss den Kopf `Authorization` an
  `/api/calendar/feeds/…` durchreichen.
- **Große Importe:** Ein Import bis zur Grenze kann länger dauern als die übliche
  Lesezeit eines Proxys (60 Sekunden). Für `/api/calendars/*/import` die Lesezeit
  erhöhen ([`KALENDER.md`](KALENDER.md#import)).
- **Sicherungsarchive hochladen:** Ein Proxy muss Uploads bis
  `HERD_BACKUP_UPLOAD_MAX_BYTES` durchlassen.

### Metriken und Alarme

Neu aus M10, alle ohne Inhalte in den Labels (nur Ausgänge, Arten, Codes, Zustände
und Anbieter):

| Metrik | Wo | Bedeutung |
|---|---|---|
| `herd_calendar_window_too_dense_total` | API, Worker | abgelehnte, zu dichte Zeiträume |
| `herd_calendar_freebusy_limited_total` | API, Worker | Abfragen der Verfügbarkeit über der Grenze |
| `herd_calendar_import_skipped_total{code}` | API | ausgelassene Termine eines Imports je Code |
| `herd_calendar_feed_requests_total{outcome}` | API | Abrufe von Feeds |
| `herd_calendar_reminders_total{outcome}` | Worker | zugestellte, übersprungene, gelöschte und zurückgestellte Erinnerungen |
| `herd_calendar_reminder_lag_seconds` | Worker | wie lange die älteste fällige Erinnerung wartet |
| `herd_calendar_subscription_fetches_total{outcome}` | Worker | Abrufe von Abos |
| `herd_calendar_sync_rounds_total{provider,outcome}` | Worker | Runden des Abgleichs je Anbieter |
| `herd_calendar_sync_events_total{kind}` | Worker | was die Runden mit Terminen taten |
| `herd_calendar_sync_lag_seconds` | Worker | wie lange das älteste fällige Konto wartet |
| `herd_calendar_accounts{provider,state}` | Worker | verbundene Konten je Anbieter und Zustand |
| `herd_calendar_links_too_large` | Worker | verknüpfte Kalender, die zu groß sind |

Vier neue Alarme in der PrometheusRule des Charts, je als Warnung:
`HerdCalendarSyncFailing`, `HerdCalendarSyncLag`, `HerdCalendarRemindersLate` und
`HerdCalendarSubscriptionsFailing`. Was sie melden und was dann zu tun ist:
[`KALENDER.md`](KALENDER.md#betrieb). Jede gescheiterte Runde des Abgleichs und jeder
gescheiterte Abruf eines Abos schreibt eine Logzeile mit ID und Code
(`calendar.sync_round_failed`, `calendar.fetch_round_failed`).

Neu aus M11, ebenso ohne Inhalte (nie eine Adresse, ein Betreff, ein Datei- oder
Ordnername, ein Host):

| Metrik | Wo | Bedeutung |
|---|---|---|
| `herd_drive_calls_total{op,outcome}` | API, Worker | Anfragen an Google Drive |
| `herd_drive_accounts{state}` | Worker | Drive-Verbindungen je Zustand |
| `herd_mail_provider_calls_total{provider,op,outcome}` | API, Worker | Aufrufe eines Mailservers bzw. von Gmail |
| `herd_mail_parse_total{outcome}` | API, Worker | Mails, die ein Lesekind las |
| `herd_mail_sends_total{outcome}` | API, Worker | Sendungen: `sent`, `failed`, `unknown`, `limited` |
| `herd_mail_intake_total{outcome}` | Worker | was der Eingang mit einer Mail tat |
| `herd_mailboxes{state}` | Worker | Postfächer je Zustand |
| `herd_mail_poll_lag_seconds` | Worker | wie lange das älteste fällige Team-Postfach mit Eingang wartet |
| `herd_mail_gate_waiting` | API, Worker | Aufrufe, die auf einen Platz im Tor zu den Mailservern warten |

Fünf neue Alarme, je als Warnung: `HerdMailPollLagging`, `HerdMailboxesFailing`,
`HerdMailSendUnknown`, `HerdMailIntakeSkipping` und `HerdDriveAccountsFailing`
([`MAIL.md`](MAIL.md#betrieb), [`DRIVE.md`](DRIVE.md#betrieb)).

### Was sich am Verhalten ändert

Aus M9b:

- **Datenbankrolle `herd_owner`** (Compose, Hostinger, Chart mit eigenem PostgreSQL):
  kein Schritt von Hand. Beim ersten Start nach dem Update legt `db-owner` die Rolle
  an, erzeugt ihr Passwort und übergibt ihr die Datenbank, das Schema `public` und
  alles darin; die App verbindet sich danach als `herd_owner`. Wer im Chart
  `database.existingSecret` mit dem eigenen PostgreSQL nutzt, legt dort vorher den
  Schlüssel `owner-password` an, sonst startet der Migrations-Job nicht. Wer selbst
  als Superuser einspielen muss: `--allow-superuser`, nur mit Archiven aus der eigenen
  Installation.
- **Kürzere Sitzungen:** Eine Sitzung endet jetzt auch nach 24 Stunden ohne Nutzung
  (vorher nur nach 7 Tagen). Wer das nicht will: `HERD_SESSION_IDLE_HOURS=0`.
- **Schreibgrenze:** Mehr als 120 Schreibaktionen einer Person in einer Minute (30
  Uploads) beantwortet die API mit 429 `rate.limited` und `Retry-After`. Eigene
  Skripte, die in Massen schreiben, warten den `Retry-After` ab. Agenten und `/mcp`
  zählen wie Personen.
- **Anmeldung mit 202:** Für eine Person mit TOTP antwortet `POST /api/auth/login` mit
  202 und öffnet noch keine Sitzung; der zweite Schritt ist `POST
  /api/auth/login/second-factor`. Skripte nehmen ein Konto ohne TOTP oder ein
  Zugangstoken.
- **TOTP-Sperre:** 10 falsche Codes in 24 Stunden sperren den zweiten Faktor der
  Person für eine Stunde. Ein Admin hebt die Sperre mit „Zwei-Faktor zurücksetzen“
  auf.
- **OAuth-Apps: neue Rückrufadresse eintragen.** Jede OAuth-App (Konnektoren, M8) hat
  jetzt ihre eigene Rückrufadresse `<HERD_PUBLIC_URL>/api/ai/oauth/<id>/callback`; ihre
  Karte in der Verwaltung zeigt sie. Sie muss beim Anbieter eingetragen werden. Die
  alte gemeinsame Adresse beendet nur noch Abläufe, die mit ihr begonnen haben; neue
  Verbindungen scheitern, bis die neue Adresse eingetragen ist. Apps von vor dem
  Update haben keinen Aussteller: Ein gesendetes `iss` wird erst verglichen, wenn ein
  Admin ihn einträgt ([`MCP.md`](MCP.md)).
- **Verknüpfen eines Anbieters** verlangt das Passwort oder eine frische Anmeldung
  über einen schon verknüpften Anbieter.
- **Eigene Collab-Prozesse:** `HERD_COLLAB_URL` entfernen, `HERD_COLLAB_ADVERTISE_URL`
  setzen. Rolle `all`, Compose und das Chart erledigen das selbst.
- **Sicherung in der Verwaltung braucht das Sicherungsverzeichnis in API und Worker.**
  Compose und der Hostinger-Stack hängen das Volume `backups` ein. Im Chart nur, wenn
  sich die PVC teilen lässt (`ReadWriteMany` oder `backup.persistence.existingClaim`);
  sonst zeigt die Seite keine Archive und „Jetzt sichern“ endet mit `backup.io`
  ([`SICHERUNG.md`](SICHERUNG.md#in-der-verwaltung)).
- **Werkzeuge für das Einspielen im Betrieb:** `pg_restore` und `psql` mindestens
  16.10 bzw. 17.6, sonst lehnt `--replace` mit `restore.tools_too_old` ab. Das Image
  bringt passende Werkzeuge mit.
- **Getrennte Datenbankrollen (optional):** Mit ihnen lehnt die Verwaltung das
  Einspielen ab (`restore.not_schema_owner`); eingespielt wird dann auf der
  Kommandozeile mit der Migrationsrolle
  ([`SICHERUNG.md`](SICHERUNG.md#getrennte-datenbankrollen-seit-m9b-optional)).
- **Virenscan:** Mit `HERD_CLAMAV_ADDRESS` werden Uploads abgelehnt, solange clamd
  nicht antwortet. Hochgeladene Sicherungsarchive werden nicht gescannt.

Aus M10:

- **Abgleich und Feeds sind aus, bis die Verwaltung sie einschaltet.** Kalender,
  Termine, Einladungen, Erinnerungen, Import, Export und Abos gibt es sofort.
- **Agenten bekommen acht neue Werkzeuge**, jeder mit seiner Stufe. Wer sie einem
  Agenten nicht geben will, sperrt sie unter „Werkzeugfreigaben“. In die Kalender
  eines Bereichs schreibt ein Agent nur, wo der Bereich Agenten direkt schreiben
  lässt; in die Kalender des persönlichen Bereichs einer Person nur in der
  Direktnachricht allein mit ihr und nach ihrer Freigabe.
- **Schon ausgestellte Zugangstoken lesen ab dem Update auch Kalender** über `/mcp`:
  die Kalender der Bereiche des Tokens, denen die Person angehört; private Termine nur
  als „belegt“; keine verknüpften Kalender. Ein persönliches Token für alle Bereiche
  liest auch den eigenen persönlichen Kalender. Wer das nicht will, gibt dem Token
  einen engeren Umfang oder sperrt die drei Werkzeuge
  ([`MCP.md`](MCP.md#kalender-nur-lesend)).
- **Frühere Antworten von Agenten tragen die Richtlinie dessen mit, was ihr Lauf
  gelesen hat.** Lässt die KI-Richtlinie eines solchen Bereichs die Verbindung nicht
  mehr zu, wird die Antwort im Verlauf weggelassen, wo sie bisher mitging. Antworten
  von vor dem Update aus Läufen, denen Gedächtnis gegeben war, tragen dessen Bereiche
  nicht.
- **Archivieren leert einen Kalender sofort**, auch das Beenden eines Abos: Seine
  Termine werden für alle gelöscht, mit Einladungen, Antworten, Erinnerungen und
  Benachrichtigungen. Der Dialog sagt es vorher. Ein verknüpfter Kalender wird erst
  gelöst, dann archiviert. Was jemand im selben Augenblick noch hineinschrieb, löscht
  die nächste Aufräumrunde des Workers.
- **In einem verknüpften Kalender schreibt nur die Person, der die Verknüpfung
  gehört**, auch ein Admin nicht: Der Termin ginge in ihrem Namen an ihren Anbieter.
- **Admins haben fremde Team- und persönliche Kalender nicht in ihren Listen.** Sie
  erreichen sie nur über den Bereich, und das steht im Audit; ebenso der Blick in
  einen privaten Termin kraft Admin-Recht.
- **Falsche Feed-Tokens zählen wie falsche Anmeldungen** je Absenderadresse
  (`HERD_LOGIN_IP_RATE_LIMIT_PER_MINUTE`) und je Feed.
- **Je Prozess schreibt ein Import zugleich.** Wer keinen Platz bekommt, erhält 429
  `calendar.import_busy` mit `Retry-After`.
- **Ein Konto, dessen gespeicherter Zugang sich nicht mehr entschlüsseln lässt** (eine
  Wiederherstellung ohne den alten `HERD_SECRET_KEY`), muss neu verbunden werden. Ohne
  `HERD_SECRET_KEY` scheitert jeder Abgleich.

Aus M11:

- **Drive und Mail sind aus, bis die Verwaltung sie einschaltet**, und erst danach
  verbinden Personen und Moderierende Ablagen und Postfächer. Ein Postfach liest kein
  Agent, bis seine Person es ihren Agenten öffnet (Standard aus).
- **Agenten bekommen sieben neue Werkzeuge**, `send_mail` immer nur mit Freigabe; wer
  sie einem Agenten nicht geben will, sperrt sie unter „Werkzeugfreigaben“.
- **Die Marke „von außen“:** Ein Lauf, der eine Mail, eine aus einer Mail entstandene
  Aufgabe oder eine Nachricht der Art `mail` liest, wartet für jedes direkte Schreiben
  (Aufgaben anlegen, kommentieren, Status setzen, Gedächtnis, Nachrichten, Seiten) auf
  Freigabe. In einem Bereich mit eingeschaltetem Eingang trifft das fast jeden Lauf,
  der Aufgaben liest; der Schalter des Eingangs sagt es.
- **Die Aufgaben des Eingangs lesen alle Leser des Bereichs**, auch wenn das Postfach
  selbst erst ab der Rolle Autor lesbar ist; in einem offenen Bereich jede Person.
- **Schon ausgestellte Zugangstoken** bekommen nichts aus Drive und Mail: `/mcp` bietet
  davon nichts, und `read_ticket`/`read_page` nennen dort weder Drive-Verweise noch die
  Mail einer Aufgabe.
- **Neue Gründe in der Aktivität:** `drive_reconnect` und `mail_paused` (eine
  Verbindung oder ein Postfach muss neu verbunden werden, ein Postfach wurde angehalten,
  sein Eingang erreichte die Stundengrenze), an die Besitzerin oder die Moderierenden.
- **Viele zugleich:** Je Prozess fragen höchstens 8 Aufrufe zugleich Mailserver, 4
  warten; wer keinen Platz bekommt, erhält 429 `mail.busy` (unten).

## Bekannte Grenzen

- **Echtes Google ist nicht geprüft** (oben, Fragen J6 und J1): weder der Abgleich der
  Kalender noch Drive noch Gmail. Solange die Google-App einer Organisation bei Google
  auf „Testen“ steht, beendet Google außerdem jeden Zugang nach sieben Tagen; ob Google
  die Apps für `drive.readonly` und `gmail.readonly` prüfen muss (außerhalb des eigenen
  Workspace), ist offen (J1).
- **Nextcloud von Hand nicht geprüft.** CalDAV ist gegen einen Stub und in der CI
  gegen Radicale geprüft; die Probe von Hand gegen Nextcloud steht aus
  ([`demo/m10.md`](demo/m10.md)).
- **Die ganze Wochenansicht verfehlt ihr Ziel knapp.** Je Aufruf ist das Ziel
  erfüllt (eine Seite der Woche p95 80 bis 103 ms, Ziel unter 300 ms). Die ganze
  Woche mit allen Seiten, die die Kalenderseite im Messbestand nacheinander lädt, lag
  bei p95 294 bis 350 ms. Eine Abhilfe ist nicht gebaut
  ([Steckbrief](STECKBRIEF.md#kalender-m10)).
- **Was der Kalender nicht kann**, jeweils mit Grund in
  [`KALENDER.md`](KALENDER.md#was-es-noch-nicht-gibt): eine unterlegene Fassung
  zurückschreiben; CalDAV-Server ohne `sync-collection`; Einladungen über CalDAV oder
  als eigene E-Mail verschicken (auch M11 bringt das nicht); Termine mit der Maus verschieben;
  über `/mcp` freie Zeiten suchen oder schreiben; Push von Google (Änderungen von dort
  kommen nach höchstens `HERD_CALENDAR_SYNC_MINUTES`); Microsoft 365; Räume und
  Ressourcen; geteilte Verbindungen eines Teams.
- **Beim Trennen eines Kontos** werden höchstens 50 Kopien von Einladungen sofort beim
  Anbieter gelöscht; was darüber hinausgeht, bleibt dort.
- **Noch nicht enthalten aus M5:** Embeddings, hybride Suche, Docling (M5 Tasks 8 bis
  11). Aus Drive werden darum PDF und Office noch nicht als Seite übernommen.
- **Was Drive und Mail nicht können**, mit Grund in [`DRIVE.md`](DRIVE.md) und
  [`MAIL.md`](MAIL.md): Microsoft-Postfächer (Microsoft 365, Outlook.com) und IMAP über
  OAuth; Ordner, Markierungen, ausgehende Anhänge und Bcc in der Ansicht; Mails,
  Drive-Inhalte oder Titel von Verweisen in der internen Suche; einzeln verwiesene
  Dateien im Inhalt durchsuchen; ein Team-Postfach durch Agenten lesen; andere Ablagen
  als Google Drive.
- **Mail unter Last verfehlt zwei Ziele** (gemessen, [Steckbrief](STECKBRIEF.md#e-mail-m11)):
  20 Personen, die zugleich ihre Mail öffnen, bekamen 8 von 200 Mal 429 `mail.busy`;
  8 hängende Mailserver halten alle Plätze eines Prozesses 15 Sekunden. Eine Runde
  des Eingangs wartet auf ihr langsamstes Postfach. Die Abhilfen stehen im Steckbrief,
  gebaut ist keine. Google Drive und Gmail sind nicht gemessen.
- **Nicht ausgeführt in der Entwicklungsumgebung** (kein Docker, kein Cluster):
  `smoke.sh` mit `SMOKE_NODES=1` und `SMOKE_S3=1`, die Abläufe zum Einspielen in
  Compose und Kubernetes, Collab-Instanzen als eigene Pods, getrennte Rollen in einem
  echten Deployment. Diese Prüfungen stehen in der CI.
- Hochgeladene Archive löscht die Oberfläche nicht, und die Aufbewahrung räumt sie
  nicht auf.
- Mit mehreren API-Pods läuft „Einspielen“ in dem Pod, der die Anfrage annahm; wird er
  vor der Wartung beendet, ist der Versuch verloren (nichts halb getan).
- Eine Collab-Adresse aus einer IPv6-Pod-IP bildet das Chart nicht.
- Die vier übrigen ASVS-Lücken sind dokumentierte Abweichungen: V5.4.3 ohne
  eingestellten Scanner, V6.3.3 (TOTP ist freiwillig), V12.3.3 und V12.3.4 (TLS
  zwischen API und Collab-Prozess).
- Gemessen und nicht gemessen: [`STECKBRIEF.md`](STECKBRIEF.md).
