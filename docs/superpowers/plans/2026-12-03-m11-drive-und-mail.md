# M11 Google Drive und E-Mail — Umsetzungsplan

> **Für ausführende Agenten:** Arbeite nach den Superpowers-Skills (subagent-driven-development bzw. executing-plans, TDD, verification-before-completion). Jede Aufgabe: fehlschlagender Test zuerst → kleinste Umsetzung → Tests grün → ruff/mypy sauber → Doku, wenn sich Verhalten ändert → Commit. `CLAUDE.md` gilt ohne Ausnahme. Jede Aufgabe läuft in einem eigenen Worktree mit eigener Testdatenbank (`createdb herd_m11_<task>`, `HERD_TEST_DATABASE_URL`).

**Ziel:** (1) Google Drive als Datenablage: Verbindung je Person oder je Bereich, Dateien und Ordner als **Verweise** an Seiten, Tickets und Bereichen, Übernahme einer Datei als Seite, Suche über verbundene Ordner. (2) E-Mail für die agentische Arbeit: bestehende Postfächer als Client anbinden (Gmail-API, IMAP/SMTP), je Person oder als Team-Postfach eines Bereichs, mit einer schlichten Ansicht (lesen, antworten), Übernahme von Mails in Tickets und Threads und den Werkzeugen `search_mail`, `read_mail`, `draft_mail`, `send_mail`. Kein Mailserver, kein Mailprogramm.

**Abnahme (Spezifikation 14, Zeile M11):** (a) Eine Drive-Datei an einem Ticket ist für Personen ohne Drive-Zugriff nur als Titel sichtbar und für Agenten in `none`-Bereichen gar nicht; (b) eine eingehende Mail wird zu einem Ticket, und der Entwurf eines Agenten geht erst nach Freigabe hinaus. Belegt durch Backend-Tests (Tasks 4, 14, 15, 17, 19) und Browsertests gegen Stubs (Task 22). Gegen echtes Google ist beides erst belegt, wenn ein OAuth-Client vorliegt (Frage J1); bis dahin steht das in Demo-Protokoll und Release-Notiz.

**Architektur:** Zwei neue Module, `modules/drive` und `modules/mail`, die nichts spiegeln: Inhalte bleiben beim Anbieter und werden auf Anfrage geholt; im System liegen nur Verbindungen, Verweise, Entwürfe und das, was eine Person bewusst übernimmt (Ticket, Nachricht, Seite). Zugänge sind Konnektoren aus M8 mit den neuen Zwecken `drive` und `mail`; Google spricht ein eigener kleiner REST-Client über `core/egress.py`, IMAP und SMTP die Standardbibliothek über einen neuen geschützten TCP-Ausgang. Der einzige Hintergrundteil ist eine Abruf-Schleife im Worker für Team-Postfächer mit eingeschaltetem Eingang (`lease_repository.claim`, `RoundLoop`).

**Tech Stack:** wie M10. **Keine neue Laufzeit-Abhängigkeit.** IMAP/SMTP: `imaplib`, `smtplib` (nur in `modules/mail/wire/`), MIME: `email` (nur in `modules/mail/mime/`), HTML nach Text/Markdown: `html.parser` (nur in `core/html_text.py`); Importgrenzen prüft `backend/tests/test_mail_imports.py`. `aioimaplib` scheidet aus (GPL-3.0), ein Google-SDK auch (wie bei S3 und Kalender: eigener Client).

**Spezifikation:** `docs/superpowers/specs/2026-11-12-to-herd-cats-ai-design.md`, Zeile M11 in Abschnitt 14 [Jan, 13.11.2026, mit dem Umfang von 23:10], dazu 2 („Kein Ersatz für E-Mail“), 5.3 bis 5.6, 7.3, 8.2, 8.3 (nicht vertrauenswürdige Daten), 8.6, 10, 11 (Dateien, Konnektoren, `/mcp`).

**Voraussetzung:** M10 ist abgeschlossen (Task 24). Dieser Plan ist gegen `4bdcd53` und den Zweig `m10-task13b` geschrieben (Abgleich-Kern: `worker/round_loop.RoundLoop`, `calendars/lease_repository.claim`, die Zustände `active/failing/needs_reconnect/paused`, die Fehlerklassen `NotAuthorized/Throttled/Unavailable`). **Jede Aufgabe gleicht zuerst die hier genannten Namen mit dem dann aktuellen Stand ab** und nennt Abweichungen im Bericht; der Sinn gilt, nicht der Buchstabe.

---

## Was schon da ist (Abgleich)

- **Konnektoren mit Zweck** (`connectors/purposes.py`, M10 Task 13a): `Purpose` (`mcp`, `calendar`), `Rule(use, manage, return_to, extra_authorization, extra_keys)`, `create_personal`, `require_right`; die M8-Dienste sehen nur `mcp`. `credentials.headers_for(connector, purpose)` und `oauth/tokens.renew`/`bearer_headers` verweigern einen fremden Zweck (`WrongPurpose`). OAuth mit PKCE, Rückruf je App, Erneuerung unter Zeilensperre, Trennen bei neuem Ursprung (`connectors/moving.py`). Geheimnisse `enc:` (`core/secrets.py`), Rotation in `ai/secret_rotation.py` über `connector.secret_ref` und `refresh_token_ref`.
- **Was fehlt dort:** ein Zugang, der einem **Bereich** gehört (heute: `shared` = Organisation, `personal` = Person), und eine Zugangsart für **Benutzername und Passwort** (heute: `bearer`, `header`, `oauth`).
- **Ausgang:** `core/egress.py` schützt nur HTTP. Seine Prüfung `checked_addresses(rules, network, host, port, …)` ist aber vom Protokoll unabhängig und wird für IMAP/SMTP wiederverwendet. Freigabelisten privater Hosts: `core/egress_allowance.parse_allowance(raw, setting)`.
- **Schleifen:** `lease_repository.claim` (generisch), `RoundLoop` (`m10-task13b`), das Muster aus `worker/calendar_fetch.py`: kurze Transaktion zum Kopieren, Netz ohne Transaktion, Schreiben nur für Lease und Version des Beginns, Rückzug mit Verdopplung, beim fünften Fehler anhalten und die Moderierenden benachrichtigen.
- **Lesen fremder Eingaben:** Kindprozess unter `RLIMIT_CPU`/`RLIMIT_AS` (`calendars/ical_bounded.py`, `ical_child.py`), gezählte Arbeit, `import_gate` (begrenzte Gleichzeitigkeit, 429). Virenprüfung `core/virus_scan.scan` (nie bei offener Transaktion), Schreibgrenzen `auth/write_limits.COUNTED`/`UPLOAD`, `core/ratelimit.RateLimiter` (Fenster bis 10 Minuten), `core/failure_limit.FailureLimiter`, Downloads `core/downloads.content_disposition`.
- **Agenten:** Katalog (`toolbox/catalog_reading.py`, `catalog_acting.py`, `ToolSpec` mit `level`, `effect`, `floor`, `subjects`, `action`), Freigaben mit Fingerabdruck (`approvals/gate.py`), `Reads` (`spaces`, `own_spaces`, `personal`, `drafts`), persönliche Marke (`personal_mark.py`), `policy.watched(grant, spec, event_rule=)` (in Läufen von Ereignisregeln wird ein nach außen wirkendes `allow` zu `confirm`), `CallContext.alone_with()`. Stufe 4 trägt heute nur externe MCP-Werkzeuge; ihr Aufruf läuft in zwei Transaktionen um das Senden (`agents/external_step.py`, Journaleintrag `OUTCOME_UNKNOWN` vor dem Senden, nie ein zweites Mal). Werkzeuge laufen sonst **in** der Transaktion des Schritts; ein Netzaufruf dort ist verboten.
- **Tickets und Nachrichten:** Verknüpfungen Ticket↔Seite (`tickets/links.py`, Muster für Verweise: beide Enden in SQL gefiltert), Ticket-Thread (`thread_ticket`) mit Systemmeldungen (`author_type = 'system'`), `Principal.system()` als Schreibende (M10 Task 8b), `tickets/agent_hooks.py` als Muster für Haken ohne Importe zwischen Modulen.
- **Seiten:** Anhänge mit KI-Sperre (`attachment.no_ai`, `wiki/ai_lock.py`), `ai/policy_filters.py` entscheidet in SQL, was KI lesen darf. **Nicht da:** Umwandlung von Dateien (M5 Task 11, Docling), Embeddings und Hybridsuche (M5 Tasks 8 bis 10; sie warten auf F4).
- **`/mcp`:** `mcp_tools/exposed.READ_TOOLS`/`WRITE_TOOLS`; gespiegelte Kalender eines Anbieters kommen dort bewusst nicht (M10 Entscheidung 21).
- **Benachrichtigungen:** Gründe und Ziele in `messaging/notification_models.py` (Prüfbedingungen `reason`, `target`; M10 hat sie mit `contract_of` nur erweitert), Sicht in `messaging/activity_sight.py`, Muster `calendar_paused` mit eigener Zielspalte.

## Entscheidungen dieses Plans

Ohne Rückfrage entschieden; jede mit Grund. Was Jans Ziel ändern würde, steht zusätzlich unter „Fragen an Jan“; gebaut wird nach der Empfehlung dort.

1. **Drei Teile.** **M11a** Grundlage und Drive (Tasks 1 bis 7), **M11b** E-Mail (Tasks 8 bis 16), **M11c** Agenten, Betrieb, Abschluss (Tasks 17 bis 24). M11a und M11b haben je ein Modul-Review mit Fix-Welle; M11a ist ohne M11b nutzbar und umgekehrt. *Grund:* Drive und Mail teilen nur Task 1; getrennte Reviews halten die Angriffsfläche Mail (fremde Eingaben, Senden) für sich.
2. **Nichts wird gespiegelt.** Weder Postfächer noch Drive-Inhalte liegen im System. Gespeichert werden: Verbindungen (`drive_account`, `mailbox`), Verweise (`drive_link`, `mail_ref`), Entwürfe (`mail_draft`) und was jemand bewusst übernimmt. Listen, Lesen und Suchen gehen bei jeder Anfrage zum Anbieter. *Grund:* Jans Vorgabe „Verweis, keine Kopie“ und „nur Anbindung als Client“; ein Spiegel brächte riesige Postfächer, Aufbewahrungsfragen, private Post in Backups und die Frage, was Admins sehen (E4), ins System. *Preis:* jede Ansicht kostet einen Anbieteraufruf (gemessen in Task 23), und ohne Anbieter gibt es keine Ansicht.
3. **Wem eine Verbindung gehört.** Genau einer von zwei Fällen, in beiden Tabellen als `owner_id` XOR `space_id`:
    - **persönlich:** gehört der Person. Niemand sonst nutzt sie, auch kein Admin und nicht auf dem benannten Weg: Es gibt keinen Codepfad, der mit einem fremden persönlichen Zugang liest (Test je Route). Das ist enger als E4 und möglich, weil nichts gespeichert ist (Frage J3).
    - **Bereich:** gehört einem Team- oder offenen Bereich (nie einem persönlichen). Wer sie nutzen darf, sagen Bereichsrechte (Entscheidung 4). Verbinden und Trennen: `drive.moderate` bzw. `mail.moderate`.
    - Eine deaktivierte Person oder ein ausgeschalteter Schalter (Entscheidung 5) hält ihre Verbindungen an (`paused`); ein gelöschter Bereich, eine gelöschte Person nimmt sie mit (Fremdschlüssel, Zugang wird widerrufen wie in M8).
4. **Rechte** (alle in `core/permissions.py`; das Frontend liest sie nur aus `/auth/me` und `my_role`):
    - Systemweit, abgeleitet (wie `calendar.sync`): `drive.connect`, `mail.connect` für aktive Nicht-Gäste, solange der jeweilige Schalter an ist. Systemweit für Admins: `drive.manage`, `mail.manage` (Schalter, Google-Apps).
    - Je Bereich: `drive.read` (Leser: Einzelheiten und Inhalt über die Verbindung **des Bereichs**), `drive.moderate` (Moderator: Verbindung des Bereichs, Verweise am Bereich, KI-Sperre eines Verweises); `mail.read` (Autor: Team-Postfach lesen, übernehmen), `mail.send` (Autor: Entwürfe und Senden), `mail.moderate` (Moderator: Team-Postfach verbinden, Eingang schalten). `drive.read` und `mail.read` stehen in `READ_ACTIONS`, `mail.send` in `WRITE_ACTIONS`. *Grund für Autor statt Leser bei Mail:* Ein Team-Postfach enthält Post von außen mit Personendaten; „Leser“ haben in offenen Bereichen alle.
    - Einen Verweis **anhängen oder lösen** darf, wer das Ziel bearbeiten darf (`page.edit`, `ticket.edit`; am Bereich `drive.moderate`) **und** die Datei über eine eigene Verbindung öffnen kann (Entscheidung 7).
