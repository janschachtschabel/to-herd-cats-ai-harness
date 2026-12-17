# to-herd-cats-ai: nächste Freigabe (noch nicht veröffentlicht)

**Als Notiz vorbereitet:** Was hier gesammelt ist, steht für den Betrieb geordnet in
[`RELEASE-1.1.0.md`](RELEASE-1.1.0.md) (vorbereitet, nicht veröffentlicht).

Diese Notiz sammelt, was nach dem Stand von [`RELEASE-1.0.0.md`](RELEASE-1.0.0.md)
(Code-Stand `b8f7ce4`, Alembic-Revision `9e4b6d2f8a17`) dazugekommen ist: M9b Tasks 12
bis 16 und 18, die Nacharbeiten an der Hostinger-Installation (Task 19), M10 (Kalender,
Tasks 1 bis 24), M11 (Google Drive und E-Mail, Tasks 1 bis 24) und die Fix-Wellen nach
den Reviews.

**Niemand steigt von 1.0.0 im Betrieb um.** Der Stand 1.0.0 wurde nie veröffentlicht
(kein Tag, kein Image, kein Chart) und nach Wissen des Projekts nirgends betrieben, nur
in Entwicklung und Tests gebaut. Einen Rollout, in dem Prozesse von 1.0.0 gegen die
neue Datenbank laufen, gibt es darum nicht. Die Hinweise zum Update unten beschreiben,
was ein selbst gebauter Stand von 1.0.0 beim Wechsel träfe; die Migrationen bleiben
nach den Regeln des Projekts trotzdem rückwärtsverträglich (nur erweiternd).

**Noch keine Freigabe.** Der Tag `v1.0.0` ist nie veröffentlicht worden, und Jan hat
entschieden, dass der Freigabe-Tag erst kommt, wenn die ganze App fertig ist. Bis
dahin gilt:

- `pyproject.toml`, Chart-`version` und `appVersion` stehen weiter auf **1.0.0**;
  `backend/alembic/RELEASED` nennt weiter `9e4b6d2f8a17`. Erst beim Tag wird
  `RELEASED` auf den dann aktuellen Head gesetzt (`release.yml` prüft das).
