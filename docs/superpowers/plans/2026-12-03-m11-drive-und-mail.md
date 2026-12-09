# M11 Google Drive und E-Mail — Umsetzungsplan

**Überarbeitet nach Review (3.12.2026):** Der Plan wurde unabhängig geprüft (`.superpowers/sdd/m11/review-plan.md`: 2 kritische, 24 wichtige, 18 kleine Befunde, P-1 bis P-44); alle sind eingearbeitet, die Zuordnung steht dort im Abschnitt „Review-Abgleich“. Geändert: (1) **Agenten und Post:** Agenten lesen nur das eigene Postfach der auslösenden Person (Entscheid J6), auch im Lauf ihrer Automation (J7); Team-Post erreicht Agenten nur über Übernommenes; die Marke „von außen“ gilt auf jedem Weg, auf dem Mailtext in einen Lauf kommt. (2) **Drive:** Über die Verbindung eines Bereichs hängt nur an, wer `drive.moderate` hat oder eine Datei unterhalb eines schon verwiesenen Ordners wählt; die Verbindung des Bereichs dient nur Verweisen, die über sie entstanden; Titel werden nur ausdrücklich aufgefrischt; geteilte Ablagen; der Gang durch Ordner läuft beim Anhängen, nie in der Suche. (3) **Zugänge:** eigener Besitzwert `space` am Konnektor statt `shared`. (4) **Senden:** die Version des Entwurfs bindet die Freigabe; SMTP Schritt für Schritt, ein abgelehnter Empfänger sendet an niemanden; „unbekannt“ und „gescheitert“ sind definiert. (5) **Feindliche Eingaben:** begrenzte Bytes je Aufruf, feste Formen aller Kennungen, Listen aus Kopfzeilen statt `ENVELOPE`, Anhänge aus dem Kindprozess in eine Datei, Vorlauf vor dem MIME-Parser. (6) **Eingang:** System als Meldende eines Tickets, Nachrichtenart `mail` mit Vertrag, Runden mit Zeitgrenze, übersprungene Mails, Zeiger nach einem Neubeginn. (7) **Aufteilung:** Tasks 9a/9b/9c und 15a/15b; Task 18 nach 14 und 15a. (8) Sperrreihenfolge, Admin-Übersichten, Gründe des Anhaltens. **Nachprüfung (PR-1 bis PR-7) eingearbeitet:** `draft_mail` findet das Postfach eines Tickets selbst und kennt eine eigene Liste `sendable()`; `below` liegt in Task 4; die Marke „von außen“ gilt auch in Listen, mit der genannten Folge für Bereiche mit Eingang (Entscheidung 20); Nachrichten der Art `mail` stehen im Zaun; die Adresse eines Postfachs ist fest, ein neuer Server oder Zugang macht offene Freigaben ungültig; das Bytebudget einer Listenseite und die Leser der FETCH-Vorzeile und von `LIST (SPECIAL-USE)` sind benannt; „Neu verbinden“ behält die Zeile, eine neue Bereichsverbindung übernimmt verwaiste Verweise.

> **Für ausführende Agenten:** Arbeite nach den Superpowers-Skills (subagent-driven-development bzw. executing-plans, TDD, verification-before-completion). Jede Aufgabe: fehlschlagender Test zuerst → kleinste Umsetzung → Tests grün → ruff/mypy sauber → Doku, wenn sich Verhalten ändert → Commit. `CLAUDE.md` gilt ohne Ausnahme. Jede Aufgabe läuft in einem eigenen Worktree mit eigener Testdatenbank (`createdb herd_m11_<task>`, `HERD_TEST_DATABASE_URL`).

**Ziel:** (1) Google Drive als Datenablage: Verbindung je Person oder je Bereich, Dateien und Ordner als **Verweise** an Seiten, Tickets und Bereichen, Übernahme einer Datei als Seite, Suche über verbundene Ordner. (2) E-Mail für die agentische Arbeit: bestehende Postfächer als Client anbinden (Gmail-API, IMAP/SMTP), je Person oder als Team-Postfach eines Bereichs, mit einer schlichten Ansicht (lesen, antworten), Übernahme von Mails in Tickets und Threads und den Werkzeugen `search_mail`, `read_mail`, `draft_mail`, `send_mail`. Kein Mailserver, kein Mailprogramm.

**Abnahme (Spezifikation 14, Zeile M11):** (a) Eine Drive-Datei an einem Ticket ist für Personen ohne Drive-Zugriff nur als Titel sichtbar und für Agenten in `none`-Bereichen gar nicht; (b) eine eingehende Mail wird zu einem Ticket, und der Entwurf eines Agenten geht erst nach Freigabe hinaus. Belegt durch Backend-Tests (Tasks 4, 14, 15b, 17, 19) und Browsertests gegen Stubs (Task 22). Gegen echtes Google ist beides erst belegt, wenn ein OAuth-Client vorliegt (Frage J1); bis dahin steht das in Demo-Protokoll und Release-Notiz.

**Architektur:** Zwei neue Module, `modules/drive` und `modules/mail`, die nichts spiegeln: Inhalte bleiben beim Anbieter und werden auf Anfrage geholt; im System liegen nur Verbindungen, Verweise, Entwürfe und das, was eine Person bewusst übernimmt (Ticket, Nachricht, Seite). Zugänge sind Konnektoren aus M8 mit den neuen Zwecken `drive` und `mail`; Google spricht ein eigener kleiner REST-Client über `core/egress.py`, IMAP und SMTP die Standardbibliothek über einen neuen geschützten TCP-Ausgang. Der einzige Hintergrundteil ist eine Abruf-Schleife im Worker für Team-Postfächer mit eingeschaltetem Eingang (`lease_repository.claim`, `RoundLoop`).

**Tech Stack:** wie M10. **Keine neue Laufzeit-Abhängigkeit.** IMAP/SMTP: `imaplib`, `smtplib` (nur in `modules/mail/wire/`), MIME: `email` (nur in `modules/mail/mime/`), HTML nach Text/Markdown: `html.parser` (nur in `core/html_text.py`); Importgrenzen prüft `backend/tests/test_mail_imports.py`. `aioimaplib` scheidet aus (GPL-3.0), ein Google-SDK auch (wie bei S3 und Kalender: eigener Client).

**Spezifikation:** `docs/superpowers/specs/2026-11-12-to-herd-cats-ai-design.md`, Zeile M11 in Abschnitt 14 [Jan, 13.11.2026, mit dem Umfang von 23:10], dazu 2 („Kein Ersatz für E-Mail“), 5.3 bis 5.6, 7.3, 8.2, 8.3 (nicht vertrauenswürdige Daten), 8.6, 10, 11 (Dateien, Konnektoren, `/mcp`).

**Voraussetzung:** M10 ist abgeschlossen (Task 24). Dieser Plan ist gegen `4bdcd53` und den Zweig `m10-task13b-fix` (`f146c1f`) geschrieben (Abgleich-Kern: `worker/round_loop.RoundLoop`, `calendars/lease_repository.claim`, die Zustände `active/failing/needs_reconnect/paused`, `not_before` für gedrosselte Anbieter). Die Fehlerklassen des Abgleichs (`calendars/sync/provider.py`: `NotAuthorized`, `Throttled`, `Unavailable` mit `calendar_sync.*`-Codes) sind ein **Muster**, keine Klassen zum Importieren. **Jede Aufgabe gleicht zuerst die hier genannten Namen mit dem dann aktuellen Stand ab** und nennt Abweichungen im Bericht; der Sinn gilt, nicht der Buchstabe.

---

## Was schon da ist (Abgleich)

- **Konnektoren mit Zweck** (`connectors/purposes.py`, M10 Task 13a): `Purpose` (`mcp`, `calendar`), `Rule(use, manage, return_to, extra_authorization, extra_keys)` (`extra_keys` ist Pflicht, `__post_init__` prüft es), `create_personal`, `require_right`; die M8-Dienste sehen nur `mcp`. `credentials.headers_for(connector, purpose)` und `oauth/tokens.renew`/`bearer_headers` verweigern einen fremden Zweck (`WrongPurpose`); `headers_for` macht heute aus **jeder** Nicht-OAuth-Art `Authorization: Bearer …`. OAuth mit PKCE, Rückruf je App, Erneuerung unter Zeilensperre, Trennen bei neuem Ursprung (`connectors/moving.py`). Geheimnisse `enc:` (`core/secrets.py`), Rotation in `ai/secret_rotation.py` über `connector.secret_ref` und `refresh_token_ref`.
- **Was fehlt dort:** ein Zugang, der einem **Bereich** gehört (heute: `shared` = Organisation, `personal` = Person; der Code von 1.0.0 kennt keinen Zweck und listet jeden `shared`-Zugang in der KI-Verwaltung), und eine Zugangsart für **Benutzername und Passwort**.
- **Ausgang:** `core/egress.py` schützt nur HTTP. Seine Prüfung `async checked_addresses(rules, network, host, port, seconds, timeout_error, connect_error)` ist vom Protokoll unabhängig, aber `async` und braucht ein `Network` und zwei Fehlertypen. Freigabelisten privater Hosts: `core/egress_allowance.parse_allowance(raw, setting)`.
- **Schleifen:** `lease_repository.claim` (generisch), `RoundLoop` (13b), das Muster aus `worker/calendar_fetch.py`: kurze Transaktion zum Kopieren, Netz ohne Transaktion, Schreiben nur für Lease und Version des Beginns, Rückzug mit Verdopplung, beim fünften Fehler anhalten und die Moderierenden benachrichtigen. Lehren aus dem Review von 13b (R13b-2 bis -4): eine Runde darf ihr Lease nicht überleben, ein einzelner schlechter Eintrag darf nicht alles anhalten, „gedrosselt bis“ braucht eine Spalte.
- **Lesen fremder Eingaben:** Kindprozess unter `RLIMIT_CPU`/`RLIMIT_AS` (`calendars/ical_bounded.py`, `ical_child.py`), gezählte Arbeit, `import_gate` (begrenzte Gleichzeitigkeit je Prozess, 429). Virenprüfung `core/virus_scan.scan` (nie bei offener Transaktion), Schreibgrenzen `modules/auth/write_limits.COUNTED`/`UPLOAD`, `core/ratelimit.RateLimiter` (Fenster bis 10 Minuten), `core/failure_limit.FailureLimiter`, Downloads `core/downloads.content_disposition`.
- **Agenten:** Katalog (`toolbox/catalog_reading.py`, `catalog_acting.py`: 30 Werkzeuge seit M10 Task 19; `ToolSpec` mit `level`, `effect`, `floor`, `subjects`, `action`, `action_of`), Freigaben (`approvals/gate.py`: der Fingerabdruck bindet Werkzeug, Argumente und je Gegenstand Art, ID, **Version** und Bereich; `approvals/cards.py`: die Karte im Gespräch trägt nur den Namen des Werkzeugs), `Reads` (`spaces`, `own_spaces`, `personal`, `drafts`), persönliche Marke (`personal_mark.py`), `policy.watched(grant, spec, *, event_rule)`, `CallContext.alone_with()`, `writing.effect` (Schreibbereich, Leck-Regel, Entwurfsregel, Marke). Stufe 4 trägt heute nur externe MCP-Werkzeuge; ihr Aufruf läuft in zwei Transaktionen um das Senden (`agents/external_step.py`, `toolbox/external.OUTCOME_UNKNOWN` vor dem Senden). Werkzeuge laufen sonst **in** der Transaktion des Schritts.
- **Tickets und Nachrichten:** Verknüpfungen Ticket↔Seite (`tickets/links.py`), Ticket-Thread (`thread_ticket`) mit Systemmeldungen. `work_item.reporter_type IN ('user', 'agent')` und `char_length(title) BETWEEN 1 AND 200`: das System kann heute **kein** Ticket melden. `message`: Prüfung `author` mit `(kind = 'system') = (author_type = 'system')`, `MAX_BODY_CHARS` 20.000. Haken ohne Importe zwischen Modulen: `tickets/agent_hooks.py`, `messaging/agent_hooks.py`.
- **Seiten:** `page.no_ai`, Anhänge mit KI-Sperre (`wiki/ai_lock.py`), `ai/policy_filters.py` entscheidet in SQL, was KI lesen darf; `VersionSource.IMPORT`. **Nicht da:** Umwandlung von Dateien (M5 Task 11, Docling), Embeddings und Hybridsuche (M5 Tasks 8 bis 10; sie warten auf F4).
- **`/mcp`:** `mcp_tools/exposed.READ_TOOLS`/`WRITE_TOOLS`; gespiegelte Kalender eines Anbieters kommen dort bewusst nicht (M10 Entscheidung 21).
- **Benachrichtigungen:** Gründe und Ziele in `messaging/notification_models.py` (Prüfbedingungen `reason`, `target`; M10 hat sie mit `contract_of` nur erweitert; `scripts/check_migrations.py` lässt ersetzte Prüfbedingungen nur so zu), Sicht in `messaging/activity_sight.py`, Muster `calendar_paused` mit eigener Zielspalte.

## Entscheidungen dieses Plans

Ohne Rückfrage entschieden; jede mit Grund. „[Entscheid Koordination, 3.12.2026]“ heißt: nach dem Review vom Koordinierenden festgelegt, keine Frage an Jan mehr. Was Jans Ziel ändern würde, steht zusätzlich unter „Fragen an Jan“; gebaut wird nach der Empfehlung dort.

1. **Drei Teile.** **M11a** Grundlage und Drive (Tasks 1 bis 7), **M11b** E-Mail (Tasks 8 bis 16, mit 9a/9b/9c und 15a/15b), **M11c** Agenten, Betrieb, Abschluss (Tasks 17 bis 24). Jeder Teil hat ein Modul-Review mit Fix-Welle; M11a ist ohne M11b nutzbar und umgekehrt. *Grund:* Drive und Mail teilen nur Task 1; getrennte Reviews halten die Angriffsfläche Mail für sich.
2. **Nichts wird gespiegelt.** Weder Postfächer noch Drive-Inhalte liegen im System. Gespeichert werden: Verbindungen (`drive_account`, `mailbox`), Verweise (`drive_link`, `mail_ref`), Entwürfe (`mail_draft`) und was jemand bewusst übernimmt. Listen, Lesen und Suchen gehen bei jeder Anfrage zum Anbieter. *Grund:* Jans Vorgabe „Verweis, keine Kopie“ und „nur Anbindung als Client“; ein Spiegel brächte riesige Postfächer, Aufbewahrungsfragen, private Post in Backups und die Frage, was Admins sehen (E4), ins System. *Preis:* jede Ansicht kostet einen Anbieteraufruf (gemessen in Task 23), und ohne Anbieter gibt es keine Ansicht.
3. **Wem eine Verbindung gehört** (*J3: von Jan bestätigt am 3.12.2026*). Genau einer von zwei Fällen, in beiden Tabellen als `owner_id` XOR `space_id`:
    - **persönlich:** gehört der Person. Niemand sonst nutzt sie, auch kein Admin und nicht auf dem benannten Weg: Es gibt keinen Codepfad, der mit einem fremden persönlichen Zugang liest (Test je Route). Das ist enger als E4 und möglich, weil nichts gespeichert ist.
    - **Bereich:** gehört einem Team- oder offenen Bereich (nie einem persönlichen). Wer sie nutzen darf, sagen Bereichsrechte (Entscheidung 4). Verbinden und Trennen: `drive.moderate` bzw. `mail.moderate`.
    - **Admins** sehen, **dass** eine Verbindung besteht, nie ihren Inhalt: `GET /api/admin/drive-accounts` und `/api/admin/mailboxes` (Besitz, Bezeichnung bzw. Host, Zustand; paginiert) und „Trennen“ dort (widerruft, ohne zu lesen; auditiert), mit `drive.manage` bzw. `mail.manage`. In den Bereichsrechten eines Team-Postfachs oder einer Bereichsverbindung hat ein Admin, was er überall hat; nutzt er sie in einem Bereich, dessen Mitglied er nicht ist, geht das über `access.require` mit dem Bereich und steht im Audit (5.5). Listen (Postfächer, Verbindungen, Suche) filtern mit `member_space_ids`, nie mit Admin-Recht.
    - **Anhalten hat einen Grund:** `state = paused` trägt `pause_code` (`switch_off`, `user_deactivated`, `failures`). Der Schalter nimmt beim Einschalten nur wieder auf, was er selbst anhielt; `failures` nimmt eine Person mit „Prüfen“ oder „Neu verbinden“ auf, `user_deactivated` das Reaktivieren.
    - **Wenn der Zugang geht:** `connector_id` ist `ON DELETE SET NULL`. Entfernt `connectors/moving.py` oder das Löschen der OAuth-App den Konnektor, zählt die Verbindung als `needs_reconnect` (abgeleitet aus `connector_id IS NULL`, auch in `due()`). Wird ein Bereich oder eine Person gelöscht, widerruft der löschende Dienst vorher bei Google (`drive/ending.end_space`, `mail/ending.end_space`, `…end_person`, über `oauth/revocation`); die Kaskade allein widerruft nichts.
    - **„Neu verbinden“ behält die Zeile** (`drive_account`, `mailbox`): Es hängt nur einen neuen Konnektor an dieselbe Zeile (`reconnect`, `version` + 1), Verweise, Entwürfe, `mail_ref` und Zeiger bleiben. Bei Drive muss es dasselbe Google-Konto sein (`drive_account.google_sub_hash`, der HMAC der Konto-Kennung aus `about.get`, beim Verbinden gesetzt, bei „Neu verbinden“ verglichen: anderes Konto 409 `drive.other_account`, nichts ändert sich). **Nach echtem Trennen** (die Zeile ist fort, `drive_link.account_id` NULL): Eine neue Verbindung **des Bereichs** übernimmt in ihrer Transaktion alle Verweise dieses Bereichs mit `account_id IS NULL`, die vorher über eine Bereichsverbindung entstanden (`drive_link.via_space`, beim Anhängen gesetzt); welches Konto es ist, spielt keine Rolle, denn wer `drive.moderate` hat, verbindet den Bereich, und eine Datei, die das neue Konto nicht erreicht, antwortet wie verschwunden (nur Titel). Verweise aus einer persönlichen Verbindung übernimmt niemand; hängt jemand dieselbe Datei am selben Ziel neu an, bindet das den verwaisten Verweis neu (`attach` über einem Verweis mit `account_id IS NULL`: gleiche Prüfung wie ein neues Anhängen, `version` + 1, kein 409).
4. **Rechte** (alle in `core/permissions.py`; das Frontend liest sie nur aus `/auth/me` und `my_role`):
    - Systemweit, abgeleitet (wie `calendar.sync`): `drive.connect`, `mail.connect` für aktive Nicht-Gäste, solange der jeweilige Schalter an ist. Systemweit für Admins: `drive.manage`, `mail.manage` (Schalter, Google-Apps, Übersicht, Trennen).
    - Je Bereich: `drive.read` (Leser: Einzelheiten und Inhalt über die Verbindung **des Bereichs**), `drive.moderate` (Moderator: Verbindung des Bereichs, über sie anhängen, Verweise am Bereich, KI-Sperre eines Verweises); `mail.read` (Autor: Team-Postfach lesen, übernehmen), `mail.send` (Autor: Entwürfe und Senden), `mail.moderate` (Moderator: Team-Postfach verbinden, Eingang schalten). `drive.read` und `mail.read` stehen in `READ_ACTIONS`, `mail.send` in `WRITE_ACTIONS`. *Grund für Autor statt Leser bei Mail:* Ein Team-Postfach enthält Post von außen mit Personendaten; „Leser“ haben in offenen Bereichen alle. Was der Eingang zu Tickets macht, lesen dagegen alle Leser des Bereichs (Entscheidung 17).
    - Einen Verweis **anhängen oder lösen** darf, wer das Ziel bearbeiten darf (`page.edit`, `ticket.edit`; am Bereich `drive.moderate`), unter den Bedingungen aus Entscheidung 7.
5. **Schalter.** Tabelle `integration_setting` (eine Zeile je Organisation: `drive_enabled`, `mail_enabled`, beide **aus**, `version`), `PUT /api/admin/integration-settings` (`drive.manage` bzw. `mail.manage` je Schalter, ein ausgelassener Schalter bleibt, auditiert). Aus heißt: keine neue Verbindung, bestehende ruhen (`paused`, `switch_off`), Verweise zeigen weiter ihren Titel. Wer verbindet, hält den Schalter `FOR SHARE` (wie beim Kalender). *Grund:* Die Organisation entscheidet, ob Post und Dateien Dritter ins System reichen; Standard aus, damit ein Update nichts öffnet.
6. **Zugänge über M8, erweitert in Task 1.** Neue Zwecke `drive` und `mail`. Neu:
    - **Besitzwert `space`** [Entscheid Koordination]: `connector.scope = 'space'` mit `space_id` gesetzt und `owner_id` leer, nur für diese Zwecke. *Grund:* Der Code von 1.0.0 kennt keinen Zweck; nach einem Zurückrollen listete er einen `shared`-Zugang eines Teams in der KI-Verwaltung und machte aus einem IMAP-Passwort einen Bearer-Kopf. Berichtigt (Review M11 R1-1): 1.0.0 listet geteilte Zugänge nach `owner_id IS NULL`, nicht nach dem Besitzwert, sieht also Bereichs- und Passwort-Zugänge doch (seine Listen antworten mit 500, nichts gelangt hinaus); die Regeln für Umstieg und Zurückrollen stehen in `docs/RELEASE-NEXT.md` und `docs/MCP.md`.
    - **`AuthKind.PASSWORD`** (nur Zweck `mail`): das Passwort eines IMAP/SMTP-Kontos, `enc:` in `secret_ref`, Klartext nur in `credentials.password_for(connector, purpose)`; `headers_for` verweigert diese Art ausdrücklich. Benutzername, Hosts und Ports stehen an `mailbox`.
    - Google-Apps je Zweck (`oauth_client.purpose`): der Admin trägt Client-ID und Geheimnis je Zweck ein, also bis zu **drei Rückruf-Adressen** bei Google (Kalender, Drive, Mail; steht in den Dokumenten).
    - OAuth-Erneuerungstoken und IMAP-Passwörter liegen **nur** `enc:` vor; ohne `HERD_SECRET_KEY` antwortet jedes Verbinden 422 `secrets.key_missing`. Ein Geheimnis geht nur an den Ursprung, für den es hinterlegt wurde: neue Hosts, Ports oder eine neue Sicherung (`tls`/`starttls`) eines Postfachs verlangen das Passwort neu.