5. **Schalter.** Tabelle `integration_setting` (eine Zeile je Organisation: `drive_enabled`, `mail_enabled`, beide **aus**, `version`), `PUT /api/admin/integration-settings` (`drive.manage` bzw. `mail.manage` je Schalter, ein ausgelassener Schalter bleibt, auditiert). Aus heißt: keine neue Verbindung, bestehende ruhen (`paused`), Verweise zeigen weiter ihren Titel. *Grund:* Wie bei Abgleich und Feeds entscheidet die Organisation, ob Post und Dateien Dritter ins System reichen; Standard aus, damit ein Update nichts öffnet.
6. **Zugänge über M8, erweitert in Task 1.** Neue Zwecke `drive` und `mail`. Neu: (a) `connector.space_id` (nur für diese Zwecke, `scope = 'shared'`): ein Zugang eines Bereichs; (b) `AuthKind.PASSWORD` (nur Zweck `mail`): das Passwort eines IMAP/SMTP-Kontos, `enc:` in `secret_ref`, Klartext nur in `credentials.password_for(connector, purpose)`; `headers_for` verweigert diese Art. Benutzername, Hosts und Ports stehen an `mailbox`, nicht am Konnektor. Google-Apps je Zweck (`oauth_client.purpose`: der Admin trägt Client-ID und Geheimnis je Zweck ein; die Vorlage füllt Adressen und Umfänge). OAuth-Erneuerungstoken und IMAP-Passwörter liegen **nur** `enc:` vor; ohne `HERD_SECRET_KEY` antwortet jedes Verbinden 422 `secrets.key_missing`. Ein Geheimnis geht nur an den Ursprung, für den es hinterlegt wurde: neue Hosts oder Ports eines Postfachs verlangen das Passwort neu. *Grund:* eine Stelle für Geheimnisse, Rotation und Widerruf; keine zweite Tabelle mit Geheimnissen.
7. **Drive: Verweis und Sicht.** `drive_link` hängt eine Datei oder einen Ordner (Drive-ID) an genau ein Ziel: Seite, Ticket oder Bereich; `space_id` ist immer der Bereich des Ziels.
    - **Titel für alle, die das Ziel lesen:** `title` (beim Anhängen gelesen, höchstens 255 Zeichen), Art (`file`/`folder`), MIME-Typ und der Link zu Google. Mehr steht nicht in der Zeile; mehr bekommt ohne Zugriff niemand, auch keine Größe, kein Datum, kein Besitzer, kein Vorschaubild.
    - **„Drive-Zugriff“ entscheidet Google**, je Anfrage: Einzelheiten, Ordnerinhalt, Text und Übernahme gibt es, wenn eine Verbindung der **Betrachtenden** die Datei bei Google öffnen kann: erst die Verbindung des Bereichs des Verweises (mit `drive.read`), dann ihre persönliche. Sonst `access: false`, derselbe Antwortkörper wie bei einer nicht mehr vorhandenen Datei, kein Hinweis, wem sie gehört.
    - **Über die Verbindung eines Bereichs erreicht man nur Verwiesenes:** die verwiesene Datei selbst oder etwas unterhalb eines verwiesenen Ordners (jeder Schritt abwärts wird an `parents` geprüft), nie eine beliebige ID des verbundenen Kontos. Frei blättern im ganzen Konto darf nur, wer die Verbindung verwaltet (Person selbst; beim Bereich `drive.moderate`), zum Auswählen. Dateien der Bereichsverbindung lassen sich nur an Ziele **dieses** Bereichs hängen.
    - **KI-Sperre je Verweis** (`no_ai`, `drive.moderate` im Bereich des Ziels, oder beim Anhängen gesetzt). Gesperrt gewinnt: Ist dieselbe Datei irgendwo in der Organisation gesperrt verwiesen, liest kein Agent sie über irgendeinen Verweis; ein Verweis an einer gesperrten Seite gilt als gesperrt.
    - Der Titel ist ein Schnappschuss; er wird aufgefrischt, wenn jemand mit Zugriff die Einzelheiten öffnet. Höchstens 50 Verweise je Ziel, 200 je Bereichsebene.
    - *Grund:* So ist der Abnahmesatz wörtlich erfüllt, ohne dass das System Googles Freigaben nachbaut oder speichert; „nur als Titel“ ist eine bewusste Angabe der anhängenden Person.
8. **Drive: Umfang bei Google.** Ein Umfang, `https://www.googleapis.com/auth/drive.readonly`: Das System liest und schreibt nie nach Drive. `drive.file` scheidet aus (verlangt Googles Auswahl-Dialog mit Skripten von Google; die Oberfläche lädt nichts von Dritten). Der Umfang ist bei Google „eingeschränkt“ (Frage J1).
9. **Drive: Suche über verbundene Ordner, live.** `GET /api/drive/search?q=` sucht bei Google (`fullText contains`) in den verwiesenen Dateien und unterhalb der verwiesenen Ordner, die die Person lesen darf, je über die Verbindung aus Entscheidung 7. Unterordner findet ein begrenzter Gang (höchstens 200 Ordner und 5 Ebenen je verwiesenem Ordner), dessen Ergebnis als `drive_link.folder_ids` mit `walked_at` eine Stunde gilt. Die Antwort sagt `truncated`, wenn ein Ordner größer war. Eigene Rubrik „Drive“ auf der Suchseite, nicht in die Rangfolge der internen Suche gemischt. *Grund:* Ein Inhaltsindex wäre eine Kopie und setzt M5 Tasks 9 und 10 voraus, die fehlen.
10. **Drive: als Seite übernehmen, kleinster Weg jetzt, Docling später.** `POST /api/drive/links/{id}/page` legt aus einer Datei einen **Entwurf** einer Seite an (Kopie zum Zeitpunkt; die neue Seite trägt einen Verweis auf die Quelle). Jetzt gehen: Google Docs (Googles Export `text/markdown`), Google Sheets (Export CSV, erstes Blatt, höchstens 500 Zeilen als Tabelle), Google Slides (Export Text), Dateien `text/markdown`, `text/plain` und `text/html` (HTML über `core/html_text.to_markdown`, ohne Skripte, Stile und Bilder). Höchstens `HERD_DRIVE_READ_MAX_BYTES` (5 MiB). **PDF und Office warten auf M5 Task 11:** `drive/takeover.CONVERTERS` ist ein Register `mime → Converter`; M5 Task 11 trägt Docling dort ein, ohne `drive` zu ändern. Bis dahin 422 `drive.conversion_unavailable`, in der Oberfläche als „für diesen Dateityp noch nicht möglich“. Die Abhängigkeit steht in der Zeile M5 der Spezifikation (Task 24) und in Frage J4. *Grund:* Der nützlichste Fall (Google Docs) braucht keine Umwandlung im System; Docling hängt an F4 und einer eigenen Worker-Rolle.
11. **Mail: zwei Anbieter hinter einer Schnittstelle** `MailProvider` (Task 9): `imap` (IMAP zum Lesen, SMTP zum Senden) und `gmail` (Gmail-API mit `gmail.readonly` und `gmail.send`). Kein XOAUTH2 über IMAP (bräuchte Googles vollen Umfang `https://mail.google.com/`). **Der Zustand des Postfachs wird nie geändert:** kein „gelesen“ setzen, kein Verschieben, kein Löschen (IMAP nur `EXAMINE` und `BODY.PEEK`); die einzige Wirkung nach außen ist Senden. Nur der Posteingang (`INBOX`, bei Gmail das Label `INBOX`). *Grund:* Jans „schlichte Ansicht“; gelesen wird in Thunderbird, dort stimmt der Lesestand weiter.
12. **Mail: was eine Mail im System ist.** Eine gelesene Mail ist das Ergebnis einer reinen Funktion über ihre Rohbytes (`mail/mime/reading.read`): Kopfzeilen als Text, **ein** Textkörper, die Liste der Anhänge (Name, Typ, Größe). HTML wird nie ausgeliefert und nie gerendert: Gibt es keinen Textteil, wird der HTML-Teil zu Text (`core/html_text.to_text`: Skripte, Stile, Kopf und Bilder fallen weg, ein Link wird „Text (Adresse)“). Nichts aus einer Mail wird je nachgeladen (keine Bilder, keine Zählpixel). Absender erscheinen immer mit Adresse, nie nur mit Namen. Die Oberfläche zeigt den Text als Text (kein Markdown, kein Autolink auf andere Schemata als `https` und `mailto`).
13. **Mail: Schranken gegen feindliche Eingaben.**
    - **Größe:** Eine Mail wird bis `HERD_MAIL_MAX_BYTES` (25 MiB) geholt (IMAP als Teilabruf `BODY.PEEK[]<0.N>`, Gmail nach `sizeEstimate`); größere zeigen Kopf und Anhangsliste aus `BODYSTRUCTURE`/`payload` und den Code `mail.too_large`. Listen holen nie Körper.
    - **Lesen im Kindprozess** (`mail/mime_bounded.read_bounded`, wie `ical_bounded`): `python -E -s -m`, `RLIMIT_CPU` `HERD_MAIL_PARSE_CPU_SECONDS` (10), `RLIMIT_AS` 1 GiB, Ergebnis als JSON. Strukturgrenzen: Schachtelung ≤ 10, Teile ≤ 200, Anhänge ≤ 100, Kopfzeilen ≤ 1.000 mit je ≤ 10.000 Zeichen, Textkörper ≤ 500.000 Zeichen (Rest gezählt, `truncated`), unbekannte Zeichensätze mit Ersatzzeichen. Archive werden nie entpackt, `message/rfc822` zählt als Anhang. Jeder Fehlschlag ist ein Code (`mail.unreadable`, `mail.too_costly`), nie Text der Mail.
    - **Riesige Postfächer:** Listen blättern in UID-Fenstern abwärts (Start 200, verdoppelt, höchstens 8 Fenster je Anfrage), nie `SEARCH ALL`, nie ein unbegrenzter `FETCH`; eine Seite hat höchstens 50 Einträge. Die Suche gilt für die letzten 365 Tage (`SINCE`), der Suchtext (≤ 200 Zeichen, ohne Steuerzeichen) geht als IMAP-Literal; eine Antwort über 1 MiB ist 422 `mail.search_too_broad`.
    - **Hängende Server:** jeder Befehl höchstens 15 s, ein Aufruf insgesamt 30 s; danach schließt die Ereignisschleife den Socket, der wartende Thread endet. IMAP/SMTP laufen in einem eigenen Pool von 8 Threads (nie im Standard-Pool), je Prozess höchstens 8 Anbieteraufrufe und 2 je Postfach zugleich, sonst 429 `mail.busy` mit `Retry-After: 5` (`mail/gate.py`). Keine Transaktion und keine Verbindung aus dem Pool während eines Aufrufs.
    - **Anhänge:** nur Download (`Content-Disposition: attachment`, `nosniff`), bis `HERD_MAIL_MAX_BYTES`, vorher durch `core/virus_scan` (Fund 422 `attachment.rejected_by_scan`, Prüfung nicht erreichbar 503). Anhänge werden in M11 nicht im System gespeichert und nie an ein Modell gegeben.
14. **Mail: SSRF bei selbst eingetragenen Hosts.** Neuer `core/egress_tcp.open_guarded` (Task 9): löst den Namen beim Verbinden auf, prüft mit `egress.checked_addresses` und verbindet genau mit der geprüften Adresse (kein Rebinding). Erlaubt sind nur die Ports 993 und 143 (IMAP) sowie 465 und 587 (SMTP); private Adressen und andere Ports nur für Hosts aus `HERD_MAIL_ALLOWED_HOSTS`. **TLS ist Pflicht:** 993/465 von Anfang an, 143/587 nur mit `STARTTLS`; bietet der Server es nicht an, endet der Versuch mit `mail.tls_required`, bevor ein Passwort gesendet wird. Zertifikate werden immer gegen den Namen geprüft; eine Option „unsicher“ gibt es nicht. **Fehler sind feste Codes** (`mail.unreachable`, `mail.blocked`, `mail.tls`, `mail.tls_required`, `mail.auth_failed`, `mail.timeout`, `mail.protocol`), nie der Text des Servers: sonst läse man über die Fehlermeldung Banner interner Dienste. Verbindungstests: höchstens 10 je Person in 10 Minuten (kein Portscanner). IMAP und SMTP gehen nicht durch `HERD_AI_EGRESS_PROXY` (ein HTTP-Proxy); Gmail und Drive schon.
15. **Mail: Entwürfe und Senden.** `mail_draft` liegt im System, nicht beim Anbieter: Empfänger (An, Kopie; zusammen ≤ 50), Betreff (≤ 500), Text (nur `text/plain`, ≤ 100.000 Zeichen), bei einer Antwort der Bezug (`In-Reply-To`, `References`, höchstens 20). Absender ist immer die Adresse des Postfachs. Kopfzeilen werden von `mail/mime/writing.compose` gebaut; Zeilenumbrüche in Betreff oder Adressen sind 422, nicht-ASCII vor dem `@` ist 422 `mail.address_unsupported`. Keine ausgehenden Anhänge, kein Bcc, keine Signaturen.
    - **Zustände:** `draft` → `sending` (festgeschrieben, **bevor** gesendet wird) → `sent` oder `failed` (der Anbieter hat sicher abgelehnt). Geht der Prozess dazwischen verloren, bleibt `sending`: Die Oberfläche zeigt „Ausgang unbekannt“, niemand sendet von selbst noch einmal; „Erneut senden“ ist eine ausdrückliche Handlung mit derselben `Message-ID`.
    - **Grenzen:** je Postfach 10 Sendungen in 10 Minuten (`RateLimiter`, `long:mail-send:<mailbox>`) und `HERD_MAIL_SEND_PER_DAY` (200, gezählt aus `mail_draft.sent_at`); 429 `mail.send_limited`.
    - Nach einem Versand über SMTP legt das System eine Kopie in den Ordner mit `\Sent` (RFC 6154), wenn der Server einen nennt; das ist die eine Ausnahme von „Zustand nie ändern“, ihr Scheitern ist nur ein Code am Entwurf. Gmail legt die Kopie selbst ab.
    - Eine Person, die in der Ansicht „Senden“ drückt, gibt damit frei (ihr Entwurf oder der eines Agenten).
16. **Mail: übernehmen in Tickets und Threads.** „Als Ticket“ (Bereich wählen, `ticket.create`) legt ein Ticket an: Titel = Betreff (gekürzt), Beschreibung = Kopfzeile „Von … am …“ und der Text als Zitat (gekürzt auf die Ticketgrenze). „In Thread“ schreibt den Text als Nachricht der Person in einen Thread, in dem sie schreiben darf. Beides ist eine bewusste Kopie; `mail_ref` hält den Bezug (Postfach, ferne Kennung, SHA-256 der `Message-ID`, Ziel). Wer das Postfach lesen darf, öffnet vom Ticket aus die Originalmail samt Anhängen; alle anderen sehen nur, was übernommen wurde.
17. **Mail: Eingang eines Team-Postfachs** (Schalter `mailbox.intake`, nur Bereichs-Postfächer, Standard aus; Frage J2). Der Worker fragt alle `HERD_MAIL_POLL_MINUTES` (5) nach Neuem **ab dem Einschalten** (kein Nachholen des Bestands) und schreibt als System (`Principal.system()`):
    - eine neue Mail → ein Ticket im Bereich (Art `task`, erster offener Status), wie in Entscheidung 16;
    - eine Antwort auf eine schon übernommene Mail (`In-Reply-To`/`References` trifft `mail_ref.message_id_hash` dieses Postfachs) → eine Nachricht der neuen Art `mail` im Thread dieses Tickets;
    - jede `Message-ID` je Postfach genau einmal (eindeutiger Index; ohne `Message-ID` der Hash der Rohbytes).
    - Höchstens 60 Tickets je Postfach und Stunde; darüber bleibt der Zeiger stehen (nichts geht verloren), `last_code = mail.intake_limited`, die Moderierenden werden einmal benachrichtigt.
    - **Das System antwortet nie von selbst** (keine Eingangsbestätigung): so entsteht keine Mailschleife. Kein Ereignis-Auslöser „neue Mail“ für Automationen in M11; ein so entstandenes Ticket löst wie jedes Ticket die bestehenden Ereignisregeln aus, mit deren Schutz (8.3).
    - Fünf Fehler in Folge halten das Postfach an und benachrichtigen die Moderierenden (Grund `mail_paused`).