- Es gibt noch **kein veröffentlichtes Image** unter `ghcr.io/<owner>/to-herd-cats-ai`
  und kein Chart unter `oci://ghcr.io/<owner>/charts`. Die Hostinger-Datei
  (`docker-compose.yml`, `HERD_IMAGE_TAG=1.0`) kann deshalb erst nach der ersten
  veröffentlichten Freigabe ein Image laden; bis dahin baut man das Image selbst
  (`docker build`, [`INSTALLATION.md`](INSTALLATION.md#docker-compose-auf-einem-eigenen-server)).
- Auch `RELEASE-1.0.0.md` ist nicht endgültig; beide Notizen werden zur Freigabe
  zusammengeführt.
- Auf dem Arbeitszweig liegt außerdem der Anfang von M10 (Kalender, Tasks 1 bis 6, 7a,
  7b, 8a, 8b, 9, 10, 11, 12a, 12b, 13a, 13b, 13c, 14, 15, 16, 17, 18, 20, 21 und 22, [`KALENDER.md`](KALENDER.md); Task 9, die Überlagerungen, bringt keine
  Migration und keine Einstellung; Task 10 ist die Kalenderseite unter „Arbeit“, Task 11
  der Termin-Dialog mit Serien-Editor und Einladungen, beide ohne Migration; Task 5
  bringt Verfügbarkeit, Terminsuche und die Zeitzone im Profil; Task 6 sind die
  Erinnerungen, die der Worker feuert; Task 7b Import und Export von `.ics`-Dateien mit
  den Einstellungen `HERD_CALENDAR_IMPORT_MAX_BYTES` und
  `HERD_CALENDAR_PARSE_CPU_SECONDS`, nur API; in beiden Compose-Dateien und im Chart als
  `calendar.importMaxBytes` und `calendar.parseCpuSeconds`; je API-Prozess schreibt ein
  Import zugleich, wer keinen Platz bekommt, erhält 429 `calendar.import_busy`; eine
  exportierte Ausnahme ist ein einzelnes Vorkommen ihrer Serie; Task 8a Feeds für
  Thunderbird, Apple Kalender und Nextcloud, `GET /api/calendar/feeds/<id>.ics` mit HTTP
  Basic, hinter dem neuen Schalter `feeds_enabled` der Kalender-Einstellungen, Standard
  aus, ohne neue Einstellung; Ausschalten beendet alle Feeds, je Feed 30 Abrufe in
  10 Minuten; ein Reverse-Proxy muss den Kopf `Authorization` dorthin durchreichen;
  Task 8b Abos von
  `.ics`-Adressen, die der Worker in einer eigenen Schleife abruft, mit den
  Einstellungen `HERD_CALENDAR_ALLOWED_HOSTS` (API und Worker) und
  `HERD_CALENDAR_SUBSCRIPTION_MINUTES` (Worker), im Chart `calendar.allowedHosts` und
  `calendar.subscriptionMinutes`; die Import-Grenzen bekommt jetzt auch der Worker;
  Metrik `herd_calendar_subscription_fetches_total{outcome}`;
  Task 12a bringt Task 5 und 6 in die Oberfläche:
  Verfügbarkeit und „Zeit finden“ im Termin-Dialog, eigene Erinnerungen am Termin,
  Überlagerungen je Art abschaltbar, die Kalenderseite in der Zeitzone des Profils
  (sie nennt die Zone), dazu `except_event` an Verfügbarkeit und Terminsuche, damit
  der geänderte Termin niemanden belegt; ohne Migration und ohne Einstellung;
  Task 12b bringt Task 7b, 8a und 8b in die Oberfläche: Kalender anlegen, bearbeiten
  und archivieren, Import mit Ergebnis und Export als Link, Abos (nur ihr Host wird
  gezeigt), Feeds mit dem Token genau einmal, und die Seite „Kalender-Einstellungen“
  der Verwaltung (`/admin/calendar`) für Abgleich und Feeds; Abos und externe Kalender
  sind in der Oberfläche nur zu lesen; ohne Migration und ohne Einstellung; Task 18
  gibt Agenten vier lesende Kalender-Werkzeuge, `list_calendars`, `list_events`,
  `read_event` und `find_free_time`, Stufe 1, ohne Migration und ohne Einstellung: der
  Werkzeugkatalog hat jetzt 26 Werkzeuge; jeder Agent hat sie mit seiner Stufe, wer sie
  einem Agenten nicht geben will, sperrt sie unter „Werkzeugfreigaben“; ihre
  Abfragen freier Zeit zählen unter einem eigenen Schlüssel der Läufe,
  `long:freebusy-agent:…`, 30 in 10 Minuten; eine frühere Antwort eines Agenten im
  Verlauf, in `read_conversation` und `search_past_runs` nimmt jetzt die Richtlinie
  und den Datenstandort dessen mit, was ihr Lauf gelesen und bei seiner Übernahme
  bekommen hat: lässt die Richtlinie eines solchen Bereichs die Verbindung nicht mehr
  zu, wird die Antwort weggelassen, wo sie bisher mitging; Antworten von vor dem
  Update aus Läufen, denen Gedächtnis gegeben war, tragen dessen Bereiche nicht, ihr
  Journal hält keine Übernahme; Task 20 bietet über `/mcp` jedem Token, auch einem
  `read`-Token und einem Agenten-Token, `list_calendars`, `list_events` und
  `read_event` an, ohne Migration und ohne Einstellung: nur Kalender der Bereiche des
  Tokens, denen die Person angehört, private Termine immer nur „belegt“, keine
  Termine, die sie nur als Eingeladene sieht, keine gespiegelten Kalender, kein
  `find_free_time` und kein Schreiben ([`MCP.md`](MCP.md#kalender-nur-lesend)); wer
  das einem externen Agenten nicht geben will, sperrt die drei Werkzeuge unter
  „Werkzeugfreigaben“; schon ausgestellte Token lesen damit ab dem Update auch
  Kalender, ein persönliches Token für alle Bereiche auch den eigenen persönlichen
  Kalender der Person, private Termine nur als „belegt“; wer das nicht will, gibt dem
  Token einen engeren Umfang; Task 13b ist der Kern des Abgleichs verbundener
  Kalender, noch ohne Anbieter und ohne Oberfläche, mit der Einstellung
  `HERD_CALENDAR_SYNC_MINUTES` (Worker, Standard 5; im Chart `calendar.syncMinutes`)
  und den Metriken `herd_calendar_sync_rounds_total{outcome}` (seit Task 21
  `{provider,outcome}`) und
  `herd_calendar_sync_events_total{kind}`; ein Termin, dessen Organisatorin
  anderswo ist, antwortet auf Änderungen außer „belegt“ mit 409
  `event.organised_elsewhere`; Task 13c bringt die Routen dazu, ohne Oberfläche:
  Konten verbinden, Kalender wählen und lösen, Modus, „Jetzt abgleichen“,
  Konfliktliste, Benachrichtigung `calendar_sync`, Anhalten mit Schalter und Person
  und durch die Person selbst (`PUT /api/calendar/accounts/{id}`, das weder Schalter
  noch Stand fortsetzen), höchstens fünf Konten je Person (409
  `calendar_sync.account_limit`), höchstens 30 Anfragen an den Anbieter je Person in
  zehn Minuten (429 `calendar_sync.remote_limited`), die Übersicht und die
  Kalender-Apps der Verwaltung unter `/api/admin/calendar/…`; jede Änderung an einem
  Konto gibt die Lease einer laufenden Runde frei, das Leeren eines Kalenders kostet
  wenige Anweisungen und ein Outbox-Ereignis `calendar.emptied`;
  ein verbundener Kalender wird erst nach dem Lösen archiviert (409
  `calendar.unlink_first`), und ändert sich ein Endpunkt einer Kalender-App, behalten
  ihre Zugänge Konto und Kalender, verlieren aber ihre Tokens, wo Task 13a sie
  löschte; Task 15 bringt den Anbieter CalDAV, ohne Migration und ohne neue
  Einstellung: der Worker gleicht CalDAV-Konten jetzt wirklich ab, `POST
  /api/calendar/accounts/caldav/discovery` findet den Server ohne Zugangsdaten, und
  das Verbinden fragt den Server vorher (ein Server ohne `sync-collection` wird
  abgelehnt, ein Kalender auf einem zweiten Host muss bestätigt werden); `http://`
  geht nur noch für Hosts in `HERD_CALENDAR_ALLOWED_HOSTS` (sonst 422
  `calendar_sync.origin_not_https` statt `connector.origin_invalid`); API und Worker
  brauchen dafür ausgehende Verbindungen zu den CalDAV-Servern (oder dem Proxy), mit
  `networkPolicy.enabled` über `networkPolicy.aiEgress`; die Termine einer Seite liest
  ein Kindprozess unter den Grenzen des Imports, `HERD_CALENDAR_PARSE_CPU_SECONDS`
  gilt also auch im Worker für CalDAV; Server finden und Verbinden zählen gegen die
  30 Anfragen je Person in 10 Minuten; eine Liste über 8 MiB macht die Verknüpfung
  `too_large`;
  Task 14 bringt den Anbieter Google (Calendar API v3, eigener Client
  durch den Egress-Schutz, ohne neue Einstellung; die Kalender-App aus der Vorlage
  `POST /api/admin/calendar/oauth-clients/google`, noch ohne Oberfläche), und ein
  Konto, bei dem die Person später mit einem anderen Anbieter-Konto zustimmt, wird
  `needs_reconnect` mit `calendar_sync.identity_changed`; der Fingerabdruck merkt sich,
  unter welchem Schlüssel er entstand: `rotate_secrets` schreibt ihn mit um, und einer
  unter einem Schlüssel, den die Installation nicht mehr kennt, wird bei der nächsten
  Runde neu gelernt und auditiert (`calendar.account_identity_relearned`); ohne
  `HERD_SECRET_KEY` scheitert die Runde mit `calendar_sync.secret_key_missing`. Nach der
  Prüfung von Task 14 bleibt jeder Aufruf bei Google in 50 Anfragen und 50 Sekunden
  (was nicht passt, geht in der nächsten Runde weiter, ohne Konflikt), ein Termin, den
  das Lesen nicht ganz fassen konnte, ist hier bis auf „belegt“ schreibgeschützt (409
  `calendar_sync.lossy_read`), ein hier abgesagter Termin wird bei Google gelöscht und
  bei erneutem Stattfinden neu angelegt, und ein bei Google gelöschter Kalender hält
  nur seine Verbindung an (Zustand `gone`, die Aktivität sagt es); Task 21 ist der
  Betrieb, ohne Migration und ohne neue Einstellung: die Runden des Abgleichs zählen
  ihren Anbieter (`herd_calendar_sync_rounds_total{provider,outcome}`; Abfragen auf
  `{outcome}` summieren über ihn), neue Zähler der API
  `herd_calendar_feed_requests_total{outcome}` und
  `herd_calendar_import_skipped_total{code}`, neue Gauges des Workers
  `herd_calendar_accounts{provider,state}`, `herd_calendar_links_too_large`,
  `herd_calendar_sync_lag_seconds` und `herd_calendar_reminder_lag_seconds`, und die
  Alarme `HerdCalendarSyncFailing`, `HerdCalendarSyncLag`,
  `HerdCalendarRemindersLate` und `HerdCalendarSubscriptionsFailing` in der
  PrometheusRule des Charts ([`KALENDER.md`](KALENDER.md#betrieb)); ein verbundenes
  Konto, dessen gespeicherter Zugang sich mit dem Schlüssel der Installation nicht
  mehr entschlüsseln lässt (eine Wiederherstellung ohne den alten `HERD_SECRET_KEY`),
  wird `needs_reconnect` mit `calendar_sync.credential_unreadable`, statt bis
  `failing` weiter zu scheitern; jede gescheiterte Runde und jeder gescheiterte Abruf
  eines Abos schreibt eine Logzeile mit ID und Code (`calendar.sync_round_failed`,
  `calendar.fetch_round_failed`); Task 22 sind die Browsertests des Kalenders (Google
  nur gegen einen Stub, bis ein echter Google-Client geprüft ist) und Demo-Daten
  (`scripts.demo_seed` legt Kalender und Termine an; Ablauf in
  [`demo/m10.md`](demo/m10.md)), ohne Migration und ohne Einstellung). Er ist
  hier nur bei den Migrationen erwähnt und wird
  beschrieben, wenn M10 fertig ist.
- Auf dem Arbeitszweig liegen außerdem die Spiegelkopien (M10 Task 16, Migration
  `b8d4f2a6c1e3`, ohne Einstellung): je Konto ein Ziel für Einladungen
  (`PUT /api/calendar/accounts/<id>/copy-target`), in das jeder Termin, den die Person
  organisiert oder zu dem sie eingeladen ist und den sie ganz sieht, als Kopie geht;
  ein Vorkommen, zu dem sie allein eingeladen ist, als einzelner Termin; nur nach
  außen, eine dort gelöschte Kopie ist ihre Absage; was eine Kopie hier wegnimmt
  (Löschen, Archivieren, ein anderes Ziel, Lösen), löscht sie auch beim Anbieter; das
  Ziel bleibt `two_way` (409 `calendar_sync.copy_target_mode`); ein Termin mit
  bekannter UID wird im Ziel verknüpft statt verdoppelt; Adressen eines Termins in
  einem in beide Richtungen abgeglichenen Google-Kalender lädt Google ein (`delivery`
  `provider`, solange das Konto aktiv ist und Google den Termin hält)
  ([`KALENDER.md`](KALENDER.md#spiegelkopien-und-einladungen-über-den-abgleich)).
- M10 Task 17 bringt verbundene Kalender in die Oberfläche, ohne Migration und ohne
  Einstellung: „Verbundene Kalender“ (`/calendar/accounts`, auch der Rückweg von
  Googles Zustimmung mit `?status=`) mit Zustand, „Jetzt abgleichen“, eigenem Anhalten,
  neuem App-Passwort, „Kalender wählen“ mit Modus und Trennen oder Lösen mit der Wahl,
  die Termine zu behalten; CalDAV in drei Schritten (Server finden, gefundenen Server
  bestätigen, erst dann Benutzername und App-Passwort; ein zweiter Host wird vor dem
  Senden bestätigt); die Konfliktliste (`/calendar/conflicts`, nur lesbar, „Erledigt“);
  in beide Richtungen verknüpfte Kalender sind auf der Kalenderseite schreibbar, ihr
  Menü bietet „Verknüpfung lösen“ statt „Archivieren“; je Konto „Ziel für Einladungen“
  (Task 16: ein Kalender in beide Richtungen oder „keins“; ohne `calendar.sync` nur
  lösen); die Aktivität öffnet Konten oder Konflikte. Die Verwaltung (`/admin/calendar`) legt Google-Apps aus der Vorlage an,
  zeigt ihre Weiterleitungs-URI zum Kopieren und eine Übersicht der Konten ohne Inhalte.
  Neu in der API: `GET /api/calendar/apps` (die Kalender-Apps für Personen mit
  `calendar.sync`, nur `id` und `name`), `user_name` in der Übersicht der Konten und
  `app_name` an jedem Konto (die Google-App, über die es verbunden ist; bei CalDAV
  `null`), damit mehrere Google-Konten unterscheidbar sind.
  Schritt für Schritt: [`KALENDER.md`](KALENDER.md#verbundene-kalender-in-der-oberfläche).
- M10 Task 19 lässt Agenten Termine vorschlagen und schreiben (Migration `d6e1a3f7b9c2`,
  ohne Einstellung); der Werkzeugkatalog hat jetzt 30 Werkzeuge: `propose_event`
  (Stufe 2) schlägt der fragenden Person einen Termin vor, den nur sie sieht (auf der
  Kalenderseite über der Ansicht und in ihrer Aktivität, Grund `event_proposal`) und
  annimmt (der Termin entsteht als ihrer, mit ihren Rechten in dem Moment) oder
  ablehnt; `create_event` und `update_event` (Stufe 3) schreiben in Kalender eines
  Bereichs mit `agent_write_policy = direct`, sonst nur ein Vorschlag, in die
  Kalender ihres persönlichen Bereichs nur in ihrer Direktnachricht allein mit dem
  Agenten und nur nach ihrer Freigabe; `invite_external` (Stufe 4, immer mit Freigabe) lädt Adressen nur zu
  ihrem Termin in einem in beide Richtungen mit Google abgeglichenen Kalender ein.
  Jeder Termin, den ein Lauf anlegt, trägt das KI-Kennzeichen (`EventOut.by_agent`,
  im Termin-Dialog „Von einem Agenten angelegt“; bei einem privaten Termin nur für
  wen ihn ganz sieht). Hat ein Lauf einen Bereich gelesen, dessen Richtlinie den
  Datenstandort `external` nicht zulässt, schreibt er nichts in einen verknüpften
  Kalender, und was er anderswo schreibt, geht erst als Spiegelkopie hinaus, wenn eine
  Person es ändert. Neue Routen: `GET /api/calendar/proposals` (mit `from`/`to`),
  `GET …/{id}`, `POST …/{id}/accept` und `…/reject` (mit `version`). Wer einem Agenten
  die neuen Werkzeuge nicht geben will, sperrt sie unter „Werkzeugfreigaben“
  ([`KALENDER.md`](KALENDER.md#agenten-schlagen-termine-vor-und-schreiben)).
- M11 Task 1 legt die Grundlage für Google Drive und Postfächer (Migration
  `b5d9e3a7c1f4`, ohne Einstellung; noch ohne Oberfläche und ohne Abgleich): Zugänge
  und OAuth-Apps haben die neuen Zwecke `drive` und `mail`; ein Zugang kann jetzt auch
  einem Team- oder offenen Bereich gehören (Art `space`, angelegt und verbunden nur mit
  `drive.moderate` bzw. `mail.moderate` im Bereich, bei der Rückkehr vom Anbieter noch
  einmal geprüft), und ein Postfach-Zugang kann ein Passwort sein (nur `enc:`
  gespeichert, nie als Kopfzeile). Neue Rechte: `drive.read`, `drive.moderate`,
  `mail.read`, `mail.send`, `mail.moderate` im Bereich, `drive.manage` und
  `mail.manage` für die Verwaltung, abgeleitet `drive.connect` und `mail.connect`. Neu
  ist die Route `GET|PUT /api/admin/integration-settings` mit den Schaltern
  `drive_enabled` und `mail_enabled` (Standard **aus**, mit `version`, jeder Schalter
  braucht sein eigenes Verwaltungsrecht, protokolliert als `integrations.settings_set`);
  solange ein Schalter aus ist, hält niemand das abgeleitete Recht. Die Seiten der
  KI-Verwaltung zeigen weder Drive- noch Postfach-Zugänge oder -Apps; ein Zugang eines
  Bereichs steht in keiner Liste geteilter Zugänge ([`MCP.md`](MCP.md#oauth-konnektoren)).
  **Neben 1.0.0:** Ein Prozess von 1.0.0 (beim schrittweisen Ersetzen oder nach einem
  Zurückrollen) liest die neuen Zeilen mit: Er fragt geteilte Zugänge mit
  `owner_id IS NULL` ab und die einer Person nur nach `owner_id`, und sein Schema kennt
  weder die Art `space` noch `password`. Darum antwortet dort die Liste geteilter
  Zugänge der KI-Verwaltung mit 500, solange irgendein Bereich einen Zugang hat, und die
  Liste persönlicher Zugänge einer Person mit 500, solange sie einen Postfach-Zugang mit
  Passwort hat; über die ID kann dort jemand mit `ai.manage` den Zugang eines Bereichs
  löschen oder seinen OAuth-Ablauf starten. Inhalte gelangen nicht hinaus, und einem
  MCP-Server zuordnen kann er keinen (der Fremdschlüssel über den Zweck). Zwei Regeln:
  die Schalter `drive_enabled` und `mail_enabled` erst einschalten, wenn alle
  Prozesse (API und Worker) den neuen Code ausführen; **vor dem Zurückgehen auf Code von 1.0.0**
  beide Schalter ausschalten und alle Bereichs- und Passwort-Zugänge trennen, oder die
  Datenbank unter `b5d9e3a7c1f4` zurückmigrieren (deren Downgrade löscht diese Zeilen).
  Einen Zugang eines Bereichs trennen darf die Moderation des Bereichs auch bei
  ausgeschaltetem Schalter.
- M11 Task 2 (ohne Migration, ohne Einstellung, ohne Route; nichts zu tun): ein eigener
  kleiner Client für Googles REST-Schnittstellen und darauf der nur lesende Drive-Client,
  noch ohne Verbindungen und Oberfläche. Der Google-Kalender nutzt seither denselben
  Transport: Antworten werden jetzt selbst entpackt und nach dem Entpacken gezählt (wie
  bisher höchstens 8 MiB, verlangt wie bisher `gzip` oder `deflate`); eine kaputt
  verpackte Antwort zählt als Fehler `calendar_sync.encoding`. Eine Antwort ohne Inhalt
  bleibt leer, gleich welche Verpackung sie nennt, und `deflate` wird mit und ohne
  zlib-Kopf gelesen (wie vor dem Umbau).
- M11 Task 3 verbindet Google Drive (Migration `c7e2a4f9d1b3`, ohne Einstellung; noch
  ohne Oberfläche außer der Meldung in der Aktivität): eine Person verbindet bis zu drei
  eigene Google-Konten, die Moderation eines Team- oder offenen Bereichs eines für den
  Bereich; neu verbinden behält die Verbindung und nimmt nur dasselbe Google-Konto an,
  trennen widerruft bei Google. Neue Routen `GET|POST /api/drive/accounts`, `PATCH|DELETE
  /api/drive/accounts/{id}`, `POST …/{id}/reconnect`, `GET|POST
  /api/spaces/{id}/drive-account`, `GET /api/admin/drive-accounts` und `POST
  …/{id}/disconnect`. Der Drive-Schalter pausiert jetzt die Verbindungen und setzt beim
  Wiedereinschalten fort, was er pausiert hat; Deaktivieren einer Person pausiert ihre.
  Neuer Benachrichtigungsgrund `drive_reconnect` ([`DRIVE.md`](DRIVE.md)).
  **Neben 1.0.0:** Ein Prozess von 1.0.0 wählt eine solche Meldung nie aus (seine
  Aktivität kennt nur die Ziele, die er selbst schreibt): Liste, Zähler und „gelesen“
  lassen sie aus, nichts scheitert. Den Drive-Schalter trotzdem erst einschalten, wenn
  alle Prozesse, API und Worker, den neuen Code ausführen (die Regel für Task 1 gilt
  weiter). Neu für
  Drive: Google-Apps unter `/api/admin/drive/oauth-clients` (Vorlage `…/google`, Umfang
  `drive.readonly`; je Zweck eine Rückruf-Adresse bei Google), die Auswahl für Personen
  `GET /api/drive/apps`. Eine misslungene Zustimmung widerruft nichts mehr bei Google
  (die neuen Tokens werden nur vergessen; gegen echtes Google bei J1 zu bestätigen).
- M11 Task 4 hängt Dateien und Ordner aus Drive an Seiten, Aufgaben und Bereiche
  (Migration `d8f3b1a6c4e9`, ohne Einstellung; noch ohne Oberfläche außer der Zeile in
  der Zeitleiste einer Aufgabe): wer das Ziel liest, sieht Titel, Art und Link zu Google;
  Einzelheiten nur, wer die Datei über die eigene Verbindung oder die des Bereichs
  öffnen kann (60 je Person in 10 Minuten). Neue Routen `GET|POST
  /api/pages/{id}/drive-links`, `/api/tickets/{number}/drive-links`,
  `/api/spaces/{id}/drive-links`, `GET|PATCH|DELETE /api/drive/links/{id}` und `POST
  …/{id}/title`; das Live-Ereignis `drive.changed` und die Zeitleisten-Einträge
  `ticket.drive_linked`/`ticket.drive_unlinked` ([`DRIVE.md`](DRIVE.md)). **Neben
  1.0.0:** Ein Prozess von 1.0.0 zeigt diese Zeitleisten-Einträge als „hat das Ticket
  geändert“ und kennt das Live-Ereignis nicht (es kommt nur, solange Drive an ist);
  nichts scheitert. Ein **Worker** von 1.0.0 kennt die Ereignisse `drive_link.*` und die
  neuen Zeitleisten-Einträge nicht und lässt sie fallen (kein Live-Ereignis, kein
  Eintrag in der Zeitleiste der Aufgabe), bis er den neuen Code ausführt: auch die
  Worker ersetzen, bevor Drive eingeschaltet wird (Review M11a MA-5). Nach dem Review: Einen für KI gesperrten Verweis löst nur die
  Moderation (403 sonst); Anhängen und Titel-Auffrischen zählen nur gegen die
  Schreibgrenze.
- M11 Task 5 öffnet verwiesene Ordner und durchsucht sie (Migration `f2a6c8e4b1d7`,
  ohne Einstellung; noch ohne Oberfläche): Beim Anhängen eines Ordners liest das System
  seine Unterordner ein (höchstens 20 Anfragen, 20 s, 200 Ordner, 5 Ebenen), neu auf
  `POST /api/drive/links/{id}/walk`. Neue Routen `GET /api/drive/links/{id}/children`
  (der Inhalt eines verwiesenen Ordners, jeder Schritt abwärts bei Google geprüft),
  `GET /api/drive/accounts/{id}/browse` (das ganze Konto, nur für die, die die Verbindung
  verwalten) und `GET /api/drive/search` (Volltext bei Google unter den verwiesenen
  Ordnern, die man lesen kann, höchstens 8 Anfragen je Suche); alle zählen mit den
  Einzelheiten unter 60 je Person in 10 Minuten. Ein Verweis zeigt `walked_at` und
  `walk_truncated` ([`DRIVE.md`](DRIVE.md)). **Neben 1.0.0:** nichts zu beachten (die
  neuen Spalten sind leer oder haben einen Standard; ein Prozess von 1.0.0 liest sie
  nicht). Nach dem Review: Die Suche zählt einen Treffer über die Verbindung eines
  Bereichs nur, wenn sein Ordner bei Google noch unter dem verwiesenen liegt (je
  Antwortseite höchstens 40 Anfragen mehr); ein abgelehntes Anhängen liest keinen
  Ordner ein; das ganze eigene Konto durchblättern braucht `drive.connect` (Gäste
  nicht).
- M11 Task 6 übernimmt eine Drive-Datei als Seite (ohne Migration; neue Einstellung
  `HERD_DRIVE_READ_MAX_BYTES`, Standard 5 MiB; noch ohne Oberfläche):
  `POST /api/drive/links/{id}/page` legt aus der verwiesenen Datei, oder einer Datei
  unter einem verwiesenen Ordner, einen Seitenentwurf mit einem Verweis auf die Quelle
  an. Jetzt gehen Google Docs (als Markdown), Google Sheets (das erste Blatt, höchstens
  500 Zeilen als Tabelle), Google Slides (als Text) sowie Text-, Markdown- und
  HTML-Dateien; PDF und Office-Formate antworten 422 `drive.conversion_unavailable`,
  bis M5 Task 11 (Docling) sie umwandelt. Eine für KI gesperrte Datei wird eine
  gesperrte Seite. Gezählt mit den Einzelheiten (60 je Person in 10 Minuten)
  ([`DRIVE.md`](DRIVE.md)). **Neben 1.0.0:** nichts zu beachten. Nach dem Review: Ein
  gesperrter Ordner irgendwo über der Datei sperrt die Seite, gleich über welchen
  Verweis man übernimmt (die Übernahme fragt dafür bis zu 5 Ordner bei Google nach);
  reiner Text bleibt ohne Listen und Überschriften; Googles Exportgrenze antwortet 413
  `drive.file_too_large`; eine beim Durchblättern abgelehnte Verbindung steht danach auf
  „neu verbinden“.
- M11 Task 7 bringt Drive in die Oberfläche (ohne Migration, ohne Einstellung, ohne
  neue Route): eigene Verbindungen im Profil, die des Bereichs auf seiner Seite,
  „Drive-Dateien“ unter Seiten, in Aufgaben und am Bereich (anhängen über die eigene
  Verbindung, die des Bereichs oder einen über sie verwiesenen Ordner, auf Wunsch für KI
  gesperrt; Details, Ordnerinhalt, Titel auffrischen, neu einlesen, sperren, lösen), die
  Drive-Suche als eigene Seite `/drive/search` (aus der Befehlspalette), „Als Seite
  übernehmen“, die Rückkehr von Googles Zustimmung `/drive/connected` und
  **Verwaltung → Integrationen** (`/admin/integrations`: Schalter, Drive-Apps,
  Übersicht der Drive-Verbindungen). Google wird nur auf ausdrücklichen Druck gefragt
  ([`DRIVE.md`](DRIVE.md)). **Neben 1.0.0:** nichts zu beachten. Zuvor die Fix-Welle
  des Task-6-Reviews: Ein gesperrter Ordner über der Datei sperrt die Seite auch dann,
  wenn er weiter oben liegt, als die Übernahme bei Google nachsieht, sofern sein
  eingelesener Unterordner-Baum die Datei erreicht.
- Die Prüfung von M11 Task 7 (ohne Migration, ohne Einstellung): Die Oberfläche fragt
  Google nicht mehr von selbst, wenn sich Rechte ändern oder das Netz zurückkommt, und
  wiederholt keine abgelehnte oder bei Google fehlgeschlagene Anfrage; ein Schalter der
  Verwaltung (Integrationen, Kalender), den eine andere Person umgestellt hat, lässt
  sich nach „Aktuelle Fassung laden“ zurückstellen; Ordner der tiefsten Ebene führen
  nur noch zu Google; ob eine Datei sich als Seite übernehmen lässt, sagt der Server
  (`convertible` an Verweisen und Listeneinträgen); „In Drive suchen“ in der
  Befehlspalette nur für wer Drive verbinden darf oder einen Ordnerverweis gesehen hat;
  „Drive ist ausgeschaltet“ nur, wo es stimmt; „Meine Ablage“ nur für die eigene
  Verbindung. **Neben 1.0.0:** nichts zu beachten.
- M11 Task 11 verbindet Postfächer (Migration `e8b4d2f6a9c1`, ohne Einstellung; noch
  ohne Oberfläche, ohne Posteingang und ohne Senden): eine Person verbindet bis zu drei
  eigene Postfächer, die Moderation eines Team- oder offenen Bereichs bis zu drei für den
  Bereich, über IMAP/SMTP (die Server werden vor dem Speichern gefragt, das Passwort nur
  verschlüsselt gespeichert) oder Gmail über eine Mail-App (die Adresse kommt mit der
  Zustimmung; neu verbinden nimmt nur dieselbe an). Die Adresse eines Postfachs ändert
  sich nie. Neue Routen `GET|POST /api/mailboxes`, `PATCH|DELETE /api/mailboxes/{id}`,
  `POST …/{id}/check`, `POST …/{id}/reconnect`, `POST /api/spaces/{id}/mailboxes`,
  `GET /api/admin/mailboxes` und `POST …/{id}/disconnect`. Der Mail-Schalter pausiert
  jetzt die Postfächer und setzt beim Wiedereinschalten fort, was er pausiert hat;
  Deaktivieren einer Person pausiert ihre ([`MAIL.md`](MAIL.md)). Mailserver im eigenen
  Netz oder auf anderen Ports brauchen `HERD_MAIL_ALLOWED_HOSTS` (seit M11 Task 21
  in Compose und im Chart, `mail.allowedHosts`). **Neben 1.0.0:**
  den Mail-Schalter erst einschalten, wenn alle API-Prozesse den neuen Code ausführen
  (wie für Task 1).
- M11 Task 10 liest und sendet Gmail über die Gmail-API (ohne Migration, ohne
  Einstellung; noch ohne Oberfläche): Gmail-Postfächer werden jetzt geprüft und
  genutzt wie IMAP-Postfächer (zuvor 409 `mailbox.provider_unavailable`). Neue Routen
  `GET|POST(/google)|GET|PATCH|DELETE /api/admin/mail/oauth-clients…` (eine Gmail-App
  aus der Vorlage mit den Berechtigungen `gmail.readonly` und `gmail.send`) und
  `GET /api/mail/apps` ([`MAIL.md`](MAIL.md)). Bei Google die Gmail-API für das
  Projekt der App einschalten. Anfragen an `gmail.googleapis.com` gehen über
  `HERD_AI_EGRESS_PROXY`, wenn gesetzt. Dazu die Nacharbeiten der Prüfungen von Task 9c
  und Task 11 (Senden über SMTP, Postfächer) und von Task 10 selbst: eine Mail an viele
  Empfänger mit langen Namen geht auch über Gmail, eine Rohmail wird außerhalb der
  Ereignisschleife dekodiert, neue Mails hinter vielen Verlaufsseiten ohne Posteingang
  kommen an, eine Mail mit riesigem Kopf lässt sich öffnen, und eine Antwort, die
  keine Ablehnung ist, gilt beim Senden als „vielleicht gesendet“.
- M11 Task 12 liest den Posteingang (Migration `a3d7f1c9e5b2`, neue Einstellung
  `HERD_MAIL_TEXT_FETCH_BYTES`; noch ohne Oberfläche): `GET
  /api/mailboxes/{id}/messages`, `…/messages/search?q=`, `…/messages/{remote_id}` und
  `…/messages/{remote_id}/attachments/{index}` listen, durchsuchen (das letzte Jahr) und
  lesen Mails beim Mailserver, als Text, nie gespeichert; Anhänge nur als Download, mit
  `HERD_CLAMAV_ADDRESS` vorher geprüft. Höchstens 120 Anfragen je Person in 10
  Minuten; ein Mailserver, der dreimal in Folge nicht antwortet, wird eine Minute lang
  nicht gefragt (503 `mail.backing_off`). Ein Anhang wird als ganze Mail (bis
  `HERD_MAIL_MAX_BYTES`) unter `HERD_DATA_DIR/tmp` gespoolt: dort Platz für einige
  solcher Dateien zugleich lassen. Neue Metriken `herd_mail_provider_calls_total` und
  `herd_mail_parse_total` ([`MAIL.md`](MAIL.md)). **Neben 1.0.0:** nichts zu beachten
  (die neuen Spalten haben einen Standard oder sind leer; 1.0.0 kennt `mailbox` nicht).
- Die Prüfung von M11 Task 12 (ohne Migration, ohne Einstellung): eine Gmail-Mail über
  `HERD_MAIL_TEXT_FETCH_BYTES` nennt keinen Scheinanhang mehr; geladen wird nur ein
  Anhang, den die Ansicht der Mail nennt (sonst 404 `mail.attachment_not_found`); eine
  Pause des Anbieters hebt nur ein Aufruf auf, der danach begann; eine Person hält
  höchstens zwei offene Downloads und ihren Anteil am Tor auch, während ihre Mail
  gelesen oder ihr Anhang geschnitten wird. **Für den Betrieb:** Platz unter
  `HERD_DATA_DIR/tmp` je API-Prozess grob (24 + 2 × gerade ladende Personen) ×
  `HERD_MAIL_MAX_BYTES` ([`MAIL.md`](MAIL.md)).
- M11 Task 13 bringt Entwürfe und Senden (Migration `b9e4c2a7d5f1`, neue Einstellung
  `HERD_MAIL_SEND_PER_DAY`; noch ohne Oberfläche): `POST /api/mailboxes/{id}/drafts`,
  `…/messages/{remote_id}/reply`, `GET /api/mailboxes/{id}/drafts`, `GET|PATCH|DELETE
  /api/mail/drafts/{id}` und `POST …/{id}/send` bzw. `…/resend`. Eine Mail geht
  einmal, immer von der Adresse des Postfachs; ist ihr Ausgang unbekannt, bleibt sie
  „wird gesendet“, bis jemand sie bewusst erneut sendet (dieselbe `Message-ID`) oder
  verwirft. Höchstens 10 Mails je Postfach in 10 Minuten und `HERD_MAIL_SEND_PER_DAY`
  (200) in 24 Stunden (429 `mail.send_limited`), höchstens 200 offene Entwürfe je
  Postfach. Solange ein Entwurf gesendet wird, sind ein neuer Server oder Zugang 409
  `mailbox.sending`. Neue Metrik `herd_mail_sends_total{outcome}`; Audit `mail.sent`
  mit Postfach und Zahl der Empfänger. Gesendete und verworfene Entwürfe gehen nach
  30 Tagen ([`MAIL.md`](MAIL.md)). **Neben 1.0.0:** nichts zu beachten (1.0.0 kennt
  `mail_draft` nicht).
- Die Prüfung von M11 Task 13 (Migration `c4f8a2d6e1b9`, keine Einstellung): ein
  Entwurf, dessen Ausgang unbekannt ist, steht jetzt auf `unknown`; `sending` heißt nur
  noch „ein Senden läuft“ und gilt nach zwei Minuten als `unknown`. „Erneut senden“
  geht nur aus `unknown` oder `failed`, nie während ein Senden läuft; Verwerfen
  während des Sendens ist 409 `mail.draft_sending`, das Verwerfen eines unbekannten
  steht im Protokoll (`mail.unknown_discarded`). Jeder Sendeversuch zählt zur
  Tagesgrenze (neue Tabelle `mail_send_attempt`, zwei Tage aufbewahrt), auch ein
  erneuter. Ein neuer Server hält nur ein laufendes Senden auf. „Allen antworten“ an
  mehr als 50 Empfänger ist 422 `mail.recipients_too_many`, statt still zu kürzen
  ([`MAIL.md`](MAIL.md)). **Neben 1.0.0:** nichts zu beachten.
- M11 Task 14 übernimmt Mails in Aufgaben und Fäden (Migration `d7a3f9c1b5e2`, ohne
  Einstellung; noch ohne Oberfläche für Postfächer): `POST
  /api/mailboxes/{id}/messages/{remote_id}/ticket` und `…/thread`, `GET
  /api/tickets/{number}/mail-refs`, `mail_ref_id` bei einer Antwort. Der Text der Mail
  steht als Zitat in einem Codeblock und wirkt nie (keine Erwähnung, keine
  Benachrichtigung, keine Aufgabenkarte, kein Link); eine Mail wird je Postfach nur
  einmal zur Aufgabe (409 `mail.already_taken`). Erwähnungen in Code zeigt die
  Oberfläche jetzt als Text und zählt sie nicht mehr. Audit `mail.taken_over` mit IDs
  ([`MAIL.md`](MAIL.md)). **Neben 1.0.0:** nichts zu beachten (1.0.0 kennt `mail_ref`
  nicht).
- M11 Task 15a bereitet den Mail-Eingang vor (Migration `f1c5a9e3d7b4`, ohne
  Einstellung, ohne Route): das System als Meldender einer Aufgabe, die Nachrichtenart
  `mail` in Aufgabendiskussionen und die Benachrichtigung `mail_paused`
  (`notification.mailbox_id`), wenn ein Postfach neu verbunden werden muss. Die Suche
  nutzt den neuen Index `ix_message_search_text`, den die Migration `c2e8a4f6b9d3`
  `CONCURRENTLY` außerhalb ihrer Transaktion baut (Nachrichten bleiben währenddessen
  les- und schreibbar; bis er steht, sucht die Suche ohne ihn); der alte
  `ix_message_search_tsv` bleibt bis zu einer späteren Version. Vor dem Bau schreibt
  die Migration fest, was davor lief (die Datenbank steht währenddessen auf
  `b6f2d8a4c1e7`, die Sperre `herd.schema` bleibt bis zum Ende gehalten). **Scheitert
  der Bau** (abgebrochen, zu wenig Platz), bleibt ein ungültiger Index zurück und die
  Datenbank auf `b6f2d8a4c1e7`: die Migration einfach erneut laufen lassen (`HERD_ROLE=migrate`
  bzw. der Neustart in Rolle `all`); sie löscht den ungültigen Rest selbst und baut ihn
  neu (von Hand ginge auch `DROP INDEX CONCURRENTLY ix_message_search_text`). Ein schon
  gültiger Index bleibt stehen. Das Einspielen eines Archivs (`restore apply`, auch mit
  `--replace`) migriert in einer Transaktion: dort entsteht der Index ohne
  `CONCURRENTLY`, unter dem Wartungsmodus. **Neben 1.0.0:** Solange
  noch kein Eingang schreibt (Task 15b), entsteht nichts davon außer `mail_paused`; ein
  1.0.0-Prozess, der einer solchen Benachrichtigung, einer Mail-Nachricht oder einer
  vom System gemeldeten Aufgabe begegnet, kennt den Wert nicht, und ein 1.0.0-Worker
  benachrichtigt bei einer Mail-Nachricht niemanden, ohne Fehler: Mail erst
  einschalten, wenn jeder API-Prozess und jeder Worker die neue Version fährt (wie bei
  Task 1). **Zurück unter `f1c5a9e3d7b4`** löscht jede Mail-Nachricht, jede vom System
  gemeldete Aufgabe mit ihrer Diskussion, ihren Verweisen und ihren übernommenen Mails
  (`mail_ref`) und jede Benachrichtigung `mail_paused`.
- M11 Task 15b macht aus neuer Post eines Team-Postfachs Aufgaben (Migration
  `b6f2d8a4c1e7`, Einstellung `HERD_MAIL_POLL_MINUTES` nur für den Worker, Standard 5):
  `PATCH /api/mailboxes/{id}` nimmt `intake` (nur Moderation eines Bereichs, anfangs
  aus); eine eigene Schleife im Worker fragt die Postfächer ohne offene Transaktion,
  macht jede neue Mail genau einmal zur Aufgabe oder legt eine Antwort in den Faden
  ihrer Aufgabe, antwortet nie und hält bei 60 Aufgaben in der Stunde an. Neue
  Metriken `herd_mail_intake_total{outcome}`, `herd_mailboxes{state}`,
  `herd_mail_poll_lag_seconds` ([`MAIL.md`](MAIL.md)). **Neben 1.0.0:** ein
  1.0.0-Worker kennt den Eingang nicht und fragt nichts; eingeschaltet wird er erst,
  wenn jeder Worker die neue Version fährt.
- M11 Task 16 bringt Mail in die Oberfläche (ohne Migration, ohne Einstellung, ohne
  Route): Postfächer im Profil und auf der Seite eines Bereichs (mit dem Schalter für
  den Eingang), der Menüpunkt „E-Mail“ mit Posteingang, Suche, Mail, Antworten,
  Entwürfen, Senden und Übernehmen in eine Aufgabe oder einen Kanal, „Aus E-Mail“ bei
  einer Aufgabe, „E-Mail-Eingang“ als Meldender, und unter Integrationen die
  Google-Apps für Gmail und die Übersicht aller Postfächer ([`MAIL.md`](MAIL.md)).
  Nach der Prüfung (ohne Migration): ein Bereichspostfach sehen in der Oberfläche nur
  Mitglieder mit Autorenrechten (wie der Server); Listen zeigen einen Absender immer
  mit Adresse; die Übernahme blättert durch Bereiche und Kanäle; neues Live-Ereignis
  `mail.changed` (nur Ids) lädt Postfachlisten, Entwürfe und „Aus E-Mail“ neu, nie
  den Posteingang. **Neben 1.0.0:** ein 1.0.0-Worker stellt `mail.changed` nicht zu;
  die Seiten laden dann erst beim nächsten Öffnen neu.
- Die Prüfung von M11 Task 15b ändert den Eingang (Migration `e5b1c7d3f9a2`: eine
  Spalte und ein Index, nur erweiternd; keine Einstellung): die 60 in der Stunde
  zählen Antworten in Fäden mit; eine Mail ohne Message-ID erkennt der Eingang an
  ihren Bytes, auch nach einer neuen UIDVALIDITY; Antworten folgen keiner Aufgabe in
  einen anderen Bereich; ein gestörter Server lässt keine Mail mehr überspringen; der
  Rückzug wächst bis zu einer Stunde, sodass ein Postfach beim Standard erst nach gut
  einer Stunde Fehlern anhält; eine Änderung oder „Prüfen“ wirkt sofort, auch wenn ein
  Worker mit seiner Lease starb ([`MAIL.md`](MAIL.md)).
- M11 Task 17 lässt Agenten Drive lesen (ohne Migration und ohne Route; Einstellung
  `HERD_DRIVE_MAX_READS_PER_RUN` nur für den Worker, Standard 30): drei lesende
  Werkzeuge der Stufe 1, `list_drive_links`, `search_drive` und `read_drive_file`; der
  Katalog hat 33 Werkzeuge. Ein Verweis in einem Bereich, dessen KI-Richtlinie den
  Datenort des Laufs ausschließt, oder ein für KI gesperrter ist für Agenten nicht da.
  Gelesen wird über die Verbindung des Bereichs, über die eigene Verbindung der
  fragenden Person nur in ihrer Direktnachricht mit dem Agenten oder ihrer eigenen
  Aufgabe (mit persönlicher Marke); Google wird ohne offene Transaktion gefragt
  ([`AGENTEN.md`](AGENTEN.md#drive-lesen-seit-m11), [`DRIVE.md`](DRIVE.md)). Nach der
  Prüfung (R17-1 bis R17-4): Eine Datei an einem Entwurf bleibt bei dessen
  Bearbeitenden wie der Entwurf selbst; ein Suchtreffer unter einem für KI gesperrten
  Ordner fällt auch dann weg, wenn der Ordner nach dem letzten Durchlauf der Sperre
  entstand (seine Kette wird bei Google geprüft, je Suche bis zu 40 Anfragen mehr);
  lange Namen und Listen werden so gekürzt und geteilt, dass nichts abgeschnitten wird;
  `HERD_DRIVE_MAX_READS_PER_RUN` zählt Werkzeugaufrufe, nicht Anfragen an Google.
  **Neben 1.0.0:** ein 1.0.0-Worker kennt die Werkzeuge nicht und bietet sie nicht an;
  der Worker liest jetzt auch `HERD_DRIVE_READ_MAX_BYTES` und braucht für Läufe, die
  Drive lesen, den Weg zu Google wie für Modellaufrufe.
- M11 Task 18 lässt Agenten das eigene Postfach lesen und markiert, was von außen
  kommt (Migration `a9d4e2f6c8b1`: `mailbox.ai_access`, Standard aus; Einstellung
  `HERD_MAIL_MAX_READS_PER_RUN` nur für den Worker, Standard 50): zwei lesende
  Werkzeuge der Stufe 1, `search_mail` und `read_mail`; der Katalog hat 35 Werkzeuge.
  Nur das eigene Postfach der fragenden Person, das sie im Profil für ihre Agenten
  geöffnet hat, nur in ihrer Direktnachricht mit dem Agenten oder ihrer eigenen
  Aufgabe, mit persönlicher Marke; ein Team-Postfach nie (422
  `mailbox.ai_access_personal_only`). Ein Lauf, der eine Mail, ein Ticket oder eine
  Nachricht aus einer Mail sieht, trägt die Marke „von außen“: jedes schreibende
  Werkzeug mit `allow`, gleich welcher Stufe, und jedes, das nach außen geht, wartet
  dann auf eine Bestätigung; Vorschläge bleiben frei (Prüfung R18-1). `read_mail`
  zeigt einen begrenzten Kopf und Teile, die der Lauf nie kürzt; schon die Aufzählung
  ihrer Postfächer setzt die persönliche Marke; der Lauf einer Ereignisregel liest nie
  ein Postfach (Prüfung R18-2 bis R18-4) ([`AGENTEN.md`](AGENTEN.md#mail-lesen-und-die-marke-von-außen-seit-m11),
  [`MAIL.md`](MAIL.md)). **Neben 1.0.0:** die Spalte kommt mit Standard, ein
  1.0.0-Prozess übergeht sie; ein 1.0.0-Worker kennt die Werkzeuge und die Marke nicht.
  Der Worker braucht für Läufe, die Mail lesen, den Weg zu den Mailservern wie die API
  (`HERD_MAIL_ALLOWED_HOSTS` auch dort).
- Die Prüfung des Mail-Moduls (M11b, ohne Migration, ohne Einstellung, ohne Route):
  Antworten auf eine Mail, die im Faden einer Aufgabe steht, landen über den Eingang
  in diesem Faden (nur im Bereich des Postfachs); eine neue Gmail-Zustimmung („Neu
  verbinden“) setzt ein nach Fehlern angehaltenes Postfach fort wie „Prüfen“; ein
  Postfach lässt sich nicht trennen, solange eine Mail aus ihm gesendet wird (409
  `mailbox.sending`, auch für die Verwaltung); „Prüfen“ hebt die Stundengrenze des
  Eingangs nicht mehr auf; ein neuer IMAP-Server, Port oder Benutzername lässt den
  Eingang dort nur lesen, was ab dann ankommt ([`MAIL.md`](MAIL.md)).
  `HERD_MAIL_TEXT_FETCH_BYTES`, `HERD_MAIL_MAX_BYTES` und `HERD_MAIL_PARSE_CPU_SECONDS`
  gelten für API **und** Worker (Eingang, Lesewerkzeuge der Agenten); wer sie ändert,
  gibt beiden dieselben Werte.
- M11 Task 19 lässt Agenten Mails entwerfen und nach einer Freigabe senden (Migration
  `c5e7a9b1d3f6`: `mail_draft.run_id`; Einstellung `HERD_MAIL_MAX_SENDS_PER_RUN` nur für
  den Worker, Standard 5): `draft_mail` (Stufe 2, sendet nichts; höchstens 10 je Lauf)
  und `send_mail` (Stufe 4, das erste eingebaute Werkzeug dieser Stufe, immer mit
  Freigabe); der Katalog hat 37 Werkzeuge. Die Freigabekarte zeigt der gefragten Person
  genau die Mail; ein danach geänderter Entwurf oder ein neuer Server, ein neues Passwort
  oder ein neuer Zugang des Postfachs sendet nichts; freigeben darf beim eigenen
  Postfach nur die Person, bei einem Team-Postfach nur, wer dort `mail.send` hat (403
  `approval.not_permitted`; nie aus Admin-Macht). Ein verlorener Worker sendet nie ein
  zweites Mal; was der Anbieter antwortet, steht gleich danach am Entwurf, auch wenn
  der Lauf abgebrochen, übernommen oder über seiner Frist ist. Die Sendegrenze je Lauf
  zählt jede begonnene Sendung, auch abgelehnte; das Audit `mail.sent` nennt Lauf und
  Agent; die Freigabekarte nennt das Ticket, auf dessen Mail ein Entwurf antwortet
  ([`AGENTEN.md`](AGENTEN.md#mail-entwerfen-und-senden-seit-m11), [`MAIL.md`](MAIL.md)).
  **Neben 1.0.0:** die Spalte ist leer erlaubt, ein 1.0.0-Prozess übergeht sie; ein
  1.0.0-Worker kennt die Werkzeuge nicht. Der Worker liest jetzt auch
  `HERD_MAIL_SEND_PER_DAY` und braucht den Weg zu SMTP-Servern und Gmail.
- M11 Task 21 bringt den Betrieb von Drive und Mail (ohne Migration, ohne Route): alle
  Einstellungen der Entscheidung 26 stehen in beiden Compose-Dateien und im Chart
  (`drive.*`, `mail.*`; Tabelle unter „Einstellungen“), mit `networkPolicy.enabled`
  eine NetworkPolicy für die Mail-Ports von API und Worker (`mail.egress`, Standard
  993, 143, 465, 587 zu jeder Adresse; enger fassen oder `[]`). Neue Metriken
  `herd_drive_calls_total{op,outcome}` (API und Worker), `herd_drive_accounts{state}`
  (Worker) und `herd_mail_gate_waiting` (Aufrufe, die am Tor eines Prozesses auf einen
  Platz warten); `herd_mail_sends_total` und `herd_mail_intake_total` tragen ihre
  Ergebnisse von Anfang an mit 0. Neue Alarme `HerdMailPollLagging` (ein Team-Postfach
  wartet über 30 Minuten), `HerdMailboxesFailing` (mindestens 3 oder die Hälfte der
  nutzbaren Postfächer scheitern 30 Minuten lang), `HerdMailSendUnknown` (ein Senden
  mit unbekanntem Ausgang in 24 Stunden), `HerdMailIntakeSkipping` (der Eingang
  übersprang eine Mail) und `HerdDriveAccountsFailing` (die meisten Drive-Anfragen
  scheitern, oder die meisten Verbindungen warten auf eine Zustimmung)
  ([`MAIL.md`](MAIL.md#betrieb), [`DRIVE.md`](DRIVE.md#betrieb)). Nichts zu tun, außer
  eigene Compose-Dateien oder Manifeste nachzuziehen.
- M11 Task 22 (ohne Migration, ohne Einstellung, ohne Route; nichts zu tun): die
  Browsertests von Drive und Mail und Demo-Daten (`scripts.demo_seed` mit
  `--drive-stub` und `--mail-stub` legt eine Drive-Verbindung des Bereichs „Team Nord“
  mit zwei Verweisen und das Team-Postfach „Team Nord Post“ mit Eingang an; Ablauf in
  [`demo/m11.md`](demo/m11.md)). **Gegen echtes Google sind Drive und Gmail noch nicht
  geprüft (Frage J1):** die Abnahme von M11 steht gegen Stubs, bis ein OAuth-Client von
  Google vorliegt.
- Die Prüfung von M11c (ohne Migration, ohne Einstellung, ohne Route; nichts zu tun):
  ein `draft_mail`-Aufruf, der nur die Postfächer auflistet, fragt auch bei „bestätigen“
  keine Freigabe mehr an; läuft der Vermerk einer gesendeten Mail eines Agenten in eine
  Zeitgrenze der Datenbank, hört das Modell, dass die Mail womöglich hinausging, statt
  „nichts behalten“. `HerdMailSendUnknown` sieht kein Senden, dessen Prozess zwischen
  Beginn und Vermerk verloren ging; solche Entwürfe stehen nach zwei Minuten in der
  Mail-Ansicht auf „unbekannt“ ([`MAIL.md`](MAIL.md#betrieb)).
- M11 Tasks 8, 9a, 9b und 9c (ohne Migration, ohne Route; nichts zu tun) legen den
  Grund für Mail, bevor es Postfächer gibt: Mail als reine Funktionen (lesen in einem
  Kindprozess unter CPU- und Speichergrenze, HTML nur als Text, schreiben nur reinen
  Text), ein eigener Ausgang für IMAP und SMTP (`core/egress_tcp.py`: nur die Ports
  993, 143, 465 und 587, keine privaten Adressen ohne `HERD_MAIL_ALLOWED_HOSTS`, TLS
  Pflicht, nie über `HERD_AI_EGRESS_PROXY`), das Lesen des Posteingangs über IMAP (nur
  `EXAMINE` und `BODY.PEEK`: nichts im Postfach ändert sich) und das Senden über SMTP
  mit der Kopie in den Ordner `\Sent`. Die Einstellungen `HERD_MAIL_MAX_BYTES`,
  `HERD_MAIL_PARSE_CPU_SECONDS` und `HERD_MAIL_ALLOWED_HOSTS` stammen von hier (Tabelle
  unter „Einstellungen“; in Compose und Chart seit Task 21).
- M11 Task 20 (ohne Migration, ohne Einstellung, ohne Route; nichts zu tun): Beweise,
  dass Drive und Mail drinnen bleiben: `/mcp` bietet kein Werkzeug, das einen Anbieter
  fragt, und `read_ticket`/`read_page` nennen dort weder Drive-Verweise noch die Mail
  eines Tickets; die interne Suche findet nur Übernommenes mit dessen Rechten;
  Benachrichtigungen und Live-Ereignisse tragen nur Namen und IDs; jede Route von
  `drive`, `mail` und `integrations` steht gezählt oder begründet ausgenommen in der
  Schreibgrenze.
- M11 Task 23 (ohne Migration, ohne Einstellung, ohne Route; nichts zu tun): die
  Messung von Mail ([Steckbrief, „E-Mail (M11)“](STECKBRIEF.md#e-mail-m11)). Erfüllt:
  das Lesekind, der Speicher bei Downloads und der Eingang von 100 Postfächern;
  **verfehlt:** 20 Personen zugleich in der Ansicht (8 von 200 Anfragen 429
  `mail.busy`) und hängende Mailserver (8 davon halten alle Plätze eines Prozesses
  15 s); dazu wartet eine Runde des Eingangs auf ihr langsamstes Postfach. Die
  Abhilfen stehen im Steckbrief, gebaut ist keine; bis dahin gilt: viele Personen, die
  zugleich ihre Mail öffnen, sehen kurz 429 und versuchen es noch einmal.
- M11 Task 24 (ohne Migration, ohne Einstellung, ohne Route; nichts zu tun): Abschluss
  von M11 mit Spezifikation, Steckbrief, README und Demo ([`demo/m11.md`](demo/m11.md)).
  **Die Abnahme von M11 steht gegen Stubs, bis echtes Google geprüft ist (J1).**
- Die Modulprüfung M10a des Kalenderkerns (ohne Migration und ohne Einstellung): ein Abo
  im persönlichen Bereich macht niemanden belegt; eine private oder abgesagte Ausnahme
  bleibt es, wenn ihre Serie wieder öffentlich wird oder wieder stattfindet; Inhalt
  einer Serie erreicht keine Ausnahme, die die Schreibende nur als „Belegt“ sieht (sie
  bekommt dafür kein 403 mehr); ändern die Eingeladenen einer Serie die Liste einer
  Ausnahme, steigt deren Version; Benachrichtigungen `event_reminder` entfernt die
  Fälligkeits-Schleife 30 Tage nach dem Anfang ihres Vorkommens (höchstens stündlich
  geprüft). Bei Import, Feeds und
  Abos (Migration `d9f2b4c6e8a1`, keine Einstellung): Exporte und Feeds antworten mit
  `Cache-Control: no-store`; Archivieren eines Kalenders und das Herabstufen einer
  Person zum Gast beenden die betroffenen Feeds, auch das Entfernen eines Abos; falsche
  Feed-Tokens zählen auch je Absenderadresse allein, mit der Grenze der Anmeldung je
  Adresse (`HERD_LOGIN_IP_RATE_LIMIT_PER_MINUTE`); ein Abo-Termin, dessen UID die Datei
  nicht mehr enthält, wird ganz gelöscht (ohne Grabstein), ebenso eine Ausnahme, die
  die Datei nicht mehr nennt; eine Abo-Antwort, die Byte für Byte der zuletzt ganz
  geschriebenen gleicht, wird nicht mehr gelesen; ein einzelner Termin in der doppelten
  Stunde bleibt auf seinem Zeitpunkt; ein Import, der einen Beginn in UTC schreibt,
  lässt einem gespeicherten Termin seine Zeitzone (der eigene Export ändert beim
  Wiedereinlesen nichts); ein großer Import braucht hinter einem Proxy eine längere
  Lesezeit ([`KALENDER.md`](KALENDER.md)). In der Oberfläche (ohne Migration): die
  Aktivität nennt Kalenderzeiten in der Zone der Person und öffnet Termin oder Abo; der
  Fokus kehrt nach dem Schließen eines Termins zurück; der geöffnete Termin folgt
  seinen Zeiten (auch wenn er inzwischen einzeln geändert wurde); die doppelte Stunde
  wird unterschieden; eine Einladung zu einer Serie öffnet deren nächsten Termin.
- Die Modulprüfung M10b der verbundenen Kalender (Migration `c3f7a9e1d5b8`, keine
  Einstellung): in einem verknüpften Kalender schreibt nur die Person, der die
  Verknüpfung gehört, und nur, solange sie in beide Richtungen läuft und `ok` ist
  (sonst 409 `calendar.read_only` mit `details.reason` `linked_elsewhere` bzw.
  `details.state`; auch ein Admin auf dem benannten Weg schreibt dort nicht mehr,
  denn der Termin ginge in ihrem Namen an ihren Anbieter); ein Ziel für Einladungen
  muss `ok` sein (409 `calendar_sync.copy_target_unavailable`), eines, das zu groß wird
  oder beim Anbieter verschwindet, wird geleert (protokolliert); eine Verknüpfung, die
  `two_way` verlässt, wird neu gelesen. Spiegelkopien tragen eine Kennung je Konto
  (nicht mehr die des Termins) und eine Marke ihres Kontos (Google: eine private
  Eigenschaft, CalDAV: `X-HERD-COPY`): eine Kopie überschreibt nie ein fremdes Objekt,
  und die Kopie eines anderen Kontos wird beim Lesen nicht zum Termin; bestehende
  Kopien behalten ihre Kennung bis zur nächsten neuen Fassung. CalDAV schreibt seine
  Änderungen in den zuletzt gelesenen Text des Termins (bis 256 KiB je Termin und
  32 MiB je Verbindung, auf `calendar_event_link.remote_text`; ein größerer oder
  unvollständig gelesener Termin ist hier nur „belegt“ zu ändern, und davon geht nur
  `TRANSP` in den Text des Servers): was wir nicht abbilden (Antworten und Namen der
  Gäste, Anhänge, Links, Kategorien, `X-`Eigenschaften, Ausnahmen in anderer
  Schreibweise), bleibt beim Server; jeder Teilnehmer, den wir hinzufügen, geht mit
  `SCHEDULE-AGENT=CLIENT`, ein CalDAV-Server verschickt also für ihn keine Einladung
  (nur Google lädt ein), die Zeilen des Servers bleiben, wie sie waren. Ein CalDAV-Termin, der vor dem Update gelesen
  wurde, wird vor seiner ersten Änderung einmal neu geholt. Das Ende eines vollen
  Lesens löscht in Paketen von 500 je Transaktion; `delivery` heißt `pending`, bis
  Google den Termin hält; `GET`/`PATCH /api/events/{id}` nennen `held`, warum ein
  Termin hier nur „belegt“ zu ändern ist; ein Anbieter, der Unlesbares antwortet, ist
  `calendar_sync.invalid_answer` statt eines Fehlers 500; eine Kalender-App, die noch
  Konten nutzen, antwortet beim Entfernen mit ihrer Anzahl (`details.accounts`). Der
  getrennte Worker (`compose.nodes.yml`, Chart) bekommt `HERD_PUBLIC_URL`, damit
  Kopien auf ihren Termin verweisen; wer `HERD_PUBLIC_URL` erst jetzt setzt, bekommt
  seine Kopien einmal neu geschickt. Eine Freigabe in `HERD_CALENDAR_ALLOWED_HOSTS`
  gilt für Abos und CalDAV zugleich: jede Person mit `calendar.sync` darf einen dort
  gelisteten Host als CalDAV-Server nennen (lesen und schreiben, mit `PROPFIND`,
  `REPORT`, `PUT` und `DELETE`, auch über `http`, mit ihrem Passwort), und die Suche
  verrät ihr, ob ein Name auf eine private Adresse zeigt
  ([`SICHERHEIT.md`](SICHERHEIT.md), V1.3.6, V12.3.1, V13.2.4).
- Die Modulprüfung M10b der verbundenen Kalender, in der Oberfläche (ohne Migration
  und ohne Einstellung): ein Termin, der hier nur „belegt“ ändern lässt (fremd
  organisiert oder unvollständig gelesen, `held` am Termin), sagt das beim Öffnen und
  bietet nur „Als belegt zeigen“, die Antwort und die Erinnerungen; eine Adresse, die
  Google gleich einlädt, heißt „wird über Google zugestellt“ (`delivery` `pending`),
  bis die Runde den Termin gesendet hat; „Trennen“ und „Lösen“ sagen, was beim
  Kalenderdienst geschieht (die Termine bleiben, Kopien der Einladungen gehen, ein
  Google-Zugang wird widerrufen, wer hier eingeladen ist, verliert mit „entfernen“ den
  Termin); die Kalenderliste zeigt, wenn ein verknüpfter Kalender angehalten ist,
  scheitert, neu verbunden werden muss, zu groß oder dort weg ist (die beiden letzten
  sind hier nur zu lesen, ebenso der verknüpfte Kalender einer anderen Person);
  Termine eines Kalenders „Nur Verfügbarkeit“ heißen „Belegt“; die Aktivität sagt
  nicht mehr „wird wieder abgeglichen“, wenn ein Konto angehalten ist; die verbundenen
  Kalender bleiben erreichbar, solange sie ein Konto hat; die Verwaltung ändert den
  Clientschlüssel einer Google-App an Ort und Stelle („Ändern …“), und eine abgelehnte
  Entfernung nennt die Zahl der Konten. Die Anleitung für die Google-App beginnt mit
  dem, was vorher gelten muss (Schalter, `HERD_PUBLIC_URL`, `HERD_SECRET_KEY`)
  ([`KALENDER.md`](KALENDER.md#verbundene-kalender-in-der-oberfläche)).
- Die Modulprüfung M10c der Kalenderarbeit der Agenten (ohne Migration und ohne
  Einstellung): Ein Einzeltermin und der Teil, den „diesen und folgende“ abtrennt
  (auch ein Einzeltermin aus einem Import), übernehmen das KI-Kennzeichen und die
  Zurückhaltung vor Spiegelkopien (`copy_out`) der Serie, aus der sie kommen; erst die
  Änderung einer Person gibt die Zeilen frei, die sie schreibt. `read_event` nennt die
  Version eines ganz gesehenen Termins (bei einem Einzeltermin auch seine Serie und
  sein Vorkommen), `list_events` die Recurrence-ID (`occurrence=`) jedes ganz
  gesehenen Vorkommens einer Serie, also genau das, was `update_event` und
  `invite_external` brauchen. `update_event` mit `attendees` und `scope=this` oder
  `following` setzt die Liste am neuen Einzeltermin bzw. am abgetrennten Teil, nicht
  mehr an der ganzen Serie. `search_past_runs` findet die Worte früherer Läufe, die
  keinen Bereich gelesen haben, auch wenn der laufende keinen lesen kann.
  `GET /api/calendar/proposals/{id}` liefert auch entschiedene Vorschläge, bis sie
  gehen (`state`, beim angenommenen `event_id`)
  ([`AGENTEN.md`](AGENTEN.md#kalender-lesen-seit-m10)).
- Die Modulprüfung M10c, Betrieb und Kalender (ohne Migration und ohne Einstellung):
  **Archivieren leert einen Kalender sofort** (auch das Beenden eines Abos): seine
  Termine werden für alle gelöscht, mit Einladungen, Antworten, Erinnerungen und
  Benachrichtigungen, wie beim Lösen einer Verknüpfung mit „entfernen“; wer eine
  Benachrichtigung zu einem davon hatte, bekommt ein Neuladen ihrer Aktivität (keine
  Absage); Spiegelkopien werden zurückgezogen; der Dialog sagt es vorher. Was ein
  Schreiber, der den Kalender kurz zuvor las, danach noch hineinschrieb, löscht die
  nächste Aufräumrunde des Workers. Bisher blieben die Termine eines archivierten
  Kalenders für immer in der Datenbank.
  Anlegen, Ändern und Archivieren eines Kalenders (auch als Abo oder Verknüpfung), ein
  neuer Modus einer Verknüpfung und das Lösen mit behaltenen Terminen gehen jetzt live
  hinaus (Outbox `calendar.created`, `calendar.updated`, `calendar.archived`, als
  `calendar.changed` an die Mitglieder des Bereichs), so laden offene Kalenderseiten
  ihre Liste neu. „Jetzt abrufen“ (auch eine neue Adresse und Fortsetzen) und „Jetzt
  abgleichen“ geben die Leihe eines Workers frei, der mitten in einer Runde stehen
  blieb (Neustart, Rollout), statt bis zu zehn Minuten zu warten; „Jetzt abgleichen“
  erhöht dabei die Version des Kontos
  ([`KALENDER.md`](KALENDER.md), [`SICHERHEIT.md`](SICHERHEIT.md) V15.3.2).

## Was neu ist

- **Wartungsmodus und Einspielen in eine laufende Installation (Task 12):**
  `python -m app.ops restore apply ARCHIV --replace --confirm "<Name der Organisation>"`
  sichert zuerst den jetzigen Stand (Sicherheitsarchiv, Auslöser `pre_restore`),
  schaltet die Wartung ein (API und `/mcp` antworten 503 `maintenance.active` mit
  `Retry-After: 30`, der Worker pausiert, Live-Bearbeitung schließt mit 4503), tauscht
  die Datenbank in einer Transaktion, migriert und meldet alle ab. Scheitert der Tausch,
  bleibt der alte Stand ganz. `python -m app.ops maintenance status|off` ist der Ausweg
  nach einem Abbruch ([`SICHERUNG.md`](SICHERUNG.md#einspielen-in-eine-laufende-installation-wartungsmodus)).
- **Sicherung in der Verwaltung (Task 13):** Verwaltung → Sicherung, nur für Inhaber
  (`backup.manage`): Läufe live, „Jetzt sichern“ (der Worker sichert), Archive
  herunter- und hochladen (bis `HERD_BACKUP_UPLOAD_MAX_BYTES`), „Prüfen“ gegen die
  Installation und „Einspielen …“ mit Bestätigung durch den Namen der Organisation;
  danach zeigt jede offene Seite die Wartungsseite und dann die Anmeldung
  ([`SICHERUNG.md`](SICHERUNG.md#in-der-verwaltung)).
- **Anhänge in S3 (Task 14):** `HERD_STORAGE=s3` mit eigenem S3-Client (SigV4, kein
  SDK, durch die Egress-Prüfung), Sicherung und Wiederherstellung über den Speicher,
  `python -m app.ops storage copy --to s3|local` und `storage check`; Compose
  `compose.s3.yml` (SeaweedFS), Chart `s3.*` ([`SICHERUNG.md`](SICHERUNG.md#anhänge-in-s3)).
- **Mehrere Collab-Instanzen (Task 15):** jede Seite in PostgreSQL an genau eine
  Instanz gebunden (`collab_instance`, `collab_page_owner` mit `epoch`), ohne Redis;
  SIGTERM speichert, gibt frei und schickt die Browser auf eine andere Instanz. Chart
  `collab.replicas` (ab 2 mit RollingUpdate und PDB), Compose `compose.nodes.yml` mit
  `collab-a` und `collab-b` ([`WIKI.md`](WIKI.md#mehrere-collab-instanzen-seit-m9b)).
- **Zweiter Faktor mit TOTP (Task 16):** freiwillig für jedes Konto mit Passwort, im
  Profil mit QR-Code und zehn Wiederherstellungscodes; Anmeldung in zwei Schritten (auch
  nach OIDC), Zurücksetzen durch Admins, ein Code beim Anlegen von Zugangstoken
  ([`ANMELDUNG.md`](ANMELDUNG.md#zweiter-faktor-totp)).
- **ASVS-Lücken J7 bis J14 (Task 18):** Inaktivitätsgrenze der Sitzung, eigene
  Sitzungen im Profil („Angemeldete Geräte“), erneute Anmeldung vor dem Verknüpfen
  eines Anbieters, Schreibgrenze je Person und Minute, optionaler Virenscan (clamd),
  TLS zur Datenbank, wechselbares internes Token, Rückruf je OAuth-App mit Prüfung von
  `iss`, optional getrennte Datenbankrollen. ASVS 5.0 L2 jetzt 197 erfüllt, 52 nicht
  anwendbar, 4 Lücken als dokumentierte Abweichungen ([`SICHERHEIT.md`](SICHERHEIT.md)).
- **Aus den Reviews (Fix-Wellen):** Das Einspielen nimmt aus einem Archiv nur, was zu
  unserem Schema gehört (`archive.dump_foreign`), nutzt den `\restrict`-Schutz von
  `pg_restore`/`psql` und erkennt einen gebrochenen Tausch (`restore.swap_broken`,
  `restore.swap_unknown`); zwei gleichzeitige Anfragen „Jetzt sichern“ oder
  „Einspielen“ starten nur eine (409 `backup.busy`); ein startender Prozess gilt bis zu
  seinem ersten Lesen als in Wartung; die TOTP-Sperre (unten); Collab misst die
  Lebendigkeit an der Uhr der Datenbank; ein Tab ohne Eingabe hält die Sitzung nicht
  mehr am Leben; die Schreibgrenze ist je Route entschieden, mit einem Test über alle
  schreibenden Routen; Skill-Importe werden mitgescannt; die Laufzeitrolle darf
  `alembic_version` nur lesen; der Beweis vor dem Verknüpfen über einen Anbieter
  verlangt eine frische Anmeldung (`prompt=login`, `max_age=600`, `auth_time`).
- **Kein Superuser mehr für die App (review M9b F2-1):** Ein Dump läuft beim Einspielen
  mit der Rolle der App; als Superuser könnte ein manipuliertes Archiv Programme auf
  dem Datenbankserver starten. Jeder mitgelieferte Stack mit eigenem PostgreSQL
  verbindet App, Migration und Sicherung darum als `herd_owner` (nur `LOGIN`,
  Besitzerin der Datenbank, ihres Schemas und aller Objekte darin), die
  `python -m app.stack db-owner` bei jedem Start als Superuser anlegt bzw. nachzieht:
  Compose (`compose.yml` und die Überlagerungen `nodes`, `s3`, `roles`; neuer Dienst
  `db-owner`, Passwort im neuen Volume `secrets`), Hostinger (Dienst `db-owner`, das
  Passwort erzeugt `init` als `db_owner_password`) und das Chart mit
  `postgresql.enabled` (Init-Container `db-owner` im Migrations-Job, Schlüssel
  `owner-password` im erzeugten Secret). Die Verwaltung lehnt das Einspielen als
  Superuser ab (409 `restore.superuser_refused`), `restore apply --replace` ebenso,
  außer mit `--allow-superuser` ([das Risiko](SICHERUNG.md#was-ein-archiv-ausführen-darf)).
- **Hostinger-Stack:** `app` hängt jetzt auch das Volume `backups` ein (für
  Verwaltung → Sicherung) und kennt `HERD_BACKUP_UPLOAD_MAX_BYTES`
  ([`HOSTINGER.md`](HOSTINGER.md)).
- **Demo-Daten aus der Verwaltung (Schlusspaket Task 3):** Die Eigentümerin lädt unter
  Verwaltung → Sicherung drei Demo-Personen (`…@demo.example`, Passwort aus dem
  Dialog) und „Team Nord“ mit Seiten, Nachrichten, Aufgaben, Sprints und Kalender,
  über die eigene API im API-Prozess, ohne Agentenlauf und ohne Verbindung nach außen;
  auf einer Installation, die schon lebt, nur mit getipptem `demo.example` und einer
  Sicherung davor. Zurück geht es über das Archiv von davor oder „Demo-Personen
  sperren“. Neue Tabelle `demo_load` (Migration `e7c3a1f5b9d2`), Schalter
  `HERD_DEMO_ENABLED` ([`SICHERUNG.md`](SICHERUNG.md#demo-daten)).
- **Skill-Bibliothek (Schlusspaket Task 6):** Unter Skills (im Bereich und in der
  Verwaltung) öffnet **Aus Bibliothek …** rund 40 mitgelieferte Skills (Apache-2.0,
  angepasst aus `anthropics/knowledge-work-plugins`); wer die Skills dort pflegt,
  übernimmt ausgewählte als gewöhnliche Skills. Nichts entsteht oder wird zugewiesen
  von selbst, ein vorhandener Name wird nie überschrieben. Neue Routen
  `/api/skill-library…`, keine Migration, keine Einstellung
  ([`AGENTEN.md`](AGENTEN.md#skill-bibliothek-apiskill-library)).
- **Demo-Daten in der Oberfläche (Schlusspaket Task 4):** Verwaltung → Sicherung hat
  den Abschnitt „Demo-Daten“: ein Dialog sagt, was entsteht und was nicht, was als
  frisch gilt und ob vorher gesichert wird (ohne `HERD_BACKUP_DIR` auf einer frischen
  Installation: kein automatischer Weg zurück); danach der Schritt live, die drei
  Konten, „Demo-Personen sperren“ und „Stand vor den Demo-Daten einspielen …“. Aus dem
  Review der zweiten Welle: Als frisch gilt eine Installation nur noch ohne weitere
  Person außer der ersten Eigentümerin und ohne Agent; ein Laden gilt erst nach 60
  Minuten als unterbrochen, und die Aufgabe schreibt dann nichts mehr in seine Zeile
  (eine Sicherung, die länger als 15 Minuten dauert, kann einem Laden nicht vorangehen:
  [`SICHERUNG.md`](SICHERUNG.md#demo-daten)); die beiden Demo-Agenten tragen je zwei
  Skills aus der Bibliothek.
- **Hilfe in der Verwaltung (Schlusspaket Task 8):** `/admin` ist eine Übersicht mit
  einer Karte je Bereich, den man verwalten darf; jedes Feld und jeder Schalter der
  Verwaltung hat einen Hilfetext, manche einen Verweis ins Fachdokument. Neu
  Verwaltung → System (`GET /api/admin/system`, Recht `audit.read`): die Einstellungen
  des Betreibers in Gruppen, jede mit ihrem Wert oder, bei Geheimnissen und Adressen mit
  Zugangsdaten, nur „gesetzt“/„nicht gesetzt“, und ob es der Standard ist. 34 Einstellungen
  zeigt die Seite nicht (die Datenbankadresse, Dateipfade von Geheimnissen, Ports,
  Feinwerte und was nur Tests oder der erste Start lesen; je mit Grund im Code). Aus
  dem Modul-Review: Jede Zeile nennt, wer die Einstellung liest (API, Worker,
  Sicherungsdienst, Migration); einen Wert zeigt die Seite nur für das, was die
  antwortende API liest, sonst „wird im Worker eingestellt“ usw. (in Rolle `all` auch
  Worker und Migration). Der Sicherungsordner heißt „vorhanden“ oder „nicht vorhanden“
  (vorhanden und beschreibbar), ein leeres `HERD_BACKUP_DIR` gilt als `/backups`. Eine
  Adresse mit unlesbarem Port zeigt die Seite als „gesetzt“ statt mit einem Fehler.
  **Damit der Sicherungsplan in der Verwaltung stimmt, bekommt die API jetzt auch
  `HERD_BACKUP_SCHEDULE` und die drei `HERD_BACKUP_KEEP_*`** (beide Compose-Dateien, der
  Hostinger-Stack und das Chart aus `backup.schedule` und `backup.keep*`); wer eigene
  Manifeste pflegt, gibt sie der API mit denselben Werten wie dem Sicherungsdienst. Ob
  eine Kopie außer Haus geht, liest nur der Sicherungsdienst; die Seite sagt das, statt
  „keine Kopie“ zu behaupten.
- **Demo-Daten, Korrekturen aus dem Modul-Review:** Ob vor dem Laden gesichert wird,
  entscheidet jetzt, ob der Sicherungsordner im API-Prozess vorhanden und beschreibbar
  ist (vorher galt er immer als da). Im Chart mit der ReadWriteOnce-PVC lädt so eine
  frische Installation ohne Sicherung, eine mit Inhalten bekommt 409
  `demo.backup_required` (vorher endete jedes Laden mit `demo.backup_failed`). Nimmt
  binnen 60 Sekunden kein Worker die Sicherung davor auf, endet das Laden mit
  `demo.worker_missing` statt nach 15 Minuten mit `demo.backup_failed`. Wurde die
  Sicherung von davor eingespielt, zeigt der Abschnitt „Stand vor den Demo-Daten
  wiederhergestellt“ (Zustand `restored`) statt einer roten Unterbrechung. Ein zu kurzes
  Passwort wird mit der Mindestlänge benannt
  ([`SICHERUNG.md`](SICHERUNG.md#demo-daten)).
- **Dokumentation (Schlusspaket Task 9):** neu [`KONFIGURATION.md`](KONFIGURATION.md)
  (jede Einstellung mit Standard, Leser, Wirkung und Ort in Compose, Chart und
  Hostinger, von Tests gegen den Code geprüft), [`INSTALLATION.md`](INSTALLATION.md)
  (welcher der drei Wege passt), [`BENUTZUNG.md`](BENUTZUNG.md) (Rundgang für neue
  Personen) und [`BETRIEB.md`](BETRIEB.md) (die Betriebshinweise, die bisher in der
  README standen); die README ist neu geordnet.
- **Bereitstellung nachgewiesen (Schlusspaket Task 11):** [`HOSTINGER.md`](HOSTINGER.md)
  endet mit „Ausprobieren mit Demo-Daten“ (drei Klicks und ein Passwort, die Sicherung
  davor im Volume `backups`, die drei Anmeldungen, die Wege zurück). Die CI spielt das
  auf dem Hostinger-Stack durch (`deploy/scripts/hostinger-smoke.sh`: frisch, Sicherung,
  geladen, eine Demo-Person meldet sich an) und mit `SMOKE_NODES=1` über zwei API-Knoten
  (`deploy/compose/smoke.sh`: geladen auf Knoten A in eine Installation mit Inhalten,
  also mit getipptem Wort, der Fortschritt als `backup.changed` und das Ende auf Knoten
  B, beide Agenten mit den Skills der Bibliothek). Jeder Smoke fragt das Image nach den
  Demo-Bausteinen und der Skill-Bibliothek samt `LICENSE` und `NOTICE`. An
  `docker-compose.yml` und `.env.example` ändert sich dadurch nichts.
- **Korrekturen aus dem Gesamt-Review (Schlusspaket Task 13):**
  - Eine Drive-Datei, deren Verweis nach dem Lesen für KI gesperrt (oder gelöscht)
    wird, erreicht kein Modell mehr: Der Lauf, der sie las, endet vor dem nächsten
    Modellaufruf mit `policy_blocked`, und `search_past_runs` findet nichts mehr aus
    ihm (G2-1, [`AGENTEN.md`](AGENTEN.md)). Läufe vor diesem Stand vermerken den
    Verweis nicht und sind davon nicht erfasst.
  - Die Freigabeprüfung (`check-chart-version.sh`, auch in der CI) lehnt jetzt einen
    Stand ab, dessen Hostinger-Stack als Standard nicht das `X.Y` der Version nennt
    (G5-1): Mit 1.1.0 wird der Standard `1.1`.
  - Scheitert ein Teil des Aufräumens im Worker (etwa ein S3-Speicher, der eine Datei
    nicht löschen lässt), laufen die übrigen Teile trotzdem; vorher hielt er die
    Aufbewahrung aller später geprüften Tabellen für immer an. Im Log
    `due.cleanup_part_failed` mit dem Teil (G3-2).
  - Die Aufbewahrung der Sicherungen lässt das Archiv vor dem Laden der Demo-Daten
    stehen; vorher löschte die nächste Sicherung desselben Tages diesen einzigen Weg
    zurück, und die Seite bot ihn weiter an. Fehlt die Datei, nennt die Seite keinen
    Weg zurück mehr (G3-1, [`SICHERUNG.md`](SICHERUNG.md#demo-daten)).
  - Das Update einer Compose-Installation in [`BETRIEB.md`](BETRIEB.md#freigaben-und-updates)
    baut das Image jetzt aus den Quellen der Freigabe (`git checkout vX.Y.Z`, dann
    `docker compose up -d --build --wait`); der frühere Schritt `docker compose pull`
    ließ die alte Version laufen (G5-2).
  - Ein Lesezugriff eines Agenten auf Drive oder ein Postfach, dessen Eintrag ins
    Protokoll an einer Zeitgrenze der Datenbank scheiterte, zählt jetzt gegen die
    Grenze je Lauf (`HERD_DRIVE_MAX_READS_PER_RUN`, `HERD_MAIL_MAX_READS_PER_RUN`);
    vorher konnte ein Lauf so beliebig oft fragen (G2-3).
  - Wird eine Sicherung zurückgespielt, während Demo-Daten laden, schreibt der Ladevorgang
    nichts mehr in die zurückgespielte Datenbank (G3-5).
  - Das Image trägt jetzt `LICENSE` und `NOTICE` des Produkts unter `/app/` und die
    Lizenz der mitgelieferten Schrift Inter (OFL-1.1) unter `/app/licenses/` (G5-9).
  - [`HOSTINGER.md`](HOSTINGER.md#grenzen) sagt, dass dieser Stack keinen Wechsel von
    `HERD_SECRET_KEY` anbietet (G5-8); [`deploy/compose/README.md`](../deploy/compose/README.md)
    nennt jetzt jede Variable, die die Compose-Dateien lesen (G5-5).

## Einstellungen

Neu (alle optional, mit Standard; in beiden Compose-Dateien und im Chart, soweit nicht
anders gesagt):

| Einstellung | Standard | Wofür | Chart |
|---|---|---|---|
| `HERD_SESSION_IDLE_HOURS` | `24` (`0` = aus) | Sitzung endet nach so vielen Stunden ohne Nutzung | `api.sessionIdleHours` |
| `HERD_WRITE_RATE_PER_MINUTE` | `120` | Schreibaktionen je Person bzw. Agent und Minute, darüber 429 `rate.limited` | `writeLimit.perMinute` |
| `HERD_UPLOAD_RATE_PER_MINUTE` | `30` | Uploads (Anhänge, Importe) je Person und Minute | `writeLimit.uploadsPerMinute` |
| `HERD_CLAMAV_ADDRESS` | leer (aus) | `host:port` eines clamd; dann werden Anhänge und Importe vorher gescannt (fail closed) | `virusScan.clamavAddress`, `virusScan.egress` |
| `HERD_DATABASE_SSLMODE` | leer | `disable` … `verify-full`, gewinnt über `sslmode` in der URL; gilt für die App, LISTEN und die pg-Werkzeuge | `database.sslMode` |
| `HERD_DATABASE_SSLROOTCERT` | leer | CA-Datei für `verify-ca`/`verify-full` (ohne: bei `verify-full` die CAs des Systems; `verify-ca` ohne sie ist ein Startfehler) | `database.caSecret` |
| `HERD_INTERNAL_TOKEN_PREVIOUS` (`_FILE`) | leer | das alte interne Token während eines Wechsels (nur die API) | Schlüssel `previous` im Token-Secret |
| `HERD_MIGRATE_DATABASE_URL`, `HERD_MIGRATE_DATABASE_PASSWORD` (`_FILE`) | leer | Migrationsrolle (besitzt das Schema; Migration, `python -m app.ops`) | `database.migrate.url`, `database.migrate.existingSecret` |
| `HERD_DATABASE_RUNTIME_ROLE` | leer | Laufzeitrolle, bekommt nach jeder Migration die Datenrechte; Pflicht zusammen mit `HERD_MIGRATE_DATABASE_URL` | `database.migrate.runtimeRole` |
| `HERD_STORAGE` | `local` | `local` oder `s3` | `s3.enabled` |
| `HERD_S3_ENDPOINT`, `HERD_S3_REGION` (`us-east-1`), `HERD_S3_BUCKET`, `HERD_S3_PREFIX`, `HERD_S3_ACCESS_KEY_ID`, `HERD_S3_SECRET_ACCESS_KEY` (`_FILE`) | – | der S3-Speicher | `s3.endpoint`, `s3.region`, `s3.bucket`, `s3.prefix`, `s3.existingSecret` |
| `HERD_COLLAB_ADVERTISE_URL` | – | Adresse, unter der die API einen Collab-Prozess erreicht (`ws://host:port`); **Pflicht für jeden Collab-Prozess**, in Rolle `all` und im Chart gesetzt | aus der Pod-IP |
| `HERD_BACKUP_UPLOAD_MAX_BYTES` | `2147483648` | größtes Archiv, das ein Inhaber hochlädt (nur API) | `backup.uploadMaxBytes` |
| `HERD_CALENDAR_IMPORT_MAX_BYTES` | `5242880` (5 MiB) | API und Worker: größte `.ics`-Datei eines Imports (darüber 413 `calendar.import_too_large`) und größte Antwort eines Abos, entpackt gezählt (1 KiB bis 100 MiB) | `calendar.importMaxBytes` |
| `HERD_CALENDAR_PARSE_CPU_SECONDS` | `20` | API und Worker: CPU-Sekunden des Kindprozesses, der eine Datei liest (Import, Abo, eine Seite CalDAV; 1 bis 300, darüber 422 `calendar.import_too_costly`) | `calendar.parseCpuSeconds` |
| `HERD_CALENDAR_ALLOWED_HOSTS` | leer | API **und Worker**: private Hosts (Namen oder CIDR, kommagetrennt), die ein Abo oder ein CalDAV-Konto nennen darf; ein CalDAV-Server darunter auch über `http://` | `calendar.allowedHosts` |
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

Ein leerer Wert von `HERD_DATABASE_PASSWORD_FILE` gilt jetzt als nicht gesetzt (so hebt
`compose.roles.yml` die Datei aus `compose.yml` für die Laufzeitrolle auf).

Wer eigene Compose-Dateien oder Manifeste pflegt: Die Kalender-Einstellungen braucht
auch der Worker (Abos und verbundene Kalender laufen dort), nicht nur die API; Collab
liest keine davon ([`KALENDER.md`](KALENDER.md), „Betrieb“).

Die `HERD_MAIL_*`- und `HERD_DRIVE_*`-Einstellungen stehen seit M11 Task 21 in beiden
Compose-Dateien und im Chart, jeweils für die Rollen, die sie lesen: die Grenzen des
Lesens und Sendens einer Mail, `HERD_MAIL_ALLOWED_HOSTS` und `HERD_DRIVE_READ_MAX_BYTES`
für API **und** Worker (mit denselben Werten), der Abstand des Eingangs und die Grenzen
je Lauf eines Agenten nur für den Worker. Wer eigene Compose-Dateien oder Manifeste
pflegt, gibt sie ebenso weiter. Mit `networkPolicy.enabled` öffnet das Chart API und
Worker die Mail-Ports 993, 143, 465 und 587 (`mail.egress`, eine eigene NetworkPolicy;
IMAP und SMTP gehen nie über `HERD_AI_EGRESS_PROXY`); Google (Drive, Gmail, Kalender)
erreichen beide wie bisher über `networkPolicy.aiEgress`.

Der Hostinger-Stack reicht von diesen nur `HERD_BACKUP_UPLOAD_MAX_BYTES` durch; dort
gelten für die übrigen die Standards ([`HOSTINGER.md`](HOSTINGER.md#grenzen)).

**Entfernt: `HERD_COLLAB_URL`.** Die API wählt die Collab-Instanz jetzt je Seite aus
den angemeldeten Instanzen; die Einstellung hat keinen Leser mehr und wird ignoriert.
Wer Collab-Prozesse selbst startet (eigenes Compose, eigene Manifeste), setzt bei
jedem `HERD_COLLAB_ADVERTISE_URL`; ohne sie endet der Prozess mit Exit-Status 2. Meldet
sich keine Instanz an, schließt das Relay mit 4502 `collab.unavailable`.

## Hinweise zum Update

Vorher sichern ([`BETRIEB.md`](BETRIEB.md#freigaben-und-updates), „Update einer Installation“), dann:

- **Migrationen:** zweiundvierzig neue Revisionen nach `9e4b6d2f8a17` (Head `e7c3a1f5b9d2`), alle erweiternd (neue
  Tabellen, neue Spalten mit Standard, ein Index): `a3c5e7f9b2d4` Wartung, `c4d8e1f7a2b9` TOTP,
  `daa60bc7c565` Collab-Instanzen, `e1f4a7c2b9d3`, `f2a5b8c3d6e9`, `a6c9d2e5f8b1`
  Sitzungen (letzte Nutzung, Gerät und Anmeldezeit, erneute Anmeldung), `b7d0e3f6a9c2`
  Aussteller der OAuth-Apps, `e4b6c8d0f2a3` TOTP-Sperre, `c8e1f4a7b0d3` frische
  Anbieter-Anmeldung, `b1c4e7a90d23` Kalender, `c5e8a1d4f7b2` Termine und
  `d5f8a1c3e7b9` Zweck der Zugänge und OAuth-Apps (M10), `e2c7a9f4b6d1`
  Einladungen (M10 Task 4), `f3a9c6e1d8b4` Erinnerungen (M10 Task 6),
  `f3a9c1e5b7d2` Zeitzone der Person (M10 Task 5, eine Spalte ohne Standard) sowie
  `a7c2e4f6b8d1` ein Teilindex der Zähltabelle `rate_limit_hit` (M10 Task 5) sowie
  `b4d6f8a2c9e3` `sequence` (Standard 0) und `organizer_email` eines Termins (M10
  Task 7b, Import und Export) sowie `c5e8a2f4d6b1` die Feeds (M10 Task 8a: Tabelle
  `calendar_feed`, Spalte `calendar_setting.feeds_enabled` mit Standard aus) sowie
  `c8e1f5a3d7b2` Abos (M10 Task 8b: die Tabelle
  `calendar_subscription` mit `answered_empty` (Standard `false`: ob die letzte
  Antwort ein leerer Kalender war), die Art eines Kalenders `kind` mit Standard `local`, eine
  Spalte `calendar_subscription_id` der Benachrichtigungen) sowie `d9f2b4c6e8a1` den
  SHA-256 der zuletzt ganz geschriebenen Antwort eines Abos
  (`calendar_subscription.body_sha256`, ohne Standard; M10a) sowie `e3a7c9d1f5b2` den
  Abgleich verbundener Kalender (M10 Task 13b: die Tabellen `calendar_account`,
  `calendar_link`, `calendar_event_link` und `calendar_sync_conflict`) sowie
  `f4b8d2e6a1c9` die Hinweise des Abgleichs (M10 Task 13c: die Spalte
  `notification.calendar_account_id`, ohne Standard) sowie `a7c3e9f1b5d4` den
  Fingerabdruck des Anbieter-Kontos und den Stand je Termin bei Google (M10 Task 14:
  `calendar_account.identity_digest` und `identity_key`, ohne Standard;
  `calendar_event_link.lossy`, `partial` und `withdrawn`, Standard `false`)
  sowie `b8d4f2a6c1e3` das Ziel für Einladungen (M10 Task 16:
  `calendar_account.copy_link_id`, ohne Standard, beim Löschen der Verbindung `NULL`;
  `calendar_event_link.copy` und `copy_ours`, Standard `false`; die neue Tabelle
  `calendar_remote_deletion`, die Objekte von Kopien bis zu ihrer Löschung beim
  Anbieter merkt, höchstens 30 Tage), `c3f7a9e1d5b8` den zuletzt gelesenen Text
  eines CalDAV-Termins (Modulprüfung M10b: `calendar_event_link.remote_text`, ohne
  Standard; geht mit seiner Verknüpfung) sowie `d6e1a3f7b9c2` die Vorschläge von Agenten
  (M10 Task 19: die Tabelle `calendar_event_proposal`, offene verfallen nach 14 Tagen,
  Zeilen gehen 30 Tage danach; `calendar_event.created_by_run_id`, ohne Standard, das
  KI-Kennzeichen; `calendar_event.copy_out`, Standard `true`; die Spalte
  `notification.event_proposal_id`) sowie `b5d9e3a7c1f4` die Zugänge für Drive und
  Postfächer (M11 Task 1: die Spalte `connector.space_id`, ohne Standard, beim Löschen
  des Bereichs mit gelöscht; die Tabelle `integration_setting` mit beiden Schaltern
  aus) sowie `c7e2a4f9d1b3` die Drive-Verbindungen (M11 Task 3: die Tabelle
  `drive_account`; die Spalte `notification.drive_account_id`, ohne Standard, geht mit
  ihrer Verbindung) sowie `d8f3b1a6c4e9` die Drive-Verweise (M11 Task 4: die Tabelle
  `drive_link`, geht mit ihrem Ziel),
  sowie `e8b4d2f6a9c1` die Postfächer (M11 Task 11: die Tabelle `mailbox`; ein Postfach
  geht mit seiner Person oder seinem Bereich, sein Zugang setzt `connector_id` beim
  Löschen auf `NULL`) sowie `f2a6c8e4b1d7` das Einlesen verwiesener Ordner (M11 Task 5:
  `drive_link.folder_ids` und `walked_at`, ohne Standard, `walk_truncated`, Standard
  `false`; eine Prüfung, die sie nur an Ordnern zulässt) sowie `a3d7f1c9e5b2` die Pause
  eines Postfachs (M11 Task 12: `mailbox.timeouts`, Standard `0`, und
  `mailbox.not_before`, ohne Standard) sowie `b9e4c2a7d5f1` die Entwürfe (M11 Task 13:
  die Tabelle `mail_draft`, geht mit ihrem Postfach; gesendete und verworfene 30 Tage
  danach) sowie `c4f8a2d6e1b9` den Zustand `unknown` eines Entwurfs und die
  Sendeversuche (Prüfung von M11 Task 13: die Tabelle `mail_send_attempt`, Zeilen nach
  2 Tagen) sowie `d7a3f9c1b5e2` übernommene Mails (M11 Task 14: die Tabelle `mail_ref`,
  `mail_draft.mail_ref_id`, ohne Standard) sowie `f1c5a9e3d7b4` das System als Meldende,
  die Nachrichtenart `mail` und den Hinweis `mail_paused` (M11 Task 15a:
  `notification.mailbox_id`, ohne Standard) sowie `b6f2d8a4c1e7` den Eingang der
  Team-Postfächer (M11 Task 15b: `mailbox.intake`, Standard `false`, und die Spalten
  seiner Abrufe) sowie `c2e8a4f6b9d3` den Suchindex über Nachrichten von Personen und
  Mails (Prüfung von M11 Task 15a: `ix_message_search_text`, **gebaut mit
  `CONCURRENTLY` außerhalb der Transaktion der Migration**, Nachrichten gehen währenddessen
  weiter; die Prüfungen aus `f1c5a9e3d7b4` werden dabei validiert) sowie `e5b1c7d3f9a2`
  (Prüfung von M11 Task 15b: ein Index der Übernahmen, `mailbox.poll_skipped`) sowie
  `a9d4e2f6c8b1` `mailbox.ai_access` (M11 Task 18, Standard `false`) sowie
  `c5e7a9b1d3f6` `mail_draft.run_id` (M11 Task 19, ohne Standard) sowie `e7c3a1f5b9d2`
  die Tabelle `demo_load` (Schlusspaket Task 3).
  Elf ersetzen Bedingungen: `e4b6c8d0f2a3` erweitert die
  erlaubten Gründe einer Benachrichtigung um `totp_locked` (`contract_of`
  `7c2e9a4f1b86`), `e2c7a9f4b6d1` um die fünf Kalendergründe und ihr Ziel, den Termin
  (`contract_of` `9e4b6d2f8a17`), `f3a9c6e1d8b4` den eindeutigen Index der
  Benachrichtigungen zu Terminen um das Vorkommen einer Erinnerung (`occurs_at`,
  `NULLS NOT DISTINCT`; `contract_of` `9e4b6d2f8a17`; der neue Index wird vor dem
  Entfernen des alten gebaut), `c8e1f5a3d7b2` die Gründe einer Benachrichtigung um
  `calendar_paused` und ihr Ziel, das Abo, und die Organisatoren eines Termins um
  `system` (`contract_of` `9e4b6d2f8a17`), `f4b8d2e6a1c9` die Gründe um
  `calendar_sync` und ihr Ziel, das Kalenderkonto (Spalte
  `notification.calendar_account_id`, ein Teilindex je Person, Konto und Grund; M10
  Task 13c; `contract_of` `9e4b6d2f8a17`), `a7c3e9f1b5d4` die Zustände einer
  Kalenderverbindung um `gone` (M10 Task 14; `contract_of` `9e4b6d2f8a17`),
  `d6e1a3f7b9c2` das Ziel einer Benachrichtigung um den Vorschlag (Grund
  `event_proposal`, M10 Task 19; `contract_of` `9e4b6d2f8a17`), `b5d9e3a7c1f4` die
  Arten, Zwecke und Eigentümer der Zugänge und die Zwecke der OAuth-Apps um `drive`,
  `mail`, `space` und `password` (M11 Task 1; `contract_of` `9e4b6d2f8a17`),
  `c7e2a4f9d1b3` die Gründe einer Benachrichtigung um `drive_reconnect` und ihr Ziel,
  die Drive-Verbindung (M11 Task 3; `contract_of` `9e4b6d2f8a17`), `c4f8a2d6e1b9` die
  Zustände eines Entwurfs um `unknown` (`contract_of` `9e4b6d2f8a17`), `f1c5a9e3d7b4`
  den Meldenden eines Tickets um `system`, die Art und den Verfasser einer Nachricht um
  `mail` und die Gründe einer Benachrichtigung um `mail_paused` mit ihrem Ziel, dem
  Postfach (M11 Task 15a; `contract_of` `9e4b6d2f8a17`; die neuen Prüfungen erst
  `NOT VALID`, validiert von `c2e8a4f6b9d3`); jede Zeile, die vorher galt, gilt weiter, und der
  alte Code schreibt weiter nur erlaubte Werte. Ein Prozess von 1.0.0 liefe also gegen
  die neue Datenbank weiter, bis er ersetzt ist (`check_migrations.py` mit
  `RELEASED=9e4b6d2f8a17`), mit einer Lücke: Die Aktivität einer Person mit einer
  neuen Benachrichtigung (`totp_locked`, eine Einladung) beantwortete er mit 500, weil
  sein Schema den Grund nicht kennt. **Alle API-Prozesse ersetzen, bevor jemand
  einlädt.** Ab diesem Stand lässt die Aktivität Gründe, die sie nicht kennt, aus
  (statt 500), damit ein späterer Stand neben ihm laufen kann. Da 1.0.0 nirgends
  läuft (oben), betrifft das nur einen selbst gebauten Stand. Nicht auf 1.0.0
  zurückgehen, sobald jemand TOTP eingeschaltet hat: 1.0.0 kennt die TOTP-Tabellen
  nicht und meldet diese Personen nur mit dem Passwort an.
- **Datenbankrolle `herd_owner` (Compose, Hostinger, Chart mit eigenem PostgreSQL):**
  Kein Schritt von Hand. Beim ersten Start nach dem Update legt `db-owner` die Rolle an,
  erzeugt ihr Passwort (Compose: Volume `secrets`; Hostinger: `init`; Chart: Schlüssel
  `owner-password`, den `lookup` im bestehenden Secret ergänzt) und übergibt ihr die
  Datenbank, das Schema `public` und alles, was der Superuser bis dahin angelegt hatte;
  die App verbindet sich danach als `herd_owner`. `POSTGRES_PASSWORD` bleibt das
  Passwort des Superusers und wird nur noch von `db-owner` benutzt. Wer im Chart
  `database.existingSecret` mit dem eigenen PostgreSQL nutzt, legt dort vorher den
  Schlüssel `owner-password` an (sonst startet der Migrations-Job nicht). Eine
  Datenbank zum Einspielen in eine leere Installation wird jetzt mit
  `OWNER herd_owner` angelegt ([`SICHERUNG.md`](SICHERUNG.md)). Wer selbst als
  Superuser einspielen muss: `--allow-superuser`, nur mit Archiven aus der eigenen
  Installation.
- **Kürzere Sitzungen.** Eine Sitzung endet jetzt auch nach 24 Stunden ohne Nutzung
  (vorher nur nach 7 Tagen). Wer das nicht will: `HERD_SESSION_IDLE_HOURS=0`.
- **Schreibgrenze.** Mehr als 120 Schreibaktionen einer Person in einer Minute
  (30 Uploads) beantwortet die API mit 429 `rate.limited` und `Retry-After`. Eigene
  Skripte, die in Massen schreiben, warten den `Retry-After` ab (wie `app/demo/api.py` und
  `loadsetup`). Agenten und `/mcp` zählen wie Personen.
- **Anmeldung mit 202.** Für eine Person mit TOTP antwortet `POST /api/auth/login` mit
  202 `{second_factor: "totp"}` und öffnet noch keine Sitzung; der zweite Schritt ist
  `POST /api/auth/login/second-factor`. Skripte, die sich als Person anmelden, nehmen
  ein Konto ohne TOTP oder ein Zugangstoken.
- **TOTP-Sperre.** 10 falsche Codes innerhalb von 24 Stunden sperren den zweiten
  Faktor der Person für eine Stunde (429 `auth.second_factor_locked`, auch für einen
  richtigen Code; Audit `user.totp_locked`, Hinweis in der Aktivität der Person). Ein
  Admin hebt die Sperre mit „Zwei-Faktor zurücksetzen“ auf.
- **OAuth-Apps: neue Rückrufadresse eintragen.** Jede OAuth-App (Konnektoren, M8) hat
  jetzt ihre eigene Rückrufadresse `<HERD_PUBLIC_URL>/api/ai/oauth/<id>/callback`; ihre
  Karte in der Verwaltung zeigt sie (`callback_url`). Sie muss beim Anbieter (GitHub,
  GitLab …) eingetragen werden. Die alte gemeinsame Adresse `/api/ai/oauth/callback`
  beendet nur noch Abläufe, die mit ihr begonnen haben; neue Verbindungen scheitern,
  bis die neue Adresse eingetragen ist. Apps, die vor dem Update angelegt wurden, haben
  **keinen Aussteller** (`issuer`): Ein gesendetes `iss` wird dann nicht verglichen,
  bis ein Admin die App bearbeitet und den Aussteller einträgt (die Erkennung über
  Discovery schlägt ihn vor) ([`MCP.md`](MCP.md)).
- **Verknüpfen eines Anbieters** verlangt jetzt das Passwort oder eine frische
  Anmeldung über einen schon verknüpften Anbieter (403 `auth.reauth_required` sonst).
- **Eigene Collab-Prozesse:** `HERD_COLLAB_URL` entfernen, `HERD_COLLAB_ADVERTISE_URL`
  setzen (oben). Rolle `all`, Compose und das Chart erledigen das selbst. Liefe
  während eines Wechsels noch ein Collab-Prozess von 1.0.0 (nur bei einem selbst
  gebauten Stand, oben), bediente die API ihn nur, solange keine neue Instanz die Seite
  besitzt; Browser sähen kurz „Getrennt – neuer Versuch …“.
- **Sicherung in der Verwaltung braucht das Sicherungsverzeichnis in API und Worker.**
  Compose und der Hostinger-Stack hängen das Volume `backups` jetzt ein. Im Chart nur,
  wenn sich die PVC teilen lässt (`backup.persistence.accessModes: [ReadWriteMany]`
  oder `backup.persistence.existingClaim`); die ReadWriteOnce-PVC aus 1.0 bleibt dem
  CronJob, die Seite zeigt dann keine Archive und „Jetzt sichern“ endet mit
  `backup.io` (Umstellen: [`SICHERUNG.md`](SICHERUNG.md#in-der-verwaltung)). Ein Proxy
  vor der App muss Uploads bis `HERD_BACKUP_UPLOAD_MAX_BYTES` durchlassen.
- **Werkzeuge für das Einspielen im Betrieb:** `pg_restore` und `psql` mindestens
  **16.10 bzw. 17.6** (18 ab .0), sonst lehnt `--replace` mit `restore.tools_too_old`
  ab (erst diese Versionen kennen `\restrict`). Das Image bringt `postgresql-client-17`
  aus Debian mit; prüfen muss das nur, wer mit eigenen Werkzeugen einspielt
  (Entwicklungsrechner, eigenes Image). Die Datenbankrolle, die einspielt, muss das
  Schema `public` besitzen (oder Besitzerin der Datenbank sein, der es gehört) und darf
  kein Superuser sein (oben).
- **Getrennte Datenbankrollen (optional):** Mit `HERD_MIGRATE_DATABASE_URL` und
  `HERD_DATABASE_RUNTIME_ROLE` lehnt die Verwaltung das Einspielen ab
  (`restore.not_schema_owner`): Die App hat dann nur die Laufzeitrolle. Eingespielt
  wird mit der Migrationsrolle auf der Kommandozeile (Backup-Dienst bzw. ‑Job);
  „Jetzt sichern“ geht weiter ([`SICHERUNG.md`](SICHERUNG.md#getrennte-datenbankrollen-seit-m9b-optional)).
- **Virenscan:** Mit `HERD_CLAMAV_ADDRESS` werden Uploads abgelehnt, solange clamd
  nicht antwortet (503 `attachment.scan_unavailable`); ein Fund ist 422
  `attachment.rejected_by_scan`. Hochgeladene Sicherungsarchive werden nicht gescannt.
- **Internes Token wechseln** geht jetzt ohne Ausfall über
  `HERD_INTERNAL_TOKEN_PREVIOUS` ([`WIKI.md`](WIKI.md#internes-token-wechseln)).
- **Archive aus 1.0.0** lassen sich einspielen, auch in eine laufende Installation;
  die Migration hebt sie an.

## Bekannte Grenzen

- Noch nicht enthalten aus M5: Embeddings, hybride Suche, Docling (M5 Tasks 8 bis 11).
  Aus Drive werden darum nur Google Docs, Sheets, Slides, Markdown, Text und HTML als
  Seite übernommen und von `read_drive_file` gelesen; PDF und Office folgen mit Docling.
- **Drive und Gmail sind nicht gegen echtes Google geprüft** (Frage J1): Es gibt noch
  keinen OAuth-Client von Google; `drive.readonly` und `gmail.readonly` sind bei Google
  eingeschränkte Umfänge (außerhalb des eigenen Workspace eine Prüfung durch Google, im
  Status „Testing“ verfallen Erneuerungen nach 7 Tagen). Ob ein abgelehnter Wechsel
  des Google-Kontos die Zustimmung wirklich unberührt lässt, ist dort zu bestätigen.
- Keine Microsoft-Postfächer (Microsoft 365, Outlook.com: kein IMAP-Passwort), kein
  XOAUTH2 für IMAP; Gmail-Konten ohne Google-App gehen über IMAP mit App-Passwort.
- Die Mail-Ansicht kennt nur den Posteingang, keine Ordner, keine Markierungen, keine
  ausgehenden Anhänge und kein Bcc; die interne Suche findet keine Mails, Drive-Inhalte
  oder Verweise, und `/mcp` bietet nichts aus Drive und Mail.
- Agenten lesen kein Team-Postfach (nur das eigene der fragenden Person, wenn sie es
  geöffnet hat); Team-Post erreicht sie nur über Übernommenes.
- Gemessene Schwächen von Mail (Task 23, oben): viele Personen zugleich und hängende
  Mailserver füllen das Tor eines Prozesses (429 `mail.busy`); eine Runde des Eingangs
  wartet auf ihr langsamstes Postfach. Google Drive und Gmail sind nicht gemessen.
- Nicht ausgeführt in dieser Umgebung (kein Docker, kein Cluster): `smoke.sh` mit
  `SMOKE_NODES=1` und `SMOKE_S3=1`, die Abläufe zum Einspielen in Compose und
  Kubernetes, Collab-Instanzen als eigene Pods, getrennte Rollen in einem echten
  Deployment. Diese Prüfungen stehen in der CI.
- Hochgeladene Archive löscht die Oberfläche nicht, und die Aufbewahrung räumt sie
  nicht auf (nur im Verzeichnis löschen).
- Mit mehreren API-Pods läuft „Einspielen“ in dem Pod, der die Anfrage annahm; wird er
  vor der Wartung beendet, ist der Versuch verloren (nichts halb getan, noch einmal
  starten).
- Eine Collab-Adresse aus einer IPv6-Pod-IP bildet das Chart nicht (eckige Klammern).
- Die vier übrigen ASVS-Lücken sind dokumentierte Abweichungen: V5.4.3 ohne
  eingestellten Scanner, V6.3.3 (TOTP ist freiwillig, J3), V12.3.3 und V12.3.4 (TLS
  zwischen API und Collab-Prozess; Mesh mit mTLS oder NetworkPolicy als
  Betriebsvoraussetzung).
- Gemessen und nicht gemessen: [`STECKBRIEF.md`](STECKBRIEF.md).