7. **Drive: Verweis und Sicht.** `drive_link` hängt eine Datei oder einen Ordner (Drive-ID der Form `[A-Za-z0-9_-]{1,128}`) an genau ein Ziel: Seite, Ticket oder Bereich; `space_id` ist immer der Bereich des Ziels; `account_id` ist die Verbindung, über die angehängt wurde.
    - **Titel für alle, die das Ziel lesen:** `title` (beim Anhängen gelesen, höchstens 255 Zeichen), Art (`file`/`folder`), MIME-Typ und der Link zu Google, **gebaut aus der geprüften `file_id`**, nie aus Googles Antwort gespeichert. Mehr steht nicht in der Zeile; mehr bekommt ohne Zugriff niemand.
    - **Der Titel ist eine bewusste Angabe und bleibt es:** Er ändert sich nur durch „Titel aktualisieren“ (`POST /api/drive/links/{id}/title`, gezählter Schreibvorgang mit `version`) einer Person, die das Ziel bearbeiten darf und die Datei öffnen kann. Wer Einzelheiten öffnet, sieht den heutigen Namen bei Google nur selbst; ein GET schreibt nichts.
    - **„Drive-Zugriff“ entscheidet Google**, je Anfrage und nur auf ausdrückliches Öffnen (nie beim Laden einer Liste; gezählt unter `long:drive:<principal>`): Einzelheiten, Ordnerinhalt, Text und Übernahme gibt es, wenn eine Verbindung der **Betrachtenden** die Datei bei Google öffnen kann. Reihenfolge: die Verbindung des Bereichs, **wenn der Verweis über sie entstand** (`account_id`) und die Person dort `drive.read` hat; sonst ihre persönlichen. Sonst `access: false`, derselbe Antwortkörper wie bei einer nicht mehr vorhandenen Datei, kein Hinweis, wem sie gehört.
    - **Über die Verbindung eines Bereichs erreicht man nur, was über sie verwiesen wurde:** die verwiesene Datei selbst oder etwas unterhalb eines so verwiesenen Ordners (jeder Schritt abwärts an `parents` geprüft), nie eine beliebige ID des verbundenen Kontos.
    - **Anhängen über die Verbindung eines Bereichs** [Entscheid Koordination] braucht `drive.moderate` dort, **oder** die Datei liegt unterhalb eines in diesem Bereich schon über sie verwiesenen Ordners (geprüft wie beim Blättern). Alle anderen hängen nur über eine persönliche Verbindung an. Dateien der Bereichsverbindung lassen sich nur an Ziele **dieses** Bereichs hängen. *Grund:* Datei-IDs sind keine Geheimnisse; ohne die Regel machte jede Autorin eine beliebige Datei des verbundenen Kontos durch Anhängen lesbar. Frei blättern im ganzen Konto darf nur, wer die Verbindung verwaltet (Person selbst; beim Bereich `drive.moderate`).
    - **KI-Sperre je Verweis** (`no_ai`, `drive.moderate` im Bereich des Ziels, oder beim Anhängen gesetzt). Gesperrt gewinnt: Ist dieselbe Datei irgendwo in der Organisation gesperrt verwiesen, liest kein Agent sie über irgendeinen Verweis (Index `(org_id, file_id) WHERE no_ai`); die anderen Verweise zeigen „anderswo für KI gesperrt“, ohne zu sagen wo. Ein Verweis an einer gesperrten Seite gilt als gesperrt.
    - Höchstens 50 Verweise je Ziel, 200 je Bereichsebene (unter der Sperre des Ziels gezählt).
8. **Drive: Umfang bei Google.** Ein Umfang, `https://www.googleapis.com/auth/drive.readonly`: Das System liest und schreibt nie nach Drive. Geteilte Ablagen gehören dazu (`supportsAllDrives=true`, `includeItemsFromAllDrives=true` an jedem Aufruf). Die Alternative `drive.file` mit Googles Auswahl-Dialog steht in Frage J1; sie lüde Skripte von Google in den Browser.
9. **Drive: Suche über verbundene Ordner, live.** `GET /api/drive/search?q=` sucht bei Google (`fullText contains`) in den verwiesenen Dateien und unterhalb der verwiesenen Ordner, die die Person lesen darf, je über die Verbindung aus Entscheidung 7.
    - **Der Gang durch Unterordner läuft beim Anhängen eines Ordners und auf „Ordner neu einlesen“** (`POST /api/drive/links/{id}/walk`), Ebene für Ebene, mit eigenem Budget (20 Anbieteraufrufe, 20 s, höchstens 200 Ordner und 5 Ebenen); sein Ergebnis steht als `drive_link.folder_ids` mit `walked_at` und `walk_truncated`. **Eine Suche geht nie.**
    - Eine Suche stellt höchstens 8 Anfragen an Google, jede mit höchstens 40 `in parents`-Gliedern; reichen sie nicht für alle Ordner, sagt die Antwort `truncated`. Der Cursor trägt (Nummer der Anfrage, Googles Seitenzeichen) und ist an Suchtext und Person gebunden.
    - Eigene Rubrik „Drive“ auf der Suchseite, nicht in die Rangfolge der internen Suche gemischt. *Grund:* Ein Inhaltsindex wäre eine Kopie und setzt M5 Tasks 9 und 10 voraus, die fehlen.
10. **Drive: als Seite übernehmen, kleinster Weg jetzt, Docling später.** `POST /api/drive/links/{id}/page` legt aus einer Datei einen **Entwurf** einer Seite an (Kopie zum Zeitpunkt; die neue Seite trägt einen Verweis auf die Quelle). Jetzt gehen: Google Docs (Googles Export `text/markdown`), Google Sheets (Export CSV, erstes Blatt, höchstens 500 Zeilen als Tabelle), Google Slides (Export Text), Dateien `text/markdown`, `text/plain` und `text/html` (HTML über `core/html_text.to_markdown`). Höchstens `HERD_DRIVE_READ_MAX_BYTES` (5 MiB). **Eine für KI gesperrte Datei** (Entscheidung 7: ihr Verweis, dessen Seite oder dieselbe Datei anderswo) **wird zu einer gesperrten Seite** (`page.no_ai = true`). **PDF und Office warten auf M5 Task 11:** `drive/takeover.CONVERTERS` ist ein Register `mime → Converter`; M5 Task 11 trägt Docling dort ein, ohne `drive` zu ändern. Bis dahin 422 `drive.conversion_unavailable`. Dasselbe Register bestimmt, was `read_drive_file` einem Agenten gibt. *Grund:* Der nützlichste Fall (Google Docs) braucht keine Umwandlung im System; Docling hängt an F4 und einer eigenen Worker-Rolle.
11. **Mail: zwei Anbieter hinter einer Schnittstelle** `MailProvider`: `imap` (IMAP zum Lesen, SMTP zum Senden) und `gmail` (Gmail-API mit `gmail.readonly` und `gmail.send`). Kein XOAUTH2 über IMAP. **Der Zustand des Postfachs wird nie geändert:** kein „gelesen“ setzen, kein Verschieben, kein Löschen (IMAP nur `EXAMINE` und `BODY.PEEK`); die einzige Wirkung nach außen ist Senden. Nur der Posteingang (`INBOX`, bei Gmail `labelIds=INBOX`). **Kennungen haben feste Formen**, geprüft an der Route und noch einmal im Anbieter: IMAP `<uidvalidity>-<uid>` (beide dezimal, ≤ 2^32), Gmail `[0-9a-f]{1,32}`, Anhangsindex 0 bis 99; alles andere ist 404, bevor ein Befehl entsteht. Angemeldet wird mit `AUTHENTICATE PLAIN` (Base64), nie mit einem zitierten `LOGIN`. *Grund:* Jans „schlichte Ansicht“; ein Zeilenumbruch in einer Kennung wäre sonst ein zweiter IMAP-Befehl.
12. **Mail: was eine Mail im System ist.** Eine gelesene Mail ist das Ergebnis einer reinen Funktion über ihre Rohbytes (`mail/mime/reading.read`): Kopfzeilen als Text, **ein** Textkörper, die Liste der Anhänge (Name, Typ, Größe). HTML wird nie ausgeliefert und nie gerendert: Gibt es keinen Textteil, wird der HTML-Teil zu Text (`core/html_text.to_text`: Skripte, Stile, Kopf und Bilder fallen weg, ein Link wird „Text (Adresse)“). Nichts aus einer Mail wird je nachgeladen. Absender erscheinen immer mit Adresse, nie nur mit Namen. Aller Text verlässt `read` ohne NUL und ohne C0/C1-Steuerzeichen (außer `\n`, `\t`), U+2028/2029 als Zeilenumbruch, Absender und Betreff ohne Bidi-Steuerzeichen (PostgreSQL verweigert NUL: ein solcher Betreff hielte sonst jede Übernahme und den Eingang an). Die Oberfläche zeigt den Text als Text.
13. **Mail: Schranken gegen feindliche Eingaben.**
    - **Bytes je Aufruf:** Der Socket, den `imaplib`/`smtplib` bekommen, steckt in einem zählenden Leser, der jenseits von `max_bytes` plus 64 KiB des Aufrufs mit `mail.protocol` endet; ein angekündigtes Literal, das größer ist als erfragt, wird abgelehnt, **bevor** es gelesen wird.
    - **Listen ohne eigenen Parser für Serverantworten:** Eine Seite holt `UID FETCH … (UID FLAGS RFC822.SIZE INTERNALDATE BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE MESSAGE-ID CONTENT-TYPE)])`; die Kopfbytes liest der begrenzte Kopfleser aus Task 8 (rein, gezählt, im Prozess). „Hat Anhänge“ kommt aus dem obersten `Content-Type`. Kein `ENVELOPE`, kein `BODYSTRUCTURE`. **Bytebudget einer Listenseite:** Jeder Kopf wird als Ausschnitt geholt (`BODY.PEEK[HEADER.FIELDS (…)]<0.16384>`, 16 KiB je Mail), ein Listenaufruf liest über `CountingSocket` insgesamt höchstens 1 MiB (`LISTING_BYTES`: 50 Köpfe zu 16 KiB und die Vorzeilen; darüber `mail.protocol`), ein abgeschnittener Kopf wird gelesen, soweit er reicht. **Die zwei kleinen Leser für Servertext**, rein und gezählt, in einer Datei (`wire/imap_lines.py`): `fetch_prefix(line) -> Prefix(uid, flags, size, internal_date)` für die Vorzeile einer FETCH-Antwort (≤ 1.000 Zeichen, nur diese vier Angaben in beliebiger Reihenfolge, Zahlen ≤ 20 Ziffern, ≤ 20 Flags je ≤ 64 Zeichen, festes Datumsformat; alles andere `mail.protocol`) und `special_use(lines) -> Folders(sent: str | None)` für `LIST (SPECIAL-USE)` (≤ 500 Zeilen je ≤ 1.000 Zeichen, Ordnernamen ≤ 255 Zeichen ohne Steuerzeichen, als Literal zurückgeschickt; kein `\Sent`: keine Kopie, `file_sent` gibt `False`).
    - **Größe:** Zum **Lesen** werden höchstens `HERD_MAIL_TEXT_FETCH_BYTES` (2 MiB) einer Mail geholt (`BODY.PEEK[]<0.N>`; Gmail `format=raw` nur bis zu dieser Größe, sonst Kopf); war sie größer, steht `truncated`, und die Anhangsliste gilt als unvollständig. Die **ganze** Mail (bis `HERD_MAIL_MAX_BYTES`, 25 MiB) wird nur für den Download eines Anhangs geholt, in eine Datei gespoolt, nie im Speicher gehalten. Eine Mail über 25 MiB zeigt nur ihren Kopf (`mail.too_large`).
    - **Lesen im Kindprozess** (`mail/mime_bounded.read_bounded`, wie `ical_bounded`): `python -E -s -m`, `RLIMIT_CPU` `HERD_MAIL_PARSE_CPU_SECONDS` (10), `RLIMIT_AS` 1 GiB, Ergebnis als JSON. Ein Anhang wird im Kindprozess aus der gespoolten Datei in eine zweite Datei geschrieben (`attachment_bounded`), nie über JSON.
    - **So halten die Grenzen mit dem Standard-Parser:** (1) ein flacher Vorlauf über die Rohbytes zählt Kopfzeilen, Grenzzeilen und Zeilen und lehnt ab, bevor `email` läuft (Kopfzeilen ≤ 1.000 mit je ≤ 10.000 Zeichen, Grenzzeilen ≤ 400); (2) geparst wird mit `policy.compat32`, Kopfzeilen über `email.header.decode_header` unter Längengrenzen, Adressen über `email.utils.getaddresses(strict=True)`; (3) der Baum wird iterativ gegangen (keine Rekursion), Schachtelung ≤ 10, Teile ≤ 200, Anhänge ≤ 100; (4) Textkörper ≤ 500.000 Zeichen (`truncated`), unbekannte Zeichensätze mit Ersatzzeichen. Archive werden nie entpackt, `message/rfc822` zählt als Anhang. Jeder Fehlschlag ist ein Code, nie Text der Mail.
    - **Riesige Postfächer:** Listen blättern in UID-Fenstern abwärts (Start 200, verdoppelt, höchstens 8 Fenster je Anfrage), nie `SEARCH ALL`, nie ein unbegrenzter `FETCH`; eine Seite hat höchstens 50 Einträge. Die Suche gilt für die letzten 365 Tage (`SINCE`), der Suchtext (≤ 200 Zeichen, ohne Steuerzeichen) geht als IMAP-Literal bzw. bei Gmail als zitierte Phrase; eine Antwort über 1 MiB ist 422 `mail.search_too_broad`.
    - **Hängende Server:** Jeder Befehl hat eine Socket-Frist von 15 s (der Thread endet also immer von selbst), ein Aufruf insgesamt 30 s; danach beendet die Ereignisschleife den Socket mit `shutdown(SHUT_RDWR)` (ein bloßes `close()` weckt ein blockiertes `recv` unter Linux nicht verlässlich). IMAP/SMTP laufen in einem eigenen Pool von 8 Threads (nie im Standard-Pool). **Tor** (`mail/gate.py`, je Prozess, wie `import_gate`): höchstens 8 Anbieteraufrufe, 2 je Postfach und **2 je Person** zugleich, sonst 429 `mail.busy` mit `Retry-After: 5`. **Kurzschluss in der Zeile:** Nach 3 Fristabläufen in Folge (`mailbox.timeouts`) antwortet ein Postfach eine Minute lang sofort mit seinem Code (`mailbox.not_before`); dieselbe Spalte trägt „gedrosselt bis“ eines Anbieters. Diese Schreibzugriffe heben `mailbox.version` **nie** (die Änderung einer Person verlöre sonst gegen einen Fristablauf). Keine Transaktion und keine Verbindung aus dem Pool während eines Aufrufs.
    - **Anhänge:** nur Download, als `application/octet-stream` mit `Content-Disposition: attachment` und `nosniff`, vorher durch `core/virus_scan` (Fund 422 `attachment.rejected_by_scan`, Prüfung nicht erreichbar 503). Anhänge werden in M11 nicht im System gespeichert und nie an ein Modell gegeben.
14. **Mail: SSRF bei selbst eingetragenen Hosts.** Neuer `core/egress_tcp` in zwei Schritten: `resolve_checked` (auf der Ereignisschleife: löst auf und prüft mit `egress.checked_addresses`) und `dial` (im Thread: verbindet genau mit der geprüften Adresse; kein Rebinding). Erlaubt sind nur die Ports 993 und 143 (IMAP) sowie 465 und 587 (SMTP); private Adressen und andere Ports nur für Hosts aus `HERD_MAIL_ALLOWED_HOSTS`. **TLS ist Pflicht**, und welche Art, steht ausdrücklich an jedem Endpunkt (`security`: `tls` oder `starttls`; die Maske belegt es aus dem Port vor): bei `starttls` endet der Versuch mit `mail.tls_required`, wenn der Server es nicht anbietet, bevor ein Passwort gesendet wird. Zertifikate werden immer gegen den Namen geprüft; eine Option „unsicher“ gibt es nicht. **Fehler sind feste Codes** (`mail.unreachable`, `mail.blocked`, `mail.tls`, `mail.tls_required`, `mail.auth_failed`, `mail.timeout`, `mail.protocol`, `mail.backing_off`), nie der Text des Servers. Verbindungstests: höchstens 10 je Person in 10 Minuten. IMAP und SMTP gehen nicht durch `HERD_AI_EGRESS_PROXY` (ein HTTP-Proxy); Gmail und Drive schon.
15. **Mail: Entwürfe und Senden.** `mail_draft` liegt im System, nicht beim Anbieter (Fremdschlüssel auf `mailbox` mit `ON DELETE CASCADE`: Entwürfe gehen mit dem Postfach): Empfänger (An, Kopie; zusammen ≤ 50), Betreff (≤ 500), Text (nur `text/plain`, ≤ 100.000 Zeichen), bei einer Antwort der Bezug (`In-Reply-To`, `References`, höchstens 20). Absender ist immer die Adresse des Postfachs. Eine Antwort geht an `Reply-To`, wenn die Mail eines hat; der Editor zeigt die wirklichen Adressen. Kopfzeilen baut `mail/mime/writing.compose`; Zeilenumbrüche in Betreff oder Adressen sind 422, nicht-ASCII vor dem `@` ist 422 `mail.address_unsupported`. Keine ausgehenden Anhänge, kein Bcc, keine Signaturen. Höchstens 200 offene Entwürfe je Postfach (409 `mail.draft_limit`).
    - **Jede Änderung eines Feldes hebt `version`.** Die Version ist es, die eine Freigabe bindet (Entscheidung 19); einen eigenen Inhalts-Hash gibt es nicht.
    - **Zustände:** `draft` → `sending` (festgeschrieben, **bevor** gesendet wird) → `sent`, `failed` oder es bleibt `sending`.
        - `failed` nur, wenn sicher nichts hinausging: eine Ablehnung, bevor der Server das Ende von `DATA` bestätigt hat (bei Gmail ein 4xx außer 408 und 429). Ein `failed`-Entwurf lässt sich ändern; die Änderung macht ihn wieder zu `draft`.
        - Fristablauf oder Verbindungsverlust, nachdem `DATA` begann, und jeder 5xx/408/429 von Gmail: es bleibt `sending` („Ausgang unbekannt“). Niemand sendet von selbst noch einmal; „Erneut senden“ ist eine ausdrückliche Handlung mit derselben `Message-ID`.
    - **SMTP Schritt für Schritt** (`MAIL`, `RCPT` je Empfänger, `DATA`), nicht `sendmail`: Lehnt der Server **einen** Empfänger ab, folgt `RSET`, der Entwurf ist `failed` mit `mail.recipient_refused`, und niemand bekommt die Mail. *Grund:* sonst ginge sie an weniger Menschen als gezeigt und freigegeben.
    - **Grenzen:** je Postfach 10 Sendungen in 10 Minuten (`RateLimiter`, `long:mail-send:<mailbox>`) und `HERD_MAIL_SEND_PER_DAY` (200), gezählt ab dem Moment von `sending` (`mail_draft.sending_at`: auch unbekannte Ausgänge zählen), unter der Sperre der Postfach-Zeile; 429 `mail.send_limited`.
    - Nach einem Versand über SMTP legt das System eine Kopie in den Ordner mit `\Sent` (RFC 6154), wenn der Server einen nennt und `mailbox.file_sent` an ist (Standard an; aus für Googles Hosts, die selbst ablegen). Das ist die eine Ausnahme von „Zustand nie ändern“; ihr Scheitern ist nur der Code `mail.sent_copy_failed` am gesendeten Entwurf. Gmail legt die Kopie selbst ab.
    - Eine Person, die in der Ansicht „Senden“ drückt, gibt damit frei (ihr Entwurf oder der eines Agenten).
16. **Mail: übernehmen in Tickets und Threads.** „Als Ticket“ (Bereich wählen, `ticket.create`) legt ein Ticket an: Titel = Betreff (gekürzt; leer: der feste gespeicherte Text `(ohne Betreff)`, eine Konstante in `mail/quoting.py`, kein i18n, weil er Daten wird), Beschreibung = Kopfzeile „Von … am …“ und der Text. „In Thread“ schreibt den Text als Nachricht der Person in einen Thread, in dem sie schreiben darf (gekürzt auf 20.000 Zeichen mit dem Vermerk „gekürzt, Original im Postfach“). **Ein Mechanismus, damit Mailtext nie als Markdown, Erwähnung oder Ticket-Schlüssel wirkt:** Der Text steht in einem umzäunten Block, dessen Zaun länger ist als jede Folge von Backticks im Text; Erwähnungen, Ticket-Karten und Autolinks gelten in einem solchen Block nicht (wo ein bestehender Parser das noch nicht beachtet, korrigiert es Task 14, mit Test). Beides ist eine bewusste Kopie; `mail_ref` hält den Bezug (Postfach, ferne Kennung, `Message-ID` und ihr SHA-256, Ziel). Dieselbe Mail zweimal als Ticket, oder eine, die der Eingang schon nahm: 409 `mail.already_taken`, mit dem Schlüssel des Tickets, wenn die Person es lesen darf. Wer das Postfach lesen darf, öffnet vom Ticket aus die Originalmail samt Anhängen; alle anderen sehen nur, was übernommen wurde.
17. **Mail: Eingang eines Team-Postfachs** (Schalter `mailbox.intake`, nur Bereichs-Postfächer, Standard aus; *J2: von Jan bestätigt am 3.12.2026*).
    - **Der Eingang macht die Post eines Team-Postfachs für alle Leser des Bereichs lesbar** [Entscheid Koordination, J8]. Das ist der Sinn des Schalters: Das Postfach selbst braucht Autorenrechte, seine Tickets lesen alle, in einem offenen Bereich jede Person. Nur `mail.moderate` schaltet ihn; der Text am Schalter und `docs/MAIL.md` sagen es in Worten.
    - Der Worker fragt alle `HERD_MAIL_POLL_MINUTES` (5) nach Neuem **ab dem Einschalten** (`intake_since`; kein Nachholen des Bestands) und schreibt als System:
        - eine neue Mail → ein Ticket im Bereich (Art `task`, erster offener Status), gemeldet vom **System** (Entscheidung 18);
        - eine Antwort auf eine schon übernommene Mail oder auf einen aus diesem Postfach gesendeten Entwurf zu einem Ticket (`In-Reply-To`/`References` trifft `mail_ref.message_id_hash` oder `mail_draft.message_id` dieses Postfachs) → eine Nachricht der Art `mail` im Thread dieses Tickets (Entscheidung 18);
        - die eigene gesendete Post des Postfachs (Absender ist die eigene Adresse und die `Message-ID` die eines gesendeten Entwurfs) wird übergangen;
        - jede `Message-ID` je Postfach genau einmal (eindeutiger Index; ohne `Message-ID` der Hash der geholten Bytes).
    - **Grenzen einer Runde** (Lehren R13b-2 bis -4): `MAIL_AT_ONCE = 8` Postfächer zugleich, je Postfach höchstens 60 s und 50 Mails je Runde; eine Runde nimmt keine weitere Mail, sobald `clock.now() >= lease − 2 min` ist, und ist dann sofort wieder fällig; jedes Schreiben prüft das Lease. Je Mail ein Savepoint: Eine Mail, deren Abruf oder Schreiben dreimal scheitert (`stuck_remote_id`, `stuck_tries`), wird mit einem gezählten Code übersprungen, und der Zeiger geht weiter. „Gedrosselt bis“ steht in `not_before`; weder eine Änderung der Moderierenden noch „Prüfen“ holt `next_poll_at` davor.
    - **Der Zeiger nach einem Neubeginn:** Wechselt bei IMAP die UIDVALIDITY, liest der Eingang nur `SINCE intake_since` (nach `INTERNALDATE`) und verlässt sich auf den Index; ist bei Gmail die Historie abgelaufen, liest er ab dem letzten gelungenen Abruf (`last_polled_at`), nie vor `intake_since`. So wird nichts von vor dem Einschalten zu Tickets und nichts geht nach einer Pause verloren.
    - Höchstens 60 Tickets je Postfach und Stunde; darüber bleibt der Zeiger stehen, `last_code = mail.intake_limited`, die Moderierenden werden einmal benachrichtigt.
    - **Das System antwortet nie von selbst** (keine Eingangsbestätigung): so entsteht keine Mailschleife. Kein Ereignis-Auslöser „neue Mail“ für Automationen in M11; ein so entstandenes Ticket löst wie jedes Ticket die bestehenden Ereignisregeln aus, mit deren Schutz (8.3) und der Marke „von außen“ (Entscheidung 20).
    - Fünf Fehler in Folge halten das Postfach an (`failures`) und benachrichtigen die Moderierenden (Grund `mail_paused`).