18. **Agenten und Drive** (Task 17; Stufe 1, lesend): `list_drive_links` (was an einem Ticket, einer Seite, einem Bereich hängt), `search_drive`, `read_drive_file` (Text, höchstens 200.000 Zeichen an das Modell, gerahmt `<untrusted source="drive">`).
    - Ein Verweis in einem Bereich, den die KI-Richtlinie für den Datenort des Laufs ausschließt (`none` immer), existiert für Agenten nicht: nicht in `list_drive_links`, nicht als Titel, nicht in `read_ticket`/`read_page` (die nennen Drive-Verweise nie), dieselbe Antwort wie für eine unbekannte ID. Ebenso ein gesperrter (`no_ai`).
    - Gelesen wird „über die Verbindung und im Rahmen der Rechte der auslösenden Person“: über die Verbindung des Bereichs, wenn sie dort `drive.read` hat und der Bereich im Lesebereich des Laufs liegt (der Bereich kommt in `Reads.spaces`); sonst über **ihre persönliche** Verbindung, und die nur allein mit ihr (`alone_with()`), mit persönlicher Marke und ihrem persönlichen Bereich in `Reads.own_spaces`.
    - Höchstens `HERD_DRIVE_MAX_READS_PER_RUN` (30) Anbieteraufrufe je Lauf.
19. **Agenten und Mail** (Tasks 18 und 19):
    - `search_mail`, `read_mail` (Stufe 1, lesend), nur in Postfächern mit `mailbox.ai_access` (Standard **aus**, die Besitzerin bzw. `mail.moderate` schaltet es ein). Das **eigene** Postfach der auslösenden Person nur allein mit ihr, mit persönlicher Marke; ein Team-Postfach, wenn sie dort `mail.read` hat und der Bereich im Lesebereich des Laufs liegt (`Reads.spaces`). Die KI-Richtlinie gilt: ein persönliches Postfach zählt wie der persönliche Bereich der Person. Team-Postfächer gehen über den Wortlaut der Spezifikation („im eigenen Postfach“) hinaus; ohne sie flösse Post nicht „in Tickets und die Arbeit von Agenten“.
    - **Marke „von außen“:** Wer Mail gelesen hat, hat Text gelesen, den ein Fremder unaufgefordert schicken kann. `Reads.outside` (journalisiert `read.outside`) gilt ab dem ersten Ergebnis von `search_mail`/`read_mail` und ab `read_ticket` auf ein Ticket mit `mail_ref`: Von da an behandelt `policy.watched` den Lauf wie den einer Ereignisregel (ein nach außen wirkendes oder direkt schreibendes `allow` wird `confirm`, jeder Aufruf eines externen Werkzeugs wartet auf Freigabe). Die Marke vergeht im Lauf nicht.
    - `draft_mail` (Stufe 2, Vorschlag): legt einen `mail_draft` an (neu oder als Antwort), den eine Person in der Ansicht prüft, ändert, sendet oder verwirft. Es sendet nichts.
    - `send_mail(draft_id)` (**Stufe 4**, `floor = CONFIRM`: immer die Freigabe der auslösenden Person, in Automationen der Eigentümerin): Die Freigabekarte zeigt Postfach, Empfänger, Betreff und Text; der Fingerabdruck bindet genau diesen Inhalt, ein seither geänderter Entwurf macht die Freigabe ungültig. Gesendet wird außerhalb der Transaktion, mit `OUTCOME_UNKNOWN` im Journal vorher; ein verlorener Worker sendet nie ein zweites Mal. Höchstens `HERD_MAIL_MAX_SENDS_PER_RUN` (5).
    - Mailinhalte sind gerahmt (`<untrusted source="mail">`); Adressen, Betreff und Text stehen nur in `run_event`, nie in Logs, Outbox, NOTIFY oder Metrik-Labels.
20. **Anbieteraufrufe in Werkzeugen laufen außerhalb der Transaktion.** Neu `agents/outside_step.py` nach dem Muster von `external_step.py` (gemeinsame Teile werden herausgehoben, nicht kopiert): erste Transaktion prüft (Lauf, Erlaubnis, Rechte, Richtlinie, Obergrenzen) und liefert einfache Werte, der Aufruf läuft ohne Transaktion, die zweite schreibt Ergebnis und `Reads`. **Lesende** Aufrufe sind wiederholbar (kein Eintrag vorher; nach einem verlorenen Worker liest der Schritt neu), **sendende** nie (`OUTCOME_UNKNOWN`). `ToolSpec.outside: OutsideTool | None` kennzeichnet solche Werkzeuge.
21. **`/mcp`: nichts aus Drive und Mail.** Kein Drive- oder Mail-Werkzeug in `READ_TOOLS`/`WRITE_TOOLS`; `read_ticket` und `read_page` nennen keine Drive-Verweise und keinen `mail_ref`. *Grund:* Inhalte eines Anbieters gingen an einen dritten Client weiter (wie M10 Entscheidung 21); Jans Liste nennt die Werkzeuge für Agenten, nicht für Tokens. Ein aus einer Mail entstandenes Ticket ist ein gewöhnliches Ticket und bleibt lesbar.
22. **Benachrichtigungen, Aktivität, Suche.** Neue Gründe `mail_paused` (Ziel `mailbox_id`) und `drive_paused` (Ziel `drive_account_id`): an die Besitzerin bzw. die jetzt Moderierenden des Bereichs; die Aktivität zeigt sie nur, solange das gilt, mit dem Namen der Verbindung, nie mit Inhalt. **Keine Benachrichtigung je eingehender Mail** (das wäre ein Mailprogramm). Die interne Suche findet weder Mails noch Drive-Inhalte, nur was übernommen wurde (als Ticket, Nachricht, Seite, mit deren Rechten). Titel von Verweisen sind nicht Teil der internen Suche. Live: `drive.changed` (`space_id`, Ziel-IDs) und `mail.changed` (`mailbox_id`), nur IDs, nur an Lesende.
23. **Einstellungen**, alle mit Standard, keine Pflicht, Präfixe `HERD_MAIL_` und `HERD_DRIVE_` (nie `HERD_AI_`), in `core/config_mail.py` und `core/config_drive.py`: `HERD_MAIL_ALLOWED_HOSTS` (leer), `HERD_MAIL_MAX_BYTES` (25 MiB), `HERD_MAIL_PARSE_CPU_SECONDS` (10), `HERD_MAIL_POLL_MINUTES` (5; 1 bis 1.440; nur Worker), `HERD_MAIL_SEND_PER_DAY` (200), `HERD_MAIL_MAX_READS_PER_RUN` (50), `HERD_MAIL_MAX_SENDS_PER_RUN` (5), `HERD_DRIVE_READ_MAX_BYTES` (5 MiB), `HERD_DRIVE_MAX_READS_PER_RUN` (30). In beiden Compose-Dateien und im Chart (Werte, Schema, Chart-Regel; mit `networkPolicy.enabled` Ausgang auf 993, 143, 465, 587 für API und Worker); nicht im Hostinger-Stack.
24. **Nicht in M11** (je mit Grund):
    - Ordnerverwaltung, Regeln, Signaturen, Lesestand, Löschen, Verschieben, Bcc, ausgehende Anhänge, „Neue Mail“ als Knopf für Personen (Jans Umfang: lesen, antworten; neue Mails entstehen nur als Entwurf eines Agenten).
    - Microsoft 365 und Outlook.com (kein IMAP mit Passwort mehr; bräuchte einen eigenen Anbieter über Graph; Frage J5). Andere Ablagen als Google Drive.
    - Speichern von Mail-Anhängen im System, Anhänge an Tickets (Tickets haben keine Anhänge), Mail-Anhänge für Agenten.
    - Schreiben nach Drive, Hochladen, Freigaben ändern; Vorschaubilder; Benachrichtigung bei Änderung einer Datei (Push braucht eine öffentliche Adresse).
    - Inhaltsindex und Hybridsuche über Drive oder Mail (M5 Tasks 9 und 10 fehlen), Umwandlung von PDF und Office (M5 Task 11).
    - Automatische Antworten, Ereignis-Auslöser „neue Mail“, Eingang für persönliche Postfächer.
    - Drive und Mail über `/mcp`; Einladungen aus dem Kalender per eigener Mail (M10 J3 nannte M11; mit einem verbundenen Postfach wäre es möglich, ist aber ein eigener Sendeweg mit eigener Freigabefrage und bleibt offen).

## Invarianten

- **I1** Kein Inhalt einer Mail oder Drive-Datei (Betreff, Text, Adressen, Dateiname, Ordnername) in Logs, Outbox- und NOTIFY-Nutzlasten, Metrik-Labels oder Audit: nur IDs, Hosts, Codes, Anzahlen.
- **I2** Ein persönlicher Zugang wird nur für Anfragen seiner Besitzerin benutzt; kein Admin-Zweig, kein benannter Weg.
- **I3** Über einen Bereichs-Zugang ist nur Verwiesenes erreichbar (Drive) bzw. nur der Posteingang dieses Postfachs (Mail), und nur mit dem Bereichsrecht zum Zeitpunkt der Anfrage.
- **I4** Wer das Ziel eines Verweises nicht lesen darf, erfährt nichts vom Verweis (404 des Ziels, wie eine unbekannte ID).
- **I5** Kein Netzaufruf bei offener Transaktion oder gehaltener Pool-Verbindung; keiner in `worker/due.py`.
- **I6** Nichts aus einer Mail wird ausgeführt, gerendert oder nachgeladen; HTML verlässt den Kindprozess nur als Text.
- **I7** Eine Mail geht nur hinaus, nachdem eine Person genau diesen Inhalt freigegeben hat (Knopf in der Ansicht oder Freigabekarte), und höchstens einmal je Freigabe.
- **I8** Agenten sehen in Bereichen mit Richtlinie `none` weder Verweise noch Titel noch Postfächer; `no_ai` gilt für jeden Weg zur selben Datei.
- **I9** Fehler eines Anbieters erreichen Menschen und Modelle nur als feste Codes.
- **I10** Geheimnisse nur `enc:`; Klartext nur im Kopf bzw. im Anmeldebefehl der ausgehenden Verbindung, nie in Journal, Fehler, URL oder Antwort.

## Fragen an Jan (nur was seine Ziele ändert)

Gebaut wird nach der Empfehlung; eine andere Antwort ändert die genannten Aufgaben.

- **J1 Google-Zugang.** `drive.readonly` und `gmail.readonly` sind bei Google „eingeschränkte“ Umfänge: Für Konten außerhalb des eigenen Workspace verlangt Google eine Prüfung mit jährlichem Sicherheitsgutachten; im Status „Testing“ verfallen Erneuerungstoken nach 7 Tagen. Innerhalb eines Workspace (App „intern“) gilt beides nicht. **Empfehlung:** Betrieb als interne App im eigenen Workspace; Abnahme gegen Stubs, echte Probe nachgeholt, sobald ein OAuth-Client vorliegt (wie M10 J6); Postfächer bei gmail.com gehen bis dahin über IMAP mit App-Passwort, Drive für solche Konten nicht. Steht so in `docs/DRIVE.md` und `docs/MAIL.md`.
- **J2 Eingang des Team-Postfachs.** Soll jede neue Mail eines Team-Postfachs von selbst ein Ticket werden? **Empfehlung:** ja, als Schalter je Postfach (Standard aus), ohne Eingangsbestätigung und ohne eigenen Auslöser für Agenten; persönliche Post wird nur von Hand übernommen. Bei Nein entfällt Task 15 bis auf das Anhalten; die Abnahme (b) trägt dann die Übernahme von Hand.
- **J3 Admins und persönliche Postfächer.** E4 sagt, Admins sehen alles (mit Audit). Persönliche Postfächer und persönliche Drive-Verbindungen wären die erste Ausnahme: Es liegt nichts im System, und kein Weg liest mit dem Zugang einer anderen Person. **Empfehlung:** so; Admins sehen, dass eine Verbindung besteht (Host, Zustand), nie ihren Inhalt. Team-Postfächer folgen den Bereichsrechten wie alles andere.
- **J4 „Als Seite übernehmen“ ohne Docling.** Jetzt gehen Google Docs, Sheets, Slides, Text, Markdown und HTML; PDF und Office erst mit M5 Task 11, das an der Embedding-Entscheidung F4 und einer eigenen Worker-Rolle hängt. **Empfehlung:** so ausliefern; M5 Task 11 danach einplanen (es braucht F4 nicht, nur Task 9 für das Indexieren, und ließe sich vorziehen).
- **J5 Microsoft-Postfächer.** Microsoft 365 und Outlook.com nehmen kein IMAP-Passwort mehr an; sie blieben in M11 außen vor. **Empfehlung:** hinnehmen; bei Bedarf ein dritter Anbieter über Microsoft Graph als eigener kleiner Plan (die Schnittstelle `MailProvider` trägt ihn).

## Global Constraints