18. **Was der Eingang in Tickets und Nachrichten braucht** (Task 15a).
    - **Das System als Meldende:** `work_item.reporter_type` nimmt `system` (geweitete Prüfung, `contract_of`). Geschrieben wird über **eine** benannte Funktion der Tickets, `tickets/intake.create_from_outside(session, org_id, space_id, *, title, description_md) -> WorkItem` (ohne Rechte einer Person, mit allem, was `TicketService.create` sonst tut: Schlüssel, Status, Ereignis). Jeder Ausgang, der eine Meldende nennt, kennt den Fall: Ticket-Schema und Oberfläche („E-Mail-Eingang“, aus dem Typ über i18n), Zeitleiste, Benachrichtigungen (das System bekommt keine), die Eigenwirkungs-Regel der Ereignisregeln (ein Ereignis des Systems ist niemandes eigenes), `read_ticket` für Agenten und `/mcp`, der Demo-Datensatz.
    - **Nachrichtenart `mail`:**
        - geschrieben nur von `messaging/mail_messages.post_mail(session, conversation, *, body, client_id) -> Message` (nicht von `mail` in Zeilen der Nachrichten); kein Verfasser (`author_type = 'system'`, wie `system`: die Prüfungen `kind` und `author` werden ersetzt, `contract_of`), `client_id` aus dem `message_id_hash` (idempotent);
        - der Körper ist `quoting.as_message(mail)`, **dieselbe Form wie bei der Übernahme von Hand**: eine Kopfzeile („Von: Name <Adresse> · Datum“, Name und Adresse durch `text.clean` und als Code-Spanne gesetzt, sodass auch sie kein Markdown sind), darunter der Mailtext im Zaun (`quoting.fenced`), zusammen auf 20.000 Zeichen gekürzt mit Vermerk; keine neuen Spalten. So zeigt jeder Leser von `body_md` (Markdown-Ansicht, Export, Vorschau der Aktivität, Suchausschnitt) den Text eines Fremden als Text;
        - aus ihr wird **keine** Erwähnung, Ticket-Karte oder Auslösung gelesen;
        - sie zählt als ungelesen und benachrichtigt die Beteiligten des Tickets wie ein Kommentar (bestehender Handler `notify_on_ticket`; die Benachrichtigung trägt wie immer nur IDs). *Grund:* Die Antwort einer Kundin auf ein zugewiesenes Ticket darf nicht still sein;
        - „Systemmeldungen ausblenden“ blendet sie nicht aus;
        - die Oberfläche zeigt sie mit dem Zeichen „E-Mail“ (Task 16, `features/messaging`); der Zaun macht den Text auf jedem Weg zu reinem Text, kein eigener Renderer;
        - im Verlauf eines Laufs ist sie fremder Inhalt, gerahmt `<untrusted source="mail">`, und setzt die Marke „von außen“;
        - Nachrichtensuche und Exporte behandeln sie wie jede Nachricht des Threads.
19. **Agenten und Mail** (Tasks 18 und 19).
    - **Agenten lesen nur das eigene persönliche Postfach der auslösenden Person** [Entscheid Koordination, J6], wie die Spezifikation sagt („im eigenen Postfach der auslösenden Person“): `search_mail`, `read_mail` (Stufe 1, lesend), nur mit `mailbox.ai_access` (nur an persönlichen Postfächern, Standard **aus**, die Besitzerin schaltet es ein). **Es gibt kein Lesen eines Team-Postfachs durch Agenten**; Team-Post erreicht sie nur über das, was in Tickets und Threads übernommen wurde. Beweis: `test_no_tool_reads_a_team_mailbox`.
    - **Wo:** allein mit der Person (`alone_with()`), **und im Lauf ihrer eigenen Automation** [Entscheid Koordination, J7] (einmalig, wiederkehrend, Heartbeat: Eigentümerin `run.user_id`), unter den bestehenden Regeln der persönlichen Marke: Der Lauf ist markiert, schreibt ohne Freigabe nur in den DM der Eigentümerin allein mit dem Agenten, alles andere wartet auf ihre Freigabe. Eigentümerinnen anderer Automationen erreichen das Postfach nie. Läufe von Ereignisregeln lesen es nicht (ihr Auslöser ist der Text einer anderen Person; mein Schluss, enger als J7). Die KI-Richtlinie gilt: ein persönliches Postfach zählt wie der persönliche Bereich der Person (`Reads.own_spaces`).
    - `draft_mail` (Stufe 2, Vorschlag): legt einen `mail_draft` an, den eine Person in der Ansicht prüft, ändert, sendet oder verwirft. Es sendet nichts. In das eigene Postfach der Person unter denselben Bedingungen wie das Lesen. In ein **Team-Postfach** nur schreibend, ohne es zu lesen: über `writing.effect` mit dem Bereich des Postfachs als Ort (Schreibbereich, Leck-Regel, Entwurfsregel, persönliche Marke), wenn die auslösende Person dort `mail.send` hat; als Antwort auf ein Ticket aus einer Mail oder als neue Mail. **Woher der Lauf das Postfach kennt:** `mailbox_id` ist wahlfrei. Mit `reply_to_ticket` ist das Postfach das des `mail_ref` dieses Tickets (Bezug aus `mail_ref.message_id`; kein `mail_ref`, das Postfach fort oder ein genanntes anderes Postfach: Werkzeugfehler mit Code, `mail.no_origin` bzw. `mail.mailbox_mismatch`); der Lauf erfährt dabei weder ID noch Adresse des Postfachs. Für eine neue Mail nennt `draft_mail` ohne Postfach und ohne Ticket die Postfächer, aus denen die auslösende Person im Schreibbereich des Laufs senden darf: `mail/agent_access.sendable()`, nur ID und Bezeichnung, nie Adresse, Inhalt oder Adressbuch; getrennt von `mailboxes()` (lesbar), dessen Beweis für J6 unverändert bleibt: Kein Lesewerkzeug nimmt eine ID aus `sendable()`. Höchstens 10 Entwürfe je Lauf. *Grund:* Das ist der Weg „Ticket aus Mail → Agent entwirft die Antwort → Mensch sendet“; er braucht kein Lesen des Postfachs.
    - `send_mail(draft_id)` (**Stufe 4**, `floor = CONFIRM`: immer die Freigabe der auslösenden Person, in Automationen der Eigentümerin). Ablauf:
        1. `subjects` liefert den Entwurf mit seiner `version` (und dem Bereich des Postfachs, bei einem persönlichen `space_id = None`); `action_of` verlangt `mail.send` im Bereich, bei einem persönlichen Postfach den Besitz. Ein Entwurf, der nicht `draft` ist, ist ein Werkzeugfehler, bevor eine Karte entsteht.
        2. Die Karte im Gespräch trägt wie heute nur den Namen des Werkzeugs; Postfach, Empfänger, Betreff und Text liest die gefragte Person über `GET /api/approvals/{id}` aus dem Entwurf **in der gebundenen Version**. Ist der Entwurf seither geändert, ist die Freigabe ungültig (`stale`). Ebenso, wenn das Postfach seither einen anderen Server oder Zugang bekam: Die Freigabe bindet neben der Version des Entwurfs auch `mailbox.route_version` (Task 11); die Adresse eines Postfachs ändert sich nie.
        3. Nach bestandener Freigabe, in der ersten Transaktion des Schritts: Postfach sperren, dann Entwurf; Zustand `draft` und Version prüfen; Grenzen prüfen; `sending` setzen; `OUTCOME_UNKNOWN` ins Journal; festschreiben.
        4. Senden ohne Transaktion. 5. Ergebnis in der zweiten Transaktion.
        Ein verlorener Worker sendet nie ein zweites Mal. Höchstens `HERD_MAIL_MAX_SENDS_PER_RUN` (5).
    - Mailinhalte sind gerahmt (`<untrusted source="mail">`); Adressen, Betreff und Text stehen nur in `run_event`, nie in Logs, Outbox, NOTIFY oder Metrik-Labels.
20. **Marke „von außen“.** Mailtext kann ein Fremder unaufgefordert schicken. Eine Regel, an einer Stelle (`agents/outside_mark.py`, neben `personal_mark.py`): **Ein Lauf ist markiert (`Reads.outside`, journalisiert `read.outside`), sobald ein Ticket oder eine Nachricht mit `mail_ref`, eine Nachricht der Art `mail` oder das Ergebnis von `search_mail`/`read_mail` auf irgendeinem Weg in seinen Kontext kommt.** Die Wege, je mit Test: `read_mail`, `search_mail`; `read_ticket`; die Aufnahme eines Laufs im Thread eines solchen Tickets (Zuweisung, Erwähnung, Übergabe: `take_up.py`); das Verlaufsfenster und `read_conversation`; Treffer von `search` und `search_tickets` (der Titel ist der Betreff), **auch wo `search_tickets` ohne Suchtext als Liste dient, und jedes Werkzeug, das Titel von Tickets in Listen zeigt** (heute: `search_tickets`, die Eltern-, Kind- und verknüpften Tickets in `read_ticket`, die Tickets einer Seite in `read_page`; ein Werkzeug für Listen oder das Board, das später kommt, fällt unter dieselbe Regel: ein Wächtertest geht den Katalog durch und verlangt, dass jedes Lesewerkzeug, dessen Ergebnis Tickets oder Nachrichten nennt, `outside_mark.judge_tickets` bzw. `judge_messages` ruft); `search_past_runs` und `carried.py` (die Antwort eines markierten Laufs trägt die Marke weiter, wie die persönliche). Ob etwas „aus Mail“ ist, fragen `tickets` und `messaging` über Haken, die `mail` registriert (`from_outside`). Ab der Marke behandelt `policy.watched` den Lauf wie den einer Ereignisregel: ein nach außen wirkendes oder direkt schreibendes `allow` wird `confirm`, jeder Aufruf eines externen Werkzeugs wartet auf Freigabe. Die Marke vergeht im Lauf nicht. Sie gilt auch für Kopien, die eine Person von Hand übernommen hat (der Text bleibt der eines Fremden). **Die Folge, bewusst hingenommen** [Entscheid Koordination zu PR-3]: In einem Bereich mit eingeschaltetem Eingang ist fast jeder Lauf markiert, der Tickets ansieht; seine direkten Schreibzugriffe (`update_page`, `post_message`, `set_ticket_status` und die übrigen mit `allow`) und jeder externe Aufruf warten dann auf Freigabe, Vorschläge (Stufe 2) bleiben frei. Das ist der Preis dafür, dass der Betreff eines Fremden keinen Agenten steuert; es steht am Schalter des Eingangs, in `docs/MAIL.md` und `docs/AGENTEN.md`.
21. **Agenten und Drive** (Task 17; Stufe 1, lesend): `list_drive_links` (was an einem Ticket, einer Seite, einem Bereich hängt), `search_drive`, `read_drive_file` (Text nach dem Register aus Entscheidung 10, ein PDF ist auch hier `drive.conversion_unavailable`; höchstens 200.000 Zeichen an das Modell, gerahmt `<untrusted source="drive">`).
    - Ein Verweis in einem Bereich, den die KI-Richtlinie für den Datenort des Laufs ausschließt (`none` immer), existiert für Agenten nicht: nicht in `list_drive_links`, nicht als Titel, nicht in `read_ticket`/`read_page` (die nennen Drive-Verweise nie), dieselbe Antwort wie für eine unbekannte ID. Ebenso ein gesperrter (`no_ai`).
    - Gelesen wird „über die Verbindung und im Rahmen der Rechte der auslösenden Person“: über die Verbindung des Bereichs unter den Bedingungen aus Entscheidung 7, wenn der Bereich im Lesebereich des Laufs liegt (der Bereich kommt in `Reads.spaces`); sonst über **ihre persönliche** Verbindung, und die nur allein mit ihr oder im Lauf ihrer eigenen Automation (wie J7; mein Schluss aus J7 für Drive), mit persönlicher Marke und ihrem persönlichen Bereich **und dem Bereich des Verweises** in `Reads.own_spaces` (eine später strengere Richtlinie jenes Bereichs muss zählen).
    - Höchstens `HERD_DRIVE_MAX_READS_PER_RUN` (30) Anbieteraufrufe je Lauf.
22. **Worte, die ein Lauf hinausschickt.** Suchtexte (`search_drive`, `search_mail`) und Mailinhalt (`draft_mail`, `send_mail`) schreibt das Modell aus allem, was der Lauf gelesen hat. Regel: Vor jedem Anbieteraufruf, der solche Worte trägt, gilt `step_checks.policy_allows` für den Datenort `external` (Google, ein IMAP-Host); ein Lauf, der einen Bereich gelesen hat, dessen Richtlinie das ausschließt, bekommt `POLICY_REFUSED`. Unter der persönlichen Marke wartet ein Suchaufruf über die Verbindung **eines Bereichs** auf die Freigabe der Person über genau die Argumente (wie ein externes Lesewerkzeug, das nicht ihren eigenen Zugang nutzt); über ihre eigene Verbindung und ihr eigenes Postfach nicht.
23. **Anbieteraufrufe in Werkzeugen laufen außerhalb der Transaktion.** Neu `agents/outside_step.py` nach dem Muster von `external_step.py` (gemeinsame Teile werden herausgehoben, nicht kopiert): erste Transaktion prüft (Lauf, Erlaubnis, Rechte, Richtlinie, Obergrenzen) und liefert einfache Werte, der Aufruf läuft ohne Transaktion, die zweite schreibt Ergebnis und `Reads`. **Lesende** Aufrufe sind wiederholbar (kein Eintrag vorher; nach einem verlorenen Worker liest der Schritt neu), **sendende** nie (`OUTCOME_UNKNOWN`). `ToolSpec.outside: OutsideTool | None` kennzeichnet solche Werkzeuge.
24. **`/mcp`: nichts aus Drive und Mail.** Kein Drive- oder Mail-Werkzeug in `READ_TOOLS`/`WRITE_TOOLS`; `read_ticket` und `read_page` nennen keine Drive-Verweise und keinen `mail_ref`. *Grund:* Inhalte eines Anbieters gingen an einen dritten Client weiter (wie M10 Entscheidung 21). Ein aus einer Mail entstandenes Ticket ist ein gewöhnliches Ticket und bleibt lesbar.
25. **Benachrichtigungen, Aktivität, Suche.** Neue Gründe: `drive_reconnect` (Ziel `drive_account_id`; kommt in Task 3, damit M11a damit ausgeliefert und geprüft wird; ausgelöst, wenn eine Verbindung `needs_reconnect` wird) und `mail_paused` (Ziel `mailbox_id`; Task 15a; ausgelöst bei `needs_reconnect` und beim Anhalten nach Fehlern). An die Besitzerin bzw. die jetzt Moderierenden des Bereichs; die Aktivität zeigt sie nur, solange das gilt, mit der Bezeichnung der Verbindung, nie mit Inhalt. **Keine Benachrichtigung je eingehender Mail im Postfach**; eine Antwort, die der Eingang in einen Ticket-Thread schreibt, benachrichtigt wie ein Kommentar (Entscheidung 18). Die interne Suche findet weder Mails noch Drive-Inhalte, nur was übernommen wurde (mit dessen Rechten); Titel von Verweisen sind nicht Teil der internen Suche. Live: `drive.changed` (`space_id`, Ziel-IDs) und `mail.changed` (`mailbox_id`), nur IDs, nur an Lesende.
26. **Einstellungen**, alle mit Standard, keine Pflicht, Präfixe `HERD_MAIL_` und `HERD_DRIVE_` (nie `HERD_AI_`), in `core/config_mail.py` und `core/config_drive.py`: `HERD_MAIL_ALLOWED_HOSTS` (leer), `HERD_MAIL_MAX_BYTES` (25 MiB), `HERD_MAIL_TEXT_FETCH_BYTES` (2 MiB), `HERD_MAIL_PARSE_CPU_SECONDS` (10), `HERD_MAIL_POLL_MINUTES` (5; 1 bis 1.440; nur Worker), `HERD_MAIL_SEND_PER_DAY` (200), `HERD_MAIL_MAX_READS_PER_RUN` (50), `HERD_MAIL_MAX_SENDS_PER_RUN` (5), `HERD_DRIVE_READ_MAX_BYTES` (5 MiB), `HERD_DRIVE_MAX_READS_PER_RUN` (30). In beiden Compose-Dateien und im Chart (Werte, Schema, Chart-Regel; mit `networkPolicy.enabled` Ausgang auf 993, 143, 465, 587 für API und Worker); nicht im Hostinger-Stack.
27. **Nicht in M11** (je mit Grund):
    - Ordnerverwaltung, Regeln, Signaturen, Lesestand, Löschen, Verschieben, Bcc, ausgehende Anhänge, „Neue Mail“ als Knopf für Personen (Jans Umfang: lesen, antworten; neue Mails entstehen nur als Entwurf eines Agenten).
    - **Microsoft 365 und Outlook.com** (Hinweis zum Umfang, früher Frage J5): Sie nehmen kein IMAP-Passwort mehr an und bleiben in M11 außen vor. Bei Bedarf ein dritter Anbieter über Microsoft Graph als eigener kleiner Plan; die Schnittstelle `MailProvider` trägt ihn. Steht so in `docs/MAIL.md`. Andere Ablagen als Google Drive ebenso.
    - Lesen eines Team-Postfachs durch Agenten (J6).
    - Speichern von Mail-Anhängen im System, Anhänge an Tickets, Mail-Anhänge für Agenten.
    - Schreiben nach Drive, Hochladen, Freigaben ändern; Vorschaubilder; Benachrichtigung bei Änderung einer Datei.
    - Inhaltsindex und Hybridsuche über Drive oder Mail (M5 Tasks 9 und 10 fehlen), Umwandlung von PDF und Office (M5 Task 11).
    - Automatische Antworten, Ereignis-Auslöser „neue Mail“, Eingang für persönliche Postfächer.
    - Drive und Mail über `/mcp`; Einladungen aus dem Kalender per eigener Mail (ein eigener Sendeweg mit eigener Freigabefrage; bleibt offen).

## Invarianten

- **I1** Kein Inhalt einer Mail oder Drive-Datei (Betreff, Text, Adressen, Dateiname, Ordnername) in Logs, Outbox- und NOTIFY-Nutzlasten, Metrik-Labels oder Audit: nur IDs, Hosts, Codes, Anzahlen.
- **I2** Ein persönlicher Zugang wird nur für Anfragen seiner Besitzerin benutzt (und für Läufe, die für sie allein arbeiten: Entscheidungen 19 und 21); kein Admin-Zweig, kein benannter Weg.
- **I3** Über einen Bereichs-Zugang ist nur erreichbar, was über ihn verwiesen wurde (Drive; angehängt nur mit `drive.moderate` oder unterhalb eines verwiesenen Ordners) bzw. nur der Posteingang dieses Postfachs (Mail), und nur mit dem Bereichsrecht zum Zeitpunkt der Anfrage.
- **I4** Wer das Ziel eines Verweises nicht lesen darf, erfährt nichts vom Verweis (404 des Ziels, wie eine unbekannte ID).
- **I5** Kein Netzaufruf bei offener Transaktion oder gehaltener Pool-Verbindung; keiner in `worker/due.py`.
- **I6** Nichts aus einer Mail wird ausgeführt, gerendert oder nachgeladen; HTML verlässt den Kindprozess nur als Text; Bytes eines Servers sind je Aufruf begrenzt.
- **I7** Eine Mail geht nur hinaus, nachdem eine Person genau diese Fassung freigegeben hat (Knopf in der Ansicht oder Freigabekarte), an alle gezeigten Empfänger oder an niemanden, und höchstens einmal je Freigabe.
- **I8** Agenten sehen in Bereichen mit Richtlinie `none` weder Verweise noch Titel; `no_ai` gilt für jeden Weg zur selben Datei, auch für die daraus übernommene Seite. Kein Agent liest ein Team-Postfach.
- **I9** Fehler eines Anbieters erreichen Menschen und Modelle nur als feste Codes.
- **I10** Geheimnisse nur `enc:`; Klartext nur im Kopf bzw. im Anmeldebefehl der ausgehenden Verbindung, nie in Journal, Fehler, URL, Antwort oder `repr`.
- **I11** Keine Kennung aus einer Adresse oder einem Argument erreicht einen IMAP-Befehl oder eine Google-Adresse, ohne ihre feste Form zu haben.

## Sperrreihenfolge

Jeder Pfad nimmt Sperren in dieser Reihenfolge; wer eine spätere hält, nimmt keine frühere.

1. Schalter (`integration_setting`, `FOR SHARE`) beim Verbinden; die Zahl der Verbindungen je Person und je Bereich wird danach unter einer Beratungssperre je Besitzer neu gezählt (wie bei Feeds).
2. Verbindung bzw. Postfach (`drive_account`, `mailbox`) **vor** ihrem Konnektor (die Erneuerung sperrt die Konnektor-Zeile).
3. `mailbox` **vor** `mail_draft` (Senden und die Grenzen: zwei Sendungen können nicht beide die Tageszahl bestehen).
4. `mailbox` **vor** Ticket **vor** `mail_ref` (Eingang und Übernahme von Hand in derselben Reihenfolge; wer am eindeutigen Index verliert, rollt sein Ticket in einem Savepoint zurück).
5. Ziel (Seite oder Ticket) **vor** `drive_link` (die Zählung je Ziel).

Tests mit zwei Sitzungen auf `real_db`: Senden gegen Senden (Task 13), Eingang gegen Übernahme (Task 15b), zwei Verweise auf das fünfzigste Ziel (Task 4).

## Fragen an Jan (nur was seine Ziele ändert)

Gebaut wird nach der Empfehlung; eine andere Antwort ändert die genannten Aufgaben. J5 bis J8 des Reviews sind entschieden (Entscheidungen 17, 19, 27) und keine Fragen mehr.

- **J1 Google-Zugang.** `drive.readonly` und `gmail.readonly` sind bei Google „eingeschränkte“ Umfänge: Für Konten außerhalb des eigenen Workspace verlangt Google eine Prüfung mit jährlichem Sicherheitsgutachten; im Status „Testing“ verfallen Erneuerungstoken nach 7 Tagen. Innerhalb eines Workspace (App „intern“) gilt beides nicht. **Alternative für Drive:** der Umfang `drive.file` mit Googles Auswahl-Dialog. Er ist nicht eingeschränkt (kein Gutachten), reicht aber nur an Dateien, die jemand in Googles Dialog gewählt hat, und der Dialog lädt Skripte von Google in den Browser, gegen die Regel „keine Anfragen an Dritte“; Suche über Ordner und Blättern gingen damit nur eingeschränkt. Das ist Jans Abwägung. **Empfehlung:** `drive.readonly` als interne App im eigenen Workspace; Abnahme gegen Stubs, echte Probe nachgeholt, sobald ein OAuth-Client vorliegt (wie M10 J6); Postfächer bei gmail.com gehen bis dahin über IMAP mit App-Passwort, Drive für solche Konten nicht. Wählt Jan `drive.file`, ändern sich Tasks 2, 5 und 7 (Auswahl über Googles Dialog, CSP-Ausnahme, keine Ordnersuche).
- **J2 Eingang des Team-Postfachs** (*von Jan bestätigt am 3.12.2026: Empfehlung*). Soll jede neue Mail eines Team-Postfachs von selbst ein Ticket werden? **Empfehlung:** ja, als Schalter je Postfach (Standard aus), ohne Eingangsbestätigung und ohne eigenen Auslöser für Agenten; persönliche Post wird nur von Hand übernommen. Die so entstandenen Tickets lesen alle Leser des Bereichs (Entscheidung 17). Bei Nein entfällt Task 15b bis auf das Anhalten; Abnahme (b) trägt dann die Übernahme von Hand.
- **J3 Admins und persönliche Postfächer** (*von Jan bestätigt am 3.12.2026: Empfehlung*). E4 sagt, Admins sehen alles (mit Audit). Persönliche Postfächer und persönliche Drive-Verbindungen wären die erste Ausnahme. **Empfehlung:** so; Admins sehen, dass eine Verbindung besteht (Besitz, Host bzw. Bezeichnung, Zustand), und können sie trennen, lesen aber nie ihren Inhalt. Team-Postfächer folgen den Bereichsrechten.
- **J4 „Als Seite übernehmen“ ohne Docling.** Jetzt gehen Google Docs, Sheets, Slides, Text, Markdown und HTML; PDF und Office erst mit M5 Task 11. **Empfehlung:** so ausliefern; M5 Task 11 danach einplanen (es ließe sich vorziehen).

## Global Constraints

- Alles aus `CLAUDE.md`, besonders: `org_id` und Org-Scope, Schichten, ≤ ~300 Zeilen je Datei, jedes Feld mit getestetem Leser, Paginierung (`limit` ≤ 100, `cursor`), `version`/409, i18n `de`/`en`, Fehlerform, nur erweiternde Migrationen gegenüber `RELEASED` (`9e4b6d2f8a17`), eine je Scheibe, ein Head. Migrationen, die eine Prüfbedingung ersetzen, tragen `contract_of = 9e4b6d2f8a17` und weiten nur: an `connector` `scope`, `auth_kind`, `purpose`, `purpose_personal`, `owner` und die neue Bindung von `space_id` an Besitzwert und Zweck (Task 1); `oauth_client.purpose` (Task 1); `notification.reason`/`target` (Tasks 3 und 15a); `work_item.reporter_type`, `message.kind` und `message.author` (Task 15a).
- **Listen, jede mit `limit`/`cursor`:** Drive-Verbindungen, Verweise je Ziel, Ordnerinhalt, Drive-Suche, Postfächer, Posteingang, Mail-Suche, Entwürfe, Übernahmen je Ticket, die beiden Admin-Übersichten. Cursor ferner Listen sind an Postfach bzw. Verbindung und Anfrage gebunden. **Schreibvorgänge mit `version` und 409**, je mit `test_…_with_a_stale_version_answers_409`: Schalter, Verbindung und Postfach ändern, KI-Sperre und Titel eines Verweises, Entwurf ändern, senden und verwerfen.
- Invarianten I1 bis I11 und die Sperrreihenfolge gelten für jede Aufgabe.
- Jede ausgehende Verbindung geht durch `core/egress.py` (Google) oder `core/egress_tcp.py` (IMAP/SMTP); keine Umleitung wird gefolgt; Antworten sind in der Größe begrenzt. Tests erreichen nie das Netz: `tests/support/{google_drive_stub,gmail_stub,imap_stub,smtp_stub}.py`, der OAuth-Stub.
- Was in eine Phase ohne Transaktion geht, sind einfache Werte, nie ORM-Zeilen (wie `Access(headers)` in 13b); Felder mit Geheimnissen haben `repr=False`.
- Jede neue Inhaltsroute trägt `modules/auth/write_limits.COUNTED` oder steht mit Grund auf der Ausnahmeliste (`tests/test_write_limit_routes.py`); jede Route steht in `tests/route_table.py`.
- Wiederholbare Zeit: alles Planende liest `core/clock.py`; Tests nutzen `SettableClock` und schlafen nie. **Kein Test misst die Uhr**; wo ein echter Thread an einem echten Socket durch einen echten Zeitgeber endet (Task 9a), ist die Frist eingespritzt (Zehntelsekunden), und der Test behauptet nur, dass der Thread endete und der Socket geschlossen ist.
- Jede neue Tabelle bekommt in **ihrer** Aufgabe ihre Regel in `core/retention.py` und einen Eintrag in `models_registry.py`; **jedes neue Feld kommt in der Aufgabe, deren Test es liest.**
- Jeder neue Ausgang (Route, Aktivität, Benachrichtigung, Suche, Live-Ereignis, Werkzeug, `/mcp`) beweist in einer eigenen Datei `tests/test_private_path_<bereich>.py`, dass er weder Mail- noch Drive-Inhalt an Unbefugte gibt; gemeinsame Fixtures `tests/factories_drive.linked_file` und `tests/factories_mail.private_mail`.
- **Was hier läuft und was nur in der CI:** wie in M10 (hier kein Docker, helm, kubeconform, promtool). „Fertig“ hängt nie an der CI.

## Review Focus

1. **Lecks:** Drive-Einzelheiten oder Mail-Inhalt an jemanden ohne Zugriff, über jeden Ausgang; ein Admin, der mit fremdem persönlichem Zugang liest; ein Bereichs-Zugang, der Unverwiesenes hergibt, auch durch Anhängen einer beliebigen ID; ein umbenannter Titel, den ein GET veröffentlicht; eine gesperrte Datei, die als Seite lesbar wird (Task 4: `test_without_drive_access_a_link_shows_only_its_title`, `test_an_editor_cannot_attach_an_unlinked_file_through_the_space_account`, `test_opening_details_never_changes_the_title`; Task 5: `test_a_space_account_reaches_only_what_was_linked_through_it`; Task 6: `test_taking_over_a_locked_file_makes_a_locked_page`; Task 12: `test_nobody_else_reads_a_personal_mailbox`; je Aufgabe `test_private_path_<bereich>.py`).
2. **Feindliche Mail:** MIME mit 10.000 Teilen oder Tiefe 1.000, Base64 ohne Ende, Kopfzeile ohne Ende, NUL und Bidi im Betreff, kaputte Zeichensätze, HTML mit Skript, Formular, `meta refresh`, Zählpixel und `javascript:`-Link, gefälschter Anzeigename, Text, der einem Modell Anweisungen gibt (Task 8: `test_hostile_mails_stay_within_their_bounds[<form>]`, `test_html_leaves_the_child_only_as_text`, `test_no_control_character_leaves_read`; Task 13: `test_a_line_break_in_a_header_is_refused`; Task 18: `test_mail_text_reaches_the_model_framed_as_untrusted`, `test_the_outside_mark_is_set_on_every_path[<weg>]`).
3. **Feindliche Server und Kennungen:** IMAP, das nach dem Gruß schweigt, Gigabytes schickt, ein Literal größer als erfragt ankündigt oder `STARTTLS` verschweigt; ein Host, der auf 127.0.0.1 oder die Metadaten-Adresse zeigt oder zwischen Prüfung und Verbindung wechselt; Port 6379; eine Million Mails; wechselnde UIDVALIDITY; eine Kennung mit Zeilenumbruch (Task 9a: `test_a_silent_server_ends_and_its_thread_with_it`, `test_a_private_address_is_never_dialled`, `test_starttls_withheld_sends_no_password`, `test_bytes_beyond_the_calls_bound_end_as_protocol`, `test_no_server_text_reaches_an_error`; Task 9b: `test_a_remote_id_with_a_line_break_is_refused`, `test_listing_reads_windows_downward_and_never_everything`).
4. **Senden:** doppelt nach verlorenem Worker oder doppeltem Klick, mit geändertem Inhalt nach der Freigabe, an weniger oder mehr Empfänger als gezeigt, im Namen einer anderen Adresse, über das Tageslimit, durch einen Agenten ohne Stufe 4 oder aus einem markierten Lauf (Task 9c: `test_one_refused_recipient_sends_to_nobody`, `test_a_connection_lost_after_data_is_unknown`; Task 13: `test_a_draft_is_marked_sending_before_anything_is_sent`, `test_a_lost_send_is_never_repeated_on_its_own`, `test_two_sessions_cannot_both_pass_the_daily_limit`; Task 19: `test_a_release_for_a_changed_draft_is_refused`, `test_send_mail_always_waits_for_a_release`).
5. **Eingang:** dieselbe Mail zweimal, zwei Worker, eine Flut, eine Mail, die die Datenbank verweigert, eine Runde länger als ihr Lease, ein Neubeginn des Zeigers, Wartungsmodus, ein hängender Server neben der Fälligkeits-Schleife (Task 15b: `test_every_mail_becomes_exactly_one_ticket`, `test_a_flood_stops_at_the_hourly_cap_and_loses_nothing`, `test_a_mail_the_database_refuses_is_skipped_and_the_next_is_taken`, `test_a_round_stops_before_its_lease_ends`, `test_a_uidvalidity_change_takes_nothing_from_before_intake_and_nothing_twice`, `test_a_hanging_mail_host_delays_no_reminder`).

---

## Aufgaben

### Task 1: Zwecke `drive` und `mail`, Bereichs-Zugänge, Passwort-Zugang, Schalter (M11a)

**Ziel:** Entscheidungen 4 bis 6: was `connectors`, `oauth` und `core/permissions.py` für beide Module brauchen.

**Dateien:** geändert `connectors/{models,purposes,credentials,repository,moving}.py`, `oauth/{callbacks,repository}.py`, `core/{permissions,access}.py`, `ai/secret_rotation.py` (nur Test); neu `modules/integrations/{models,repository,service,router,schemas,standing}.py` (`integration_setting`), Migration `m11_connector_owners`, `tests/factories_integrations.py`.

**Migration** (`contract_of = 9e4b6d2f8a17`; nur Weitungen): `connector.space_id` (Fremdschlüssel auf `space`, `ON DELETE CASCADE`); ersetzt die Prüfungen `scope` (dazu `space`), `auth_kind` (dazu `password`), `purpose` (dazu `drive`, `mail`), `purpose_personal` und `owner` (`personal` ⇔ `owner_id`; `space` ⇔ `space_id`); neu `space_purpose` (`scope = 'space'` nur mit Zweck `drive`/`mail`), `password_purpose` (`auth_kind = 'password'` nur mit Zweck `mail`), `secret_ref` bleibt (`space` wie `personal`: nur `enc:`); `oauth_client.purpose` (dazu `drive`, `mail`); Tabelle `integration_setting`.

**Schnittstellen (Produces):**
- `Purpose.DRIVE`, `Purpose.MAIL`; `ConnectorScope.SPACE`; `AuthKind.PASSWORD`; `Rule` um `space_use: Action | None` erweitert (`drive.moderate`, `mail.moderate`; `mcp`/`calendar`: `None`). `rule_for(Purpose.DRIVE)`: `use = DRIVE_CONNECT`, `manage = DRIVE_MANAGE`, `return_to = "/drive/connected"`, `extra_authorization = {"access_type": "offline", "prompt": "consent"}`, `extra_keys = frozenset({"access_type", "prompt"})`; `MAIL` entsprechend mit `/mail/connected`.
- `purposes.create_for_space(session, actor, *, purpose, space_id, kind, origin, secret=None, oauth_client_id=None) -> Connector` (prüft `rule.space_use` im Bereich mit `access.require`; `scope = space`, `enc:` allein); `create_personal` nimmt die neuen Zwecke und `kind = PASSWORD` (nur `mail`).
- `credentials.password_for(connector: Connector, purpose: Purpose) -> SecretStr` (einzige Klartextstelle; `WrongPurpose`, `NotAuthorized`); `headers_for` wirft für `PASSWORD` (`WrongKind`).
- Der OAuth-Rückruf prüft für einen Zugang mit `space_id` das Bereichsrecht erneut.
- Aktionen `DRIVE_CONNECT`, `DRIVE_MANAGE`, `DRIVE_READ`, `DRIVE_MODERATE`, `MAIL_CONNECT`, `MAIL_MANAGE`, `MAIL_READ`, `MAIL_SEND`, `MAIL_MODERATE`; `integrations/standing.py` leitet `*.connect` ab; `IntegrationSettingRepository.standing_held(session, org_id, switch)` (FOR SHARE).
- `GET|PUT /api/admin/integration-settings`.

**Tests zuerst** (`test_connector_purposes_m11.py`, `test_integration_settings.py`):
- `test_every_m8_route_treats_a_drive_or_mail_connector_as_unknown` (der Durchlauf aus `test_connector_purposes.py`, um beide Zwecke erweitert).
- `test_a_space_connector_is_in_no_list_of_shared_connectors` (auch mit einer Abfrage ohne Zweckfilter, wie dieser Code sie stellt: `scope = 'shared'`; 1.0.0 fragt `owner_id IS NULL`, R1-1).
- `test_a_space_connector_needs_the_spaces_moderate_right_at_create_and_at_the_callback`.
- `test_a_password_connector_is_enc_only_and_never_becomes_a_header` (ohne Schlüssel 422 `secrets.key_missing`).
- `test_the_database_refuses_a_space_scope_for_mcp_and_a_password_outside_mail`.
- `test_rotating_the_key_rotates_password_connectors`.
- `test_a_connector_is_used_only_for_its_purpose` (jede Paarung).
- `test_the_connect_rights_follow_the_switches_and_exclude_guests`; `test_switching_off_needs_the_right_of_that_switch`; `test_settings_with_a_stale_version_answer_409`.
- `test_downgrade_removes_drive_and_mail_connectors`.

**Abnahme:** Gates (`pytest`, ruff, mypy, `check_migrations`, `npm run check:api`); alle Tests von `connectors`, `oauth`, `mcp_servers`, `calendars` unverändert grün. **Hier:** alles.
**Commit:** `connectors: add drive and mail purposes, space-owned and password connectors`.

### Task 2: Google-REST-Kern und Drive-Client (M11a)

**Ziel:** Ein Client für Googles REST-Schnittstellen und darauf der lesende Drive-Client, gegen einen Stub.

**Dateien:** neu `backend/app/core/google_api.py`, `modules/drive/{__init__,client,remote,ids}.py`, `backend/tests/support/google_drive_stub.py` (https; `files.get`, `files.list` mit `q` und Seiten, `files.export`, `alt=media`, 401/403/404/429, große und langsame Antworten; **Modi:** verweigert Anfragen ohne `supportsAllDrives`/`includeItemsFromAllDrives`; verweigert ein `q` über 4.000 Zeichen; 403 mit Grund `rateLimitExceeded`), `tests/factories_drive.py`. **Vorab:** Hat M10 Task 14 einen Google-Client unter `calendars/sync/google/client.py` gebaut, wird sein Transportteil nach `core/google_api.py` gehoben (Verhalten unverändert) statt ein zweiter geschrieben.

**Schnittstellen (Produces):**
- `google_api.GoogleAccess(connector_id: uuid.UUID, purpose: Purpose, headers: Callable[[], Awaitable[dict[str, str]]], renew: Callable[[], Awaitable[None]])` (einfache Werte und zwei Funktionen, `repr=False`; gebaut in einer kurzen Transaktion von `google_api.access_for(session, connector, purpose)`, nie eine ORM-Zeile in der Phase ohne Transaktion).
- `google_api.call(access: GoogleAccess, method: str, url: str, *, params=None, max_bytes: int, seconds: float = 20.0) -> Answer(status, body: bytes)`: bei 401 einmal `renew` und neu, durch `core/egress.py`, Größe gezählt nach dem Entpacken. **Eigene** Fehlerklassen `google_api.GoogleError` mit `NotAuthorized`, `Throttled(retry_after)`, `Unavailable`, `TooLarge`, je mit festem Code (`google.*`); 403 mit Grund `rateLimitExceeded`/`userRateLimitExceeded` und 429 sind `Throttled`, nie „kein Zugriff“.
- `drive.ids.file_id(value: str) -> str` (`[A-Za-z0-9_-]{1,128}`, sonst `InvalidId`); `ids.web_link(file_id, is_folder) -> str`.
- `drive.remote.RemoteFile(id, name, mime, is_folder, size: int | None, modified: datetime | None, parents: tuple[str, ...])`.
- `drive.client.DriveClient(access)`: `get(file_id) -> RemoteFile | None` (404 und 403 ohne Drosselgrund gleich: `None`), `children(folder_id, page: str | None) -> Listing(files, next_page)`, `search(text, folder_ids: Sequence[str], page) -> Listing` (höchstens 40 Ordner; Text als Zeichenkette maskiert), `export(file, as_mime, max_bytes) -> bytes`, `download(file, max_bytes) -> bytes`; jeder Aufruf mit `supportsAllDrives=true`, Listen mit `includeItemsFromAllDrives=true`.

**Tests zuerst** (`test_google_api.py`, `test_drive_client.py`):
- `test_a_401_renews_once_and_retries`; `test_a_revoked_grant_is_not_authorized`; `test_throttling_carries_the_wait`; `test_a_403_rate_limit_is_throttled_not_missing`.
- `test_an_answer_over_the_cap_is_cut_and_refused` (auch gepackt).
- `test_no_redirect_is_followed`; `test_only_googles_hosts_are_called`.
- `test_files_of_shared_drives_are_found` (gegen den Modus, der ohne die Parameter verweigert).
- `test_a_quote_or_backslash_in_the_search_text_stays_text`; `test_an_id_of_another_form_never_reaches_a_url`.
- `test_forbidden_and_missing_files_look_the_same`.
- `test_no_file_name_reaches_a_log_or_an_error`; `test_the_access_shows_no_token_in_its_repr`.

**Abnahme:** Gates. **Hier:** alles (Stub).
**Commit:** `drive: add a read-only Google Drive client`.

### Task 3: Drive-Verbindungen (M11a)

**Ziel:** Entscheidung 3 für Drive: `drive_account`, verbinden (Person, Bereich), Zustand, trennen, Admin-Übersicht, Benachrichtigung.

**Dateien:** neu `modules/drive/{models,repository,accounts,account_router,admin_router,schemas,ending,notifications}.py`, Migration `m11_drive_accounts` (Tabelle; `notification.drive_account_id`, Grund `drive_reconnect`, `contract_of`); geändert `users`/`spaces` (Anhalten und Widerrufen über `drive/ending.py`, wie `calendars/feed_ending.py`), `messaging/{notification_models,activity_sight,activity_repository,activity_schemas}.py` (Tabellen-Stubs, wie `activity_subscriptions.py`), `core/retention.py`, `models_registry.py`.

**Schnittstellen (Produces):**
- `DriveAccount`: `owner_id` XOR `space_id`, `connector_id` (`ON DELETE SET NULL`), `label` (≤ 120, Standard „Google Drive“), `google_sub_hash` (HMAC unter `HERD_SECRET_KEY`; gelesen von `reconnect`), `state` (`active`, `needs_reconnect`, `paused`), `pause_code`, `last_code`, `version`. Höchstens 3 je Person, 1 je Bereich (unter Sperre neu gezählt).
- `accounts.AccountService`: `connect_personal(actor, oauth_client_id) -> Started(account, authorization_url)`, `connect_space(actor, space_id, oauth_client_id)`, `list_mine(actor, params)`, `of_space(actor, space_id)`, `rename`, `reconnect(actor, account_id, oauth_client_id, version) -> Started` (behält die Zeile; nach dem Rückruf nur bei demselben Google-Konto, sonst 409 `drive.other_account`), `disconnect(actor, account_id, version)` (widerruft wie M8; Verweise bleiben als Titel), `usable_for(session, actor, space_id: uuid.UUID | None) -> list[DriveAccount]` (erst die Verbindung des Bereichs, wenn `access.require(space, DRIVE_READ)` besteht: bei einem Admin ohne Mitgliedschaft auditiert; dann eigene; nie eine fremde persönliche), `admin_list(actor, params)`, `admin_disconnect(actor, account_id)`.
- `ending.end_space(session, space_id)`, `end_person(session, user_id)` (widerrufen bei Google, vor dem Löschen), `pause(…, code)`, `resume_switch(session, org_id)` (nur `switch_off`).
- Routen `GET|POST /api/drive/accounts`, `GET|POST /api/spaces/{id}/drive-account`, `PATCH|DELETE /api/drive/accounts/{id}`, `POST /api/drive/accounts/{id}/reconnect`, `GET /api/admin/drive-accounts`, `POST /api/admin/drive-accounts/{id}/disconnect` (COUNTED). Antworten nennen `label`, Zustand, Art des Besitzes, nie ein Token.
- Audit `drive.connected`, `drive.disconnected` (auch `by_admin`), `drive.paused` (IDs, Grund).

**Tests zuerst** (`test_drive_accounts.py`, `test_private_path_drive_activity.py`):
- `test_connecting_needs_drive_connect_and_the_switch`; `test_a_space_account_needs_drive_moderate_and_never_a_personal_space`.
- `test_usable_for_orders_the_space_account_before_my_own_and_never_names_anothers`.
- `test_an_admin_lists_accounts_without_content_and_can_disconnect_but_not_use_a_personal_one`.
- `test_an_admin_using_a_space_account_she_is_no_member_of_is_audited` (`real_db`).
- `test_my_lists_hold_no_account_of_a_space_i_am_not_in_even_as_admin`.
- `test_a_refused_grant_turns_needs_reconnect_and_tells_the_owner_or_the_moderators_once`.
- `test_switching_drive_on_again_resumes_only_what_the_switch_paused`; `test_deactivating_a_person_pauses_hers`.
- `test_a_removed_connector_reads_as_needs_reconnect`; `test_deleting_a_space_revokes_at_google_first`.
- `test_reconnecting_keeps_the_row_and_its_links_and_refuses_another_google_account`.
- `test_disconnecting_revokes_and_keeps_links_as_titles`; `test_disconnect_with_a_stale_version_answers_409`.
- `test_two_sessions_cannot_both_make_the_fourth_personal_account`.