- Alles aus `CLAUDE.md`, besonders: `org_id` und Org-Scope, Schichten, ≤ ~300 Zeilen je Datei, jedes Feld mit getestetem Leser, Paginierung (`limit` ≤ 100, `cursor`), `version`/409, i18n `de`/`en`, Fehlerform, nur erweiternde Migrationen gegenüber `RELEASED` (`9e4b6d2f8a17`), eine je Scheibe, ein Head (wer später integriert, hängt an den dann aktuellen Head). Migrationen, die eine Prüfbedingung weiten (`connector.auth_kind`, `connector`/`oauth_client.purpose`, `notification.reason`/`target`, `message.kind`), tragen `contract_of = 9e4b6d2f8a17` und weiten nur.
- **Listen, jede mit `limit`/`cursor`:** Drive-Verbindungen, Verweise je Ziel, Ordnerinhalt, Drive-Suche, Postfächer, Posteingang, Mail-Suche, Entwürfe, Übernahmen je Ticket, die Admin-Übersichten. Cursor ferner Listen sind an Postfach bzw. Verbindung und Anfrage gebunden. **Schreibvorgänge mit `version` und 409**, je mit `test_…_with_a_stale_version_answers_409`: Schalter, Verbindung und Postfach ändern, KI-Sperre eines Verweises, Entwurf ändern, senden und verwerfen.
- Invarianten I1 bis I10 gelten für jede Aufgabe.
- Jede ausgehende Verbindung geht durch `core/egress.py` (Google) oder `core/egress_tcp.py` (IMAP/SMTP); keine Umleitung wird gefolgt; Antworten sind in der Größe begrenzt. Tests erreichen nie das Netz: `tests/support/{google_drive_stub,gmail_stub,imap_stub,smtp_stub}.py`, der OAuth-Stub.
- Jede neue Inhaltsroute trägt `auth/write_limits.COUNTED` oder steht mit Grund auf der Ausnahmeliste (`tests/test_write_limit_routes.py`); jede Route steht in `tests/route_table.py`.
- Wiederholbare Zeit: alles Planende liest `core/clock.py`; Tests nutzen `SettableClock` und schlafen nie; kein Test misst die Uhr („billig“ heißt gezählte Befehle, Bytes oder Abfragen).
- Jede neue Tabelle bekommt in **ihrer** Aufgabe ihre Regel in `core/retention.py` und einen Eintrag in `models_registry.py`; jedes neue Feld kommt in der Aufgabe, deren Test es liest.
- Jeder neue Ausgang (Route, Aktivität, Benachrichtigung, Suche, Live-Ereignis, Werkzeug, `/mcp`) beweist in einer eigenen Datei `tests/test_private_path_<bereich>.py`, dass er weder Mail- noch Drive-Inhalt an Unbefugte gibt; gemeinsame Fixtures `tests/factories_drive.linked_file` und `tests/factories_mail.private_mail`.
- **Was hier läuft und was nur in der CI:** wie in M10 (hier kein Docker, helm, kubeconform, promtool). „Fertig“ hängt nie an der CI.

## Review Focus

1. **Lecks:** Drive-Einzelheiten oder Mail-Inhalt an jemanden ohne Zugriff, über jeden Ausgang: Verweisliste, Einzelheiten, Suche, Ticket- und Seitenantwort, Aktivität, Benachrichtigung, Live-Ereignis, Fehlermeldung, Werkzeug, `/mcp`, Laufansicht; ein Admin, der mit fremdem persönlichem Zugang liest; ein Bereichs-Zugang, der Unverwiesenes hergibt (Task 4: `test_without_drive_access_a_link_shows_only_its_title`, `test_an_admin_never_reads_through_another_persons_account`; Task 5: `test_a_space_account_reaches_only_what_is_linked`; Task 12: `test_nobody_else_reads_a_personal_mailbox`; je Aufgabe `test_private_path_<bereich>.py`).
2. **Feindliche Mail:** MIME mit 10.000 Teilen oder Tiefe 1.000, 25 MiB Base64, Kopfzeile ohne Ende, kaputte Zeichensätze, HTML mit Skript, Formular, `meta refresh`, Zählpixel und `javascript:`-Link, gefälschter Anzeigename, Betreff mit Zeilenumbruch, Text, der einem Modell Anweisungen gibt (Task 8: `test_hostile_mails_stay_within_their_bounds[<form>]`, `test_html_leaves_the_child_only_as_text`; Task 13: `test_a_line_break_in_a_header_is_refused`; Task 18: `test_mail_text_reaches_the_model_framed_as_untrusted`, `test_a_run_that_read_mail_waits_before_acting_outward`).
3. **Feindliche Server:** IMAP, das nach dem Gruß schweigt, endlos Zeilen schickt, ein Literal von 2 GiB ankündigt oder `STARTTLS` verschweigt; ein Host, der auf 127.0.0.1 oder die Metadaten-Adresse zeigt oder zwischen Prüfung und Verbindung wechselt; Port 6379; ein Postfach mit einer Million Mails; UIDVALIDITY wechselt (Task 9: `test_a_silent_server_ends_after_the_deadline`, `test_a_private_address_is_never_dialled`, `test_starttls_withheld_sends_no_password`, `test_no_server_text_reaches_an_error`; Task 12: `test_listing_a_million_mails_reads_a_bounded_window`).
4. **Senden:** doppelt nach verlorenem Worker oder doppeltem Klick, mit geändertem Inhalt nach der Freigabe, an mehr Empfänger als gezeigt, im Namen einer anderen Adresse, über das Tageslimit, durch einen Agenten ohne Stufe 4 oder aus einem markierten Lauf (Task 13: `test_a_draft_is_marked_sending_before_anything_is_sent`, `test_a_lost_send_is_never_repeated_on_its_own`; Task 19: `test_a_release_for_changed_content_is_refused`, `test_send_mail_always_waits_for_a_release`).
5. **Eingang:** dieselbe Mail zweimal, zwei Worker, eine Flut, eine Antwort auf ein Ticket eines anderen Postfachs, eine Mail ohne `Message-ID`, Wartungsmodus, ein hängender Server neben der Fälligkeits-Schleife (Task 15: `test_every_mail_becomes_exactly_one_ticket`, `test_a_flood_stops_at_the_hourly_cap_and_loses_nothing`, `test_a_hanging_mail_host_delays_no_reminder`).

---

## Aufgaben

### Task 1: Zwecke `drive` und `mail`, Bereichs-Zugänge, Passwort-Zugang, Schalter (M11a)

**Ziel:** Entscheidungen 4 bis 6: was `connectors`, `oauth` und `core/permissions.py` für beide Module brauchen.

**Dateien:** geändert `connectors/{models,purposes,credentials,repository,moving}.py`, `oauth/{callbacks,repository}.py`, `core/{permissions,access}.py`, `ai/secret_rotation.py` (nur Test); neu `modules/integrations/{models,repository,service,router,schemas,standing}.py` (`integration_setting`), Migration `m11_connector_owners` (`connector.space_id`, geweitete Prüfungen für `purpose`, `auth_kind`, Besitz; `oauth_client.purpose`; `integration_setting`), `tests/factories_integrations.py`.

**Schnittstellen (Produces):**
- `Purpose.DRIVE`, `Purpose.MAIL`; `AuthKind.PASSWORD`; `Rule` um `space_use: Action | None` erweitert (`drive.moderate`, `mail.moderate`; `mcp`/`calendar`: `None`). `rule_for(Purpose.DRIVE)`: `use = DRIVE_CONNECT`, `manage = DRIVE_MANAGE`, `return_to = "/drive/connected"`, `extra_authorization = {"access_type": "offline", "prompt": "consent"}`; `MAIL` entsprechend mit `/mail/connected`.
- `purposes.create_for_space(session, actor, *, purpose, space_id, kind, origin, secret=None, oauth_client_id=None) -> Connector` (prüft `rule.space_use` im Bereich mit `access.require`; `scope = shared`, `space_id` gesetzt, `enc:` allein); `create_personal` nimmt die neuen Zwecke und `kind = PASSWORD` (nur `mail`).
- `credentials.password_for(connector: Connector, purpose: Purpose) -> SecretStr` (einzige Klartextstelle; `WrongPurpose`, `NotAuthorized`).
- Der OAuth-Rückruf prüft für einen Zugang mit `space_id` das Bereichsrecht erneut.
- Aktionen `DRIVE_CONNECT`, `DRIVE_MANAGE`, `DRIVE_READ`, `DRIVE_MODERATE`, `MAIL_CONNECT`, `MAIL_MANAGE`, `MAIL_READ`, `MAIL_SEND`, `MAIL_MODERATE`; `integrations/standing.py` leitet `*.connect` ab; `IntegrationSettingRepository.standing_held(session, org_id, switch)` (FOR SHARE, wie beim Kalender).
- `GET|PUT /api/admin/integration-settings`.

**Tests zuerst** (`test_connector_purposes_m11.py`, `test_integration_settings.py`):
- `test_every_m8_route_treats_a_drive_or_mail_connector_as_unknown` (der Durchlauf aus `test_connector_purposes.py`, um beide Zwecke erweitert).
- `test_a_space_connector_needs_the_spaces_moderate_right_at_create_and_at_the_callback`.
- `test_a_password_connector_is_enc_only_and_never_becomes_a_header` (`headers_for` verweigert; ohne Schlüssel 422 `secrets.key_missing`).
- `test_rotating_the_key_rotates_password_connectors`.
- `test_a_connector_is_used_only_for_its_purpose` (jede Paarung).
- `test_the_connect_rights_follow_the_switches_and_exclude_guests`; `test_switching_off_needs_the_right_of_that_switch`; `test_settings_with_a_stale_version_answer_409`.
- `test_downgrade_removes_drive_and_mail_connectors`.

**Abnahme:** Gates (`pytest`, ruff, mypy, `check_migrations`, `npm run check:api`); alle Tests von `connectors`, `oauth`, `mcp_servers`, `calendars` unverändert grün. **Hier:** alles.
**Commit:** `connectors: add drive and mail purposes, space-owned and password connectors`.

### Task 2: Google-REST-Kern und Drive-Client (M11a)

**Ziel:** Ein Client für Googles REST-Schnittstellen und darauf der lesende Drive-Client, gegen einen Stub.

**Dateien:** neu `backend/app/core/google_api.py`, `modules/drive/{__init__,client,remote}.py`, `backend/tests/support/google_drive_stub.py` (https; `files.get`, `files.list` mit `q` und Seiten, `files.export`, `alt=media`, 401/403/404/429, große und langsame Antworten), `tests/factories_drive.py`. **Vorab:** Hat M10 Task 14 einen Google-Client unter `calendars/sync/google/client.py` gebaut, wird sein Transportteil nach `core/google_api.py` gehoben (Verhalten unverändert, seine Tests bleiben grün) statt ein zweiter geschrieben.

**Schnittstellen (Produces):**
- `google_api.call(connector: Connector, purpose: Purpose, method: str, url: str, *, params=None, max_bytes: int, seconds: float = 20.0) -> Answer(status, body: bytes)`: Kopf aus `oauth.tokens.bearer_headers`, bei 401 einmal `tokens.renew` und neu, durch `core/egress.py`, Größe gezählt nach dem Entpacken. Fehlerklassen `NotAuthorized`, `Throttled(retry_after)`, `Unavailable`, `TooLarge`, je mit festem Code (`google.*`), nie der Antworttext.
- `drive.remote.RemoteFile(id, name, mime, is_folder, size: int | None, modified: datetime | None, parents: tuple[str, ...], web_link)`.
- `drive.client.DriveClient(connector)`: `get(file_id) -> RemoteFile | None` (404 und 403 gleich: `None`), `children(folder_id, page: str | None) -> Listing(files, next_page)`, `search(text, folder_ids: Sequence[str], page) -> Listing` (Text als Zeichenkette maskiert, nie als Abfragesprache), `export(file: RemoteFile, as_mime: str, max_bytes) -> bytes`, `download(file, max_bytes) -> bytes`.

**Tests zuerst** (`test_google_api.py`, `test_drive_client.py`):
- `test_a_401_renews_once_and_retries`; `test_a_revoked_grant_is_not_authorized`; `test_throttling_carries_the_wait`.
- `test_an_answer_over_the_cap_is_cut_and_refused` (auch gepackt).
- `test_no_redirect_is_followed`; `test_only_googles_hosts_are_called` (Hosts fest im Code, der Stub über `Network`).
- `test_a_quote_or_backslash_in_the_search_text_stays_text`.
- `test_forbidden_and_missing_files_look_the_same`.
- `test_no_file_name_reaches_a_log_or_an_error`.

**Abnahme:** Gates. **Hier:** alles (Stub).
**Commit:** `drive: add a read-only Google Drive client`.

### Task 3: Drive-Verbindungen (M11a)

**Ziel:** Entscheidung 3 für Drive: `drive_account`, verbinden (Person, Bereich), Zustand, trennen.

**Dateien:** neu `modules/drive/{models,repository,accounts,account_router,schemas,ending}.py`, Migration `m11_drive_accounts`; geändert `users`/`spaces` (Anhalten bei Deaktivierung und Schalter über `drive/ending.py`, wie `calendars/feed_ending.py`), `core/retention.py`, `models_registry.py`.

**Schnittstellen (Produces):**
- `DriveAccount`: `owner_id` XOR `space_id`, `connector_id` (zusammengesetzter Fremdschlüssel auf den Zweck `drive`), `label` (≤ 120, frei benannt, Standard „Google Drive“), `state` (`active`, `needs_reconnect`, `paused`), `last_code`, `version`. Höchstens 3 je Person, 1 je Bereich.
- `accounts.AccountService`: `connect_personal(actor, oauth_client_id) -> Started(account, authorization_url)`, `connect_space(actor, space_id, oauth_client_id)`, `list_mine(actor, params)`, `of_space(actor, space_id)`, `rename`, `disconnect(actor, account_id, version)` (widerruft den Zugang wie M8; Verweise bleiben als Titel), `usable_for(session, actor, space_id: uuid.UUID | None) -> list[DriveAccount]` (Reihenfolge aus Entscheidung 7: erst die Verbindung des Bereichs mit `drive.read`, dann eigene; nie eine fremde persönliche).
- Routen `GET|POST /api/drive/accounts`, `GET|POST /api/spaces/{id}/drive-account`, `PATCH|DELETE /api/drive/accounts/{id}` (COUNTED). Antworten nennen `label`, Zustand, Art des Besitzes, nie ein Token.
- Audit `drive.connected`, `drive.disconnected`, `drive.paused` (IDs, Grund).

**Tests zuerst** (`test_drive_accounts.py`):
- `test_connecting_needs_drive_connect_and_the_switch`; `test_a_space_account_needs_drive_moderate_and_never_a_personal_space`.
- `test_usable_for_orders_the_space_account_before_my_own_and_never_names_anothers`.
- `test_an_admin_sees_that_an_account_exists_but_cannot_use_it`.
- `test_a_refused_grant_turns_needs_reconnect`; `test_switching_drive_off_pauses_every_account`; `test_deactivating_a_person_pauses_hers`.
- `test_disconnecting_revokes_and_keeps_links_as_titles`; `test_disconnect_with_a_stale_version_answers_409`.
- `test_a_fourth_personal_account_is_refused`.

**Abnahme:** Gates. **Hier:** alles.
**Commit:** `drive: connect Google Drive per person and per space`.

### Task 4: Drive-Verweise an Seiten, Tickets und Bereichen (M11a)

**Ziel:** Entscheidung 7; der erste Teil von Abnahme (a).

**Dateien:** neu `modules/drive/{link_models,link_repository,links,link_router,link_schemas,sight,live,handlers}.py`, Migration `m11_drive_links`, `tests/test_private_path_drive.py`; geändert `worker/handlers.py`, `messaging/live_events.py`, `tickets/handlers.py` (Zeitleiste `ticket.drive_linked`/`_unlinked`, nur IDs), `core/retention.py`.