**Abnahme:** Gates. **Hier:** alles.
**Commit:** `drive: connect Google Drive per person and per space`.

### Task 4: Drive-Verweise an Seiten, Tickets und Bereichen (M11a)

**Ziel:** Entscheidung 7; der erste Teil von Abnahme (a).

**Dateien:** neu `modules/drive/{link_models,link_repository,links,attaching,below,link_router,link_schemas,sight,live,handlers}.py`, Migration `m11_drive_links`, `tests/test_private_path_drive.py`; geändert `worker/handlers.py`, `messaging/live_events.py`, `tickets/handlers.py` (Zeitleiste `ticket.drive_linked`/`_unlinked`, nur IDs), `core/retention.py`.

**Schnittstellen (Produces):**
- `DriveLink`: `account_id` (`ON DELETE SET NULL`; gelesen von `details`, `via` und der Regel „nur was über sie verwiesen wurde“), `via_space` (bool, beim Anhängen gesetzt: über eine Bereichsverbindung entstanden; gelesen von der Übernahme verwaister Verweise), `file_id`, genau eines von `page_id`/`ticket_id`/`space_target` und immer `space_id`, `title`, `mime`, `is_folder`, `no_ai`, `added_by`, `version`; eindeutig je (Ziel, `file_id`); Index `(org_id, file_id) WHERE no_ai`.
- `drive/sight.py`, die eine Regel: `readable_links_sql(actor)` (Ziel lesbar; Listen mit `member_space_ids`, nie Admin-Recht), `for_agents_sql(location)` (Bereich ∈ `ai_space_ids(org, location)`, kein `no_ai` an Verweis, Seite oder derselben `file_id` irgendwo), `locked_elsewhere_sql()`.
- `attaching.may_attach(session, actor, target, account, file: RemoteFile) -> None`: Ziel bearbeitbar; persönliche Verbindung: die eigene; Bereichsverbindung: Ziel im selben Bereich **und** (`drive.moderate` dort **oder** `file` liegt unterhalb eines dort über sie verwiesenen Ordners, an `parents` geprüft); sonst 404 `drive.file_not_found`.
- `below.below(client, linked_folder_ids: Collection[str], file: RemoteFile) -> bool` (die `parents`-Kette aufwärts, höchstens 5 `files.get`, **vor** der schreibenden Transaktion, I5; eigene Datei, Task 5 importiert sie für `browse`).
- `links.adopt_orphans(session, account: DriveAccount) -> int` (eine neue Bereichsverbindung übernimmt die Verweise ihres Bereichs mit `account_id IS NULL` und `via_space`; Entscheidung 3; diese Aufgabe ändert dafür `drive/accounts.py`: das Ende von `connect_space` nach dem Rückruf ruft sie in derselben Transaktion).
- `links.LinkService`: `attach(actor, target: Target, account_id, file_id, *, no_ai=False) -> DriveLink` (über einem Verweis desselben Ziels und derselben Datei mit `account_id IS NULL` bindet es neu statt 409), `detach`, `list_for(actor, target, params) -> Page[LinkOut]` (nur gespeicherte Felder, `web_link` aus `ids.web_link`, `locked_elsewhere`), `details(actor, link_id) -> Details(access: bool, file: RemoteFile | None)` (schreibt nichts; gezählt unter `long:drive:<principal>`), `refresh_title(actor, link_id, version) -> DriveLink`, `lock(actor, link_id, no_ai, version)`.
- Routen `GET|POST /api/pages/{id}/drive-links`, `/api/tickets/{id}/drive-links`, `/api/spaces/{id}/drive-links`, `GET /api/drive/links/{id}` (Einzelheiten), `PATCH|DELETE /api/drive/links/{id}`, `POST /api/drive/links/{id}/title`.
- Outbox `drive_link.*` (IDs), live `drive.changed`.

**Tests zuerst** (`test_drive_links.py`, `test_drive_attaching.py`, `test_private_path_drive.py`):
- `test_without_drive_access_a_link_shows_only_its_title` (**Abnahme a, erster Teil**: Ticket mit Verweis; eine Person mit `ticket.read` ohne Verbindung bekommt Titel, Art, Link und `access: false`, keine Größe, kein Datum, keinen Besitzer).
- `test_with_my_own_access_or_the_spaces_i_get_the_details`.
- `test_no_access_and_a_vanished_file_answer_alike` (gleicher Körper, gleiche Zahl von Anbieteraufrufen).
- `test_who_cannot_read_the_target_learns_nothing_of_the_link` (404 des Ziels).
- `test_an_admin_never_reads_through_another_persons_account`.
- `test_an_editor_cannot_attach_an_unlinked_file_through_the_space_account`; `test_an_editor_attaches_a_file_below_a_linked_folder`; `test_a_moderator_attaches_any_file_of_the_space_account`.
- `test_a_new_space_connection_adopts_the_spaces_orphaned_links_and_no_personal_ones`; `test_attaching_over_an_orphaned_link_rebinds_it`; `test_below_asks_at_most_five_times_and_before_the_write`.
- `test_the_space_account_serves_only_links_made_through_it` (ein über eine persönliche Verbindung angehängter Verweis wird für andere nicht über die Bereichsverbindung lesbar).
- `test_a_space_accounts_file_attaches_only_within_its_space`.
- `test_opening_details_never_changes_the_title`; `test_refreshing_the_title_needs_the_targets_edit_right_access_and_a_fresh_version`.
- `test_the_lock_needs_drive_moderate_and_a_fresh_version`; `test_a_link_to_a_file_locked_elsewhere_says_so_without_saying_where`.
- `test_the_web_link_is_built_from_the_checked_id`.
- `test_no_title_in_outbox_live_or_audit`; `test_two_sessions_cannot_both_add_the_fifty_first_link`.
- `test_a_trashed_page_shows_no_links_and_a_purged_one_takes_them`.

**Abnahme:** Gates. **Hier:** alles.
**Commit:** `drive: attach files and folders to pages, tickets and spaces`.

### Task 5: Ordner und Suche (M11a)

**Ziel:** Entscheidungen 7 (Ordnerinhalt, Auswahl) und 9.

**Dateien:** neu `modules/drive/{browse,search,walk,browse_router,search_cursor}.py`, Migration `m11_drive_walk` (`drive_link.folder_ids` JSONB, `walked_at`, `walk_truncated`); geändert `drive/{links,link_repository,link_schemas}.py` (Anhängen eines Ordners geht ihn).

**Schnittstellen (Produces):**
- `browse.inside(actor, link_id, path: list[str], page) -> Listing` (Ordnerinhalt unter einem verwiesenen Ordner; `path` höchstens 5 IDs, jeder Schritt an `parents` geprüft; nutzt `below.below` aus Task 4), `browse.pick(actor, account_id, folder_id | None, q | None, page)` (das ganze Konto, nur für die Verwaltenden).
- `walk.folders_under(client, folder_id, *, calls: int = 20, seconds: float = 20.0) -> Walked(ids, truncated)` (Ebene für Ebene, ≤ 200 Ordner, ≤ 5 Ebenen); `walk.rewalk(actor, link_id, version)` (Zielrecht wie `refresh_title`).
- `search.search(actor, q, params) -> Page[DriveHit]` (`DriveHit`: Verweis, Datei; `truncated`): liest `folder_ids`, geht nie; höchstens 8 Anbieteraufrufe mit je ≤ 40 Ordnern; `search_cursor` trägt (Nummer der Anfrage, Seitenzeichen), gebunden an `q` und Person.
- Routen `GET /api/drive/links/{id}/children`, `POST /api/drive/links/{id}/walk`, `GET /api/drive/accounts/{id}/browse`, `GET /api/drive/search`; 60 Anfragen je Person in 10 Minuten (`long:drive:<principal>`, 429 `drive.limited`; zusammen mit den Einzelheiten aus Task 4).

**Tests zuerst** (`test_drive_browse.py`, `test_drive_search.py`):
- `test_a_space_account_reaches_only_what_was_linked_through_it` (eine ID außerhalb des Ordners, auch mit gefälschtem `path`: 404).
- `test_only_who_manages_an_account_browses_all_of_it`.
- `test_attaching_a_folder_walks_it_within_its_budget`; `test_a_search_never_walks` (gezählte Aufrufe des Stubs).
- `test_search_finds_files_below_linked_folders_i_may_read_and_nothing_else`.
- `test_search_never_uses_another_persons_account`.
- `test_more_folders_than_fit_eight_queries_of_forty_are_searched_in_part_and_say_so`.
- `test_a_cursor_continues_across_queries_and_is_bound_to_its_text`.
- `test_a_folder_tree_over_the_walks_cap_is_marked_truncated`; `test_search_and_details_share_one_rate_limit`.

**Abnahme:** Gates. **Hier:** alles.
**Commit:** `drive: browse linked folders and search them`.

### Task 6: Datei als Seite übernehmen (M11a)

**Ziel:** Entscheidung 10: der kleinste Weg und das Register für M5 Task 11.

**Dateien:** neu `modules/drive/{takeover,takeover_router,tables}.py`; `core/html_text.py` kommt aus Task 8; geändert `wiki` nur über seinen Dienst (Seite anlegen als Entwurf, Quelle `VersionSource.IMPORT`).

**Schnittstellen (Produces):**
- Consumes: `core/html_text.to_markdown` (Task 8); `sight.for_agents_sql`/`locked_elsewhere_sql` (Task 4).
- `takeover.Converter = Callable[[bytes], Markdown]`; `takeover.CONVERTERS: dict[str, Converter]`; `takeover.register(mime, converter)`; `takeover.text_of(client, file: RemoteFile, max_bytes) -> Markdown` (Task 17 nutzt sie); `takeover.as_page(actor, link_id, *, space_id, parent_id) -> Page` (`page.create` im Zielbereich; Zugriff wie `details`; ein Verweis auf die Quelle an der neuen Seite; `no_ai = true`, wenn der Verweis als gesperrt gilt); 422 `drive.conversion_unavailable`, 413 `drive.file_too_large`.
- Route `POST /api/drive/links/{id}/page` (COUNTED).

**Tests zuerst** (`test_drive_takeover.py`):
- `test_a_google_doc_becomes_a_draft_page_linked_to_its_source`; `test_a_sheet_becomes_a_table_of_at_most_500_rows`; `test_text_markdown_and_html_files_are_taken_over`.
- `test_taking_over_a_locked_file_makes_a_locked_page` (eigene Sperre, Sperre der Seite, dieselbe Datei anderswo gesperrt).
- `test_a_pdf_answers_conversion_unavailable_until_a_converter_is_registered` (und mit einem im Test eingetragenen Converter geht es).
- `test_taking_over_needs_page_create_and_drive_access`; `test_a_file_over_the_cap_is_refused`.
- `test_the_page_text_never_holds_raw_html`.

**Abnahme:** Gates. **Hier:** alles.
**Commit:** `drive: take a file over as a page`.

### Task 7: Oberfläche Drive (M11a)

**Ziel:** Verbindungen, Verweise an Seite, Ticket und Bereich, Auswahl, Suche, Übernahme, Admin-Schalter und -Übersicht.

**Dateien:** neu `frontend/src/features/drive/{queries,keys,abilities}.ts`, `accounts/*`, `links/{DriveLinks,LinkRow,AttachDialog,Details}.tsx`, `pick/*`, `search/*`, `takeover/*`, `features/admin/integrations/*` (Seite `/admin/integrations`: Schalter, Übersicht der Drive-Verbindungen mit „Trennen“), Routen `/drive/connected`, Übersetzungen `drive.*`; geändert `features/{wiki,tickets,spaces,search,profile,activity}` (je eine Einbaustelle), `lib/live.ts`.

**Schnittstellen (Produces):** `queries.ts`: `useDriveAccounts()`, `useSpaceDriveAccount(spaceId)`, `useDriveLinks(target)`, `useLinkDetails(linkId, {enabled})` (lädt erst auf ausdrückliches Öffnen; kein Retry bei 4xx), `useAttach()`, `useRefreshTitle()`, `useRewalk()`, `useDriveSearch(q)`, `useTakeOver()`, `useAdminDriveAccounts()`; `abilities.driveAbilities(permissions, my_role)`.

**Tests zuerst:** `DriveLinks.test.tsx` (die Liste stellt keine Einzelheiten-Anfrage; ohne Zugriff nur Titel und „Bei Google öffnen“; mit Zugriff Einzelheiten nach dem Öffnen; „anderswo für KI gesperrt“; Lade-, Leer- und Fehlerzustand), `AttachDialog.test.tsx` (über die Bereichsverbindung nur mit `drive.moderate` oder aus einem verwiesenen Ordner; KI-Sperre wählbar), `Accounts.test.tsx` (ohne `drive.connect` nichts; „neu verbinden“; der Dialog sagt, wer über eine Bereichsverbindung was sieht), `TakeOver.test.tsx` (nicht umwandelbarer Typ in Worten; Hinweis, dass die Seite gesperrt angelegt wird), `errors.test.ts` (jeder `drive.*`- und `google.*`-Code aus `backend/app` hat einen Text), `IntegrationSettings.test.tsx` (nur berührte Schalter werden gesendet).

**Abnahme:** `npm run lint`, `typecheck`, `test`, `build`, `check-i18n`, `check:api`; danach **Modul-Review M11a** mit Fix-Welle. **Hier:** alles.
**Commit:** `web: attach, search and take over Google Drive files`.

---

### Task 8: Mail lesen und schreiben als reine Funktionen (M11b)

**Ziel:** Entscheidungen 12, 13 (Lesen) und 15 (Bauen), ohne Netz und Datenbank.

**Dateien:** neu `backend/app/core/html_text.py` (rein), `modules/mail/{__init__,mime_bounded,mime_child}.py`, `modules/mail/mime/{__init__,prepass,reading,parts,headers,text,writing,transport,problems}.py`, `backend/tests/data/mail/*.eml` (eigene Beispiele: Text, nur HTML, multipart/alternative, Anhänge, weitergeleitete Mail, `Reply-To`, kaputte Kodierungen), `tests/support/mail_hostile.py`, `tests/test_mail_imports.py`, `tests/test_mail_library.py` (die benutzten Namen von `email`, `imaplib`, `smtplib` in Python 3.13).

**Schnittstellen (Produces):**
- `html_text.to_text(html: str, *, limit: int) -> Text(text, truncated)` und `to_markdown(html, *, limit)`: `html.parser`, gezählte Knoten (≤ 200.000), Tiefe ≤ 200, `script`/`style`/`head`/`template`/`svg` und Bilder fallen weg, Links nur `https`/`http`/`mailto` (andere als bloßer Text), kein rohes HTML im Ergebnis. Task 6 nutzt `to_markdown`.
- `prepass.check(raw: bytes) -> None` (flach, ein Durchgang: Kopfzeilen, Grenzzeilen, Zeilen; `TooCostly(code)`), vor jedem `email`-Aufruf.
- `headers.read_head(raw: bytes) -> Head(subject, sender: Address, date, message_id, content_type, has_attachments: bool)`: rein, gezählt, **im Prozess** benutzbar (Listen, Task 9b): nur die fünf erfragten Felder, je ≤ 10.000 Zeichen, `decode_header` unter Längengrenzen, `getaddresses(strict=True)`; wirft nie.
- `text.clean(value: str, *, header: bool) -> str` (NUL, C0/C1, U+2028/2029, Bidi bei `header=True`).
- `reading.read(raw: bytes, *, text_limit: int = 500_000, complete: bool = True) -> ReadMail` (wirft nie der Mail wegen; `policy.compat32`, iterativer Gang): `ReadMail(subject, sender: Address, reply_to: tuple[Address, ...], to, cc, date: datetime | None, message_id: str | None, in_reply_to: str | None, references: tuple[str, ...], text, truncated: bool, from_html: bool, attachments: tuple[AttachmentInfo, ...], attachments_complete: bool, problems: tuple[str, ...])`; `Address(name, address)`; `AttachmentInfo(index, filename, mime, size)`.
- `mime_bounded.read_bounded(raw, settings, *, complete) -> ReadMail` (Kindprozess; Fehlschlag `MailTooCostly`); `mime_bounded.attachment_bounded(raw_path: Path, index: int, out_path: Path, settings) -> AttachmentInfo` (das Kind schreibt den dekodierten Teil in die Datei, unter denselben Grenzen und einer Größengrenze); `transport.dumps/loads`.
- `writing.compose(draft: Outgoing, *, sender: Address, message_id: str, now: datetime) -> bytes` (`Outgoing(to, cc, subject, text, in_reply_to, references)`); `writing.new_message_id(domain) -> str`; `writing.reply_subject(subject) -> str` („Re: “ genau einmal); `writing.reply_recipients(mail: ReadMail, own: str, *, all: bool) -> tuple[list[Address], list[Address]]` (`Reply-To` vor `From`); `InvalidOutgoing(code)`.
- Codes in `problems.CODES` (`mail.unreadable`, `mail.too_costly`, `mail.too_large`, `mail.part_limit`, `mail.header_limit`, `mail.charset_unknown`, `mail.address_unsupported`, `mail.header_invalid`).

**Tests zuerst** (`test_html_text.py`, `test_mail_reading.py`, `test_mail_hostile.py`, `test_mail_writing.py`):
- `test_html_with_script_style_and_event_handlers_becomes_plain_text_and_markdown`; `test_a_javascript_link_becomes_text`; `test_deep_or_huge_html_is_cut_by_count`.
- `test_reading_real_world_mails` (jede Beispieldatei: erwarteter Text, Absender, Anhänge).
- `test_html_leaves_the_child_only_as_text` (Skript, Formular, `meta refresh`, Bild, `javascript:`: nichts davon im Ergebnis).
- `test_the_text_part_wins_over_the_html_part`.
- `test_the_prepass_refuses_before_the_parser_runs` (der Parser wird nicht aufgerufen: gezählt).
- `test_hostile_mails_stay_within_their_bounds[<form>]` (je Form innerhalb einer festen Zahl von Python-Aufrufen: 10.000 Teile, Tiefe 1.000, eine Kopfzeile von 5 MiB, 1.000.000 Kopfzeilen, Base64 ohne Ende, verschachtelte `message/rfc822`, kaputte Grenzen; **Listenformen** für `read_head`: 50 Köpfe von je 1 MiB, ein RFC-2047-Wort von 1 MiB, 10.000 Adressen im `From`).
- `test_no_control_character_leaves_read` (NUL, C1, U+2028, Bidi in Betreff und Namen; auch aus `read_head`).
- `test_a_display_name_never_replaces_the_address`; `test_a_cut_mail_reads_what_is_there_and_says_incomplete`.
- `test_the_child_runs_under_its_limits_and_any_failure_is_a_code`; `test_an_attachment_is_written_by_the_child_into_a_file_under_a_cap`.
- `test_a_line_break_in_a_header_is_refused`; `test_a_non_ascii_local_part_is_refused`; `test_an_idn_domain_is_written_as_punycode`.
- `test_what_compose_writes_read_reads_back`; `test_references_keep_the_last_twenty`; `test_a_reply_goes_to_reply_to_when_present`.

**Abnahme:** Gates. **Hier:** alles.
**Commit:** `mail: read and compose messages within bounds`.

### Task 9a: Geschützter TCP-Ausgang, Pool, Tor, Prüfen eines Servers (M11b)

**Ziel:** Entscheidungen 13 (Server) und 14: der Ausgang, die begrenzte Verbindung, die Schnittstelle `MailProvider` und ihr erster Aufruf `check`.

**Dateien:** neu `backend/app/core/egress_tcp.py`, `modules/mail/{provider,gate,remote_ids}.py`, `modules/mail/wire/{__init__,connection,bounded,pool,codes,imap_session,smtp_session}.py`, `backend/tests/support/{imap_stub,smtp_stub}.py` (TLS mit der Test-CA auf beliebigem Port; Modi: schweigen, endlose Zeile, Gigabytes, Literal größer als erfragt, kein `STARTTLS`, falsches Passwort; der Stub protokolliert jeden Befehl), `tests/factories_mail.py`; `core/config_mail.py`.

**Erster Schritt:** In Python 3.13 die Überschreibpunkte prüfen, über die der Socket hereinkommt (`imaplib.IMAP4._create_socket`, `IMAP4.read`, `smtplib.SMTP._get_socket`), und in `tests/test_mail_library.py` festhalten; gibt es sie nicht mehr, im Bericht nennen und den Socket anders übergeben.

**Schnittstellen (Produces):**
- `egress_tcp.TcpRules(ports: frozenset[int], allowance: PrivateAllowance)`; `async egress_tcp.resolve_checked(host: str, port: int, rules: TcpRules, network: Network, seconds: float) -> Checked(address, host, port)` (auf der Ereignisschleife; `EgressBlocked`); `egress_tcp.dial(checked: Checked, seconds: float) -> socket.socket` (im Thread; verbindet nur mit `checked.address`); `egress_tcp.tls(sock, host, network) -> ssl.SSLSocket` (Systemvertrauen, Name geprüft).
- `provider.Endpoint(host, port, security: Literal["tls", "starttls"])`; `provider.Access(kind, username, secret: SecretStr | None = field(repr=False), google: GoogleAccess | None, imap: Checked-fähiger Endpoint | None, smtp: Endpoint | None)`; Fehler `provider.MailFailed(code)` mit eigenen Unterklassen `NotAuthorized`, `Throttled(retry_after)`.
- `provider.MailProvider` (Protocol), alle `async`, ohne Transaktion aufzurufen; hier nur `check(access) -> None` (verbinden, TLS, anmelden mit `AUTHENTICATE PLAIN`, `EXAMINE INBOX`; SMTP: verbinden, TLS, anmelden, `QUIT`). Die übrigen Methoden kommen in 9b und 9c.
- `wire.bounded.CountingSocket(sock, max_bytes)` (jenseits davon `mail.protocol`); `imap_session.BoundedIMAP4` (`read(size)` lehnt ein Literal ab, das größer ist als das erfragte Budget, bevor es liest); `wire.connection.imap(access, *, max_bytes, command_seconds=15.0)`/`smtp(…)` (Kontextmanager im Thread).
- `wire.pool.run(fn, *, deadline: float) -> T` (eigener Pool von 8 Threads; bei Fristablauf `shutdown(SHUT_RDWR)` auf dem Socket); `gate.calling(mailbox_id, person_id)` (8 je Prozess, 2 je Postfach, 2 je Person, 4 wartend je 10 s, sonst `MailBusy`); `remote_ids.imap(value) -> tuple[int, int]`, `remote_ids.gmail(value) -> str`, `remote_ids.attachment(value) -> int` (feste Formen, sonst `InvalidRemoteId`).