**Schnittstellen (Produces):**
- `DriveLink`: `account_id` (SET NULL beim Trennen), `file_id`, genau eines von `page_id`/`ticket_id`/`space_target` und immer `space_id`, `title`, `mime`, `is_folder`, `no_ai`, `folder_ids` (JSONB) und `walked_at` (Task 5 liest sie), `added_by`, `version`; eindeutig je (Ziel, `file_id`).
- `drive/sight.py`, die eine Regel: `readable_links_sql(actor)` (Ziel lesbar: Seite über `PageReader`s SQL, Ticket über `ticket.read`, Bereich über `space.read`; Listen mit `member_space_ids`, nie Admin-Recht), `for_agents_sql(location)` (Bereich ∈ `ai_space_ids(org, location)`, kein `no_ai` an Verweis, Seite oder derselben `file_id` irgendwo).
- `links.LinkService`: `attach(actor, target: Target, account_id, file_id, *, no_ai=False) -> DriveLink` (Ziel bearbeitbar, Verbindung nutzbar, Datei über sie lesbar, sonst 404 `drive.file_not_found`; Bereichsverbindung nur für Ziele ihres Bereichs), `detach`, `list_for(actor, target, params) -> Page[LinkOut]` (nur gespeicherte Felder), `details(actor, link_id) -> Details(access: bool, file: RemoteFile | None)` (fragt die Verbindungen aus `usable_for` der Reihe nach; frischt `title` auf), `lock(actor, link_id, no_ai, version)`.
- Routen `GET|POST /api/pages/{id}/drive-links`, `/api/tickets/{id}/drive-links`, `/api/spaces/{id}/drive-links`, `GET /api/drive/links/{id}` (Einzelheiten), `PATCH|DELETE /api/drive/links/{id}`.
- Outbox `drive_link.*` (IDs), live `drive.changed`.

**Tests zuerst** (`test_drive_links.py`, `test_private_path_drive.py`):
- `test_without_drive_access_a_link_shows_only_its_title` (**Abnahme a, erster Teil**: Ticket mit Verweis; eine Person mit `ticket.read` ohne Verbindung bekommt Titel, Art, Link und `access: false`, keine Größe, kein Datum, keinen Besitzer).
- `test_with_my_own_access_or_the_spaces_i_get_the_details`.
- `test_no_access_and_a_vanished_file_answer_alike` (gleicher Körper, gleiche Zahl von Abfragen bis zum Anbieter).
- `test_who_cannot_read_the_target_learns_nothing_of_the_link` (404 des Ziels).
- `test_an_admin_never_reads_through_another_persons_account`.
- `test_attaching_needs_the_targets_edit_right_and_a_file_i_can_open`; `test_a_space_accounts_file_attaches_only_within_its_space`.
- `test_the_lock_needs_drive_moderate_and_a_fresh_version`; `test_a_stale_version_answers_409`.
- `test_the_title_is_refreshed_when_someone_with_access_opens_it`.
- `test_no_title_in_outbox_live_or_audit`; `test_the_fifty_first_link_on_a_target_is_refused`.
- `test_a_trashed_page_shows_no_links_and_a_purged_one_takes_them`.

**Abnahme:** Gates. **Hier:** alles.
**Commit:** `drive: attach files and folders to pages, tickets and spaces`.

### Task 5: Ordner und Suche (M11a)

**Ziel:** Entscheidungen 7 (Ordnerinhalt, Auswahl) und 9.

**Dateien:** neu `modules/drive/{browse,search,walk,browse_router}.py`; geändert `drive/link_repository.py`, `search` (Frontend-Rubrik erst in Task 7).

**Schnittstellen (Produces):**
- `browse.inside(actor, link_id, path: list[str], page) -> Listing` (Ordnerinhalt unter einem verwiesenen Ordner; `path` höchstens 5 IDs, jeder Schritt an `parents` geprüft), `browse.pick(actor, account_id, folder_id | None, q | None, page)` (das ganze Konto, nur für die Verwaltenden).
- `walk.folders_under(client, folder_id) -> Walked(ids, truncated)` (≤ 200 Ordner, ≤ 5 Ebenen, gezählte Aufrufe); `search.search(actor, q, params) -> Page[DriveHit]` (`DriveHit`: Verweis, Datei, `truncated`), je Anfrage höchstens 10 verwiesene Ordner und 8 Anbieteraufrufe.
- Routen `GET /api/drive/links/{id}/children`, `GET /api/drive/accounts/{id}/browse`, `GET /api/drive/search`; 60 Anfragen je Person in 10 Minuten (`long:drive:<principal>`, 429 `drive.limited`).

**Tests zuerst** (`test_drive_browse.py`, `test_drive_search.py`):
- `test_a_space_account_reaches_only_what_is_linked` (eine ID außerhalb des Ordners, auch mit gefälschtem `path`: 404).
- `test_only_who_manages_an_account_browses_all_of_it`.
- `test_search_finds_files_below_linked_folders_i_may_read_and_nothing_else`.
- `test_search_never_uses_another_persons_account`.
- `test_a_folder_tree_over_the_cap_is_searched_in_part_and_says_so`.
- `test_the_walk_is_reused_for_an_hour`; `test_search_is_rate_limited`.

**Abnahme:** Gates. **Hier:** alles.
**Commit:** `drive: browse linked folders and search them`.

### Task 6: Datei als Seite übernehmen (M11a)

**Ziel:** Entscheidung 10: der kleinste Weg und das Register für M5 Task 11.

**Dateien:** neu `modules/drive/{takeover,takeover_router,tables}.py`; `core/html_text.py` kommt aus Task 8; geändert `wiki` nur über seinen Dienst (Seite anlegen als Entwurf, Quelle `import`).

**Schnittstellen (Produces):**
- Consumes: `core/html_text.to_markdown` (Task 8).
- `takeover.Converter = Callable[[bytes], Markdown]`; `takeover.CONVERTERS: dict[str, Converter]`; `takeover.register(mime, converter)`; `takeover.as_page(actor, link_id, *, space_id, parent_id) -> Page` (`page.create` im Zielbereich; Zugriff wie `details`; ein Verweis auf die Quelle an der neuen Seite); 422 `drive.conversion_unavailable`, 413 `drive.file_too_large`.
- Route `POST /api/drive/links/{id}/page` (COUNTED).

**Tests zuerst** (`test_drive_takeover.py`):
- `test_a_google_doc_becomes_a_draft_page_linked_to_its_source`; `test_a_sheet_becomes_a_table_of_at_most_500_rows`; `test_text_markdown_and_html_files_are_taken_over`.
- `test_a_pdf_answers_conversion_unavailable_until_a_converter_is_registered` (und mit einem im Test eingetragenen Converter geht es).
- `test_taking_over_needs_page_create_and_drive_access`; `test_a_file_over_the_cap_is_refused`.
- `test_the_page_text_never_holds_raw_html`.

**Abnahme:** Gates. **Hier:** alles.
**Commit:** `drive: take a file over as a page`.

### Task 7: Oberfläche Drive (M11a)

**Ziel:** Verbindungen, Verweise an Seite, Ticket und Bereich, Auswahl, Suche, Übernahme, Admin-Schalter.

**Dateien:** neu `frontend/src/features/drive/{queries,keys,abilities}.ts`, `accounts/*`, `links/{DriveLinks,LinkRow,AttachDialog,Details}.tsx`, `pick/*`, `search/*`, `takeover/*`, `features/admin/integrations/*` (Seite `/admin/integrations`), Routen `/drive/connected`, Übersetzungen `drive.*`; geändert `features/{wiki,tickets,spaces,search,profile}` (je eine Einbaustelle), `lib/live.ts`.

**Schnittstellen (Produces):** `queries.ts`: `useDriveAccounts()`, `useSpaceDriveAccount(spaceId)`, `useDriveLinks(target)`, `useLinkDetails(linkId)` (kein Retry bei 4xx), `useAttach()`, `useDriveSearch(q)`, `useTakeOver()`; `abilities.driveAbilities(permissions, my_role)`.

**Tests zuerst:** `DriveLinks.test.tsx` (ohne Zugriff nur Titel und „Bei Google öffnen“; mit Zugriff Einzelheiten; Lade-, Leer- und Fehlerzustand), `AttachDialog.test.tsx` (nur mit Bearbeitungsrecht und Verbindung; KI-Sperre wählbar), `Accounts.test.tsx` (ohne `drive.connect` nichts; „neu verbinden“; der Dialog sagt, wer über eine Bereichsverbindung was sieht), `TakeOver.test.tsx` (nicht umwandelbarer Typ in Worten), `errors.test.ts` (jeder `drive.*`-Code aus `backend/app` hat einen Text, wie beim Kalender), `IntegrationSettings.test.tsx` (nur berührte Schalter werden gesendet).

**Abnahme:** `npm run lint`, `typecheck`, `test`, `build`, `check-i18n`, `check:api`; danach **Modul-Review M11a** mit Fix-Welle. **Hier:** alles.
**Commit:** `web: attach, search and take over Google Drive files`.

---

### Task 8: Mail lesen und schreiben als reine Funktionen (M11b)

**Ziel:** Entscheidungen 12, 13 (Lesen) und 15 (Bauen), ohne Netz und Datenbank.

**Dateien:** neu `backend/app/core/html_text.py` (rein), `modules/mail/{__init__,mime_bounded,mime_child}.py`, `modules/mail/mime/{__init__,reading,parts,headers,writing,transport,problems}.py`, `backend/tests/data/mail/*.eml` (eigene Beispiele: Text, nur HTML, multipart/alternative, Anhänge, weitergeleitete Mail, kaputte Kodierungen), `tests/support/mail_hostile.py`, `tests/test_mail_imports.py`, `tests/test_mail_library.py` (die benutzten Namen von `email`, `imaplib`, `smtplib` in Python 3.13).

**Schnittstellen (Produces):**
- `html_text.to_text(html: str, *, limit: int) -> Text(text, truncated)` und `to_markdown(html, *, limit)`: `html.parser`, gezählte Knoten (≤ 200.000), Tiefe ≤ 200, `script`/`style`/`head`/`template`/`svg` und Bilder fallen weg, Links nur `https`/`http`/`mailto` (andere als bloßer Text), kein rohes HTML im Ergebnis. Task 6 nutzt `to_markdown`.
- `reading.read(raw: bytes, *, text_limit: int = 500_000) -> ReadMail` (wirft nie der Mail wegen): `ReadMail(subject, sender: Address, to, cc, date: datetime | None, message_id: str | None, in_reply_to: str | None, references: tuple[str, ...], text, truncated: bool, from_html: bool, attachments: tuple[AttachmentInfo, ...], problems: tuple[str, ...])`; `Address(name, address)`; `AttachmentInfo(index, filename, mime, size)`; `reading.attachment(raw, index) -> bytes`.
- `mime_bounded.read_bounded(raw, settings) -> ReadMail` (Kindprozess; Fehlschlag `MailTooCostly`), `transport.dumps/loads`.
- `writing.compose(draft: Outgoing, *, sender: Address, message_id: str, now: datetime) -> bytes` (`Outgoing(to, cc, subject, text, in_reply_to, references)`); `writing.new_message_id(domain) -> str`; `writing.reply_subject(subject) -> str` („Re: “ genau einmal); `InvalidOutgoing(code)`.
- Codes in `problems.CODES` (`mail.unreadable`, `mail.too_costly`, `mail.too_large`, `mail.part_limit`, `mail.header_limit`, `mail.charset_unknown`, `mail.address_unsupported`, `mail.header_invalid`).

**Tests zuerst** (`test_html_text.py`, `test_mail_reading.py`, `test_mail_hostile.py`, `test_mail_writing.py`):
- `test_html_with_script_style_and_event_handlers_becomes_plain_text_and_markdown`; `test_a_javascript_link_becomes_text`; `test_deep_or_huge_html_is_cut_by_count`.
- `test_reading_real_world_mails` (jede Beispieldatei: erwarteter Text, Absender, Anhänge).
- `test_html_leaves_the_child_only_as_text` (Skript, Formular, `meta refresh`, Bild, `javascript:`: nichts davon im Ergebnis; kein `<` eines Tags).
- `test_the_text_part_wins_over_the_html_part`.
- `test_hostile_mails_stay_within_their_bounds[<form>]` (je Form bei 25 MiB innerhalb einer festen Zahl von Python-Aufrufen: 10.000 Teile, Tiefe 1.000, eine Kopfzeile von 5 MiB, 1.000.000 Kopfzeilen, Base64 ohne Ende, verschachtelte `message/rfc822`, kaputte Grenzen).
- `test_a_display_name_never_replaces_the_address`.
- `test_the_child_runs_under_its_limits_and_any_failure_is_a_code`.
- `test_a_line_break_in_a_header_is_refused`; `test_a_non_ascii_local_part_is_refused`; `test_an_idn_domain_is_written_as_punycode`.
- `test_what_compose_writes_read_reads_back`; `test_references_keep_the_last_twenty`.

**Abnahme:** Gates. **Hier:** alles.
**Commit:** `mail: read and compose messages within bounds`.

### Task 9: Geschützter TCP-Ausgang, IMAP und SMTP (M11b)

**Ziel:** Entscheidungen 11, 13 (Server) und 14: die Schnittstelle `MailProvider` und ihr Anbieter `imap`.

**Dateien:** neu `backend/app/core/egress_tcp.py`, `modules/mail/{provider,gate}.py`, `modules/mail/wire/{__init__,imap,smtp,pool,codes}.py`, `backend/tests/support/{imap_stub,smtp_stub}.py` (TLS mit der Test-CA; Modi: schweigen, endlose Zeile, riesiges Literal, kein `STARTTLS`, falsches Passwort, eine Million Mails als Zähler ohne Daten), `tests/factories_mail.py`; `core/config_mail.py`.

**Erster Schritt:** In Python 3.13 die Überschreibpunkte prüfen, über die der Socket hereinkommt (`imaplib.IMAP4._create_socket`, `smtplib.SMTP._get_socket`), und in `tests/test_mail_library.py` festhalten; gibt es sie nicht mehr, wird der Socket über `open_guarded` gebaut und der Klasse als Datei-Objekt übergeben. Im Bericht nennen.

**Schnittstellen (Produces):**
- `egress_tcp.open_guarded(host: str, port: int, rules: TcpRules, *, seconds: float) -> socket.socket` (`TcpRules(ports: frozenset[int], allowance: PrivateAllowance)`; `EgressBlocked`), `egress_tcp.tls(sock, host) -> ssl.SSLSocket` (Systemvertrauen, Name geprüft; Tests über `egress.Network`).
- `provider.MailProvider` (Protocol), alle `async`, ohne Transaktion aufzurufen:
  `check(access) -> None`; `list_inbox(access, before: Cursor | None, limit: int) -> Listing(items: list[Envelope], next: Cursor | None)`; `search(access, text, before, limit) -> Listing`; `fetch(access, remote_id, max_bytes) -> Fetched(raw: bytes | None, envelope, too_large: bool)`; `news(access, since: Cursor | None) -> News(items: list[Envelope], cursor: Cursor)`; `send(access, raw: bytes, recipients: Sequence[str], *, thread: str | None) -> None`; `file_sent(access, raw) -> bool`.
  `Access(kind, secret: SecretStr | Mapping[str, str], imap: Endpoint | None, smtp: Endpoint | None, username)`; `Envelope(remote_id, subject, sender: Address, date, size, seen: bool, has_attachments: bool, thread: str | None)`; Fehler `MailFailed(code)` mit den Codes aus Entscheidung 14, dazu `NotAuthorized`, `Throttled`.
- `wire.imap.ImapProvider`, `wire.smtp` (nur von `ImapProvider.send` benutzt), `wire.pool.run(fn, *, deadline)` (eigener Pool von 8 Threads; bei Fristablauf wird der Socket geschlossen), `gate.calling(mailbox_id)` (8 je Prozess, 2 je Postfach, 4 wartend je 10 s, sonst `MailBusy`).

**Tests zuerst** (`test_egress_tcp.py`, `test_mail_imap.py`, `test_mail_smtp.py`):
- `test_a_private_address_is_never_dialled` (Literal, Name, eingebettetes IPv4, Metadaten-Adresse); `test_the_checked_address_is_the_dialled_one`; `test_only_mail_ports_unless_the_host_is_allowed`.
- `test_starttls_withheld_sends_no_password`; `test_a_wrong_certificate_is_tls`.
- `test_a_silent_server_ends_after_the_deadline` (gezählt über die Uhr des Stubs, kein Schlafen); `test_an_endless_line_and_a_huge_literal_end_as_protocol`.
- `test_no_server_text_reaches_an_error`.
- `test_listing_reads_windows_downward_and_never_everything` (Stub zählt Befehle und Bytes); `test_a_changed_uidvalidity_starts_the_cursor_anew`.
- `test_the_search_text_is_sent_as_a_literal`; `test_fetch_asks_for_at_most_the_cap`.
- `test_nothing_changes_the_mailbox` (nur `EXAMINE`, nur `PEEK`).
- `test_send_hands_over_exactly_the_given_recipients`; `test_the_sent_copy_goes_only_to_a_special_use_folder`.
- `test_a_hung_thread_does_not_use_the_default_pool`; `test_the_gate_refuses_beyond_its_bounds`.

**Abnahme:** Gates. **Hier:** alles (Stubs).
**Commit:** `mail: speak IMAP and SMTP through a guarded connection`.

### Task 10: Gmail (M11b)

**Ziel:** Anbieter `gmail` über die Gmail-API, Vorlage für die Google-App.

**Dateien:** neu `modules/mail/gmail/{__init__,provider,mapping,preset}.py`, `backend/tests/support/gmail_stub.py` (`messages.list/get` mit `format=raw|metadata`, `history.list` mit 404, `messages.send`, Seiten, 401/403/429).

**Schnittstellen:** `gmail.provider.GmailProvider` erfüllt `MailProvider` über `core/google_api.call` (Umfänge `gmail.readonly`, `gmail.send`); `news` über `history.list`, bei abgelaufener Historie die letzten zwei Tage ohne Dubletten; `file_sent` ist immer `True` (Gmail legt selbst ab); `preset.google_mail()` und `preset.google_drive()` (Adressen und Umfänge für die Admin-Maske).

**Tests zuerst** (`test_mail_gmail.py`):
- `test_gmail_fulfils_the_provider_contract` (dieselben Vertragstests wie `ImapProvider`, parametrisiert über beide).
- `test_only_the_inbox_label_is_listed_and_searched`; `test_an_expired_history_rereads_without_duplicates`.
- `test_a_reply_is_sent_into_its_thread`; `test_a_large_message_is_not_fetched_whole`.
- `test_a_revoked_grant_is_not_authorized`; `test_throttling_carries_the_wait`.

**Abnahme:** Gates. **Hier:** alles (Stub). **Nur mit Zugang (J1):** Probe gegen echtes Gmail, in `docs/demo/m11.md`.
**Commit:** `mail: read and send through the Gmail API`.

### Task 11: Postfächer (M11b)

**Ziel:** Entscheidung 3 für Mail: `mailbox`, verbinden (Person, Team), prüfen, Zustand, trennen.

**Dateien:** neu `modules/mail/{models,repository,mailboxes,mailbox_router,schemas,endpoints,access,ending}.py`, Migration `m11_mailboxes`; geändert `users`/`spaces` (Anhalten), `core/retention.py`, `models_registry.py`.

**Schnittstellen (Produces):**
- `Mailbox`: `owner_id` XOR `space_id`, `kind` (`gmail`, `imap`), `address` (die eigene Adresse, ≤ 254), `label`, `connector_id` (Zweck `mail`), `username`, `imap_host`, `imap_port`, `smtp_host`, `smtp_port` (nur `imap`), `ai_access` (Standard aus), `state` (`active`, `failing`, `needs_reconnect`, `paused`), `last_code`, `version`. Task 15 ergänzt die Felder des Eingangs. Höchstens 3 je Person, 3 je Bereich.
- `endpoints.normalise(host, port, role) -> Endpoint` (IDNA, ≤ 253 Zeichen, Port aus der Liste oder Host aus `HERD_MAIL_ALLOWED_HOSTS`; Codes `mailbox.host_invalid`, `mailbox.port_refused`), `endpoints.origin(endpoint) -> str`.
- `mailboxes.MailboxService`: `connect_imap(actor, data, *, space_id=None) -> Mailbox` (prüft erst mit `provider.check`, speichert nur nach Erfolg; Passwort über `purposes.create_personal`/`create_for_space`), `connect_gmail(actor, oauth_client_id, *, space_id=None) -> Started`, `update(actor, id, changes, version)` (neue Hosts oder Ports verlangen das Passwort neu, sonst 422 `mailbox.secret_required`), `check(actor, id)`, `disconnect`, `readable(session, actor) -> list[Mailbox]` (eigene; Team-Postfächer der `member_space_ids` mit `mail.read`), `access.for_use(session, actor, mailbox_id, action) -> tuple[Mailbox, Access]` (die eine Stelle, die einen Zugang herausgibt: Besitzerin, oder Bereichsrecht jetzt; sonst 404 `mailbox.not_found`).
- Routen `GET|POST /api/mailboxes`, `POST /api/spaces/{id}/mailboxes`, `PATCH|DELETE /api/mailboxes/{id}`, `POST /api/mailboxes/{id}/check` (COUNTED; Prüfungen 10 je Person in 10 Minuten). Antworten nennen Adresse, Hosts, Zustand, nie ein Passwort.
- Audit `mail.connected`, `mail.changed` (Feldnamen), `mail.disconnected` (IDs und Host, nie die Adresse).

**Tests zuerst** (`test_mailboxes.py`):
- `test_connecting_checks_the_server_first_and_stores_nothing_on_failure`.
- `test_the_password_is_enc_only_and_in_no_answer_log_or_audit`.
- `test_a_new_host_needs_the_password_again`.
- `test_a_team_mailbox_needs_mail_moderate_and_never_a_personal_space`.
- `test_nobody_but_the_owner_gets_a_personal_mailboxs_access` (Admin, Mitglied, anderer: 404).
- `test_a_team_mailboxs_access_follows_the_right_now` (Recht entzogen: 404).
- `test_connection_checks_are_limited_per_person`.
- `test_switching_mail_off_pauses_every_mailbox`; `test_a_stale_version_answers_409`.

**Abnahme:** Gates. **Hier:** alles.
**Commit:** `mail: connect mailboxes per person and per space`.

### Task 12: Posteingang lesen und suchen (M11b)

**Ziel:** Die lesende Hälfte der schlichten Ansicht (Entscheidungen 11 bis 13).

**Dateien:** neu `modules/mail/{inbox,inbox_router,inbox_schemas,attachments,cursors,metrics}.py`, `tests/test_private_path_mail.py`.

**Schnittstellen (Produces):**
- `inbox.InboxService`: `list(actor, mailbox_id, params) -> Page[EnvelopeOut]`, `search(actor, mailbox_id, q, params)`, `read(actor, mailbox_id, remote_id) -> MailOut` (holt, liest über `read_bounded`; `too_large` mit Kopf und Anhangsliste), `attachment(actor, mailbox_id, remote_id, index) -> Download` (spoolt, prüft mit `virus_scan`, dann Strom).
- `inbox.read_for(mailbox: Mailbox, access: Access, remote_id) -> ReadMail` (ohne Sitzung; Tasks 14, 15 und 18 nutzen sie), `cursors.encode/decode` (an Postfach und Suchtext gebunden).
- Routen `GET /api/mailboxes/{id}/messages`, `…/messages/search`, `…/messages/{remote_id}`, `…/messages/{remote_id}/attachments/{index}`; `Cache-Control: no-store`; 120 Anfragen je Person in 10 Minuten (`long:mail:<principal>`, 429 `mail.limited`). Die Routen halten während des Anbieteraufrufs keine Datenbankverbindung (Rechte prüfen, festschreiben, dann rufen: wie der Import in M10 Task 7b).
- `herd_mail_provider_calls_total{provider,op,outcome}`, `herd_mail_parse_total{outcome}`.

**Tests zuerst** (`test_mail_inbox.py`, `test_private_path_mail.py`):
- `test_nobody_else_reads_a_personal_mailbox` (jede Route, auch Admin: 404 wie unbekannt).
- `test_listing_a_million_mails_reads_a_bounded_window`.
- `test_a_mail_over_the_cap_shows_its_head_and_attachment_names`.
- `test_an_html_only_mail_is_served_as_text_with_no_markup`.
- `test_an_attachment_is_scanned_before_it_is_served_and_always_a_download` (Fund 422, Prüfung aus 503, `nosniff`).
- `test_no_database_connection_is_held_during_a_provider_call`.
- `test_a_busy_gate_answers_429_with_retry_after`; `test_reading_is_rate_limited`.
- `test_a_provider_failure_is_a_code_and_marks_the_mailbox` (`needs_reconnect` bei `auth_failed`).
- `test_a_cursor_of_another_mailbox_is_refused`.
- `test_no_subject_or_address_in_logs_metrics_or_errors`.

**Abnahme:** Gates. **Hier:** alles.
**Commit:** `mail: list, search and read the inbox`.

### Task 13: Entwürfe und Senden (M11b)

**Ziel:** Entscheidung 15; I7.

**Dateien:** neu `modules/mail/{draft_models,draft_repository,drafts,sending,draft_router,draft_schemas}.py`, Migration `m11_mail_drafts`; geändert `core/retention.py` (gesendete, verworfene und gescheiterte Entwürfe 30 Tage nach dem Ende; offene bleiben), `mail/metrics.py`.

**Schnittstellen (Produces):**
- `MailDraft`: `mailbox_id`, `author_type`/`author_id`, `run_id` (Agent), `to`, `cc` (JSONB, Adressen mit Namen), `subject`, `text`, `reply_to_remote_id`, `in_reply_to`, `references`, `thread`, `message_id` (beim Anlegen vergeben), `state` (`draft`, `sending`, `sent`, `failed`, `discarded`), `sent_at`, `last_code`, `sent_copy` (bool), `version`.
- `drafts.DraftService`: `reply(actor, mailbox_id, remote_id, *, all: bool) -> MailDraft` (Empfänger, Betreff und Zitat aus der gelesenen Mail vorbelegt), `create(author, mailbox_id, data, *, run_id=None)`, `update(actor, id, changes, version)`, `discard`, `list(actor, mailbox_id, params)`, `fingerprint(draft) -> str` (SHA-256 über Postfach, Empfänger, Betreff, Text, Bezug; Task 19 bindet die Freigabe daran).
- `sending.send(db, actor_ids, draft_id, version, clock) -> Sent | Unknown | Refused`: (1) Transaktion: Recht `mail.send` bzw. Besitz, Grenzen, `draft → sending`, festschreiben; (2) ohne Transaktion `provider.send`, dann `file_sent`; (3) Transaktion: `sent`/`failed`. `sending.resend(…)` nur aus `sending`, ausdrücklich. Audit `mail.sent` (IDs, Anzahl der Empfänger).
- Routen `POST /api/mailboxes/{id}/messages/{remote_id}/reply`, `GET /api/mailboxes/{id}/drafts`, `PATCH|DELETE /api/mail/drafts/{id}`, `POST /api/mail/drafts/{id}/send`, `…/resend` (COUNTED).
- `herd_mail_sends_total{outcome}` (`sent`, `failed`, `unknown`, `limited`).

**Tests zuerst** (`test_mail_drafts.py`, `test_mail_sending.py`; was einen Rollback überleben muss, auf `real_db`):
- `test_a_draft_is_marked_sending_before_anything_is_sent`.
- `test_a_lost_send_is_never_repeated_on_its_own` (Abbruch zwischen Senden und zweiter Transaktion: `sending`, kein zweiter Versand ohne `resend`; `resend` trägt dieselbe `Message-ID`).
- `test_two_sends_of_one_draft_send_once` (zweiter: 409).
- `test_send_with_a_stale_version_answers_409_and_sends_nothing`.
- `test_the_sender_is_always_the_mailboxs_address`; `test_only_the_listed_recipients_get_it`; `test_more_than_fifty_recipients_are_refused`.
- `test_sending_is_limited_per_ten_minutes_and_per_day`.
- `test_a_reply_quotes_as_text_and_keeps_the_thread`.
- `test_a_failed_sent_copy_leaves_the_mail_sent`.
- `test_a_personal_mailboxs_drafts_are_the_owners_alone`; `test_a_team_draft_needs_mail_send`.
- `test_ended_drafts_are_removed_after_thirty_days`.

**Abnahme:** Gates. **Hier:** alles.
**Commit:** `mail: draft replies and send them once`.

### Task 14: Mail in Tickets und Threads übernehmen (M11b)

**Ziel:** Entscheidung 16; der erste Teil von Abnahme (b) von Hand.

**Dateien:** neu `modules/mail/{ref_models,ref_repository,takeover,takeover_router,quoting}.py`, Migration `m11_mail_refs`; geändert `tickets` und `messaging` nur über ihre Dienste; `core/retention.py`.