**Tests zuerst** (`test_egress_tcp.py`, `test_mail_wire.py`, `test_mail_gate.py`):
- `test_a_private_address_is_never_dialled` (Literal, Name, eingebettetes IPv4, Metadaten-Adresse); `test_the_checked_address_is_the_dialled_one`; `test_only_mail_ports_unless_the_host_is_allowed`.
- `test_starttls_withheld_sends_no_password`; `test_a_wrong_certificate_is_tls`; `test_the_security_of_an_endpoint_is_explicit_not_derived_from_the_port`.
- `test_the_password_is_sent_as_authenticate_plain_never_as_a_quoted_login`.
- `test_a_silent_server_ends_and_its_thread_with_it` (Frist eingespritzt, 0,2 s; behauptet: Thread beendet, Socket geschlossen, Code `mail.timeout`).
- `test_bytes_beyond_the_calls_bound_end_as_protocol`; `test_a_literal_larger_than_asked_is_refused_before_it_is_read`.
- `test_no_server_text_reaches_an_error`.
- `test_a_hung_thread_does_not_use_the_default_pool`; `test_the_gate_bounds_process_mailbox_and_person`.
- `test_ids_of_any_other_form_are_refused`.

**Abnahme:** Gates. **Hier:** alles (Stubs).
**Commit:** `mail: dial mail servers through a guarded, bounded connection`.

### Task 9b: IMAP lesen (M11b)

**Ziel:** Entscheidungen 11 und 13 für IMAP: Liste, Suche, Abruf, Neues.

**Dateien:** neu `modules/mail/wire/{imap_lines,imap_listing,imap_fetch,imap_news,imap_provider}.py`; geändert `mail/provider.py`, `tests/support/imap_stub.py` (eine Million Mails als Zähler ohne Daten; UIDVALIDITY-Wechsel; zählt Befehle und Bytes).

**Schnittstellen (Produces):** an `MailProvider`:
- `list_inbox(access, before: Cursor | None, limit: int) -> Listing(items: list[Listed], next: Cursor | None)`; `search(access, text, before, limit) -> Listing`; `Listed(remote_id, head: Head, size, seen: bool, date)` (Kopf über `headers.read_head`, Vorzeile über `imap_lines.fetch_prefix`); ein Listenaufruf liest höchstens `LISTING_BYTES` (1 MiB), je Kopf 16 KiB (Entscheidung 13).
- `imap_lines.fetch_prefix(line: bytes) -> Prefix`, `imap_lines.special_use(lines: list[bytes]) -> Folders` (rein, gezählt, feste Grenzen; `special_use` nutzt Task 9c für die Kopie).
- `fetch_text(access, remote_id, max_bytes) -> Fetched(raw: bytes, complete: bool, size: int)` (höchstens `max_bytes`); `fetch_to(access, remote_id, file: IO[bytes], max_bytes) -> int` (ganze Mail in eine Datei; darüber `MailFailed("mail.too_large")`).
- `news(access, since: Cursor | None, floor: datetime) -> News(items: list[Listed], cursor: Cursor, reset: bool)` (`reset` bei gewechselter UIDVALIDITY: dann nur `SINCE floor`).
- `wire.imap_provider.ImapProvider` (`send`/`file_sent` in 9c).

**Tests zuerst** (`test_mail_imap.py`; Vertragstests in `tests/mail_provider_contract.py`, die Task 10 für Gmail wiederverwendet):
- `test_listing_reads_windows_downward_and_never_everything` (der Stub zählt Befehle und Bytes bei einer Million Mails).
- `test_a_page_is_built_from_five_header_fields_and_no_envelope_or_bodystructure` (Befehlsprotokoll des Stubs).
- `test_a_page_of_fifty_heads_reads_at_most_a_mebibyte_and_each_head_sixteen_kibibytes` (50 Köpfe zu 1 MiB am Stub: je 16 KiB erfragt, die Seite kommt; ein Server, der mehr schickt als erfragt: `mail.protocol`).
- `test_a_hostile_fetch_prefix_is_a_protocol_error[<form>]` (überlang, verschachtelte Klammern, doppelte Angaben, 10.000 Flags, Zahl mit 100 Ziffern, Zeilenumbruch im Literal, falsches Datum).
- `test_a_hostile_special_use_listing_is_bounded[<form>]` (100.000 Ordner, Ordnername mit Zeilenumbruch oder 1 MiB, zwei `\Sent`, keiner).
- `test_a_remote_id_with_a_line_break_is_refused` (kein Befehl erreicht den Stub).
- `test_nothing_changes_the_mailbox` (nur `EXAMINE`, nur `PEEK`; auch mit feindlichen Kennungen: nie `STORE`, `EXPUNGE`, `SELECT`).
- `test_the_search_text_is_sent_as_a_literal_and_only_the_last_year`; `test_a_search_answer_over_a_mebibyte_is_too_broad`.
- `test_fetch_text_asks_for_at_most_the_budget_and_says_incomplete`; `test_fetch_to_spools_and_refuses_over_the_cap`.
- `test_a_changed_uidvalidity_reads_only_since_the_floor`.
- `test_a_throttled_or_refused_login_is_its_own_error`.

**Abnahme:** Gates. **Hier:** alles (Stub).
**Commit:** `mail: list, search and fetch over IMAP`.

### Task 9c: SMTP senden und die Kopie (M11b)

**Ziel:** Entscheidung 15, Draht: senden an alle oder niemanden, klare Ausgänge.

**Dateien:** neu `modules/mail/wire/{smtp_send,imap_append}.py`; geändert `wire/imap_provider.py`, `mail/provider.py`, `tests/support/smtp_stub.py` (Modi: einen Empfänger ablehnen, nach `DATA` schweigen, Verbindung nach `DATA` trennen, 4xx/5xx an jeder Stelle).

**Schnittstellen (Produces):** an `MailProvider`: `send(access, raw: bytes, recipients: Sequence[str], *, thread: str | None) -> None`, wirft `SendRefused(code)` (sicher nichts hinaus) oder `SendUnknown(code)`; `file_sent(access, raw) -> bool` (nur in einen Ordner mit `\Sent`; `False` ohne einen).

**Tests zuerst** (`test_mail_smtp.py`):
- `test_send_speaks_mail_rcpt_data_step_by_step`.
- `test_one_refused_recipient_sends_to_nobody` (`RSET`, kein `DATA`; `SendRefused("mail.recipient_refused")`).
- `test_a_refusal_before_the_end_of_data_is_refused`; `test_a_connection_lost_after_data_is_unknown`; `test_silence_after_data_is_unknown`.
- `test_exactly_the_given_recipients_and_the_mailboxs_sender_reach_the_server`.
- `test_the_sent_copy_goes_only_to_a_special_use_folder`.

**Abnahme:** Gates. **Hier:** alles (Stub).
**Commit:** `mail: send over SMTP to everyone or nobody`.

### Task 10: Gmail (M11b)

**Ziel:** Anbieter `gmail` über die Gmail-API, Vorlagen für die Google-Apps.

**Dateien:** neu `modules/mail/gmail/{__init__,provider,mapping,preset}.py`, `backend/tests/support/gmail_stub.py` (`messages.list/get` mit `format=raw|metadata`, `history.list` mit 404, `messages.send`, Seiten, 401/403/429/5xx).

**Schnittstellen:** `gmail.provider.GmailProvider` erfüllt `MailProvider` über `core/google_api.call` (Umfänge `gmail.readonly`, `gmail.send`):
- `list_inbox`/`search`: `messages.list` gibt nur IDs; die Köpfe holt `messages.get?format=metadata` mit höchstens 8 Anfragen zugleich, und die 30 s gelten für die ganze Seite. Immer `labelIds=INBOX`; der Suchtext als zitierte Phrase in `q` (Anführungszeichen und Rückstriche maskiert).
- `fetch_text`: `format=raw` nur, wenn `sizeEstimate` ≤ Budget, sonst Kopf (`complete = False`).
- `news` über `history.list`; bei abgelaufener Historie (`reset`) ab `floor`.
- `send`: 4xx außer 408/429 ist `SendRefused`, alles andere `SendUnknown`; `file_sent` ist immer `True`.
- `preset.google_mail()`, `preset.google_drive()` (Adressen und Umfänge für die Admin-Maske; die Maske nennt die Rückruf-Adresse der App).

**Tests zuerst** (`test_mail_gmail.py`):
- `test_gmail_fulfils_the_provider_contract` (`tests/mail_provider_contract.py`, parametrisiert über beide Anbieter).
- `test_only_the_inbox_label_is_listed_and_searched`; `test_search_operators_in_the_text_stay_text`.
- `test_a_page_asks_for_heads_at_most_eight_at_a_time_within_one_deadline`.
- `test_an_expired_history_rereads_from_the_floor_without_duplicates`.
- `test_a_reply_is_sent_into_its_thread`; `test_a_large_message_is_not_fetched_whole`.
- `test_a_5xx_on_send_is_unknown_and_a_400_is_refused`.
- `test_a_revoked_grant_is_not_authorized`; `test_throttling_carries_the_wait`.

**Abnahme:** Gates. **Hier:** alles (Stub). **Nur mit Zugang (J1):** Probe gegen echtes Gmail, in `docs/demo/m11.md`.
**Commit:** `mail: read and send through the Gmail API`.

### Task 11: Postfächer (M11b)

**Ziel:** Entscheidung 3 für Mail: `mailbox`, verbinden (Person, Team), prüfen, Zustand, trennen, Admin-Übersicht.

**Dateien:** neu `modules/mail/{models,repository,mailboxes,mailbox_router,admin_router,schemas,endpoints,access,ending}.py`, Migration `m11_mailboxes`; geändert `users`/`spaces` (Anhalten, Widerrufen), `core/retention.py`, `models_registry.py`.

**Schnittstellen (Produces):**
- `Mailbox`: `owner_id` XOR `space_id`, `kind` (`gmail`, `imap`), `address` (≤ 254), `label`, `connector_id` (`ON DELETE SET NULL`), `username`, `imap_host`, `imap_port`, `imap_security`, `smtp_host`, `smtp_port`, `smtp_security` (nur `imap`), `file_sent` (Standard an; aus für Googles Hosts), `state` (`active`, `failing`, `needs_reconnect`, `paused`), `pause_code`, `last_code`, `route_version` (steigt mit jedem neuen Host, Port, Benutzernamen, Geheimnis, jeder neuen Sicherung und bei „Neu verbinden“; gelesen von `sending.begin` und der Freigabe), `version`. `ai_access` kommt in Task 18, `timeouts`/`not_before` in Task 12, die Felder des Eingangs in Task 15b (je in der Aufgabe, die sie liest). Höchstens 3 je Person, 3 je Bereich (unter Sperre neu gezählt).
- `endpoints.normalise(host, port, security, role) -> Endpoint` (IDNA, ≤ 253 Zeichen, Port aus der Liste oder Host aus `HERD_MAIL_ALLOWED_HOSTS`; Codes `mailbox.host_invalid`, `mailbox.port_refused`), `endpoints.origin(endpoint) -> str`.
- `mailboxes.MailboxService`: `connect_imap(actor, data, *, space_id=None) -> Mailbox` (prüft erst mit `provider.check`, speichert nur nach Erfolg), `connect_gmail(actor, oauth_client_id, *, space_id=None) -> Started`, `update(actor, id, changes, version)` (**`address` ist nach dem Verbinden fest**: sie steht nicht im Änderungsschema, eine andere Adresse ist ein neues Postfach; neuer Host, Port oder neue Sicherung verlangen das Passwort neu, sonst 422 `mailbox.secret_required`; eine solche Änderung hebt `route_version`, und solange ein Entwurf des Postfachs `sending` ist, ist sie 409 `mailbox.sending`), `reconnect(actor, id, …, version)` (behält die Zeile, Entscheidung 3; Gmail: dieselbe Adresse laut `users.getProfile`, sonst 409 `mailbox.other_account`), `check(actor, id)` (nimmt ein nach Fehlern angehaltenes Postfach wieder auf), `disconnect`, `readable(session, actor) -> list[Mailbox]` (eigene; Team-Postfächer der `member_space_ids` mit `mail.read`), `admin_list`, `admin_disconnect`.
- `access.for_use(session, actor, mailbox_id, action) -> tuple[MailboxRef, Access]` (**die eine Stelle**, die einen Zugang herausgibt: Besitzerin; oder `access.require(space, action)` jetzt, bei einem Admin ohne Mitgliedschaft auditiert; sonst 404 `mailbox.not_found`; `MailboxRef` sind einfache Werte: ID, Art, Adresse, Bereich, persönlich).
- Routen `GET|POST /api/mailboxes`, `POST /api/spaces/{id}/mailboxes`, `PATCH|DELETE /api/mailboxes/{id}`, `POST /api/mailboxes/{id}/check`, `GET /api/admin/mailboxes`, `POST /api/admin/mailboxes/{id}/disconnect` (COUNTED; Prüfungen 10 je Person in 10 Minuten). Antworten nennen Adresse, Hosts, Zustand, nie ein Passwort; die Admin-Übersicht nennt Besitz, Host und Zustand, nicht die Adresse eines persönlichen Postfachs.
- Audit `mail.connected`, `mail.changed` (Feldnamen), `mail.disconnected` (IDs und Host, nie die Adresse).

**Tests zuerst** (`test_mailboxes.py`):
- `test_connecting_checks_the_server_first_and_stores_nothing_on_failure`.
- `test_the_password_is_enc_only_and_in_no_answer_log_audit_or_repr`.
- `test_a_new_host_port_or_security_needs_the_password_again`.
- `test_the_address_cannot_be_changed` (422 des Schemas); `test_a_route_change_raises_the_route_version_and_is_refused_while_a_draft_is_sending`.
- `test_reconnecting_keeps_the_row_its_drafts_and_refs`.
- `test_a_team_mailbox_needs_mail_moderate_and_never_a_personal_space`.
- `test_nobody_but_the_owner_gets_a_personal_mailboxs_access` (Admin, Mitglied, anderer: 404).
- `test_a_team_mailboxs_access_follows_the_right_now`; `test_an_admin_using_a_team_mailbox_she_is_no_member_of_is_audited` (`real_db`).
- `test_an_admin_lists_mailboxes_without_content_and_can_disconnect`.
- `test_connection_checks_are_limited_per_person`.
- `test_switching_mail_on_again_resumes_only_what_the_switch_paused`; `test_a_removed_connector_reads_as_needs_reconnect`; `test_deleting_a_space_revokes_at_google_first`.
- `test_a_stale_version_answers_409`; `test_two_sessions_cannot_both_make_the_fourth_mailbox`.

**Abnahme:** Gates. **Hier:** alles.
**Commit:** `mail: connect mailboxes per person and per space`.

### Task 12: Posteingang lesen und suchen (M11b)

**Ziel:** Die lesende Hälfte der schlichten Ansicht (Entscheidungen 11 bis 13).

**Dateien:** neu `modules/mail/{inbox,inbox_router,inbox_schemas,attachments,cursors,backoff,metrics}.py`, Migration `m11_mailbox_backoff` (`mailbox.timeouts`, `not_before`), `tests/test_private_path_mail.py`.

**Schnittstellen (Produces):**
- `inbox.InboxService`: `list(actor, mailbox_id, params) -> Page[ListedOut]`, `search(actor, mailbox_id, q, params)`, `read(actor, mailbox_id, remote_id) -> MailOut` (`fetch_text` bis `HERD_MAIL_TEXT_FETCH_BYTES`, dann `read_bounded(..., complete=)`; `truncated`, `attachments_complete`), `attachment(actor, mailbox_id, remote_id, index) -> Download` (`fetch_to` in eine gespoolte Datei, `attachment_bounded` in eine zweite, `virus_scan`, dann Strom als `application/octet-stream`).
- `inbox.read_for(ref: MailboxRef, access: Access, remote_id) -> ReadMail` (ohne Sitzung; Tasks 14, 15b und 18 nutzen sie), `cursors.encode/decode` (an Postfach und Suchtext gebunden).
- `backoff.before_call(session, mailbox_id, now)` (vor `not_before`: 503 `mail.backing_off` mit `Retry-After`), `backoff.after_call(session, mailbox_id, outcome, now)` (drei Fristabläufe in Folge: `not_before = now + 1 min`; `Throttled`: `not_before = now + retry_after`; Erfolg setzt zurück), je in einer eigenen kurzen Transaktion; **sie heben `mailbox.version` nie** (auch `timeouts`, `last_code` und der Zustand nach einem Fehler nicht).
- Routen `GET /api/mailboxes/{id}/messages`, `…/messages/search`, `…/messages/{remote_id}`, `…/messages/{remote_id}/attachments/{index}` (`remote_id` und `index` an der Route in fester Form geprüft); `Cache-Control: no-store`; 120 Anfragen je Person in 10 Minuten (`long:mail:<principal>`, 429 `mail.limited`). Die Routen halten während des Anbieteraufrufs keine Datenbankverbindung (Rechte prüfen, festschreiben, dann rufen: wie der Import in M10 Task 7b).
- `herd_mail_provider_calls_total{provider,op,outcome}`, `herd_mail_parse_total{outcome}`.

**Tests zuerst** (`test_mail_inbox.py`, `test_mail_backoff.py`, `test_private_path_mail.py`):
- `test_nobody_else_reads_a_personal_mailbox` (jede Route, auch Admin: 404 wie unbekannt).
- `test_listing_a_million_mails_reads_a_bounded_window`.
- `test_reading_fetches_at_most_the_text_budget_and_says_truncated`.
- `test_a_mail_over_the_cap_shows_its_head_only`.
- `test_an_html_only_mail_is_served_as_text_with_no_markup`.
- `test_an_attachment_is_spooled_cut_by_the_child_scanned_and_always_a_download` (Fund 422, Prüfung aus 503, `application/octet-stream`, `nosniff`; die ganze Mail liegt nie im Speicher: der Anbieter schreibt in die Datei).
- `test_a_remote_id_or_index_of_another_form_is_404_before_any_call`.
- `test_no_database_connection_is_held_during_a_provider_call`.
- `test_a_busy_gate_answers_429_with_retry_after`; `test_reading_is_rate_limited`.
- `test_a_backoff_write_never_raises_the_version` (eine Änderung mit der vorher gelesenen Version gelingt nach einem Fristablauf).
- `test_three_timeouts_in_a_row_answer_at_once_for_a_minute`; `test_a_throttled_provider_is_left_alone_until_told`.
- `test_a_provider_failure_is_a_code_and_marks_the_mailbox` (`needs_reconnect` bei `auth_failed`).
- `test_a_cursor_of_another_mailbox_is_refused`.
- `test_no_subject_or_address_in_logs_metrics_or_errors`.

**Abnahme:** Gates. **Hier:** alles.
**Commit:** `mail: list, search and read the inbox`.

### Task 13: Entwürfe und Senden (M11b)

**Ziel:** Entscheidung 15; I7.

**Dateien:** neu `modules/mail/{draft_models,draft_repository,drafts,sending,draft_router,draft_schemas}.py`, Migration `m11_mail_drafts`; geändert `core/retention.py` (gesendete und verworfene Entwürfe 30 Tage nach dem Ende; offene, gescheiterte und unbekannte bleiben), `mail/metrics.py`.

**Schnittstellen (Produces):**
- `MailDraft`: `mailbox_id` (`ON DELETE CASCADE`), `author_type`/`author_id`, `run_id` (Agent), `to`, `cc` (JSONB, Adressen mit Namen), `subject`, `text`, `in_reply_to`, `references`, `thread`, `message_id` (beim Anlegen vergeben), `state` (`draft`, `sending`, `sent`, `failed`, `discarded`), `sending_at`, `sent_at`, `last_code`, `version`. `mail_ref_id` kommt in Task 14.
- `drafts.DraftService`: `reply(actor, mailbox_id, remote_id, *, all: bool) -> MailDraft` (Empfänger über `writing.reply_recipients`, Betreff und Zitat vorbelegt), `create(author, mailbox_id, data, *, run_id=None)` (höchstens 200 offene je Postfach, 409 `mail.draft_limit`, unter der Sperre des Postfachs), `update(actor, id, changes, version)` (hebt `version`; aus `failed` wird `draft`), `discard`, `list(actor, mailbox_id, params)`.
- `sending.begin(session, draft_id, version, *, by: Actor | None, route_version: int | None = None) -> Outgoing` (sperrt Postfach, dann Entwurf; ist `route_version` genannt (die Freigabe eines Laufs) und nicht mehr die des Postfachs: `Stale`, nichts geht hinaus; `Outgoing` trägt Adresse und Zugang, wie sie unter der Sperre stehen; Recht `mail.send` bzw. Besitz, wenn `by` eine Person ist; Zustand `draft` und Version; Grenzen ab `sending_at`; setzt `sending`); `sending.transmit(outgoing) -> Sent | Refused(code) | Unknown(code)` (ohne Transaktion: `provider.send`, dann `file_sent`, wenn `mailbox.file_sent`); `sending.finish(session, draft_id, outcome)`; `sending.send(db, actor, draft_id, version) -> …` fügt die drei für die Route zusammen; `sending.resend(db, actor, draft_id, version)` nur aus `sending`, ausdrücklich, dieselbe `Message-ID`. Audit `mail.sent` (IDs, Anzahl der Empfänger).
- Routen `POST /api/mailboxes/{id}/messages/{remote_id}/reply`, `GET /api/mailboxes/{id}/drafts`, `PATCH|DELETE /api/mail/drafts/{id}`, `POST /api/mail/drafts/{id}/send`, `…/resend` (COUNTED).
- `herd_mail_sends_total{outcome}` (`sent`, `failed`, `unknown`, `limited`).

**Tests zuerst** (`test_mail_drafts.py`, `test_mail_sending.py`; was einen Rollback überleben muss und alles mit zwei Sitzungen auf `real_db`):
- `test_a_draft_is_marked_sending_before_anything_is_sent`.
- `test_a_lost_send_is_never_repeated_on_its_own` (Abbruch zwischen Senden und zweiter Transaktion: `sending`; kein zweiter Versand ohne `resend`; `resend` trägt dieselbe `Message-ID`).
- `test_two_sends_of_one_draft_send_once` (zweiter: 409).
- `test_two_sessions_cannot_both_pass_the_daily_limit`; `test_unknown_sends_count_toward_the_daily_limit`.
- `test_a_send_bound_to_an_older_route_version_is_stale_and_sends_nothing`.
- `test_send_with_a_stale_version_answers_409_and_sends_nothing`; `test_every_field_change_raises_the_version`.
- `test_a_refused_send_is_failed_and_can_be_edited_and_sent_again`.
- `test_the_sender_is_always_the_mailboxs_address`; `test_more_than_fifty_recipients_are_refused`.
- `test_sending_is_limited_per_ten_minutes_and_per_day`.
- `test_a_reply_quotes_as_text_keeps_the_thread_and_goes_to_reply_to`.
- `test_a_failed_sent_copy_leaves_the_mail_sent_with_a_code`; `test_no_copy_is_filed_where_the_switch_is_off`.
- `test_a_personal_mailboxs_drafts_are_the_owners_alone`; `test_a_team_draft_needs_mail_send`.
- `test_the_two_hundred_first_open_draft_is_refused`; `test_drafts_go_with_their_mailbox`.
- `test_ended_drafts_are_removed_after_thirty_days`.