**Schnittstellen (Produces):**
- `MailRef`: `mailbox_id` (SET NULL beim Trennen), `remote_id`, `message_id_hash`, genau eines von `ticket_id`/`message_id` und immer `space_id`, `taken_by_type`/`taken_by_id`; eindeutig `(mailbox_id, message_id_hash)` für Tickets.
- `quoting.as_ticket(mail: ReadMail) -> tuple[str, str]` (Titel ≤ 200, Beschreibung ≤ 100.000: Kopfzeile, Text als Zitat, Liste der Anhangsnamen; Markdown-Zeichen des Textes maskiert, damit nichts als Markdown wirkt), `quoting.as_message(mail) -> str`.
- `takeover.TakeoverService`: `as_ticket(actor, mailbox_id, remote_id, space_id) -> WorkItem`, `into_thread(actor, mailbox_id, remote_id, conversation_id, thread_root_id | None) -> Message`, `refs_of(actor, ticket_id) -> list[RefOut]` (`can_open: bool` nach `access.for_use`), `write_ticket(session, author, mailbox, mail, space_id) -> WorkItem` (ohne Rechteprüfung, für Task 15).
- Routen `POST /api/mailboxes/{id}/messages/{remote_id}/ticket`, `…/thread`, `GET /api/tickets/{id}/mail-refs` (COUNTED).

**Tests zuerst** (`test_mail_takeover.py`):
- `test_a_mail_becomes_a_ticket_with_its_text_as_a_quote` (**Abnahme b, erster Teil, von Hand**).
- `test_taking_over_needs_ticket_create_there_and_the_mailbox`.
- `test_mail_text_never_acts_as_markdown_or_a_mention` (Überschriften, Links, `@name`, Ticket-Schlüssel im Mailtext bleiben Text; keine Erwähnung, keine Benachrichtigung).
- `test_who_reads_the_ticket_without_the_mailbox_sees_the_copy_and_cannot_open_the_original`.
- `test_into_a_thread_posts_as_the_person_where_she_may_write`.
- `test_the_ticket_event_carries_ids_only`.

**Abnahme:** Gates. **Hier:** alles.
**Commit:** `mail: take a mail over into a ticket or a thread`.

### Task 15: Eingang eines Team-Postfachs (M11b)

**Ziel:** Entscheidung 17; Abnahme (b), erster Teil, von selbst.

**Dateien:** neu `modules/mail/{intake,intake_repository,outcome,notifications}.py`, `backend/app/worker/mail_poll.py`, Migration `m11_mail_intake` (`mailbox.intake`, `intake_since`, `poll_cursor`, `next_poll_at`, `leased_until`, `failures`, `paused_at`; `notification.mailbox_id` und `drive_account_id`, Gründe `mail_paused`, `drive_paused`; `message.kind = 'mail'` mit geweiteten Prüfungen zu Art und Verfasser: eine Nachricht der Art `mail` hat wie `system` keinen Verfasser und eine `client_id`; `contract_of`), `tests/factories_mail_loop.py`; geändert `worker/main.py`, `messaging/{notification_models,activity_sight,activity_repository,activity_schemas}.py` (Tabellen-Stubs, wie `activity_subscriptions.py`), `drive/ending.py` (benachrichtigt jetzt bei `needs_reconnect`).

**Schnittstellen (Produces):**
- `Mailbox.due(now)`, `due_order()` (nur `intake`, Bereich, `active`/`failing`, Schalter an).
- `intake.take(session, mailbox, mail: ReadMail, envelope) -> Taken` (`ticket`, `reply`, `duplicate`, `limited`): neu über `takeover.write_ticket` als `Principal.system()`; Antwort als Nachricht der Art `mail` im Ticket-Thread mit `client_id` aus dem `message_id_hash`.
- `mail_poll.MailPoll(db, clock, paused, providers)` (`RoundLoop`): `lease_repository.claim` (`MAIL_AT_ONCE = 2`, `LEASE` 10 Minuten), je Postfach: kurze Transaktion kopiert, was der Abruf braucht; `provider.news` und je Mail `fetch` und `read_bounded` ohne Transaktion; je Mail eine Transaktion (Ticket, `mail_ref`, Zeiger) nur für Lease und Version des Beginns; höchstens 50 Mails je Runde. `outcome.succeeded/failed/held` wie `subscription_outcome` (Rückzug 5 Minuten verdoppelt bis zum Intervall; der fünfte Fehler hält an, hebt `version`, benachrichtigt).
- `PATCH /api/mailboxes/{id}` nimmt `intake` (`mail.moderate`; Einschalten setzt `intake_since = now` und den Zeiger auf „jetzt“).
- `herd_mail_intake_total{outcome}`, `herd_mail_poll_lag_seconds`, `herd_mailboxes{state}`.

**Tests zuerst** (`test_mail_intake.py`, `test_mail_poll_loop.py`, `test_private_path_mail_activity.py`):
- `test_every_mail_becomes_exactly_one_ticket` (**Abnahme b, erster Teil**; auch bei zwei Schleifen und bei einem Abbruch vor dem Festschreiben).
- `test_nothing_from_before_switching_intake_on_is_taken`.
- `test_a_reply_lands_in_its_tickets_thread_not_in_a_new_ticket`; `test_a_reply_to_another_mailboxs_ticket_is_a_new_ticket`.
- `test_a_mail_without_a_message_id_is_taken_once`.
- `test_a_flood_stops_at_the_hourly_cap_and_loses_nothing`.
- `test_the_system_never_answers_a_mail`.
- `test_a_mail_too_large_or_unreadable_becomes_a_ticket_that_says_so` (Titel aus dem Kopf, Code statt Text).
- `test_no_transaction_is_open_during_a_provider_call`; `test_a_lost_worker_is_taken_over_after_the_lease`; `test_a_moderators_change_meanwhile_wins`.
- `test_five_failures_pause_and_tell_the_moderators_once`; `test_the_activity_shows_the_pause_only_to_who_moderates_now`.
- `test_intake_pauses_in_maintenance`; `test_a_hanging_mail_host_delays_no_reminder`.
- `test_personal_mailboxes_are_never_polled`.

**Abnahme:** Gates. **Hier:** alles.
**Commit:** `mail: turn a team mailbox's incoming mail into tickets`.

### Task 16: Oberfläche Mail (M11b)

**Ziel:** Die schlichte Ansicht: Posteingang, Mail, Antwort, Entwürfe, Übernahme; Postfächer verbinden; Aktivität.

**Dateien:** neu `frontend/src/features/mail/{queries,keys,abilities}.ts`, `inbox/{MailPage,MessageList,MessageView,Attachments}.tsx`, `drafts/{DraftEditor,DraftList,SendState}.tsx`, `takeover/*`, `mailboxes/{Mailboxes,ConnectImap,ConnectGmail,IntakeSwitch}.tsx`, Routen `/mail`, `/mail/connected`, Übersetzungen `mail.*`; geändert `features/tickets` (Rubrik „Aus E-Mail“ mit „Original öffnen“), `features/activity`, `features/spaces`, `features/profile`, `lib/live.ts`.

**Schnittstellen (Produces):** `queries.ts`: `useMailboxes()`, `useInbox(mailboxId)`, `useMailSearch(mailboxId, q)`, `useMessage(mailboxId, remoteId)`, `useDrafts(mailboxId)`, `useReply()`, `useSendDraft()`, `useTakeOver()`, `useMailboxMutations()` (Mutationen mit Geheimnis: `gcTime: 0`); kein Retry bei 4xx; `mail.changed` macht nur die Schlüssel des Postfachs ungültig.

**Tests zuerst:** `MessageView.test.tsx` (Text als Text: ein `<script>` im Körper erscheint als Zeichen; Absender immer mit Adresse; Hinweis „aus HTML umgewandelt“; zu große Mail), `MessageList.test.tsx` (Lade-, Leer-, Fehler- und 429-Zustand; „Weitere laden“), `DraftEditor.test.tsx` (Senden fragt nach, zeigt Empfänger; 409 lädt neu und behält die Eingabe; „Ausgang unbekannt“ bietet nur „Erneut senden“ mit Warnung), `ConnectImap.test.tsx` (Passwortfeld leer beim Bearbeiten; neue Hosts verlangen es; Fehlercodes in Worten), `IntakeSwitch.test.tsx` (sagt, was geschieht, und dass nichts nachgeholt wird), `errors.test.ts` (jeder `mail.*`- und `mailbox.*`-Code hat einen Text), `MailPage.test.tsx` (ohne lesbares Postfach kein Menüpunkt; Tastaturbedienung der Liste).

**Abnahme:** wie Task 7; danach **Modul-Review M11b** mit Fix-Welle. **Hier:** alles.
**Commit:** `web: read, answer and take over e-mail`.

---

### Task 17: Agenten lesen Drive (M11c)

**Ziel:** Entscheidungen 18 und 20; der zweite Teil von Abnahme (a).

**Dateien:** neu `agents/outside_step.py` (und, was es mit `external_step.py` teilt, in `agents/step_two_phase.py`), `agents/toolbox/drive_tools.py`, `drive/agent_access.py`, `tests/factories_agent_drive.py`, `tests/test_private_path_drive_agents.py`; geändert `agents/toolbox/{base,catalog_reading}.py`, `agents/step_host.py`, `agents/external_step.py` (nur das Herausheben).

**Schnittstellen (Produces):**
- `base.OutsideTool(prepare, call, record)`; `ToolSpec.outside: OutsideTool | None`: `prepare(ctx: ToolContext, args) -> Prepared | ToolResult` (in der Transaktion; einfache Werte), `call(prepared) -> Outcome` (ohne Transaktion), `record(ctx, prepared, outcome) -> ToolResult` (zweite Transaktion; setzt `Reads`).
- `drive/agent_access.for_call(session, actor, location, *, alone_with) -> AgentDrive` mit `links(target)`, `via(link) -> Via(account, personal: bool) | None` (einfache Werte: `drive` importiert `agents` nicht).
- Werkzeuge `list_drive_links(target)`, `search_drive(query)`, `read_drive_file(link_id, file_id | None)`, Stufe 1, `READ`.

**Tests zuerst** (`test_agent_drive_tools.py`, `test_private_path_drive_agents.py`):
- `test_in_a_none_space_an_agent_sees_no_link_and_no_title` (**Abnahme a, zweiter Teil**: `list_drive_links`, `read_ticket`, `search_drive` und `read_drive_file` mit der richtigen ID: nichts, dieselbe Antwort wie für eine unbekannte ID).
- `test_a_restricted_space_follows_the_runs_data_location`.
- `test_a_locked_link_locks_the_file_on_every_link`; `test_a_link_on_a_locked_page_is_locked`.
- `test_a_run_reads_through_the_space_account_within_the_askers_rights_and_notes_the_space`.
- `test_my_own_account_is_used_only_alone_with_me_and_marks_the_run`.
- `test_file_text_reaches_the_model_framed_as_untrusted_and_cut`.
- `test_no_transaction_is_open_while_drive_answers`; `test_a_lost_worker_rereads_and_writes_nothing_twice`.
- `test_the_run_stops_reading_at_its_cap`; `test_errors_reach_the_model_as_codes`.
- `test_external_step_behaves_as_before` (die bestehenden Tests unverändert grün).

**Abnahme:** Gates. **Hier:** alles.
**Commit:** `agents: let runs read linked Google Drive files`.

### Task 18: Agenten lesen Mail (M11c)

**Ziel:** Entscheidung 19, lesender Teil, mit der Marke „von außen“.

**Dateien:** neu `agents/toolbox/mail_reading.py`, `mail/agent_access.py`, `agents/outside_mark.py`, `tests/test_private_path_mail_agents.py`; geändert `agents/{actor,step_checks,take_up,journal}.py` (`Reads.outside`, journalisiert und wiedergegeben), `agents/toolbox/{policy,catalog_reading,reading}.py` (`watched(grant, spec, *, event_rule, outside)`; `read_ticket` fragt einen Haken), `tickets/agent_hooks.py` (Haken `from_outside(session, ticket_id) -> bool`, von `mail` registriert), `mail/mailboxes.py` (`ai_access` schalten).

**Schnittstellen (Produces):**
- `mail/agent_access.for_call(session, actor, location, *, alone_with) -> AgentMail` mit `mailboxes() -> list[Usable(mailbox_id, personal: bool, space_id)]` (nur `ai_access`, Richtlinie erlaubt; persönlich nur allein).
- Werkzeuge `search_mail(mailbox_id | None, query)`, `read_mail(mailbox_id, remote_id)`, Stufe 1, `READ`, `outside`; Ergebnis höchstens 50.000 Zeichen Text je Mail an das Modell, Anhänge nur als Namen.
- `Reads.outside: bool`; `outside_mark.note(ctx)`.

**Tests zuerst** (`test_agent_mail_reading.py`, `test_outside_mark.py`, `test_private_path_mail_agents.py`):
- `test_a_mailbox_without_ai_access_does_not_exist_for_agents`.
- `test_my_own_mailbox_is_read_only_alone_with_me_and_marks_the_run`.
- `test_a_team_mailbox_needs_the_askers_mail_read_and_the_runs_scope`.
- `test_a_none_policy_hides_the_mailbox`; `test_a_personal_mailbox_follows_the_personal_spaces_policy`.
- `test_mail_text_reaches_the_model_framed_as_untrusted`.
- `test_a_run_that_read_mail_waits_before_acting_outward` (externes Lesewerkzeug, `post_message`, `update_page` warten auf Freigabe; Werkzeuge der Stufe 2 bleiben).
- `test_reading_a_ticket_made_from_a_mail_sets_the_outside_mark`.
- `test_the_outside_mark_survives_a_lost_worker`.
- `test_nothing_of_a_mail_reaches_logs_outbox_or_metrics`; `test_the_run_view_shows_others_no_mail_text`.
- `test_the_run_stops_reading_at_its_cap`.

**Abnahme:** Gates. **Hier:** alles.
**Commit:** `agents: let runs search and read mail`.

### Task 19: Agenten entwerfen und senden (M11c)

**Ziel:** Entscheidung 19, schreibender Teil; der zweite Teil von Abnahme (b).

**Dateien:** neu `agents/toolbox/mail_writing.py`; geändert `agents/toolbox/catalog_acting.py`, `agents/approvals` (Karte für `send_mail`: Postfach, Empfänger, Betreff, Text), `mail/sending.py` (`send_released`), `frontend/src/features/approvals` (Karte, vitest), `docs/AGENTEN.md`.