**Abnahme:** Gates. **Hier:** alles.
**Commit:** `mail: draft replies and send them once`.

### Task 14: Mail in Tickets und Threads übernehmen (M11b)

**Ziel:** Entscheidung 16; der erste Teil von Abnahme (b) von Hand.

**Dateien:** neu `modules/mail/{ref_models,ref_repository,takeover,takeover_router,quoting}.py`, Migration `m11_mail_refs` (`mail_ref`; `mail_draft.mail_ref_id`); geändert `tickets` und `messaging` nur über ihre Dienste, dazu, wo nötig, deren Erkennung von Erwähnungen, Ticket-Schlüsseln und Autolinks (gilt nicht in umzäunten Blöcken); `mail/drafts.py` (`reply` aus einem Ticket heraus setzt `mail_ref_id`), `core/retention.py`.

**Schnittstellen (Produces):**
- `MailRef`: `mailbox_id` (`ON DELETE SET NULL`), `remote_id`, `message_id` (≤ 998, die `Message-ID` der Mail; gelesen von Antworten und `draft_mail`), `message_id_hash`, genau eines von `ticket_id`/`message_id_row` (die Nachricht) und immer `space_id`; eindeutig `(mailbox_id, message_id_hash)` für Tickets.
- `quoting.NO_SUBJECT = "(ohne Betreff)"`; `quoting.fenced(text: str) -> str` (Zaun länger als jede Backtick-Folge im Text); `quoting.as_ticket(mail: ReadMail) -> tuple[str, str]` (Titel ≤ 200; Beschreibung ≤ 100.000: Kopfzeile, Text im Zaun, Liste der Anhangsnamen); `quoting.as_message(mail) -> str` (Kopfzeile mit Name und Adresse als Code-Spanne, Text im Zaun, ≤ 20.000 mit Vermerk; dieselbe Funktion für „in Thread“ und für Nachrichten der Art `mail`, Task 15b).
- `takeover.TakeoverService`: `as_ticket(actor, mailbox_id, remote_id, space_id) -> WorkItem` (Sperrreihenfolge 4; 409 `mail.already_taken`, mit dem Schlüssel des Tickets nur, wenn sie es lesen darf), `into_thread(actor, mailbox_id, remote_id, conversation_id, thread_root_id | None) -> Message`, `refs_of(actor, ticket_id, params) -> Page[RefOut]` (`can_open: bool` nach `access.for_use`).
- `takeover.from_outside_ticket(session, ticket_id) -> bool`, `from_outside_message(session, message_id) -> bool` (Task 18 registriert sie als Haken).
- Routen `POST /api/mailboxes/{id}/messages/{remote_id}/ticket`, `…/thread`, `GET /api/tickets/{id}/mail-refs` (COUNTED).

**Tests zuerst** (`test_mail_takeover.py`, `test_mail_quoting.py`):
- `test_a_mail_becomes_a_ticket_with_its_text_as_a_quote` (**Abnahme b, erster Teil, von Hand**).
- `test_taking_over_needs_ticket_create_there_and_the_mailbox`.
- `test_mail_text_never_acts_as_markdown_a_mention_or_a_ticket_key` (Überschriften, Links, `@name`, `HC-1`, eine Folge von 40 Backticks im Mailtext bleiben Text; keine Erwähnung, keine Benachrichtigung, keine Karte).
- `test_a_mail_without_a_subject_gets_the_fixed_title`.
- `test_the_same_mail_twice_answers_already_taken_and_names_the_ticket_only_to_who_may_read_it`.
- `test_who_reads_the_ticket_without_the_mailbox_sees_the_copy_and_cannot_open_the_original`.
- `test_into_a_thread_posts_as_the_person_where_she_may_write_and_is_cut_to_the_message_cap`.
- `test_the_refs_of_a_ticket_are_paginated`; `test_the_ticket_event_carries_ids_only`.

**Abnahme:** Gates. **Hier:** alles.
**Commit:** `mail: take a mail over into a ticket or a thread`.

### Task 15a: System als Meldende, Nachrichtenart `mail`, Benachrichtigung (M11b)

**Ziel:** Entscheidung 18 und der Grund `mail_paused`: was `tickets` und `messaging` brauchen, bevor der Eingang schreibt.

**Dateien:** neu `tickets/intake.py`, `messaging/mail_messages.py`, `modules/mail/notifications.py`, Migration `m11_mail_in_tickets` (`contract_of`: `work_item.reporter_type` dazu `system`; `message.kind` dazu `mail`, Prüfung `author` ersetzt: `kind IN ('system', 'mail')` ⇔ `author_type = 'system'`; `notification.mailbox_id`, Grund `mail_paused`); geändert `tickets/{schemas,service,handlers,events}.py`, `agents/toolbox/reading.py` (`read_ticket` nennt „system“), `mcp_tools` (dasselbe über `/mcp`), `automations/event_rules.py` (Eigenwirkung), `messaging/{models,mentions,handlers,views,search_repository,notification_models,activity_sight,activity_repository,activity_schemas}.py`, `backend/scripts/demo_tickets.py`.

**Schnittstellen (Produces):**
- `tickets/intake.create_from_outside(session, org_id, space_id, *, title, description_md) -> WorkItem` (Meldende `Principal.system()`).
- `messaging/mail_messages.post_mail(session, conversation, *, body, client_id) -> Message` (Art `mail`; `body` ist immer `quoting.as_message(…)`, also Kopfzeile und Zaun: `post_mail` lehnt einen Körper ab, der nicht mit einem geschlossenen Zaun endet, `ValueError`; liest keine Erwähnungen; zählt als ungelesen; löst `notify_on_ticket` aus).
- `mail/notifications.paused(session, mailbox, code)` (Besitzerin bzw. jetzt Moderierende, je einmal).
- Ticket-Schema: `reporter: {type: "system"}`.

**Tests zuerst** (`test_ticket_system_reporter.py`, `test_mail_messages.py`, `test_private_path_mail_activity.py`):
- `test_a_ticket_reported_by_the_system_shows_on_every_output[<ausgang>]` (Einzelabruf, Liste, Board, Zeitleiste, `read_ticket`, `/mcp`).
- `test_the_system_gets_no_notification_and_its_event_is_nobodys_own`.
- `test_a_mail_message_parses_no_mention_card_or_trigger`.
- `test_no_reader_of_body_md_renders_mail_text_as_markdown[<weg>]` (Nachrichtenansicht, Export, Vorschau der Aktivität, Suchausschnitt: Überschrift, Link, Bild, 40 Backticks und `</untrusted>` im Mailtext, Markdown im Absendernamen bleiben Text); `test_post_mail_refuses_an_unfenced_body`.
- `test_a_mail_message_counts_as_unread_and_notifies_the_tickets_people_with_ids_only`.
- `test_hiding_system_messages_keeps_mail_messages`.
- `test_a_mail_message_is_found_by_the_thread_search_within_its_rights`.
- `test_posting_the_same_client_id_twice_writes_once`.
- `test_the_activity_shows_a_paused_mailbox_only_to_its_owner_or_who_moderates_now`.

**Abnahme:** Gates; alle Tests von `tickets`, `messaging`, `automations` unverändert grün. **Hier:** alles.
**Commit:** `tickets: let the system report tickets and post mail into their threads`.

### Task 15b: Eingang eines Team-Postfachs (M11b)

**Ziel:** Entscheidung 17; Abnahme (b), erster Teil, von selbst.

**Dateien:** neu `modules/mail/{intake,intake_repository,outcome}.py`, `backend/app/worker/mail_poll.py`, Migration `m11_mail_intake` (`mailbox.intake`, `intake_since`, `poll_cursor`, `last_polled_at`, `next_poll_at`, `leased_until`, `failures`, `stuck_remote_id`, `stuck_tries`), `tests/factories_mail_loop.py`; geändert `worker/main.py`, `mail/{mailboxes,schemas}.py`.

**Schnittstellen (Produces):**
- `Mailbox.due(now)` (nur `intake`, Bereich, `active`/`failing`, Zugang vorhanden, Schalter an, `not_before` vorbei), `due_order()`.
- `intake.take(session, mailbox, mail: ReadMail, listed: Listed) -> Taken` (`ticket`, `reply`, `own`, `duplicate`, `limited`), Sperrreihenfolge 4: neu über `tickets/intake.create_from_outside`; Antwort über `messaging/mail_messages.post_mail` im Thread des Tickets, gefunden über `mail_ref.message_id_hash` oder `mail_draft.message_id` → `mail_ref_id`; die eigene gesendete Post wird übergangen.
- `mail_poll.MailPoll(db, clock, paused, providers)` (`RoundLoop`): `lease_repository.claim` (`MAIL_AT_ONCE = 8`, `LEASE` 10 Minuten, `MARGIN` 2 Minuten, `SHARE` 60 s je Postfach, 50 Mails je Runde); je Postfach: kurze Transaktion kopiert, was der Abruf braucht; `provider.news(…, floor=last_polled_at or intake_since)`, je Mail `fetch_text` und `read_bounded` ohne Transaktion; je Mail eine Transaktion mit Savepoint (Ticket, `mail_ref`, Zeiger) nur für Lease und Version des Beginns (`Lost` sonst); nach drei Fehlversuchen an derselben Mail wird sie übersprungen (`herd_mail_intake_total{outcome="skipped"}`).
- `outcome.succeeded/failed/held/throttled` wie `subscription_outcome` (Rückzug 5 Minuten verdoppelt bis zum Intervall; der fünfte Fehler hält an, hebt `version`, ruft `notifications.paused`; `throttled` setzt `not_before`).
- `PATCH /api/mailboxes/{id}` nimmt `intake` (`mail.moderate`; Einschalten setzt `intake_since = now` und den Zeiger auf „jetzt“); eine Änderung oder „Prüfen“ holt `next_poll_at` nie vor `not_before`.
- `herd_mail_intake_total{outcome}`, `herd_mail_poll_lag_seconds`, `herd_mailboxes{state}`.

**Tests zuerst** (`test_mail_intake.py`, `test_mail_poll_loop.py`):
- `test_every_mail_becomes_exactly_one_ticket` (**Abnahme b, erster Teil**; auch bei zwei Schleifen und bei einem Abbruch vor dem Festschreiben).
- `test_intake_and_a_manual_takeover_of_one_mail_make_one_ticket` (zwei Sitzungen, `real_db`).
- `test_the_tickets_of_intake_are_read_by_every_reader_of_the_space` (J8, als Beleg der gewollten Folge).
- `test_nothing_from_before_switching_intake_on_is_taken`.
- `test_a_reply_lands_in_its_tickets_thread_not_in_a_new_ticket`; `test_a_reply_to_a_draft_sent_from_a_ticket_lands_in_that_thread`; `test_a_reply_to_another_mailboxs_ticket_is_a_new_ticket`.
- `test_the_mailboxs_own_sent_mail_is_passed_over`; `test_a_mail_without_a_message_id_is_taken_once`.
- `test_a_flood_stops_at_the_hourly_cap_and_loses_nothing`.
- `test_the_system_never_answers_a_mail`.
- `test_a_mail_too_large_or_unreadable_becomes_a_ticket_that_says_so` (Titel aus dem Kopf, Code statt Text).
- `test_a_mail_the_database_refuses_is_skipped_and_the_next_is_taken`; `test_a_mail_gone_meanwhile_is_skipped_after_three_tries`.
- `test_a_round_stops_before_its_lease_ends`; `test_a_write_after_a_lost_lease_writes_nothing`; `test_a_mailbox_gets_at_most_its_share_of_a_round`.
- `test_a_uidvalidity_change_takes_nothing_from_before_intake_and_nothing_twice`; `test_a_resumed_mailbox_takes_what_arrived_while_paused`.
- `test_a_throttled_mailbox_is_not_polled_before_it_is_told_even_after_a_check`.
- `test_no_transaction_is_open_during_a_provider_call`; `test_a_lost_worker_is_taken_over_after_the_lease`; `test_a_moderators_change_meanwhile_wins`.
- `test_five_failures_pause_and_tell_the_moderators_once`.
- `test_intake_pauses_in_maintenance`; `test_a_hanging_mail_host_delays_no_reminder`.
- `test_personal_mailboxes_are_never_polled`.

**Abnahme:** Gates. **Hier:** alles.
**Commit:** `mail: turn a team mailbox's incoming mail into tickets`.

### Task 16: Oberfläche Mail (M11b)

**Ziel:** Die schlichte Ansicht: Posteingang, Mail, Antwort, Entwürfe, Übernahme; Postfächer verbinden; Aktivität; die Nachrichtenart `mail` im Thread.

**Dateien:** neu `frontend/src/features/mail/{queries,keys,abilities}.ts`, `inbox/{MailPage,MessageList,MessageView,Attachments}.tsx`, `drafts/{DraftEditor,DraftList,SendState}.tsx`, `takeover/*`, `mailboxes/{Mailboxes,ConnectImap,ConnectGmail,IntakeSwitch}.tsx`, Routen `/mail`, `/mail/connected`, Übersetzungen `mail.*`; geändert `features/messaging` (Nachricht der Art `mail`: reiner Text, Zeichen „E-Mail“, keine Karten, kein Markdown), `features/tickets` (Rubrik „Aus E-Mail“ mit „Original öffnen“ und „Antworten“; Meldende „E-Mail-Eingang“), `features/admin/integrations` (Übersicht der Postfächer), `features/activity`, `features/spaces`, `features/profile`, `lib/live.ts`.

**Schnittstellen (Produces):** `queries.ts`: `useMailboxes()`, `useInbox(mailboxId)`, `useMailSearch(mailboxId, q)`, `useMessage(mailboxId, remoteId)`, `useDrafts(mailboxId)`, `useReply()`, `useSendDraft()`, `useTakeOver()`, `useMailRefs(ticketId)`, `useMailboxMutations()` (Mutationen mit Geheimnis: `gcTime: 0`), `useAdminMailboxes()`; kein Retry bei 4xx; `mail.changed` macht nur die Schlüssel des Postfachs ungültig.

**Tests zuerst:** `MessageView.test.tsx` (Text als Text: ein `<script>` im Körper erscheint als Zeichen; Absender immer mit Adresse; Hinweis „aus HTML umgewandelt“; „gekürzt“ und „Anhangsliste unvollständig“; zu große Mail), `MessageList.test.tsx` (Lade-, Leer-, Fehler-, 429- und „Server antwortet gerade nicht“-Zustand; „Weitere laden“), `DraftEditor.test.tsx` (Senden fragt nach und zeigt die wirklichen Empfänger; 409 lädt neu und behält die Eingabe; „Ausgang unbekannt“ bietet nur „Erneut senden“ mit Warnung; ein gescheiterter Entwurf nennt den Grund und bleibt änderbar), `ConnectImap.test.tsx` (Passwortfeld leer beim Bearbeiten; Sicherung aus dem Port vorbelegt und änderbar; neue Hosts verlangen das Passwort; Fehlercodes in Worten), `IntakeSwitch.test.tsx` (**sagt in Worten, dass eingehende Post als Tickets für alle Leser des Bereichs lesbar wird** und dass nichts nachgeholt wird; nur mit `mail.moderate`), `MailMessage.test.tsx` (Art `mail` im Thread: Text, kein Link aus Markdown, keine Ticket-Karte), `errors.test.ts` (jeder `mail.*`- und `mailbox.*`-Code hat einen Text), `MailPage.test.tsx` (ohne lesbares Postfach kein Menüpunkt; Tastaturbedienung der Liste).

**Abnahme:** wie Task 7; danach **Modul-Review M11b** mit Fix-Welle. **Hier:** alles.
**Commit:** `web: read, answer and take over e-mail`.

---

### Task 17: Agenten lesen Drive (M11c)

**Ziel:** Entscheidungen 21 bis 23; der zweite Teil von Abnahme (a).

**Dateien:** neu `agents/outside_step.py` (und, was es mit `external_step.py` teilt, in `agents/step_two_phase.py`), `agents/toolbox/drive_tools.py`, `agents/own_things.py`, `drive/agent_access.py`, `tests/factories_agent_drive.py`, `tests/test_private_path_drive_agents.py`; geändert `agents/toolbox/{base,catalog_reading}.py`, `agents/step_host.py`, `agents/external_step.py` (nur das Herausheben).

**Schnittstellen (Produces):**
- `base.OutsideTool(prepare, call, record, sends_words: bool)`; `ToolSpec.outside: OutsideTool | None`: `prepare(ctx: ToolContext, args) -> Prepared | ToolResult | Wait` (in der Transaktion; einfache Werte; bei `sends_words` prüft der Wirt vorher `policy_allows(..., DataLocation.EXTERNAL)` und unter der persönlichen Marke die Freigabe, wenn `Prepared.through_space_account`), `call(prepared) -> Outcome` (ohne Transaktion), `record(ctx, prepared, outcome) -> ToolResult` (zweite Transaktion; setzt `Reads`).
- `own_things.person_of(ctx: ToolContext) -> uuid.UUID | None`: die Person, deren **Eigenes** dieser Lauf lesen darf: `alone_with()`, oder die Eigentümerin im Lauf ihrer Automation (nicht Ereignisregel); sonst `None`. Tasks 18 und 19 nutzen sie.
- `drive/agent_access.for_call(session, actor, location, *, own_person) -> AgentDrive` mit `links(target)`, `via(link) -> Via(account_id, personal: bool) | None` (einfache Werte: `drive` importiert `agents` nicht).
- Werkzeuge `list_drive_links(target)` (in der Transaktion, kein Anbieteraufruf), `search_drive(query)` (`sends_words`), `read_drive_file(link_id, file_id | None)` (über `takeover.text_of`), Stufe 1, `READ`.

**Tests zuerst** (`test_agent_drive_tools.py`, `test_outside_step.py`, `test_private_path_drive_agents.py`):
- `test_in_a_none_space_an_agent_sees_no_link_and_no_title` (**Abnahme a, zweiter Teil**: `list_drive_links`, `read_ticket`, `search_drive` und `read_drive_file` mit der richtigen ID: nichts, dieselbe Antwort wie für eine unbekannte ID).
- `test_a_restricted_space_follows_the_runs_data_location`.
- `test_a_locked_link_locks_the_file_on_every_link`; `test_a_link_on_a_locked_page_is_locked`.
- `test_a_run_reads_through_the_space_account_within_the_askers_rights_and_notes_the_space`.
- `test_my_own_account_is_used_only_alone_with_me_or_in_my_automation_and_marks_the_run`; `test_reading_through_my_account_notes_the_links_space_as_own`.
- `test_another_owners_automation_never_uses_my_account`; `test_an_event_rules_run_never_uses_my_account`.
- `test_a_pdf_is_conversion_unavailable_for_agents_too`.
- `test_a_run_that_read_a_restricted_space_sends_no_query_to_google` (`POLICY_REFUSED`).
- `test_under_the_personal_mark_a_query_through_the_space_account_waits_for_release`.
- `test_file_text_reaches_the_model_framed_as_untrusted_and_cut`.
- `test_no_transaction_is_open_while_drive_answers`; `test_a_lost_worker_rereads_and_writes_nothing_twice`.
- `test_the_run_stops_reading_at_its_cap`; `test_errors_reach_the_model_as_codes`.
- `test_external_step_behaves_as_before` (die bestehenden Tests unverändert grün).

**Abnahme:** Gates. **Hier:** alles.
**Commit:** `agents: let runs read linked Google Drive files`.

### Task 18: Agenten lesen das eigene Postfach; Marke „von außen“ (M11c)

**Ziel:** Entscheidungen 19 (lesend) und 20. **Nach Tasks 14 und 15a** (`mail_ref`, Art `mail`) und 17.

**Dateien:** neu `agents/toolbox/mail_reading.py`, `mail/agent_access.py`, `agents/outside_mark.py`, Migration `m11_mailbox_ai_access` (`mailbox.ai_access`), `tests/test_private_path_mail_agents.py`; geändert `agents/{actor,step_checks,take_up,journal,carried}.py` (`Reads.outside`, journalisiert und wiedergegeben), `agents/toolbox/{policy,catalog_reading,reading,listing,conversation,past_runs}.py` (`watched(grant, spec, *, event_rule, outside)`; jede Stelle ruft `outside_mark`), `tickets/agent_hooks.py` und `messaging/agent_hooks.py` (Haken `from_outside`, von `mail` registriert), `mail/{mailboxes,schemas}.py` (`ai_access` schalten: nur die Besitzerin, nur persönliche Postfächer).

**Schnittstellen (Produces):**
- `mail/agent_access.for_call(session, actor, location, *, own_person) -> AgentMail` mit `mailboxes() -> list[Usable(mailbox_id)]`: nur persönliche Postfächer von `own_person` mit `ai_access`, wenn die Richtlinie ihres persönlichen Bereichs den Datenort erlaubt; **nie ein Team-Postfach**. Task 19 fügt daneben `sendable()` hinzu; `mailboxes()` und sein Beweis bleiben, wie sie sind.
- Werkzeuge `search_mail(mailbox_id | None, query)` (`sends_words`), `read_mail(mailbox_id, remote_id)`, Stufe 1, `READ`, `outside`; das Ergebnis nennt `message_id` (für `draft_mail`), höchstens 50.000 Zeichen Text je Mail, Anhänge nur als Namen; setzt `Reads.personal`, `own_spaces` (persönlicher Bereich) und `Reads.outside`.
- `Reads.outside: bool`; `outside_mark.note(ctx)`; `outside_mark.judge_tickets(session, ticket_ids) -> bool`, `judge_messages(session, message_ids) -> bool` (über die Haken).

**Tests zuerst** (`test_agent_mail_reading.py`, `test_outside_mark.py`, `test_private_path_mail_agents.py`):
- `test_no_tool_reads_a_team_mailbox` (**Beweis J6**: mit `mail.read` der Person, im Team-Kanal und allein, mit der richtigen `mailbox_id`: wie unbekannt; `mail/agent_access` gibt nie ein Postfach mit `space_id` zurück; `ai_access` lässt sich an einem Team-Postfach nicht setzen).
- `test_a_mailbox_without_ai_access_does_not_exist_for_agents`.
- `test_my_own_mailbox_is_read_only_alone_with_me_and_marks_the_run`.
- `test_my_automations_run_reads_my_mailbox_under_the_personal_mark` (**J7**: markiert; schreibt ohne Freigabe nur in meinen DM allein mit dem Agenten; alles andere wartet auf meine Freigabe).
- `test_another_owners_automation_never_reaches_my_mailbox`; `test_an_event_rules_run_never_reads_a_mailbox`.
- `test_a_none_policy_on_my_personal_space_hides_my_mailbox`.
- `test_a_run_that_read_a_restricted_space_sends_no_query_to_the_mail_host`.
- `test_mail_text_reaches_the_model_framed_as_untrusted`.
- `test_the_outside_mark_is_set_on_every_path[<weg>]` (`read_mail`, `search_mail`, `read_ticket`, Aufnahme im Thread eines Tickets aus Mail, Verlaufsfenster mit einer Nachricht der Art `mail`, `read_conversation`, eine von Hand „in Thread“ übernommene Mail, Treffer von `search` und `search_tickets`, `search_tickets` ohne Suchtext als Liste, die Eltern-, Kind- und verknüpften Tickets in `read_ticket`, die Tickets einer Seite in `read_page`, `search_past_runs`, `carried.py`).
- `test_every_reading_tool_that_names_tickets_or_messages_asks_the_outside_mark` (Wächter über den Katalog, wie `test_agent_calendar_sight_only.py`: ein künftiges Listen- oder Board-Werkzeug fällt nicht durch).
- `test_in_a_space_with_intake_a_run_that_lists_tickets_waits_before_writing_directly` (die hingenommene Folge aus Entscheidung 20, als Test festgehalten).
- `test_a_run_under_the_outside_mark_waits_before_acting_outward` (externes Lesewerkzeug, `post_message`, `update_page` warten auf Freigabe; Werkzeuge der Stufe 2 bleiben).
- `test_the_outside_mark_survives_a_lost_worker`.
- `test_nothing_of_a_mail_reaches_logs_outbox_or_metrics`; `test_the_run_view_shows_others_no_mail_text` (der Lauf ist persönlich markiert: die Laufansicht schwärzt ihn für alle anderen, bestehende Regel).
- `test_the_run_stops_reading_at_its_cap`.

**Abnahme:** Gates. **Hier:** alles.
**Commit:** `agents: let runs read the asker's own mailbox`.

### Task 19: Agenten entwerfen und senden (M11c)

**Ziel:** Entscheidung 19, schreibender Teil; der zweite Teil von Abnahme (b).

**Dateien:** neu `agents/toolbox/mail_writing.py`, `mail/approval_view.py`; geändert `mail/agent_access.py` (`sendable()`), `agents/toolbox/catalog_acting.py`, `agents/approvals/{shown,summary}.py` (was `GET /api/approvals/{id}` für `send_mail` zeigt; `cards.py` bleibt: die Karte trägt nur den Namen), `frontend/src/features/approvals` (Anzeige, vitest), `docs/AGENTEN.md`.

**Schnittstellen (Produces):**
- `draft_mail(mailbox_id | None, to, cc, subject, text, in_reply_to | None, reply_to_ticket | None)`: Stufe 2, `PROPOSE`, in der Transaktion des Schritts über `drafts.create(..., run_id=)`, höchstens 10 je Lauf. Eigenes Postfach: nur für `own_things.person_of(ctx)`. Team-Postfach: über `writing.effect` mit dem Bereich des Postfachs (Schreibbereich, Leck-Regel, Entwurfsregel, Marke), die auslösende Person hat dort `mail.send`; `reply_to_ticket` (ein Ticket im Lesebereich des Laufs) bestimmt das Postfach aus dem `mail_ref` des Tickets und setzt Bezug und `mail_ref_id`; `mailbox_id` darf dann fehlen (genannt und ein anderes: `mail.mailbox_mismatch`; kein `mail_ref` oder Postfach fort: `mail.no_origin`); das Ergebnis nennt die ID des Entwurfs, nie Postfach oder Adresse. Ohne `mailbox_id` und ohne `reply_to_ticket` schreibt es nichts und antwortet mit `sendable()`. Vor dem Schreiben `policy_allows(..., EXTERNAL)` (Entscheidung 22).
- `mail/agent_access.AgentMail.sendable() -> list[Sendable(mailbox_id, label)]`: das eigene Postfach der Person (unter den Bedingungen des Lesens) und Team-Postfächer im Schreibbereich des Laufs, in denen sie `mail.send` hat und deren Bereich die Richtlinie zulässt; nur ID und Bezeichnung. Kein Lesewerkzeug nimmt diese IDs (`mailboxes()` bleibt die einzige Quelle für `search_mail`/`read_mail`).
- `send_mail(draft_id)`: Stufe 4, `WRITE`, `floor = Grant.CONFIRM`, `subjects` = der Entwurf mit `version`, der `route_version` seines Postfachs und dem Bereich des Postfachs (`None` bei einem persönlichen), `action_of` → `MAIL_SEND` bzw. Besitzprüfung in `prepare`; `outside` mit `sends_words`: `prepare` ruft nach bestandener Freigabe `sending.begin(session, draft_id, version, by=None, route_version=…)` und schreibt `OUTCOME_UNKNOWN`; `call` ist `sending.transmit`; `record` ist `sending.finish`. Ein Entwurf, der nicht `draft` ist: Werkzeugfehler vor jeder Karte.
- `mail/approval_view.for_draft(session, draft_id, version, route_version) -> Shown | Stale` (Postfach, Empfänger, Betreff, Text aus dem Entwurf in genau dieser Version).
- Der Katalog hat danach 33 Werkzeuge (26 nach M10 Task 18, dazu `list_drive_links`, `search_drive`, `read_drive_file`, `search_mail`, `read_mail`, `draft_mail`, `send_mail`); baut M10 Task 19 vorher weitere, zählt der dann aktuelle Stand plus diese sieben. `send_mail` ist das erste eingebaute Werkzeug auf Stufe 4.

**Tests zuerst** (`test_agent_mail_writing.py`):
- `test_an_agents_draft_goes_out_only_after_release` (**Abnahme b, zweiter Teil**: `draft_mail` sendet nichts; `send_mail` wartet; nach der Freigabe genau ein Versand; nach Ablehnung keiner).
- `test_send_mail_always_waits_for_a_release` (auch mit `allow` am Agenten, auch auf Stufe 4, auch im Lauf einer Automation: dort gibt die Eigentümerin frei).
- `test_a_release_for_a_changed_draft_is_refused` (Entwurf nach der Freigabe geändert: Version höher, kein Versand, `stale`).
- `test_the_person_asked_sees_exactly_the_bound_version_and_the_card_only_the_tools_name`.
- `test_a_draft_that_is_not_open_is_a_tool_error_before_any_card`.
- `test_releasing_a_personal_mailboxs_send_needs_its_owner`; `test_releasing_a_team_send_needs_mail_send_there`.
- `test_an_agent_below_level_four_is_not_offered_send_mail`.
- `test_a_lost_worker_never_sends_twice` (Wiedergabe: Ausgang unbekannt, Entwurf `sending`).
- `test_the_run_sends_at_most_its_cap`; `test_the_mailboxs_limits_hold_for_runs`; `test_a_run_drafts_at_most_ten`.
- `test_a_run_drafts_only_within_its_write_scope`; `test_what_a_run_read_elsewhere_is_not_drafted_into_a_team_mailbox` (Leck-Regel).
- `test_a_marked_run_drafts_only_into_the_askers_own_mailbox`.
- `test_a_reply_to_a_ticket_from_mail_carries_its_message_id_without_reading_the_mailbox`.
- `test_a_run_replies_to_a_ticket_from_mail_without_being_given_a_mailbox` (**PR-1**: nur `reply_to_ticket`; der Entwurf liegt im Postfach des `mail_ref`; das Ergebnis nennt weder Postfach noch Adresse).
- `test_a_reply_names_another_mailbox_or_a_ticket_without_origin_is_a_tool_error`.
- `test_draft_mail_without_a_mailbox_lists_what_she_may_send_from_by_id_and_label_only`; `test_an_id_from_sendable_reads_nothing` (`search_mail`/`read_mail` mit der ID eines Team-Postfachs aus `sendable()`: wie unbekannt; J6 unverändert).
- `test_a_release_is_stale_after_the_mailboxs_server_or_secret_changed`.
- `test_a_run_that_read_a_restricted_space_drafts_and_sends_nothing`.
- `test_send_mail_is_never_offered_over_mcp`.

**Abnahme:** Gates, vitest für die Anzeige. **Hier:** alles.
**Commit:** `agents: draft mail and send it after release`.

### Task 20: Nachweise für `/mcp`, Suche, Aktivität, Benachrichtigungen (M11c)

**Ziel:** Entscheidungen 24 und 25 als Tests über alle Ausgänge, die M11 nicht selbst gebaut hat.

**Dateien:** neu `tests/test_private_path_m11_mcp.py`, `test_private_path_m11_search.py`, `test_private_path_m11_notifications.py`; geändert nur, wo ein Test etwas findet; `docs/MCP.md` (ein Absatz).

**Tests:**
- `test_mcp_offers_no_drive_or_mail_tool[<modus>]` (jede Token-Art und jeder Modus, auch externe Agenten).
- `test_read_ticket_and_read_page_name_no_drive_link_and_no_mail_ref` (Agent und `/mcp`).
- `test_the_search_finds_no_mail_and_no_drive_title` (nur Übernommenes, mit den Rechten des Ziels).
- `test_no_notification_carries_mail_or_file_content[<grund>]`; `test_no_live_event_carries_more_than_ids`.
- `test_every_new_route_is_in_the_route_table_and_counted_or_exempt`.

**Abnahme:** Gates. **Hier:** alles.
**Commit:** `mcp: prove that drive and mail stay inside`.

### Task 21: Betrieb (M11c)

**Ziel:** Metriken, Alarme, Einstellungen, Aufbewahrung, Dokumentation.

**Inhalt:** Metriken (nur IDs, Zahlen, Codes): die aus Tasks 12, 13 und 15b, dazu `herd_drive_calls_total{op,outcome}`, `herd_drive_accounts{state}`, `herd_mail_gate_waiting`. Alarme: `HerdMailPollLagging` (Rückstand über 30 Minuten), `HerdMailboxesFailing`, `HerdMailSendUnknown` (ein `unknown` in 24 h), `HerdMailIntakeSkipping`, `HerdDriveAccountsFailing`. Einstellungen aus Entscheidung 26 in beiden Compose-Dateien und im Chart (`mail.*`, `drive.*`; Schema; Chart-Regel; Ausgangsregel für die Mail-Ports). `docs/DRIVE.md` und `docs/MAIL.md` (neu: Bedienung, Rechte, was gespeichert wird und was nicht; Google-Apps einrichten mit J1, **drei Rückruf-Adressen** für Kalender, Drive und Mail; IMAP-Hosts, Sicherung und TLS; Grenzen; **der Eingang macht Team-Post für alle Leser des Bereichs lesbar**; **mit eingeschaltetem Eingang sind Läufe, die Tickets des Bereichs lesen, „von außen“ markiert, ihre direkten Schreibzugriffe warten auf Freigabe** (Entscheidung 20); die Adresse eines Postfachs ist fest; Agenten lesen nur das eigene Postfach; Microsoft-Postfächer gehen nicht; Fehlercodes; Metriken und Alarme), `docs/AGENTEN.md` (Werkzeuge, Marke „von außen“, Stufe 4: `send_mail` braucht einen Agenten der Organisation auf Stufe 4, persönliche Agenten enden bei Stufe 2 und bekommen es nie angeboten), `docs/SICHERHEIT.md` (Zeilen zu Ausgang, HTML, Anhängen, Geheimnissen), `docs/SICHERUNG.md` (was eine Sicherung enthält: Verbindungen, Verweise, Entwürfe, Übernommenes), `docs/RELEASE-NEXT.md`, README. `core/retention.py`: jede neue Tabelle hat ihre Regel.

**Tests zuerst:** `test_m11_metrics.py` (jede Metrik wird an ihrer Stelle gezählt, kein Inhalt im Label), `check_alert_metrics.py` grün, `tests/test_chart_values.py`/`check_values.py` (jede Einstellung in Compose und Chart), `test_retention.py`, `test_security_doc.py`.

**Abnahme:** **Hier:** Python-Tests, `check_values.py`, `bash -n`. **Nur CI:** `helm lint`, `kubeconform`, `promtool`, Compose-Smoke (erweitert: ein Drive-Verweis gegen den Stub zeigt ohne Verbindung nur den Titel; eine Mail im IMAP-Stub wird im Worker zum Ticket).
**Commits:** `mail: count provider calls, sends and intake`, `deploy: add mail and drive settings and alerts`, `docs: describe Google Drive and e-mail`.

### Task 22: Browsertests, Demo-Daten, Demo (M11c)

**Ziel:** Beide Abnahmesätze im echten System.

**Dateien:** neu `e2e/tests/{drive.spec.mjs,mail.spec.mjs,mail-agent.spec.mjs,drive-helpers.mjs,mail-helpers.mjs}`, `e2e/global-setup.mjs` (Drive-, Gmail-, IMAP- und SMTP-Stub auf eigenen Ports mit ausdrücklicher Sicherung; `HERD_MAIL_ALLOWED_HOSTS=localhost`), `backend/scripts/{demo_drive,demo_mail}.py` (nur mit `--drive-stub`/`--mail-stub`), `docs/demo/m11.md`.

**Tests:** `drive.spec`: Eine Person verbindet Drive, hängt eine Datei an ein Ticket; eine zweite ohne Verbindung sieht nur den Titel und „Bei Google öffnen“, eine dritte mit Bereichsrecht (Verweis über die Bereichsverbindung) die Einzelheiten; ein Google-Doc wird zur Seite; ein Agent in einem `none`-Bereich nennt die Datei auf Nachfrage nicht. `mail.spec`: Team-Postfach verbinden, Eingang einschalten (der Dialog sagt, wer liest), der Stub erhält eine Mail, im Board erscheint das Ticket; eine HTML-Mail mit Skript zeigt nur Text; antworten und senden, der SMTP-Stub hat genau eine Mail. `mail-agent.spec`: **mit einem Agenten der Organisation auf Stufe 4** (persönliche Agenten enden bei Stufe 2), allein mit ihm: „entwirf eine Antwort“, der Entwurf steht da und nichts ging hinaus; „sende ihn“, die Freigabe zeigt Empfänger und Text; nach der Freigabe hat der Stub genau eine Mail.

**Abnahme:** `npx playwright test` grün, Demo protokolliert (mit dem Vermerk zu J1). **Hier:** alles.
**Commits:** `e2e: cover drive links, the mail view and the agent's draft`, `demo: seed drive links and a team mailbox`.

### Task 23: Messung für den Steckbrief (M11c)

**Ziel:** Gemessene Zahlen statt Annahmen für Entscheidung 2 („jede Ansicht kostet einen Anbieteraufruf“).

**Inhalt:** `backend/scripts/measure_mail.py` gegen die Stubs mit eingestellter Verzögerung, als Prozess. Ziele **vorab** im Skript: Posteingang (50 Einträge) und eine Mail lesen bei 20 Personen zugleich (p95 ≤ Verzögerung des Stubs + 300 ms); **Speicher der API:** bei 8 Aufrufen zugleich, darunter Downloads von 25-MiB-Anhängen, wächst der RSS um höchstens 150 MiB; Lesen von 2 MiB im Kindprozess (Zeit, Speicher); der Eingang mit **100 Postfächern** und je 5 neuen Mails (Rückstand bleibt unter zwei Intervallen); 8 hängende Server neben 50 gewöhnlichen Anfragen (die gewöhnlichen bleiben unter ihrem Ziel). Verfehlt, steht es mit Vorschlag im Steckbrief (erste Abhilfe: Kopfzeilen-Cache je Sitzung, ohne Körper).

**Tests zuerst:** `test_measure_mail_report.py` (Auswertung einer festen Messreihe).

**Abnahme:** Messung mit Urteil in `docs/STECKBRIEF.md`. **Hier:** alles. Danach **Modul-Review M11c** über Tasks 17 bis 23 mit Fix-Welle.
**Commit:** `deploy: measure the mail view and intake`.

### Task 24: Abschluss M11

Nach dem Modul-Review M11c. Spezifikation nachführen (2: „Kein Ersatz für E-Mail“ bleibt, Verweis auf die Anbindung; 5.3 Rechtekatalog; 5.4 und 5.5: persönliche Zugänge als Ausnahme von E4 nach J3, Eigenes der Person auch im Lauf ihrer Automation; 8.2: Stufe 4 enthält jetzt `send_mail`; 8.3: Marke „von außen“ und die Regel für hinausgeschickte Worte; 8.6 Werkzeuge; 10: System als Meldende, Nachrichtenart `mail`; 11: Zwecke, Besitzwert `space`, Passwort-Zugang, Dateien: Übernahme ohne Docling; 14: Zeile M11 mit Belegen und Abweichungen, darunter „Agenten lesen kein Team-Postfach“ und „keine Microsoft-Postfächer“, Zeile M5 mit dem Register für Task 11), `CLAUDE.md` (Stand, Stack, Konventionen: Importgrenzen, „kein Mailinhalt in Logs“, die eine Stelle für Zugänge, `OutsideTool`, Sperrreihenfolge), `docs/RELEASE-NEXT.md`, Steckbrief, Demo `docs/demo/m11.md` vollständig.

## Reihenfolge und Parallelität

Höchstens drei Implementierer zugleich. **Gemeinsame Dateien** ändert je Welle nur ein Task; die anderen nennen ihre Zeilen im Bericht:

- Kern: `core/permissions.py`, `core/access.py`, `core/retention.py`, `models_registry.py`, `core/config_mail.py`, `core/config_drive.py`.
- Zugänge: `connectors/*`, `oauth/*` (nur Task 1).
- Worker: `worker/main.py`, `worker/handlers.py` (Tasks 4 und 15b).
- Nachrichten: `messaging/notification_models.py`, `messaging/activity*.py` (Tasks 3 und 15a, in dieser Reihenfolge integriert), `messaging/live_events.py` (Task 4), `messaging/{models,mentions}.py` (Tasks 14 und 15a nacheinander).
- Mail selbst: `mail/provider.py`, `wire/imap_provider.py` (9a → 9b → 9c), `mail/{models,mailboxes,schemas}.py` (11 → 12 → 15b → 18).
- Agenten: `agents/toolbox/{base,catalog_reading,catalog_acting,policy}.py`, `agents/{actor,step_checks,step_host}.py` (Tasks 17, 18, 19 nacheinander).
- Erzeugte Dateien `frontend/openapi.json`, `src/lib/api-types.ts`: der Integrierende erzeugt sie nach jedem Zusammenführen neu. Migrationen hängen beim Integrieren am aktuellen Head; die mit `contract_of` (Tasks 1, 3, 15a) in dieser Reihenfolge.
- Sonst: Compose, Chart, `locales/*`, `app/router/routes.tsx`, `tests/route_table.py`, `CLAUDE.md`.

**M11a:** Welle 1: Task 1. Welle 2: Task 2 und Task 8 parallel (Task 8 ist rein, gehört zu M11b, hängt an nichts und liefert `core/html_text.py`, das Task 6 braucht). Welle 3: Task 3 (nach 1, 2). Welle 4: Task 4 (nach 3). Welle 5: Task 5 und Task 6 (beide nach 4; Task 6 auch nach 8; Task 5 zuerst integriert, wegen `drive/links.py`). Welle 6: Task 7. Dann Modul-Review M11a.

**M11b** (Tasks 8, 9a, 9b, 9c dürfen während M11a laufen; sie berühren nur `mail/` und `core/egress_tcp.py`): Task 9a (nach 8). Task 9b und Task 9c (beide nach 9a; 9b zuerst integriert). Task 10 (nach 2, 9b, 9c) und Task 11 (nach 1, 9a) parallel. Task 12 (nach 9b, 10, 11). Task 13 (nach 9c, 12) und Task 14 (nach 12) parallel; Task 13 zuerst integriert (Task 14 ergänzt `mail_draft.mail_ref_id`). Task 15a (nach 3 und 14; berührt `tickets` und `messaging`). Task 15b (nach 13, 14, 15a). Task 16 (nach 13, 14, 15b). Dann Modul-Review M11b.

**M11c:** Task 17 kann nach Task 6 beginnen (parallel zu M11b). **Task 18 nach 12, 14, 15a und 17.** Task 19 nach 13, 14 und 18. Task 20 nach 19. Task 21 nach 16 und 19; Task 22 nach 7, 16 und 19; Task 23 nach 15b, parallel zu 21 und 22. Dann Modul-Review M11c, zum Schluss Task 24.

**Minimum je Abnahmesatz:** (a) Tasks 1 bis 4 und 17. (b) Tasks 1, 8, 9a bis 9c, 11 bis 15b und 17 (für `outside_step.py`), 18, 19 (mit IMAP allein; Gmail, Task 10, ist für die Abnahme nicht nötig, für Jans Ziel schon).

## Abdeckung der Spezifikation (Selbstprüfung)

| Zeile M11 | Wo |
|---|---|
| Verbindung je Person oder je Bereich, OAuth über die Konnektoren aus M8 | Entscheidungen 3, 6; Tasks 1, 3, 11 |
| Dateien und Ordner an Seiten, Tickets, Bereiche (Verweis, keine Kopie) | Entscheidungen 2, 7; Task 4 |
| als Seite übernehmen (Umwandlung aus M5) | Entscheidung 10; Task 6; J4 |
| Suche über verbundene Ordner | Entscheidung 9; Task 5 |
| Agenten lesen nur über die Verbindung, im Rahmen der Rechte der auslösenden Person; Richtlinie und KI-Sperre | Entscheidungen 7, 21, 22; Task 17 |
| Anbindung als Client (IMAP/SMTP, Gmail), kein Server, kein Mailprogramm | Entscheidungen 2, 11, 27; Tasks 9a bis 9c, 10 |
| schlichte Ansicht (lesen, antworten) ohne Ordner, Regeln, Signaturen | Entscheidungen 11, 12, 15; Tasks 12, 13, 16 |
| Postfach je Person oder Team-Postfach je Bereich | Entscheidung 3; Task 11 |
| Mails in Tickets und Threads übernehmen | Entscheidungen 16 bis 18; Tasks 14, 15a, 15b |
| `search_mail`, `read_mail` (Stufe 1, eigenes Postfach der auslösenden Person) | Entscheidung 19 (J6, J7); Task 18 |
| `draft_mail`, `send_mail` (Stufe 4, immer Freigabe) | Entscheidung 19; Task 19 |
| Mailinhalte als nicht vertrauenswürdige Daten | Entscheidungen 12, 13, 20; Tasks 8, 18 |
| Abnahme (a) | Task 4 `test_without_drive_access_a_link_shows_only_its_title`; Task 17 `test_in_a_none_space_an_agent_sees_no_link_and_no_title`; Task 22 |
| Abnahme (b) | Task 15b `test_every_mail_becomes_exactly_one_ticket`; Task 19 `test_an_agents_draft_goes_out_only_after_release`; Task 22 |

Was der Auftrag sonst verlangt: Datenmodell und Migrationen (Tasks 1, 3, 4, 5, 11, 12, 13, 14, 15a, 15b, 18; alle erweiternd, ersetzte Prüfbedingungen mit `contract_of`); Sicht je Ausgang (Entscheidungen 7, 24, 25; Task 20); Geheimnisse (Entscheidung 6, I10); feindliche Eingaben (Entscheidungen 11 bis 14; Review Focus 2 und 3); Grenzen, Aufbewahrung, Metriken, Alarme, Compose, Chart, Doku, Demo, e2e (Entscheidungen 15, 26; Tasks 21 bis 23); die Abhängigkeit von M5 (Entscheidung 10, J4).