**Schnittstellen (Produces):**
- `draft_mail(mailbox_id, to, cc, subject, text, reply_to_remote_id | None)`: Stufe 2, `PROPOSE`, in der Transaktion des Schritts über `drafts.create(..., run_id=)`; ein markierter Lauf (persönlich) schreibt den Entwurf nur in das Postfach der Person selbst, sonst `ReleaseFirst`.
- `send_mail(draft_id)`: Stufe 4, `WRITE`, `floor = Grant.CONFIRM`, `subjects` = der Entwurf, `action = MAIL_SEND` (Team) bzw. Besitz; `outside` mit `OUTCOME_UNKNOWN` vor dem Senden; `sending.send_released(db, draft_id, fingerprint, clock) -> Sent | Unknown | Refused` (prüft den Fingerabdruck gegen den Entwurf **jetzt**).
- Der Katalog hat danach 33 Werkzeuge (26 nach M10 Task 18, dazu `list_drive_links`, `search_drive`, `read_drive_file`, `search_mail`, `read_mail`, `draft_mail`, `send_mail`); baut M10 Task 19 vorher weitere, zählt der dann aktuelle Stand plus diese sieben. `send_mail` ist das erste eingebaute Werkzeug auf Stufe 4.

**Tests zuerst** (`test_agent_mail_writing.py`):
- `test_an_agents_draft_goes_out_only_after_release` (**Abnahme b, zweiter Teil**: `draft_mail` sendet nichts; `send_mail` wartet; nach der Freigabe genau ein Versand; nach Ablehnung keiner).
- `test_send_mail_always_waits_for_a_release` (auch mit `allow` am Agenten, auch auf Stufe 4, auch im Lauf einer Automation: dort gibt die Eigentümerin frei).
- `test_a_release_for_changed_content_is_refused` (Entwurf nach der Freigabe geändert: kein Versand, `stale`).
- `test_an_agent_below_level_four_is_not_offered_send_mail`.
- `test_a_lost_worker_never_sends_twice` (Wiedergabe: Ausgang unbekannt, Entwurf `sending`).
- `test_the_run_sends_at_most_its_cap`; `test_the_mailboxs_limits_hold_for_runs`.
- `test_send_mail_is_never_offered_over_mcp`; `test_the_release_card_shows_exactly_what_is_sent`.
- `test_a_marked_run_drafts_only_into_the_askers_own_mailbox`.

**Abnahme:** Gates, vitest für die Karte. **Hier:** alles.
**Commit:** `agents: draft mail and send it after release`.

### Task 20: Nachweise für `/mcp`, Suche, Aktivität, Benachrichtigungen (M11c)

**Ziel:** Entscheidungen 21 und 22 als Tests über alle Ausgänge, die M11 nicht selbst gebaut hat.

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

**Inhalt:** Metriken (nur IDs, Zahlen, Codes): die aus Tasks 12, 13 und 15, dazu `herd_drive_calls_total{op,outcome}`, `herd_drive_accounts{state}`, `herd_mail_gate_waiting`. Alarme: `HerdMailPollLagging` (Rückstand über 30 Minuten), `HerdMailboxesFailing`, `HerdMailSendUnknown` (ein `unknown` in 24 h), `HerdDriveAccountsFailing`. Einstellungen aus Entscheidung 23 in beiden Compose-Dateien und im Chart (`mail.*`, `drive.*`; Schema; Chart-Regel; Ausgangsregel für die Mail-Ports). `docs/DRIVE.md` und `docs/MAIL.md` (neu: Bedienung, Rechte, was gespeichert wird und was nicht, Google-App einrichten mit J1, IMAP-Hosts und TLS, Grenzen, Eingang, Agenten, Fehlercodes, Metriken und Alarme), `docs/AGENTEN.md` (Werkzeuge, Marke „von außen“, Stufe 4), `docs/SICHERHEIT.md` (Zeilen zu Ausgang, HTML, Anhängen, Geheimnissen), `docs/SICHERUNG.md` (was eine Sicherung von Mail und Drive enthält: Verbindungen, Verweise, Entwürfe, Übernommenes), `docs/RELEASE-NEXT.md`, README. `core/retention.py`: jede neue Tabelle hat ihre Regel (`drive_account`, `drive_link`, `mailbox`, `mail_draft`, `mail_ref`, `integration_setting`).

**Tests zuerst:** `test_m11_metrics.py` (jede Metrik wird an ihrer Stelle gezählt, kein Inhalt im Label), `check_alert_metrics.py` grün, `test_chart_settings.py`/`check_values.py` (jede Einstellung in Compose und Chart), `test_retention.py`, `test_security_doc.py`.

**Abnahme:** **Hier:** Python-Tests, `check_values.py`, `bash -n`. **Nur CI:** `helm lint`, `kubeconform`, `promtool`, Compose-Smoke (erweitert: ein Drive-Verweis gegen den Stub zeigt ohne Verbindung nur den Titel; eine Mail im IMAP-Stub wird im Worker zum Ticket).
**Commits:** `mail: count provider calls, sends and intake`, `deploy: add mail and drive settings and alerts`, `docs: describe Google Drive and e-mail`.

### Task 22: Browsertests, Demo-Daten, Demo (M11c)

**Ziel:** Beide Abnahmesätze im echten System.

**Dateien:** neu `e2e/tests/{drive.spec.mjs,mail.spec.mjs,mail-agent.spec.mjs,drive-helpers.mjs,mail-helpers.mjs}`, `e2e/global-setup.mjs` (Drive-, Gmail-, IMAP- und SMTP-Stub; `HERD_MAIL_ALLOWED_HOSTS=localhost`), `backend/scripts/{demo_drive,demo_mail}.py` (nur mit `--drive-stub`/`--mail-stub`), `docs/demo/m11.md`.

**Tests:** `drive.spec`: Eine Person verbindet Drive, hängt eine Datei an ein Ticket; eine zweite ohne Verbindung sieht nur den Titel und „Bei Google öffnen“, eine dritte mit Bereichsrecht die Einzelheiten; ein Google-Doc wird zur Seite; ein Agent in einem `none`-Bereich nennt die Datei auf Nachfrage nicht. `mail.spec`: Team-Postfach verbinden, Eingang einschalten, der Stub erhält eine Mail, im Board erscheint das Ticket; eine HTML-Mail mit Skript zeigt nur Text; antworten und senden, der SMTP-Stub hat genau eine Mail. `mail-agent.spec`: allein mit dem Agenten „entwirf eine Antwort“, der Entwurf steht da und nichts ging hinaus; „sende ihn“, die Freigabekarte zeigt Empfänger und Text; nach der Freigabe hat der Stub genau eine Mail.

**Abnahme:** `npx playwright test` grün, Demo protokolliert (mit dem Vermerk zu J1). **Hier:** alles.
**Commits:** `e2e: cover drive links, the mail view and the agent's draft`, `demo: seed drive links and a team mailbox`.

### Task 23: Messung für den Steckbrief (M11c)

**Ziel:** Gemessene Zahlen statt Annahmen für Entscheidung 2 („jede Ansicht kostet einen Anbieteraufruf“).

**Inhalt:** `backend/scripts/measure_mail.py` gegen die Stubs mit eingestellter Verzögerung, als Prozess: Posteingang (50 Einträge) und eine Mail lesen bei 20 Personen zugleich (p50, p95, Threads, RSS der API), Lesen einer 25-MiB-Mail im Kindprozess (Zeit, Speicher), eine Runde des Eingangs mit 50 Mails, 8 hängende Server neben 50 gewöhnlichen Anfragen (die gewöhnlichen bleiben unter ihrem Ziel). Ziele vorab im Skript; verfehlt, steht es mit Vorschlag im Steckbrief (erste Abhilfe: Kopfzeilen-Cache je Sitzung, ohne Körper).

**Tests zuerst:** `test_measure_mail_report.py` (Auswertung einer festen Messreihe).

**Abnahme:** Messung mit Urteil in `docs/STECKBRIEF.md`. **Hier:** alles.
**Commit:** `deploy: measure the mail view and intake`.

### Task 24: Abschluss M11

Spezifikation nachführen (2: „Kein Ersatz für E-Mail“ bleibt, Verweis auf die Anbindung; 5.3 Rechtekatalog; 5.4 und 5.5: persönliche Zugänge als Ausnahme von E4 nach J3; 8.2: Stufe 4 enthält jetzt `send_mail`; 8.3: Marke „von außen“; 8.6 Werkzeuge; 11: Zwecke, Bereichs-Zugang, Passwort-Zugang, Dateien: Übernahme ohne Docling; 14: Zeile M11 mit Belegen und Abweichungen, Zeile M5 mit dem Register für Task 11), `CLAUDE.md` (Stand, Stack, Konventionen: Importgrenzen, „kein Mailinhalt in Logs“, die eine Stelle für Zugänge, `OutsideTool`), `docs/RELEASE-NEXT.md`, Steckbrief, Demo `docs/demo/m11.md` vollständig. **Vorher:** Modul-Review M11c über Tasks 17 bis 23 mit Fix-Welle; Task 24 schließt erst danach.

## Reihenfolge und Parallelität

Höchstens drei Implementierer zugleich. **Gemeinsame Dateien** ändert je Welle nur ein Task; die anderen nennen ihre Zeilen im Bericht:

- Kern: `core/permissions.py`, `core/access.py`, `core/retention.py`, `models_registry.py`, `core/config_mail.py`, `core/config_drive.py`.
- Zugänge: `connectors/*`, `oauth/*` (nur Task 1).
- Worker: `worker/main.py`, `worker/handlers.py` (Tasks 4 und 15).
- Nachrichten: `messaging/notification_models.py`, `messaging/activity*.py`, `messaging/live_events.py` (Tasks 4 und 15).
- Agenten: `agents/toolbox/{base,catalog_reading,catalog_acting,policy}.py`, `agents/{actor,step_checks,step_host}.py` (Tasks 17, 18, 19 nacheinander).
- Erzeugte Dateien `frontend/openapi.json`, `src/lib/api-types.ts`: der Integrierende erzeugt sie nach jedem Zusammenführen neu. Migrationen hängen beim Integrieren am aktuellen Head; die mit `contract_of` (Tasks 1 und 15) in dieser Reihenfolge.
- Sonst: Compose, Chart, `locales/*`, `app/router/routes.tsx`, `tests/route_table.py`, `CLAUDE.md`.

**M11a:** Welle 1: Task 1. Welle 2: Task 2 und Task 8 parallel (Task 8 ist rein, gehört zu M11b, hängt an nichts und liefert `core/html_text.py`, das Task 6 braucht). Welle 3: Task 3 (nach 1, 2). Welle 4: Task 4 (nach 3). Welle 5: Task 5 und Task 6 (beide nach 4; Task 6 auch nach 8). Welle 6: Task 7. Dann Modul-Review M11a.

**M11b** (Tasks 8 und 9 dürfen während M11a laufen; sie berühren nur `mail/` und `core/egress_tcp.py`): Task 9 (nach 8). Task 10 (nach 2 und 9) und Task 11 (nach 1 und 9) parallel. Task 12 (nach 10, 11). Task 13 und Task 14 parallel (nach 12). Task 15 (nach 14). Task 16 (nach 13, 14, 15). Dann Modul-Review M11b.

**M11c:** Task 17 kann nach Task 5 beginnen (parallel zu M11b). Task 18 nach 12 und 17 (wegen `outside_step.py`). Task 19 nach 13 und 18. Task 20 nach 19. Task 21 nach 16 und 19; Task 22 nach 16, 19 und 7; Task 23 nach 15, parallel zu 21 und 22. Dann Modul-Review M11c, zum Schluss Task 24.

**Minimum je Abnahmesatz:** (a) Tasks 1 bis 4 und 17. (b) Tasks 1, 8, 9, 11 bis 15 und 18, 19 (mit IMAP allein; Gmail, Task 10, ist für die Abnahme nicht nötig, für Jans Ziel schon).

## Abdeckung der Spezifikation (Selbstprüfung)

| Zeile M11 | Wo |
|---|---|
| Verbindung je Person oder je Bereich, OAuth über die Konnektoren aus M8 | Entscheidungen 3, 6; Tasks 1, 3, 11 |
| Dateien und Ordner an Seiten, Tickets, Bereiche (Verweis, keine Kopie) | Entscheidungen 2, 7; Task 4 |
| als Seite übernehmen (Umwandlung aus M5) | Entscheidung 10; Task 6; J4 |
| Suche über verbundene Ordner | Entscheidung 9; Task 5 |
| Agenten lesen nur über die Verbindung, im Rahmen der Rechte der auslösenden Person; Richtlinie und KI-Sperre | Entscheidungen 7, 18; Task 17 |
| Anbindung als Client (IMAP/SMTP, Gmail), kein Server, kein Mailprogramm | Entscheidungen 2, 11, 24; Tasks 9, 10 |
| schlichte Ansicht (lesen, antworten) ohne Ordner, Regeln, Signaturen | Entscheidungen 11, 12, 15; Tasks 12, 13, 16 |
| Postfach je Person oder Team-Postfach je Bereich | Entscheidung 3; Task 11 |
| Mails in Tickets und Threads übernehmen | Entscheidungen 16, 17; Tasks 14, 15 |
| `search_mail`, `read_mail` (Stufe 1, eigenes Postfach) | Entscheidung 19; Task 18 |
| `draft_mail`, `send_mail` (Stufe 4, immer Freigabe) | Entscheidung 19; Task 19 |
| Mailinhalte als nicht vertrauenswürdige Daten | Entscheidungen 12, 13, 19; Tasks 8, 18 |
| Abnahme (a) | Task 4 `test_without_drive_access_a_link_shows_only_its_title`; Task 17 `test_in_a_none_space_an_agent_sees_no_link_and_no_title`; Task 22 |
| Abnahme (b) | Task 15 `test_every_mail_becomes_exactly_one_ticket`; Task 19 `test_an_agents_draft_goes_out_only_after_release`; Task 22 |

Was der Auftrag sonst verlangt: Datenmodell und Migrationen (Tasks 1, 3, 4, 11, 13, 14, 15; alle erweiternd, Prüfbedingungen mit `contract_of`); Sicht je Ausgang (Entscheidungen 7, 21, 22; Task 20); Geheimnisse (Entscheidung 6, I10); feindliche Eingaben (Entscheidungen 12 bis 14; Review Focus 2 und 3); Grenzen, Aufbewahrung, Metriken, Alarme, Compose, Chart, Doku, Demo, e2e (Entscheidungen 15, 23; Tasks 21 bis 23); die Abhängigkeit von M5 (Entscheidung 10, J4).
