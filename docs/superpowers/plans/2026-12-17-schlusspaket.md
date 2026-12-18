# Schlusspaket — Umsetzungsplan

> **Für ausführende Agenten:** Arbeite nach den Superpowers-Skills (subagent-driven-development bzw. executing-plans, TDD, verification-before-completion). Jede Aufgabe: fehlschlagender Test zuerst → kleinste Umsetzung → Tests grün → ruff/mypy/oxlint/tsc sauber → Doku, wenn sich Verhalten ändert → Commit. `CLAUDE.md` gilt ohne Ausnahme. Jede Aufgabe läuft in einem eigenen Worktree mit eigener Testdatenbank (`createdb herd_test_<task>`, `HERD_TEST_DATABASE_URL`); nie zwei pytest-Läufe auf einer Datenbank. Schritte tragen Kästchen (`- [ ]`).

**Ziel:** Die App wird fertig: Demo-Daten lädt eine Eigentümerin aus der Verwaltung („Sicherung“), jede Einstellung ist für Nicht-Fachleute auffindbar und erklärt, README und Anleitungen sind vollständig und bebildert (Architekturdiagramme), die KI-Kollegen bekommen eine mitgelieferte Skill-Bibliothek, die Reste sind aufgeräumt, die ganze App ist geprüft, und die Freigabe 1.1.0 ist vorbereitet bis vor das Tag.

**Abnahme:** (a) Auf einer frischen Installation nach `docs/HOSTINGER.md` lädt die Eigentümerin die Demo-Daten mit drei Klicks und einem Passwort; ein Rundgang durch alle Bereiche mit diesen Daten ist mit Bildschirmfotos belegt (`/mnt/project-files/konzept/final-screens/`, `docs/demo/final.md`). (b) Jede `HERD_*`-Einstellung steht in `docs/KONFIGURATION.md`, ein Test hält das. (c) Jede Verwaltungsseite hat eine Beschreibung, jeder Schalter einen Hilfetext, ein Test hält das. (d) README zeigt mindestens drei Diagramme aus `docs/architektur/`. (e) Eine Verwalterin übernimmt Skills aus der Bibliothek und weist sie einem Agenten zu. (f) Kein Quelltext über 300 Zeilen, `SpacePages.test.tsx` 50-mal in Folge grün unter Last. (g) Gesamt-Review ohne offenen kritischen oder wichtigen Befund, alle CI-Jobs grün, Versionen, `RELEASED` und Chart auf 1.1.0.

**Architektur:** Kein neues Modul außer zweien: `backend/app/demo/` (die heutigen `scripts/demo_*.py`, ins Image verschoben, plus das Laden aus der Verwaltung als Aufgabe im API-Prozess, nach dem Muster von `backups/replacing.ReplaceRunner`) und `backend/app/skill_library/` (mitgelieferte SKILL.md-Dateien mit Manifest und NOTICE; übernommen über den bestehenden Skill-Dienst, nichts wird automatisch angelegt). Alles andere sind Texte, Prüfungen, Dokumente und Aufräumen.

**Tech Stack:** wie M11. **Keine neue Laufzeit-Abhängigkeit.** Archify und das Repository `knowledge-work-plugins` sind Werkzeug bzw. Quelle zur Entwicklungszeit, nie Abhängigkeit, nie im Image als Code.

**Spezifikation:** `docs/superpowers/specs/2026-11-12-to-herd-cats-ai-design.md` (Abschnitte 7.3 Skills, 11 Betrieb, 12 Oberfläche, 14 Meilensteine) und Jans Auftrag vom 17.12.2026 (acht Punkte; unten als A1 bis A8 zitiert). Dieser Plan ist gegen `53325ff` geschrieben.

---

## Was schon da ist (Abgleich)

- **Demo-Daten:** `backend/scripts/demo_seed.py` (Kommando), `demo_build.py` (`seed(connect, *, admin_email, admin_password, people_password, settle, wait_seconds, ai, mcp_stub, oidc_stub, totp_file, calendar_stub, drive_stub, drive_authorize, mail_stub) -> Seeded`, `DemoExists`), `demo_api.py` (`call`, wartet 429 ab, `DemoFailed`) und zwölf Bausteine `demo_*.py`; alles nur über die öffentliche API. `backend/scripts/` ist **nicht** im Image (`Dockerfile` kopiert `backend/app` und `backend/alembic`). Tests `tests/test_demo_*.py` rufen `seed` im Prozess über `httpx.ASGITransport`.
- **Sicherung:** `modules/backups` (`guard.require_backup_manage`: nur Eigentümer, sonst 404 `backup.not_found`; `service.request` legt die Anforderung an, der Worker (`jobs.BackupJobLoop`) sichert; `replacing.ReplaceRunner`: eine Aufgabe im API-Prozess, höchstens eine, mit `claim`; `live.tell_managers` → `backup.changed`). Oberfläche `frontend/src/features/backup/` (`BackupPage`, `ReplaceDialog`, `queries.ts`), Texte `locales/{de,en}/backup.json`.
- **Skills:** `modules/skills` (`format.parse_skill_md`: Kopf streng, nur `name`, `description` und die Formatfelder `license`, `compatibility`, `metadata`, `allowed-tools`; Inhalt ≤ 50.000 Zeichen, Beschreibung ≤ 1.024; `transfer.SkillTransfer.import_body`: Datei oder ZIP, je Skill ein Savepoint, vorhandener Name → `exists`; `service.SkillService.create/update`; `base.require_manage(session, actor, space_id)`). Oberfläche `features/skills/` (`SkillsAdminPage`, `ImportSkillsDialog`).
- **Dokumente:** `README.md` (1.173 Zeilen: Hostinger, Compose, Helm, Entwicklung, Betriebshinweise), 16 Dokumente in `docs/`, `docs/RELEASE-1.1.0.md` (vorbereitet, unveröffentlicht), `docs/RELEASE-NEXT.md`. Kein Dokument listet alle Einstellungen; eine Stichprobe (Namen `HERD_*` im Code gegen README und `docs/`) findet nur `HERD_COLLAB_HOST` und `HERD_DB_SUPERUSER_PASSWORD` unerwähnt. Keine Diagramme, keine `NOTICE`-Datei.
- **Verwaltung:** 19 Seiten unter `/admin` (`frontend/src/app/router/adminRoutes.tsx`, 333 Zeilen), `PageHeader` hat `description`. Betreiber-Einstellungen (`HERD_*`) sind in der Oberfläche nirgends zu sehen.
- **Hostinger:** Wurzel-`docker-compose.yml`, `.env.example`, `backend/tests/test_hostinger_compose.py`, `deploy/scripts/hostinger-smoke.sh`.
- **Versionen:** `backend/pyproject.toml` 1.0.0, Chart 1.0.0/1.0.0, `backend/alembic/RELEASED` `9e4b6d2f8a17`, Alembic-Kopf `c5e7a9b1d3f6`. Ein Tag `v1.0.0` wurde nie veröffentlicht.
- **Reste:** 23 Dateien über 300 Zeilen (Liste in Task 1; `frontend/src/lib/api-types.ts` ist erzeugt und ausgenommen). Der wacklige Test ist `frontend/src/features/spaces/SpacePages.test.tsx` „admin creates a team space and adds a group as editor“: allein 11 von 11 grün, im vollen Lauf unter Last gelegentlich rot (`.superpowers/sdd/m11/task-19-report.md`).
- **Fremde Quellen (geprüft am 17.12.2026 aus diesem Container, `git ls-remote` und flacher Klon gehen):**
  - `github.com/tt-a1i/archify` @ `694919b8b402137380e97b4f65f0f9ae244cf622`: Apache-2.0 (`LICENSE`, `NOTICE`), Version 3.3.5; das Skill liegt in `archify/`, Aufruf `node bin/archify.mjs finalize <type> <candidate.json> <output.html> --quality showcase --json` aus `archify/`, SVG über `bin/export-svg.mjs`; `finalize` prüft in einem echten Browser.
  - `github.com/anthropics/knowledge-work-plugins` @ `f25a35d97b8f776bae5361a19172c4d23b7694d6`: Wurzel-`LICENSE` Apache-2.0; 13 der 17 eigenen Plugin-Ordner tragen eine eigene `LICENSE`, `design`, `engineering`, `human-resources`, `operations`, `small-business` nicht (für sie gilt die der Wurzel); `partner-built/` (75 Skills, fünf Partner) hat je Partner eine eigene Lizenz. 181 eigene Skills, davon 141 nur eine `SKILL.md` ohne Beidateien; Größe Median 9,5 KB, größte 26 KB. Die Köpfe tragen teils `argument-hint` (hier ungültig), 55 Dateien nutzen Platzhalter `~~…` für Konnektoren und verweisen auf `CONNECTORS.md`.

## Entscheidungen dieses Plans

Ohne Rückfrage entschieden, jede mit Grund und Empfehlung. Was Jans Ziel ändern würde, steht zusätzlich unter „Fragen an Jan“; gebaut wird nach der Empfehlung.

1. **Demo laden darf nur die Eigentümerin** (`backup.manage`, der Wächter der Sicherung; jede andere Person, Admins eingeschlossen: 404 `backup.not_found`). *Grund:* Jan will es im Bereich „Sicherung“; das Laden legt Konten an und ist nur über eine Sicherung rückgängig zu machen; ein zweites Recht wäre ein Recht ohne zweiten Nutzer.
2. **Geladen wird im API-Prozess, über die öffentliche API im selben Prozess** (`httpx.ASGITransport` auf die laufende App, wie die Tests), als höchstens eine Aufgabe je Prozess (`demo/runner.DemoRunner`, Muster `ReplaceRunner`). Nicht im Worker, keine Warteschlange. *Grund:* Das Passwort der Demo-Personen darf nirgends gespeichert werden (eine Zeile für den Worker müsste es tragen und reiste in Sicherungen mit); die Bausteine bleiben, was sie sind (öffentliche API, also dieselben Rechte, Prüfungen, Audits und Ereignisse wie im Browser), es entsteht kein zweiter Schreibweg.
3. **Das Passwort der Demo-Personen tippt die Eigentümerin im Dialog** (die Passwortregeln der App, wie beim Anlegen einer Person). Es steht nur im Speicher der Aufgabe und als Hash an den drei Konten, nie in Zeile, Log, Audit, Outbox, Fehlertext oder Antwort. Als Admin handelt die Aufgabe mit einer **eigenen Sitzung der Eigentümerin** (`AuthService`, Gerätehinweis „Demo-Daten“), die sie im `finally` beendet; ihr Passwort wird nicht gebraucht (TOTP und OIDC stören nicht). *Grund:* Ein erzeugtes Passwort müsste nach einer minutenlangen Aufgabe „einmal gezeigt“ werden; das eigene ist einfacher und sicherer.
4. **Wann geladen werden darf:** nie, wenn die Demo schon da ist (eine `demo_load`-Zeile in `running` oder `done`, oder eine der drei Adressen `…@demo.example` existiert: 409 `demo.exists`); nie in der Wartung; nie ohne laufenden Worker-Nachweis (siehe 7). Auf einer **frischen** Installation (kein Ticket, keine Nachricht einer Person, kein Team- oder offener Bereich außer dem mitgelieferten, keine Seite außerhalb persönlicher Bereiche; Task 3 legt das mit einem Test gegen die Erstinstallation fest) genügt ein Bestätigen. Auf einer **nicht frischen** nur mit getippter Bestätigung `demo.example` **und** einer Sicherung unmittelbar davor, die gelingen muss (422 `demo.confirm_required`, 409 `demo.backup_required`, wenn `HERD_BACKUP_DIR` fehlt). *Grund:* Jan will testen können, auch auf einer Installation, die schon lebt; verhindert wird das Versehen, nicht der Wille.
5. **Entfernen heißt: die Sicherung von davor einspielen.** Es gibt kein gezieltes Löschen der Demo-Daten. Die Seite merkt sich das Archiv der Sicherung vor dem Laden (`demo_load.archive`) und bietet „Stand vor den Demo-Daten einspielen …“ über den bestehenden `ReplaceDialog` an (der sagt, dass alles seither verloren geht). Dazu **„Demo-Personen sperren“** (deaktiviert die drei Konten über `UserService.deactivate`, auditiert, umkehrbar in der Personenverwaltung). *Grund:* Kein Pfad löscht heute einen Bereich oder eine aktive Person; ein Löschweg über hundert Tabellen wäre das größte und gefährlichste Stück des Pakets. Die Sicherung ist der eine geprüfte Weg zurück, und der Dialog steht auf derselben Seite.
6. **Markierung:** Die Demo ist an `demo_load` und an der Domäne `demo.example` zu erkennen. Solange `demo_load.state = done` und eine Demo-Person aktiv ist, zeigt die Sicherungsseite einen Hinweis („Diese Installation enthält Demo-Daten mit Konten, deren Passwort du vergeben hast“) mit den beiden Auswegen aus 5. Keine Spalte an Fachzeilen. *Grund:* Regel 5 (kein Feld ohne Leser).
7. **Umfang beim Laden aus der Verwaltung:** Personen, „Team Nord“, Seiten, Kanäle, Direktnachricht, Seitendiskussion, Tickets, Sprints, Kalender. **Nicht:** MCP (schaltet einen Schalter um und zeigt ein Token nur einmal), OIDC, TOTP, Drive, Mail, CalDAV (alle nur gegen Stubs sinnvoll) und **keine Agentenläufe** (kosten Geld und enden nicht vorhersagbar). Ist ein Modell zugewiesen (`ai.use` für die Demo-Personen ableitbar), entstehen zwei Agenten **ohne Lauf** mit Mitgliedschaft in „Team Nord“ und zwei Skills aus der Bibliothek; sonst sagt das Ergebnis `agents: skipped`. Der Baustein der Seitendiskussion wartet wie bisher bis 60 s auf die Systemeinträge des Workers; kommen sie nicht: Fehler `demo.worker_missing`. *Grund:* nichts, was nach außen geht oder kostet, ohne dass es jemand so bestellt hat.
8. **Fehler und Abbruch:** Ein Fehler lässt stehen, was entstand (`state = failed`, `error_code`, `step`); die Seite sagt das und bietet die Sicherung von davor an. Stirbt der Prozess, bleibt `running`; `GET` liest eine `running`-Zeile, deren `started_at` älter als `STALE` (15 min) ist, als `interrupted` (abgeleitet beim Lesen wie `mail_draft.state_at`, keine Schleife). Ein zweites Laden nach `failed`/`interrupted` gibt es nur nach dem Einspielen (die Adressen existieren). *Grund:* ehrlich statt halb aufgeräumt.
9. **Schalter für Betreiber:** `HERD_DEMO_ENABLED` (Standard `true`, nur API). `false`: der Abschnitt fehlt, die Routen antworten 404 `backup.not_found`. In beiden Compose-Dateien und im Chart (`demo.enabled`), **nicht** im Hostinger-Stack (dort gilt der Standard; der einfachste Weg soll die Demo haben). *Grund:* Wer produktiv betreibt, kann die Möglichkeit ganz wegnehmen.
10. **Die Demo-Bausteine ziehen nach `backend/app/demo/`** (`git mv`, Importe angepasst, `scripts/demo_seed.py` bleibt als dünnes Kommando). *Grund:* `app` darf `scripts` nicht importieren, und `scripts` ist nicht im Image.
11. **Skill-Bibliothek: ja, aus `knowledge-work-plugins`, als ausgewählte und angepasste Kopie.** Die Lizenz (Apache-2.0) steht auf der Liste der erlaubten Lizenzen und erlaubt Weitergabe und Änderung unter Bedingungen, die wir erfüllen: Lizenztext beilegen, geänderte Dateien kennzeichnen, Herkunft nennen. Regeln:
    - Nur Anthropics eigene Plugin-Ordner; **nie** `partner-built/` (fremde Lizenzen, Marken, an Produkte gebunden). Nicht: `bio-research`, `cowork-plugin-management`, `pdf-viewer`, `enterprise-search` (ohne ihre Konnektoren sinnlos).
    - Nur Skills, die aus genau einer `SKILL.md` bestehen (ein Skill ist hier nur Text), die ohne Konnektor einen Nutzen haben und deren angepasster Text die Grenzen von `skills/format.py` hält.
    - **Höchstens 40**, quer über die Rollen (Produkt, Support, Marketing, Vertrieb, Daten, Personal, Betrieb, Technik, Gestaltung, Finanzen, Recht, Produktivität); die Liste steht im Manifest und geht durch das Review von Task 5.
    - Anpassung, mechanisch und im Skript festgehalten: Kopf auf `name`, `description`, `license: Apache-2.0`, `metadata` (Quelle, Commit) gekürzt; die Zeile zu `CONNECTORS.md` entfernt; Platzhalter `~~<Kategorie>` durch die neutrale Wendung der Tabelle in `adapt.py` ersetzt („your project tracker“ …); ein Skill, der danach noch `~~` oder einen Verweis auf eine Beidatei trägt, fällt heraus. Am Ende jeder Datei ein HTML-Kommentar mit Quelle, Commit und „modified for to-herd-cats-ai“ (Apache-2.0 Abschnitt 4 b).
    - Die Texte bleiben **englisch** (sie sind Anweisungen an ein Modell); das Manifest trägt je Skill Titel und Kurzbeschreibung in `de` und `en` für die Oberfläche.
    - *Rückfall:* Zeigt die Prüfung in Task 5 für einen Ordner eine andere Lizenz als Apache-2.0, fällt der Ordner heraus; bliebe nichts, schreibt Task 5 zwölf eigene Skills (Besprechungsnotiz, Ticket aus Gespräch, Seitenentwurf, Wochenbericht, Rückblick, Fehlerbericht, Anforderung, Entscheidungsvorlage, Kundenantwort, Übergabe, Zusammenfassung, Review) unter der Lizenz des Projekts, im selben Manifest.
12. **Die Bibliothek liegt im Image, nichts wird von selbst angelegt.** `backend/app/skill_library/` (`manifest.yaml`, `skills/<name>/SKILL.md`, `LICENSE`, `NOTICE`). Eine Person mit dem Recht, Skills des Ziels zu verwalten (`base.require_manage`: organisationsweit oder im Bereich), sieht die Bibliothek und **übernimmt** ausgewählte Skills; das ist ein gewöhnliches Anlegen durch sie (Autorin sie, Version 1, Audit). Zugewiesen wird wie immer von Hand. *Grund:* Ein Skill lenkt Agenten; was niemand gewählt hat, soll keiner bekommen. Keine Spalte für die Herkunft: „übernommen“ heißt, im Ziel gibt es einen aktiven Skill gleichen Namens; „abweichend“ heißt, sein Inhalt ist nicht der der Bibliothek (beim Lesen verglichen). „Auf den Stand der Bibliothek bringen“ ist eine gewöhnliche Änderung mit `version` (neue Skill-Version, 409 bei Konflikt). Ein vorhandener Name wird beim Übernehmen nie überschrieben (`exists`).
13. **Herkunft sichtbar:** Wurzel-`NOTICE` (Projekt, Bibliothek mit Quelle und Commit, Archify als Werkzeug der Diagramme), `backend/app/skill_library/NOTICE` (jede Datei mit Quellpfad und „geändert“), README-Abschnitt „Lizenz“; die Bibliotheksansicht nennt Quelle und Lizenz. Namen und Logos Dritter werben nicht (keine Marke in Titeln der Oberfläche). CI: `scripts/check_skill_library.py` im Job `licenses`.
14. **Diagramme mit Archify aus einem Klon außerhalb des Repositories**, fest auf dem Commit oben; im Repository liegen nur die Quellen (`docs/architektur/src/<name>.json`) und die Ausgaben (`docs/architektur/<name>.svg` und `.png`), **keine** HTML-Fassung (Größe; die Doku soll ohne Skript lesbar sein). Beschriftung deutsch. *Rückfall,* falls `finalize` im Container an der Browserprüfung scheitert: Chromium von Playwright aus `e2e/` zuweisen; hilft das nicht, `export-svg.mjs` allein; als Letztes Mermaid-Blöcke in den Dokumenten (GitHub zeichnet sie), und Task 10 meldet es.
15. **Betreiber-Einstellungen werden sichtbar, nicht änderbar:** neue Seite `/admin/system` (Eigentümer und Admins mit `audit.read`) zeigt aus einer festen Erlaubnisliste die wirksamen, **nicht geheimen** Werte (Version, öffentliche Adresse, Speicherart, ob Sicherungsverzeichnis, Geheimschlüssel, Virenprüfung, Ausgangs-Proxy gesetzt sind — nur ja/nein —, Grenzen und Intervalle) mit Erklärung und dem Namen der Variable, dazu der Verweis auf `docs/KONFIGURATION.md`. Geändert wird weiter nur in der Umgebung. *Grund:* A2 („leicht erreichbar für Nicht-Fachleute“) ist für alles, was in der Umgebung steht, sonst nicht erfüllbar; ändern in der Oberfläche hieße Zustand außerhalb der Umgebung (ADR 0007) und wäre ein eigenes Projekt.
16. **Eine Referenz aller Einstellungen:** `docs/KONFIGURATION.md`, nach Gebiet geordnet, je Einstellung Name, Standard, wer sie liest (API, Worker, Collab, Kommandos), Wirkung in einem Satz, wo sie in Compose, Chart und Hostinger steht. Ein Test liest die Felder aller `*Settings`-Klassen und die `HERD_*`-Namen in `collab/` und `app/stack/` und verlangt jede im Dokument; die Fachdokumente behalten ihre Abschnitte und verweisen dorthin.
17. **Dateigrenze 300 Zeilen wird geprüft** (`backend/tests/test_file_lengths.py` für `backend/app`, `frontend/src`, `collab`; Tests eingeschlossen; ausgenommen nur erzeugte Dateien, namentlich). *Grund:* Die Regel steht in CLAUDE.md und wurde 23-mal knapp gerissen; ohne Prüfung kommt es wieder.
18. **Die Fassung heißt 1.1.0, nicht 2.0.0.** *Grund:* Seit 1.0.0 ist nichts Unverträgliches dazugekommen: jede Migration ist gegen `9e4b6d2f8a17` verträglich (`check_migrations.py`), die API wurde nur erweitert, `docs/RELEASE-1.1.0.md` ist dafür vorbereitet und nennt die eine Rückroll-Einschränkung (R1-1). 2.0.0 hieße einen Bruch behaupten, den es nicht gibt, und verlangte ohne Not einen Vertrag-Schritt. Veröffentlicht wird **ein** Tag, `v1.1.0`; `v1.0.0` bleibt Geschichte im Repository (`docs/RELEASE-1.0.0.md`), ohne nachträgliches Tag.
19. **Die Abnahmen gegen echtes Google (J1, J6) halten die Freigabe nicht auf.** Sie stehen in der Freigabenotiz als „gegen Stubs belegt, gegen Google offen“. *Grund:* Sie brauchen Jans Konto und sind seit M10 als seine Prüfung geführt.
20. **Reviews:** nach jeder Aufgabe ein Review mit Fix-Welle (wie bisher); ein Modul-Review nach Teil A/B (Funktionen: Demo, Bibliothek, Systemseite); das **Gesamt-Review** (Fable) in Task 13 über die ganze App, nicht nur dieses Paket.

## Invarianten

- **S1** Kein Passwort, kein Sitzungscookie und kein Token der Demo-Aufgabe steht in Log, Audit, Outbox, `NOTIFY`, Fehlertext, Antwort, Metrik oder Zeile. Belegt durch `tests/test_private_path_demo.py` (durchsucht `audit_entry`, `event_outbox`, `demo_load`, die aufgezeichneten Logs und jede Antwort nach dem Passwort und dem Cookie).
- **S2** Die Demo entsteht nur über die öffentliche API (`app/demo` importiert kein Modul aus `app/modules` außer in `runner.py`, `service.py`, `repository.py`, `standing.py`; Test über die Importe).
- **S3** Wer kein `backup.manage` hat, erfährt nichts: jede Demo-Route antwortet wie ein unbekanntes Backup.
- **S4** Ein Skill der Bibliothek wird nie von selbst angelegt, zugewiesen oder überschrieben.
- **S5** Was die Bibliothek enthält, ist nicht vertrauenswürdiger als jeder andere Skill: Rahmung `<untrusted …>`, keine Rechte, keine Werkzeuge daraus.
- **S6** `/admin/system` gibt nur Werte der Erlaubnisliste aus; für jedes geheime oder dateigebundene Feld (`*_FILE`, Schlüssel, Passwörter, URLs mit Nutzerteil) höchstens „gesetzt“. Ein Test geht über **alle** Felder der Settings-Klassen und verlangt für jedes: gelistet oder mit Grund ausgenommen.
- **S7** Die Wurzel-`docker-compose.yml` erfüllt weiter jede Regel aus `tests/test_hostinger_compose.py`; dieses Paket fügt dort keine Variable hinzu.
- **S8** Kein SVG der Doku enthält `<script>`, `<foreignObject>`, Ereignisattribute oder eine externe Adresse.

## Fragen an Jan (nur was seine Ziele ändert)

Gebaut wird nach der Empfehlung; eine andere Antwort ändert nur die genannte Aufgabe.

- **F1 (Entscheidung 5):** Reicht „entfernen = Sicherung von davor einspielen“ plus „Demo-Personen sperren“? *Empfehlung: ja.* Ein gezieltes Löschen wäre ein eigenes Vorhaben nach 1.1.0.
- **F2 (Entscheidung 18):** 1.1.0 und nur ein Tag `v1.1.0`? *Empfehlung: ja.* Das Tag selbst und das Veröffentlichen (GHCR) setzt Jan.
- **F3 (Entscheidung 11):** Die Bibliothek bleibt englisch mit deutschen Titeln. *Empfehlung: ja*; eine Übersetzung der Texte wäre eine eigene, prüfpflichtige Arbeit.

## Global Constraints

- Postgres only; `org_id` an jeder Tabelle; `router → service → repository`; Dateien ≤ 300 Zeilen; jedes gespeicherte Feld hat einen getesteten Leser.
- Fehlerform `{"error": {"code", "message", "trace_id"}}`; neue Codes `demo.*`, `skill_library.*`, jeder mit de/en-Text (`errors.test.ts` der jeweiligen Funktion).
- Jede Liste paginiert (`limit` ≤ 100, `cursor`); jede Schreibroute `COUNTED` oder mit Grund ausgenommen (`tests/test_write_limit_routes.py`); Wächter in `tests/route_table.py`.
- Jeder Text der Oberfläche über i18n, `de` Standard, `en` vollständig (`node scripts/check-i18n.mjs`); Anzeige nur aus `/auth/me` und `my_role`.
- Eine Migration (`demo_load`), auf `c5e7a9b1d3f6`, nur erweiternd; Aufbewahrungsregel in `core/retention.py`.
- Laufzeit-Lizenzen nur von der Liste in CLAUDE.md; keine neue Abhängigkeit.
- Neue Einstellung `HERD_DEMO_ENABLED`: beide Compose-Dateien, Chart (Werte, Schema, Helfer, Chart-Regel), `docs/KONFIGURATION.md`, `docs/SICHERUNG.md`.
- Commit-Nachrichten `<area>: <imperative summary>`, englisch; nie pushen; CLAUDE.md ändert nur Task 14 (Abschluss).

## Review Focus

Die fünf Fälle, die das Paket nahelegt und die am ehesten jemanden treffen; jeder hat seinen Test in der genannten Aufgabe.

1. **Laden ohne laufenden Worker** (nur API gestartet): Erwartet wird ein klarer Fehler `demo.worker_missing` nach höchstens 60 s, `state = failed`, kein hängender Dialog, die Sicherung von davor angeboten. → Task 3, `test_without_a_worker_the_load_fails_and_says_so`.
2. **Der Prozess endet mitten im Laden** (Deploy, Absturz): Erwartet wird, dass die Seite nach 15 min „abgebrochen“ zeigt statt ewig „läuft“, und dass ein neuer Versuch mit `demo.exists` erklärt, was zu tun ist. → Task 3, `test_a_load_left_running_reads_as_interrupted`.
3. **Ein Skill gleichen Namens existiert schon mit eigenem Inhalt:** Erwartet wird `exists`, nichts überschrieben, die Ansicht zeigt „abweichend“ und ändert nur auf ausdrücklichen Wunsch mit `version`. → Task 6, `test_an_own_skill_of_the_same_name_is_never_overwritten`.
4. **Eine Einstellung kommt später hinzu und niemand dokumentiert sie**, oder ein Geheimnis rutscht in die Systemseite: → Task 9 `test_every_setting_is_documented`, Task 8 `test_every_settings_field_is_listed_or_exempt`.
5. **Doppelklick und zwei Eigentümerinnen zugleich** auf „Demo-Daten laden“: genau ein Lauf, der zweite 409 `demo.running`; auch über zwei API-Knoten (die Zeile entscheidet, nicht der Prozess). → Task 3, `test_two_loads_at_once_start_one` (auf `real_db`).

---

## Aufgaben

### Task 1: Aufräumen — wackliger Test und Dateigrenze (A7)

**Files:**
- Create: `backend/tests/test_file_lengths.py`
- Modify: `frontend/src/features/spaces/SpacePages.test.tsx` und, je nach Ursache, `frontend/src/test/render.tsx` oder die betroffene Komponente
- Split (jede über 300 Zeilen, Stand `53325ff`): `backend/app/modules/agents/toolbox/base.py` (334), `backend/app/core/egress.py` (320), `backend/app/modules/mail/wire/imap_lines.py` (318), `backend/app/modules/messaging/service.py` (315), `backend/app/web/public.py` (311), `backend/app/modules/calendars/ical/times.py` (307), `backend/app/modules/agents/toolbox/ticket_tools.py` (307), `backend/app/modules/tickets/repository.py` (305), `backend/app/modules/messaging/notification_repository.py` (304), `backend/app/modules/calendars/sync/account_repository.py` (303), `backend/app/modules/agents/service.py` (303), `backend/app/modules/messaging/models.py` (302), `backend/app/modules/calendars/sync/models.py` (302), `backend/app/modules/messaging/activity_schemas.py` (301); `frontend/src/app/router/adminRoutes.tsx` (333), `frontend/src/features/calendars/event/EventView.tsx` (310); Tests `frontend/src/features/messaging/live.test.ts` (363), `approvals/Approvals.test.tsx` (334), `messaging/Conversation.test.tsx` (322), `calendars/event/EventView.test.tsx` (315), `automations/AutomationDetail.test.tsx` (314), `spaces/SpacePages.test.tsx` (308)

**Interfaces:**
- Produces: `adminRoutes.tsx` behält den Export, den `app/router` heute nutzt; die KI- und Agenten-Routen ziehen nach `app/router/adminAiRoutes.tsx` (Tasks 4, 6 und 8 hängen ihre Routen danach an). Jede geteilte Python-Datei behält ihre öffentlichen Namen am alten Ort als Re-Export **nur**, wo ein Importgrenzen-Test den Ort nennt; sonst werden die Importe umgestellt.

- [ ] **Schritt 1: Den wackligen Test nachstellen** (Skill systematic-debugging). `cd frontend && for i in $(seq 1 50); do npx vitest run src/features/spaces/SpacePages.test.tsx --reporter=dot || break; done`, einmal allein und einmal, während `npm test` in einem zweiten Terminal läuft und `stress-ng --cpu 4` (oder `yes > /dev/null` viermal) die Kerne belegt. Erwartet: mindestens ein Fehlschlag unter Last; die Meldung festhalten (Zeitlimit des Tests oder ein `findBy…` nach 1.000 ms).
- [ ] **Schritt 2: Ursache beheben, nicht das Limit.** Zu prüfen in dieser Reihenfolge: ein `getBy…` direkt nach einem Klick, wo ein `findBy…` hingehört; eine Erwartung auf den Router, bevor die Navigation fertig ist; Tippen Zeichen für Zeichen in einem Test, dessen Gegenstand nicht das Tippen ist (`user.type` → `user.paste` bzw. `fireEvent.change`); zuletzt erst ein eigenes Zeitlimit für diesen einen Test. Die Ursache steht im Commit.
- [ ] **Schritt 3: Belegen.** Dieselbe Schleife unter Last: 50 von 50 grün.
- [ ] **Schritt 4: Den Längentest schreiben** (er schlägt mit den 22 Dateien fehl):

```python
LIMIT = 300
ROOTS = ("backend/app", "frontend/src", "collab")
GENERATED = {"frontend/src/lib/api-types.ts"}  # npm run generate:api

def test_no_source_file_is_longer_than_the_limit() -> None:
    assert too_long(ROOTS, LIMIT, GENERATED) == []
```

  `too_long` listet `.py`, `.ts`, `.tsx`, `.mjs` ohne `node_modules` und `dist` als `"<pfad> (<zeilen>)"`.
- [ ] **Schritt 5: Jede Datei nach Verantwortung teilen**, eine je Commit-Gruppe (Backend je Modul, Frontend je Funktion); nach jeder Gruppe `uv run pytest -q <betroffene Tests>` bzw. `npx vitest run <ordner>`, dazu `ruff`, `mypy`, `npm run lint`, `npm run typecheck`. Kein Verhalten ändert sich; kein Test wird inhaltlich geändert, nur verschoben.
- [ ] **Schritt 6:** Ganzer Lauf Backend und Frontend grün; `test_file_lengths` grün. Commit `chore: hold every source file to 300 lines` (und davor `test: fix the SpacePages flake (<cause>)`).

### Task 2: Demo-Bausteine ins Image (`app/demo`) (A1)

**Files:**
- Move: `backend/scripts/demo_{ai,ai_model,api,automations,build,calendar,drive,mail,mcp,messaging,oidc,pages,sprints,summary,tickets,totp}.py` → `backend/app/demo/{…ohne Vorsilbe}.py` (`git mv`), `backend/app/demo/__init__.py` leer
- Modify: `backend/scripts/demo_seed.py` (nur noch das Kommando), `backend/tests/test_demo_*.py` (Importe), `README.md`/Doku-Stellen, die `scripts/demo_*.py` nennen
- Create: `backend/tests/test_demo_imports.py`

**Interfaces:**
- Produces: `app.demo.build.seed(connect, *, admin: httpx.AsyncClient | None = None, admin_email: str = "", admin_password: str = "", people_password: str, settle, wait_seconds: float = 60, parts: frozenset[str] = ALL_PARTS, …wie bisher) -> Seeded`. Neu: `admin` (ein schon angemeldeter Client; dann werden `admin_email`/`admin_password` nicht benutzt) und `parts` aus `PARTS = ("pages", "messaging", "tickets", "sprints", "ai", "automations", "mcp", "oidc", "calendar", "drive", "mail", "totp")`; ein ausgelassener Teil wird nicht gebaut, Teile, die ihn brauchen, auch nicht (`sprints` braucht `tickets`, `automations` braucht `ai`). `app.demo.build.PEOPLE`, `DemoExists`, `app.demo.api.DemoFailed` unverändert.

- [ ] **Schritt 1:** `tests/test_demo_imports.py` schreiben: `test_the_demo_only_speaks_http` (kein Modul unter `app/demo` importiert `app.modules`, `app.core.db` oder `sqlalchemy`; Ausnahmenliste leer, Task 3 trägt seine vier Dateien ein) und in `test_demo_seed.py` `test_seed_takes_a_signed_in_admin_and_leaves_parts_out` (`seed(connect, admin=<Client>, people_password=…, parts=frozenset({"pages", "messaging"}))`: `Seeded.tickets.numbers == {}`, `Seeded.calendar` leer, zwei Kanäle da). Lauf: rot (Modul fehlt).
- [ ] **Schritt 2:** Verschieben, Importe umstellen, `admin` und `parts` einbauen. `scripts/demo_seed.py` importiert aus `app.demo`.
- [ ] **Schritt 3:** `uv run pytest tests/test_demo_*.py -q` grün, `ruff`, `mypy app scripts`; `docker build` ist nicht nötig, aber `python -c "import app.demo.build"` in einer Umgebung ohne `scripts` im Pfad.
- [ ] **Schritt 4:** Commit `demo: move the demo's builders into the app package`.

### Task 3: Demo-Daten laden — Backend (A1)

**Files:**
- Create: `backend/app/demo/{models,repository,standing,service,runner,router,schemas,idle_agents}.py` (`idle_agents.build(admin, *, space_id, skills: tuple[str, ...]) -> list[str]`: zwei Agenten über die öffentliche API mit Stufe, Mitgliedschaft und zugewiesenen Skills, nie ein Lauf), `backend/alembic/versions/<rev>_demo_load.py`, `backend/app/core/config_demo.py`
- Modify: `backend/app/web/public.py` (Router, `DemoRunner` in der Lebensspanne wie `ReplaceRunner`: `stop()` beim Ende), `backend/app/core/config.py` (Mixin), `backend/app/core/retention.py` (`demo_load`: `Keep`), `backend/tests/route_table.py`, `backend/tests/test_write_limit_routes.py` (Ausnahme mit Grund: eine Eigentümer-Aktion, höchstens eine zugleich), `deploy/compose/compose.yml`, `compose.nodes.yml`, Chart (`values.yaml`, Schema, `_helpers.tpl`, `deploy/helm/scripts/chart-rules-admin.sh`), `docs/SICHERUNG.md` (Abschnitt „Demo-Daten“)
- Test: `backend/tests/factories_demo.py`, `test_demo_load.py`, `test_demo_load_refusals.py`, `test_demo_load_races.py` (`real_db`), `test_private_path_demo.py`, `test_demo_settings_deploy.py`

**Interfaces:**
- Consumes: Task 2 (`seed(..., admin=, parts=)`), `backups.guard.require_backup_manage`, `backups.service.BackupService.request`, `backups.live.tell_managers`, `users` (`UserService.deactivate`), `audit.recorder.record`/`record_system`, `core.clock`.
- Produces:
  - Tabelle `demo_load` (eine je Organisation, `uq_demo_load_org`): `id`, `org_id`, `state` (`running|done|failed`), `step` (≤ 32, der laufende Teil aus `PARTS` oder `backup`/`people`), `requested_by` (Person), `started_at`, `finished_at`, `error_code` (≤ 64), `archive` (Dateiname der Sicherung davor oder NULL), `agents` (`made|skipped`, NULL bis entschieden).
  - `GET /api/admin/demo` → `DemoOut {enabled: true, fresh: bool, backup_possible: bool, load: DemoLoadOut | null, people: [{id, name, active}]}`; `DemoLoadOut {state: running|done|failed|interrupted, step, started_at, finished_at, error_code, archive, agents, requested_by: {id, name}}`.
  - `POST /api/admin/demo` Body `DemoLoadIn {people_password: SecretStr, confirm: str | None}` → 202 `DemoLoadOut`.
  - `POST /api/admin/demo/lock-people` → 200 `DemoOut` (deaktiviert die aktiven Demo-Personen).
  - Codes: `demo.exists`, `demo.running`, `demo.confirm_required` (422), `demo.backup_required` (409), `demo.password_invalid` (422, mit dem Code der Passwortprüfung in `details.reason`), `demo.backup_failed`, `demo.worker_missing`, `demo.step_failed` (mit `details.step`, nie der Text der API-Antwort), `demo.interrupted`.
  - Audit: `demo.load_requested` (wer, `fresh`, `archive`), `demo.loaded` (System; Zahl der Personen, `agents`), `demo.load_failed` (System; `step`, Code), `demo.people_locked` (Zahl). Live: `backup.changed` an die Eigentümer bei jedem Zustandswechsel und Schritt.
  - `HERD_DEMO_ENABLED` (`Settings.demo_enabled: bool = True`).
  - `demo/standing.Standing(fresh: bool, tickets: int, messages: int, spaces: int, pages: int)` und `async def standing(session, org_id) -> Standing` (SQL in `repository.py`).
  - `demo/runner.DemoRunner(app_of: Callable[[], ASGIApp])` mit `claim() -> Claim` (`DemoBusy`), `Claim.start(org_id, load_id, owner_id, people_password)`, `stop()`.

- [ ] **Schritt 1: Migration und Modell, Test zuerst.** `test_demo_load.py::test_the_table_holds_one_load_per_organisation` (zweite Zeile derselben Organisation: `IntegrityError`); `tests/test_retention.py` wird rot ohne Regel. Migration schreiben, `uv run python -m scripts.check_migrations` grün.
- [ ] **Schritt 2: Der Wächter.** `test_demo_load_refusals.py`: `test_an_admin_learns_nothing` (Admin ohne Eigentum: alle drei Routen 404 `backup.not_found`, Form und Text wie `GET /api/admin/backups/x`), `test_switched_off_there_is_nothing` (`HERD_DEMO_ENABLED=false`: 404 auch für die Eigentümerin), `test_in_maintenance_it_answers_like_everything` (503 `maintenance.active`).
- [ ] **Schritt 3: Frisch oder nicht.** `test_a_fresh_installation_counts_as_fresh` (die Erstinstallation der Tests nach dem Bootstrap: `fresh is True`; je ein Ticket, eine Nachricht einer Person, ein Team-Bereich, eine Seite in „Allgemein“ macht `False`; persönliche Bereiche, Systemnachrichten und Standardkalender nicht). `standing` implementieren; ein Statement je Zahl, auf die Organisation begrenzt.
- [ ] **Schritt 4: Die Weigerungen vor dem Start.** `test_a_weak_password_is_refused_before_anything` (422 `demo.password_invalid`, keine Zeile), `test_not_fresh_needs_the_typed_word` (ohne `confirm == "demo.example"` 422 `demo.confirm_required`), `test_not_fresh_needs_a_backup_place` (ohne `HERD_BACKUP_DIR` 409 `demo.backup_required`), `test_a_second_load_is_refused` (Zeile `done` oder eine Adresse `…@demo.example` vorhanden: 409 `demo.exists`).
- [ ] **Schritt 5: Der Lauf.** `factories_demo.py`: Fixture `demo_bench` (Eigentümerin, laufender In-Prozess-Worker wie in `test_demo_seed.py`, `DemoRunner` auf der Test-App, `wait(load)` bis zum Ende). `test_demo_load.py::test_the_owner_loads_the_demo` : 202, danach `state == "done"`, die drei Personen können sich mit dem Passwort anmelden, „Team Nord“ hat Seiten, Kanäle, Tickets, Sprints und einen Kalender, `mcp`-Schalter unverändert, keine Verbindung zu Drive, Mail oder OIDC, Audit `demo.load_requested` und `demo.loaded`, die eigene Sitzung der Aufgabe ist beendet (die Sitzungsliste der Eigentümerin zeigt kein Gerät „Demo-Daten“). `service.load` implementieren: Wächter → Schalter → Passwortprüfung → `standing` → Zeile einfügen (`running`, der eindeutige Index entscheidet das Rennen: 409 `demo.running`) → Audit → Commit → `Claim.start`. `runner`: (1) wenn eine Sicherung verlangt oder möglich ist: `BackupService.request`, warten bis `ok` (höchstens `BACKUP_WAIT` 15 min, sonst `demo.backup_failed`), `archive` merken; (2) Sitzung der Eigentümerin anlegen, Client mit `ASGITransport` und dem Cookie; (3) `seed(connect, admin=…, people_password=…, settle=nothing, parts=UI_PARTS)` mit `UI_PARTS = {"pages", "messaging", "tickets", "sprints", "calendar"}`, vor jedem Teil `step` schreiben und `tell_managers`; (4) Agenten ohne Lauf, wenn ein Modell zugewiesen ist (Task 6 liefert die zwei Bibliotheks-Skills nach; bis dahin ohne Skills), sonst `agents = skipped`; (5) `done` bzw. `failed` mit Code; `finally`: Sitzung beenden, Clients schließen.
- [ ] **Schritt 6: Die Fälle des Review-Fokus.** `test_without_a_worker_the_load_fails_and_says_so` (Bench ohne Worker, `wait_seconds` auf 0,2 gesetzt: `failed`, `demo.worker_missing`, `step == "messaging"`, Audit `demo.load_failed`); `test_a_load_left_running_reads_as_interrupted` (Zeile `running` mit `started_at` 16 min alt an einer `SettableClock`: `GET` zeigt `interrupted`, `POST` 409 `demo.exists`); `test_a_failed_backup_loads_nothing` ; `test_demo_load_races.py::test_two_loads_at_once_start_one` (zwei Anfragen gleichzeitig auf `real_db`: 202 und 409 `demo.running`, eine Zeile).
- [ ] **Schritt 7: Sperren.** `test_locking_deactivates_the_demo_people_only` (drei deaktiviert, ihre Sitzungen beendet, niemand sonst berührt, Audit mit der Zahl; ein zweiter Aufruf ändert nichts und ist 200).
- [ ] **Schritt 8: Der private Pfad.** `test_private_path_demo.py::test_the_password_and_the_session_appear_nowhere`: nach einem gelungenen und einem gescheiterten Lauf steht weder das Passwort noch der Wert des Sitzungscookies in `audit_entry`, `event_outbox`, `demo_load`, `notification`, den mit `caplog` gesammelten Logs oder einer Antwort; `repr(DemoLoadIn(...))` zeigt es nicht.
- [ ] **Schritt 9: Einstellung ausrollen.** `test_demo_settings_deploy.py` (Muster `test_m11_settings_deploy.py`): `HERD_DEMO_ENABLED` in beiden Compose-Dateien am API-Dienst, im Chart `demo.enabled` mit Standard `true` gleich dem Code, **nicht** in der Wurzel-`docker-compose.yml`. `helm lint`, `check_values.py`, `check-chart-rules.sh`.
- [ ] **Schritt 10:** `npm run generate:api` im Frontend (Typen), ganzer Backend-Lauf, `ruff`, `mypy`. `docs/SICHERUNG.md` „Demo-Daten“ (was entsteht, was nicht, die Wege zurück, der Schalter). Commit `demo: load the demo data from the administration`.

### Task 4: Demo-Daten laden — Oberfläche und Browsertest (A1)

**Files:**
- Create: `frontend/src/features/backup/demo/{DemoSection,DemoLoadDialog,DemoProgress,DemoNotice,queries,steps}.ts(x)`, `frontend/src/features/backup/demo/Demo.test.tsx`, `e2e/tests/demo-data.spec.mjs`, `e2e/tests/demo-helpers.mjs`
- Modify: `frontend/src/features/backup/BackupPage.tsx` (Abschnitt unter den Archiven), `frontend/src/features/backup/codes.ts`, `frontend/src/locales/{de,en}/backup.json` (Schlüssel `backup.demo.*`, `errors.demo.*`), `frontend/src/features/messaging/live.ts` (bei `backup.changed` auch den Demo-Schlüssel)

**Interfaces:**
- Consumes: Task 3 (`GET|POST /api/admin/demo`, `POST …/lock-people`, Codes), `ReplaceDialog` (unverändert, mit `demo.load.archive`).
- Produces: `useDemo()`, `useLoadDemo()` (`gcTime: 0`: das Passwort verlässt den Speicher mit dem Dialog), `useLockDemoPeople()`; `steps.stepLabel(step, t)`.

- [ ] **Schritt 1:** `Demo.test.tsx`, erst rot: `the section is absent when the API answers 404`; `a fresh installation asks only for the password` (Feld `type=password`, `autocomplete=new-password`, leer; kein Bestätigungsfeld); `a living installation asks for the typed word and says a backup comes first` (Knopf gesperrt, bis `demo.example` getippt ist; der Text nennt die Sicherung); `the dialog says what is made and what is not` (Liste: drei Personen mit Adressen, „Team Nord“, Seiten, Nachrichten, Tickets, Kalender; „keine Verbindung nach außen, keine Agentenläufe“); `while it runs the step is named and nothing can be started`; `done shows the three accounts, the lock button and the way back`; `failed shows the code in words, the step and the way back`; `interrupted says so`; `a 409 demo.running reloads the state`; jeder `demo.*`-Code des Backends hat einen Text (Erweiterung von `features/backup/errors.test.ts` bzw. neu nach dem Muster von `features/drive/errors.test.ts`).
- [ ] **Schritt 2:** Umsetzen. Zustände laden/leer/Fehler; Fokus: der Dialog gibt ihn an den Knopf zurück, nach dem Start an die Überschrift des Abschnitts (`role="status"` für den Fortschritt). Kontrast und Tastatur wie die übrige Seite.
- [ ] **Schritt 3:** `npm run lint && npm run typecheck && npm test && node scripts/check-i18n.mjs && npm run check:api` grün.
- [ ] **Schritt 4:** `e2e/tests/demo-data.spec.mjs`: die Eigentümerin öffnet „Sicherung“, lädt die Demo (die e2e-Installation ist nicht frisch: getipptes Wort, Sicherung davor), wartet auf „Fertig“ (bis 4 min, auf das Element, kein Schlaf), meldet sich als Anna an und sieht „Team Nord“ mit Tickets und dem Kalender; zurück als Eigentümerin „Demo-Personen sperren“: Annas Anmeldung scheitert. Der ganze e2e-Lauf bleibt grün (die Demo-Adressen kollidieren mit keinem anderen Spec; wenn doch ein Spec Gesamtzahlen prüft, wird der Spec auf seine eigenen Daten eingeengt, nicht die Demo).
- [ ] **Schritt 5:** Commit `backup: offer the demo data in the administration`.

### Task 5: Skill-Bibliothek — Inhalt, Lizenz, Prüfung (A5)

**Files:**
- Create: `backend/app/skill_library/{__init__.py,manifest.yaml,LICENSE,NOTICE}`, `backend/app/skill_library/skills/<name>/SKILL.md` (≤ 40), `backend/scripts/skill_library_adapt.py` (einmaliges Ableiten aus einem Klon, Entwicklungszeit), `backend/scripts/check_skill_library.py`, `NOTICE` (Wurzel), `backend/tests/test_skill_library_files.py`
- Modify: `.github/workflows/ci.yml` (Job `licenses`: `uv run python scripts/check_skill_library.py`), `README.md` (Abschnitt „Lizenz“), `Dockerfile` nur falls `*.md`/`*.yaml` unter `app/` ausgeschlossen wären (prüfen: `.dockerignore`)

**Interfaces:**
- Produces: `manifest.yaml`:

```yaml
source:
  repository: https://github.com/anthropics/knowledge-work-plugins
  commit: f25a35d97b8f776bae5361a19172c4d23b7694d6
  license: Apache-2.0
skills:
  - name: competitive-brief          # = Ordnername = `name` im Kopf
    category: product                # product|support|marketing|sales|data|people|operations|engineering|design|finance|legal|productivity
    path: product-management/skills/competitive-brief/SKILL.md
    upstream_sha256: <hex>
    sha256: <hex der angepassten Datei>
    title: {de: "Wettbewerbsübersicht", en: "Competitive brief"}
    summary: {de: "…≤ 200 Zeichen", en: "…"}
```

  und `scripts/skill_library_adapt.py --from <klon> --commit <sha> [--check]` (leitet jede Datei des Manifests neu ab; `--check` vergleicht mit dem Bestand, Ausgang 1 bei Abweichung; braucht den Klon, läuft nicht in CI), `scripts/check_skill_library.py` (ohne Netz; Ausgang 1 mit einer Zeile je Befund).

- [ ] **Schritt 1: Lizenz belegen.** Klon nach `/tmp/kwp` auf dem Commit oben (eigenes leeres Verzeichnis; Skripte nicht von dort starten, Python mit `-I`). Für die Wurzel und jeden Ordner, aus dem gewählt wird: `LICENSE` ist der Text der Apache-Lizenz 2.0 (Vergleich des normalisierten Textes mit `backend/app/skill_library/LICENSE`, die aus der Wurzel stammt; Abweichungen nur im Copyright-Anhang), keine Datei `NOTICE` mit zusätzlichen Pflichten, kein Lizenzvermerk im Kopf einer gewählten `SKILL.md`, der etwas anderes sagt. Ergebnis als Tabelle in den Bericht der Aufgabe. Fällt ein Ordner durch: Rückfall nach Entscheidung 11.
- [ ] **Schritt 2: Den Prüfer zuerst** (`test_skill_library_files.py`, rot ohne Dateien): `test_every_listed_skill_is_a_valid_skill_here` (`format.parse_skill_md` nimmt jede Datei; `ignored` ⊆ `{"license", "metadata"}`; Name = Ordner = Manifest), `test_the_hashes_match`, `test_no_file_is_unlisted_and_none_is_missing`, `test_no_placeholder_or_side_file_is_left` (kein `~~`, kein `CONNECTORS.md`, kein relativer Link auf eine Datei), `test_every_file_says_where_it_comes_from` (der Schlusskommentar mit Repository, Commit, Pfad und „modified“), `test_the_notice_names_every_file`, `test_at_most_forty_and_every_category_known`, `test_titles_and_summaries_in_both_languages` (1–80 bzw. 1–200 Zeichen), `test_no_partner_folder_is_a_source`. `check_skill_library.py` führt dieselben Prüfungen als Kommando aus (eine Funktion `problems(root) -> list[str]`, die Tests rufen sie).
- [ ] **Schritt 3: Auswählen** nach Entscheidung 11 (Kriterien dort); die Liste mit einem Satz Begründung je Skill und der Liste der verworfenen Kandidaten mit Grund in den Bericht. Ausgewogen: aus keiner Kategorie mehr als sechs.
- [ ] **Schritt 4: Ableiten** mit `skill_library_adapt.py` (Kopf kürzen, Zeile zu `CONNECTORS.md` streichen, Platzhalter nach der Tabelle `REPLACEMENTS` im Skript ersetzen, Schlusskommentar anhängen, Hashes ins Manifest). Jede abgeleitete Datei wird einmal ganz gelesen (Review-Auftrag: ergibt der Text ohne Konnektor Sinn, verlangt er nichts, was ein Agent hier nicht kann, enthält er keine Anweisung, die Rechte oder Freigaben berührt).
- [ ] **Schritt 5:** `NOTICE` (Wurzel und Bibliothek), README „Lizenz“. `uv run pytest tests/test_skill_library_files.py`, `uv run python scripts/check_skill_library.py` grün; `scripts/check_licenses.py` unverändert grün. Commit `skills: ship a library of skills adapted from knowledge-work-plugins`.

### Task 6: Skill-Bibliothek — übernehmen und anzeigen (A5)

**Files:**
- Create: `backend/app/modules/skills/{library,library_router,library_schemas}.py`, `backend/tests/test_skill_library.py`, `test_skill_library_sight.py`; `frontend/src/features/skills/library/{LibraryDialog,LibraryList,LibraryPreview,queries,state}.ts(x)`, `Library.test.tsx`
- Modify: `backend/app/web/public.py`, `tests/route_table.py`, `frontend/src/features/skills/{SkillToolbar,SpaceSkillsView}.tsx`, `locales/{de,en}/skills.json`, `backend/app/demo/` (der Agenten-Schritt aus Task 3 übernimmt zwei Skills), `docs/AGENTEN.md` (Abschnitt „Skill-Bibliothek“), `e2e/tests/proposals-skills.spec.mjs` (ein Fall)

**Interfaces:**
- Consumes: Task 5 (`app/skill_library`), `SkillService.create/update`, `base.require_manage`, `base.gate`, `format.parse_skill_md`.
- Produces:
  - `library.Library` (liest Manifest und Dateien einmal je Prozess, unveränderlich): `entries() -> tuple[Entry, ...]`, `get(name) -> Entry | None`; `Entry(name, category, title: dict, summary: dict, description, content, source_path)`.
  - `GET /api/skill-library?space_id=&category=&limit=&cursor=` → `Page[LibraryEntryOut {name, category, title, summary, description, state: available|adopted|differs, skill_id | null, skill_version | null}]` (nach Name; `state` gegen die aktiven Skills des Ziels: organisationsweit bei fehlender `space_id`).
  - `GET /api/skill-library/{name}` → `LibraryEntryDetailOut` (dazu `content`, `source {repository, commit, path, license}`).
  - `POST /api/skill-library/adopt` Body `{names: [1..40], space_id: uuid | null}` → `{adopted: [{name, skill_id}], skipped: [{name, reason: exists|unknown|archived}]}` (`COUNTED`; je Skill ein Savepoint).
  - `POST /api/skill-library/{name}/refresh` Body `{skill_id, version}` → `SkillOut` (Inhalt und Beschreibung auf den Stand der Bibliothek, neue Version; 409 `skill.version_conflict`, 422 `skill_library.name_mismatch`).
  - Rechte: lesen und übernehmen, wer die Skills des Ziels verwaltet (`require_manage`); ohne `ai.use` 404 wie jede Skill-Route; ein nicht lesbarer Bereich 404. Audit `skill.library_adopted` (Namen, Ziel), `skill.updated` wie bisher.

- [ ] **Schritt 1:** `test_skill_library.py`, rot: `test_the_list_pages_and_says_what_is_adopted`, `test_adopting_makes_ordinary_skills_by_the_adopter` (Autorin sie, Version 1, im Ziel, nicht zugewiesen, Audit), `test_an_own_skill_of_the_same_name_is_never_overwritten` (eigener Skill `competitive-brief` mit anderem Inhalt: `skipped … exists`, Inhalt unverändert, `state == "differs"`), `test_an_archived_skill_of_the_name_is_skipped_as_archived`, `test_refresh_writes_a_new_version_at_the_given_version` (409 bei alter Version), `test_refresh_refuses_a_skill_of_another_name`, `test_unknown_names_are_skipped_not_fatal`, `test_adopting_into_a_space_needs_its_rights` .
- [ ] **Schritt 2:** `test_skill_library_sight.py`: ohne `ai.use` 404 `skill.not_found`-gleich auf allen vier Routen; ein Bereichsmoderator sieht die Bibliothek für seinen Bereich, nicht organisationsweit (403 wie beim Anlegen); fremder Bereich 404; `tests/test_hostile_cursors.py` nimmt die Liste auf.
- [ ] **Schritt 3:** Umsetzen (`library.py` rein, `library_router.py` dünn; kein SQL im Dienst: Namen und Inhalte des Ziels über `SkillRepository`).
- [ ] **Schritt 4:** Frontend, Test zuerst (`Library.test.tsx`): „Aus Bibliothek …“ in der Werkzeugleiste nur mit dem Verwaltungsrecht; Liste nach Kategorie mit deutschem Titel und Kurztext, Zustand als Wort („übernommen“, „weicht ab“); Vorschau zeigt den englischen Text als Markdown ohne HTML, Quelle und Lizenz; Mehrfachauswahl, Ergebnis in `role="status"` mit jedem übersprungenen Namen und Grund in Worten; „Auf Bibliotheksstand bringen …“ fragt nach und lädt bei 409 neu. Lade-, Leer- und Fehlerzustand.
- [ ] **Schritt 5:** Demo: der Agenten-Schritt übernimmt `REVIEW_SKILLS` (zwei Namen aus dem Manifest, im Test gegen das Manifest geprüft) organisationsweit und weist sie zu; `test_demo_load.py::test_with_a_model_two_idle_agents_carry_library_skills` (kein `run`, keine `usage_record`).
- [ ] **Schritt 6:** e2e-Fall: Verwalterin übernimmt zwei Skills, weist einen einem Agenten zu, der Skill steht in dessen Ansicht. Alle Prüfbefehle, `generate:api`. Commit `skills: adopt skills from the shipped library`.

### Task 7: Durchgang Konfiguration und Hilfetexte — die Liste (A2)

**Files:**
- Create: `docs/superpowers/reviews/2026-12-17-konfiguration-und-hilfe.md` (die Liste; die erste Datei in diesem Ordner)

**Interfaces:**
- Produces: eine Tabelle je Verwaltungs- und Einstellungsseite mit den Spalten `Seite | Element | Art (Schalter, Feld, Aktion, Zustand) | Erreichbar über | Hilfetext da? | Befund | Schwere (fehlt, unklar, versteckt, ok) | Vorschlag (de-Text)`; dazu eine zweite Tabelle „Einstellungen der Umgebung“ (jedes Feld der `*Settings`-Klassen: Name, Standard, wo dokumentiert, ob für Nicht-Fachleute verständlich beschrieben, ob auf `/admin/system` zu zeigen: ja, nur „gesetzt“, nein mit Grund). Task 8 und 9 arbeiten sie ab.

- [ ] **Schritt 1: Inventar aus dem Code**, nicht aus dem Gedächtnis: alle Routen unter `/admin`, dazu `/profile`, die Bereichseinstellungen (Mitglieder, KI-Richtlinie, Kalender, Drive, Postfächer, Skills), `/calendar/accounts`, `/ai/*`, Automationen; je Seite jedes `Switch`, `Select`, `Input`, jede Aktion mit Folgen (löschen, trennen, sperren, einspielen). Hilfsmittel: `grep -rn "<Switch\|<Select\|<Input\|<Textarea" frontend/src/features` und die Routentabelle.
- [ ] **Schritt 2: Ansehen** in der laufenden App (Skill `run`; mit den Demo-Daten per Kommando, da Task 4 noch nicht gemischt sein muss) als Eigentümerin, Admin, Moderatorin, Mitglied: Wie viele Klicks von der Startseite? Steht dort, was das Element bewirkt, für wen, und was beim Umschalten passiert (besonders: Feeds aus, Abgleich aus, Drive/Mail aus, `no_ai`, KI-Richtlinie, Selbstregistrierung, Budgets, Schreibrichtlinie für Agenten)? Gibt es Fachwörter ohne Erklärung (Konnektor, Fingerabdruck, Outbox, Lease)? Sagt jeder leere Zustand, was als Nächstes zu tun ist?
- [ ] **Schritt 3: Liste schreiben**, jede Zeile mit Vorschlag; am Ende die Zählung nach Schwere und die zehn wichtigsten Befunde. Kein Code. Commit `docs: list what the configuration pages lack`.

### Task 8: Hilfetexte, Wegweiser und die Systemseite (A2)

**Files:**
- Create: `frontend/src/features/shared/help/{FieldHelp,HelpLink}.tsx`, `frontend/src/features/admin/AdminHome.tsx` (Übersicht statt Weiterleitung), `frontend/src/features/admin/system/{SystemPage,SettingRow,queries}.ts(x)`, `System.test.tsx`, `frontend/src/features/admin/help.test.tsx`; `backend/app/modules/system_info/{router,service,schemas,listing}.py`, `backend/tests/test_system_info.py`
- Modify: die Seiten aus der Liste von Task 7, `app/router/adminRoutes.tsx` (Index, `/admin/system`), `locales/{de,en}/*.json`, `backend/app/web/public.py`, `tests/route_table.py`

**Interfaces:**
- Consumes: Task 7 (Liste), Task 1 (geteilte Routen).
- Produces:
  - `FieldHelp({id, children})` (ein `<p id>` in gedämpfter, kontrastgeprüfter Farbe; das Feld trägt `aria-describedby`), `HelpLink({doc, anchor, children})` (Verweis auf das Dokument im Repository über eine feste Tabelle `DOCS` → kein freier URL).
  - `GET /api/admin/system` → `SystemInfoOut {version, groups: [{key, settings: [{name: "HERD_…", value: string | number | bool | null, shown: "value" | "set" | "unset", default: bool}]}]}`; Recht `audit.read` (Eigentümer und Admins), sonst 404. `listing.SHOWN: dict[str, Show]` (`Show.VALUE` oder `Show.SET_ONLY`) und `listing.EXEMPT: dict[str, str]` (Feld → Grund).
  - `/admin` ist eine Übersichtsseite: je Bereich eine Karte mit Titel, einem Satz und dem Verweis, nur was `/auth/me` erlaubt.

- [ ] **Schritt 1:** `test_system_info.py`, rot: `test_every_settings_field_is_listed_or_exempt` (über alle Felder von `Settings` und seinen Mixins), `test_no_secret_is_ever_a_value` (jedes Feld, dessen Name `key`, `secret`, `password`, `token`, `_file` oder `url` enthält, ist `SET_ONLY` oder ausgenommen; mit gesetzten Kennwörtern in der Umgebung enthält die Antwort keines davon), `test_only_admins_see_it` (Mitglied 404), `test_the_answer_names_the_variable_and_whether_it_is_the_default`.
- [ ] **Schritt 2:** Backend umsetzen (rein lesend, kein SQL, kein Audit).
- [ ] **Schritt 3:** `help.test.tsx`, rot: für jede Route unter `/admin` (aus der Routentabelle, nicht von Hand) rendert die Seite mit Verwalterrechten eine `PageHeader`-Beschreibung; jedes `role="switch"` und jedes Formularfeld der Verwaltungsseiten hat `aria-describedby` auf einen nicht leeren Text. Ausnahmen namentlich mit Grund im Test.
- [ ] **Schritt 4:** Die Liste aus Task 7 abarbeiten, Schwere „fehlt“ und „versteckt“ ganz, „unklar“ ganz; jede erledigte Zeile wird in der Liste abgehakt (Commit-Hash). Texte nach den Vorgaben der Oberfläche (klare Sprache, Du-Form wie bisher, sagt die Folge: „Aus: bestehende Feeds enden sofort und kommen nicht zurück“).
- [ ] **Schritt 5:** `SystemPage` und `AdminHome`, Tests zuerst (`System.test.tsx`: Gruppen mit Erklärung je Einstellung aus `locales/…/system.json`, „gesetzt/nicht gesetzt“ statt eines Werts, der Name der Variable als Code, der Verweis auf `docs/KONFIGURATION.md`; ein Test verlangt für jeden Namen in `SHOWN` einen de- und en-Text, gelesen über `import.meta.glob` wie `calendars/errors.test.ts`).
- [ ] **Schritt 6:** Alle Frontend-Prüfbefehle, `generate:api`, Backend-Lauf. Commit `admin: explain every setting and show what the operator configured`.

### Task 9: README, Anleitungen, Referenz der Einstellungen (A3, A6)

**Files:**
- Create: `docs/KONFIGURATION.md`, `docs/INSTALLATION.md` (Wegweiser: welcher der drei Wege für wen), `docs/BENUTZUNG.md` (Rundgang für neue Personen, mit Verweisen in die Fachdokumente), `backend/tests/test_settings_doc.py`, `backend/tests/test_doc_links.py`
- Modify: `README.md`, `docs/HOSTINGER.md`, `deploy/compose/README.md`, `deploy/helm/to-herd-cats-ai/README.md` (anlegen, falls es fehlt), `docs/SICHERUNG.md`, `.env.example` nur Kommentare

**Interfaces:**
- Consumes: Task 7 (zweite Tabelle), Task 3 (`HERD_DEMO_ENABLED`), Task 8 (`/admin/system`).
- Produces: `docs/KONFIGURATION.md` mit genau einer Zeile `| \`HERD_NAME\` | Standard | gelesen von | Wirkung | Compose | Chart | Hostinger |` je Einstellung, Überschriften je Gebiet; Anker, auf die `HelpLink` (Task 8) zeigt.

- [ ] **Schritt 1:** `test_settings_doc.py`, rot: `test_every_setting_is_documented` (jedes Feld der Settings-Klassen als `HERD_<FELD>`, jede `*_FILE`-Form aus `core/config_files.py`, jeder `HERD_*`-Name in `collab/*.mjs`, `app/stack/*.py`, `deploy/compose/*.yml`, der Wurzel-`docker-compose.yml` und `.env.example` steht in `docs/KONFIGURATION.md`), `test_nothing_documented_is_unknown` (jeder Name im Dokument existiert an einer dieser Stellen), `test_documented_defaults_are_the_code's` (für jedes Feld mit einfachem Standard), `test_chart_column_names_a_real_value` (der genannte Pfad existiert in `values.yaml`).
- [ ] **Schritt 2:** `test_doc_links.py`, rot wo etwas bricht: jeder relative Verweis und jeder `#anker` in `README.md` und `docs/*.md` zeigt auf eine vorhandene Datei bzw. Überschrift; jedes eingebundene Bild existiert.
- [ ] **Schritt 3:** `docs/KONFIGURATION.md` schreiben (aus den Settings-Klassen und der Tabelle von Task 7), danach die beiden Tests grün.
- [ ] **Schritt 4: README neu ordnen** (Inhalt bleibt, Ordnung ändert sich): was die App ist (mit Bildschirmfoto aus Task 12, Platzhalter bis dahin im Test ausgenommen), drei Wege zur Installation in einer Tabelle (Hostinger: am einfachsten; Compose: eigener Server; Helm: Cluster) mit Verweis auf `docs/INSTALLATION.md`, erste Schritte nach der Installation (anmelden, Demo-Daten laden, erste Person, KI verbinden), Verweise auf die Fachdokumente, Entwicklung, Lizenz. Betriebshinweise, die länger als ein Absatz sind, ziehen in ihr Fachdokument; README verweist.
- [ ] **Schritt 5: Jede Anleitung einmal wörtlich durchgehen** und das Protokoll in den Bericht: `docs/HOSTINGER.md` gegen `bash deploy/scripts/hostinger-smoke.sh` und `uv run pytest tests/test_hostinger_compose.py` (unverändert grün, **S7**); Compose gegen `bash deploy/compose/smoke.sh`; Chart gegen `helm lint --strict`, `helm template … | kubeconform`, `check_values.py`. Jede Stelle, an der die Anleitung nicht zum Ergebnis führt, wird berichtigt.
- [ ] **Schritt 6:** `docs/BENUTZUNG.md` (zwei Seiten: Bereiche, Seiten, Nachrichten, Aufgaben, Kalender, Kollegen aus KI, Postfach und Drive; je ein Absatz und der Verweis). Commit `docs: reference every setting and order the installation guides`.

### Task 10: Architekturdiagramme mit Archify (A4)

**Files:**
- Create: `docs/architektur/README.md` (wie die Diagramme entstehen, mit dem Commit des Werkzeugs), `docs/architektur/src/{ueberblick,schichten,hostinger,cluster,agentenlauf,integrationen,sicherung}.json`, `docs/architektur/{…}.svg`, `docs/architektur/{…}.png`, `backend/tests/test_architecture_diagrams.py`
- Modify: `README.md`, `docs/INSTALLATION.md`, `docs/HOSTINGER.md`, `docs/AGENTEN.md`, `docs/SICHERUNG.md`, `docs/STECKBRIEF.md` (je das passende Bild), `NOTICE` (Archify als Werkzeug)

**Interfaces:**
- Produces: sieben Diagramme, Beschriftung deutsch, je hell lesbar:
  1. `ueberblick` (architecture): Browser, Reverse-Proxy, API, Worker, Collab, PostgreSQL, Dateispeicher (lokal/S3), Sicherungsverzeichnis, nach außen: Modellanbieter, MCP-Server, Google, IMAP/SMTP, OIDC — alle über den Ausgangsschutz.
  2. `schichten` (architecture): `router → service → repository`, Outbox → Worker-Handler → `NOTIFY` → SSE; `runtime/` als einziger Ort für Pydantic AI.
  3. `hostinger` (architecture): Traefik, die Dienste der Wurzel-`docker-compose.yml`, Volumes, die Einmal-Dienste `init` und `db-owner`.
  4. `cluster` (architecture): Chart mit Deployments, Jobs, HPA, PDB, NetworkPolicies, Secrets.
  5. `agentenlauf` (sequence): Auslöser → Lauf → Schritt → Prüfungen → Werkzeug → Freigabe → Journal → Antwort.
  6. `integrationen` (dataflow): Drive, Mail, Kalender, MCP: was gespeichert wird und was beim Anbieter bleibt.
  7. `sicherung` (lifecycle): sichern, prüfen, einspielen, Wartung, Demo-Daten laden.

- [ ] **Schritt 1:** `test_architecture_diagrams.py`, rot: für jeden der sieben Namen existieren `src/<name>.json`, `<name>.svg`, `<name>.png`; jedes SVG ist wohlgeformt und enthält weder `<script`, `<foreignObject`, `on…=`-Attribute noch `http://`/`https://` außerhalb von `xmlns` (**S8**); jedes Diagramm ist in mindestens einem Dokument eingebunden, mit Alternativtext.
- [ ] **Schritt 2: Werkzeug holen,** außerhalb des Repositories: `git clone https://github.com/tt-a1i/archify /tmp/archify && git -C /tmp/archify checkout 694919b8b402137380e97b4f65f0f9ae244cf622`; `archify/SKILL.md` und `references/authoring-defaults.md` lesen und danach arbeiten (Kandidat als JSON, dann `cd /tmp/archify/archify && node bin/archify.mjs finalize <type> <candidate.json> <output.html> --repo-root <repo> --quality showcase --json`). Braucht `finalize` einen Browser: den Chromium von Playwright aus `e2e/` zuweisen. Rückfälle nach Entscheidung 14, im Bericht benannt.
- [ ] **Schritt 3: Jedes Diagramm aus dem Code belegen** (Dienste aus den Compose-Dateien und dem Chart, Schichten und Schleifen aus CLAUDE.md und den Modulen; nichts zeichnen, was es nicht gibt, etwa DBOS oder Redis), `finalize` bis zum bestandenen Beleg, dann SVG (`bin/export-svg.mjs`) und PNG (Bildschirmfoto der hellen Fassung, 2× Dichte, Breite ≤ 1.600 px). Jedes Bild ansehen (Read-Werkzeug): keine überlappende Schrift, keine abgeschnittene Kante.
- [ ] **Schritt 4:** Einbinden, `test_architecture_diagrams.py` und `test_doc_links.py` grün. Commit `docs: add architecture diagrams`.

### Task 11: Bereitstellung nachweisen (A6)

**Files:**
- Modify: nur was die Nachweise verlangen (`docker-compose.yml`, `.env.example`, `docs/HOSTINGER.md`, `deploy/…`)
- Test: bestehend (`tests/test_hostinger_compose.py`, `deploy/scripts/hostinger-smoke.sh`, `deploy/compose/smoke.sh` in den drei Arten, `check-chart-rules.sh`, `restore-rehearsal.sh`)

**Interfaces:**
- Consumes: alle Aufgaben davor (das Image enthält `app/demo` und `app/skill_library`).

- [ ] **Schritt 1:** Image bauen (`docker build -t to-herd-cats-ai:local .`); im Image `python -c "import app.demo.build; from app.modules.skills.library import Library; assert Library().entries()"` und `ls /app/app/skill_library/NOTICE`. Ohne Docker im Container: denselben Nachweis über `uv build`/eine Kopie nach dem `Dockerfile` und im Bericht sagen, dass der Bau in CI belegt wird.
- [ ] **Schritt 2:** Jans Regeln (`vorgaben/hostinger-docker.md`) Zeile für Zeile gegen die Wurzel-`docker-compose.yml` lesen und gegen `tests/test_hostinger_compose.py` halten: jede Regel hat ihren Test; eine Regel ohne Test bekommt einen. Die Datei selbst ändert sich durch dieses Paket nicht (**S7**); `git diff 53325ff -- docker-compose.yml .env.example` ist leer oder begründet.
- [ ] **Schritt 3:** `hostinger-smoke.sh`, danach auf dem so gestarteten Stack: anmelden, Demo-Daten laden (ohne Sicherungsverzeichnis? Der Hostinger-Stack hat eines: der Lauf sichert vorher), eine Demo-Person meldet sich an. Der Ablauf kommt als letzter Abschnitt in `docs/HOSTINGER.md` („Ausprobieren mit Demo-Daten“).
- [ ] **Schritt 4:** `smoke.sh` einfach, `SMOKE_NODES=1` (Demo laden auf Knoten A, Fortschritt per `backup.changed` auf Knoten B sichtbar: ein Schritt im Smoke), `SMOKE_S3=1`; Chart-Prüfungen. Commit `deploy: prove the final package in every shipped stack`.

### Task 12: Rundgang mit den Demo-Daten (A1)

**Files:**
- Create: `e2e/walk/final-walk.mjs` (kein Test der Suite; `npm run walk`), `docs/demo/final.md`, Bilder in `/mnt/project-files/konzept/final-screens/` (`NN-<bereich>-<ansicht>.png`), eine Auswahl von höchstens zwölf zusätzlich in `docs/bilder/` für README und `docs/BENUTZUNG.md`
- Modify: `e2e/package.json` (Skript), `README.md`, `docs/BENUTZUNG.md`

**Interfaces:**
- Consumes: Tasks 4, 6, 8 (gemischt), der e2e-Starter (`global-setup.mjs`) mit einer **frischen** Datenbank und dem OpenAI-Stub als zugewiesenem Modell.

- [ ] **Schritt 1:** `final-walk.mjs`: startet die App wie die Suite, meldet die Eigentümerin an, lädt die Demo **über die Oberfläche** (frische Installation: nur das Passwort aus `HERD_WALK_PASSWORD`, nie im Skript, nie in einem Bild — das Feld ist beim Foto leer oder verdeckt), wartet auf „Fertig“ und geht dann als Eigentümerin, Anna (Moderatorin), Ben (Autor) und Clara (Leserin) durch: Start, Bereichsliste, „Team Nord“ (Seiten, eine Seite, Bearbeiten, Versionen, Mitglieder), Kanal mit Thread, Direktnachricht, Aktivität, Ticketliste, Board, Sprint, Epic, ein Ticket mit Thread, „Mein Board“, Kalender (Monat, Woche, Agenda, ein Termin, Serie bearbeiten), Suche, Profil (Zeitzone, Sitzungen, zweiter Faktor), Agentenliste und ein Agent mit Skills, Skill-Bibliothek, Automationen, jede Verwaltungsseite samt `/admin` und `/admin/system`, Sicherung mit dem Demo-Abschnitt; dazu fünf Ansichten in `en` und fünf im dunklen Thema, drei in 390 px Breite. Je Ansicht: auf ein benanntes Element warten, Foto, und die Konsole der Seite auf Fehler und fehlgeschlagene Anfragen (≥ 400 außer erwarteten 404 der Rechteproben) prüfen; jeder Fund in eine Liste.
- [ ] **Schritt 2:** Laufen lassen, **jedes Bild ansehen** (Read-Werkzeug): leere Zustände, wo Daten sein sollten; abgeschnittene oder überlappende Texte; unübersetzte Schlüssel; englische Reste in `de`; Kontrast. Befunde in `docs/demo/final.md` (Tabelle: Bild, Befund, Schwere, behoben in).
- [ ] **Schritt 3:** Befunde der Schwere „falsch“ und „stört“ beheben (jeder mit Test, wo ein Test ihn hält), Rundgang wiederholen, bis die Liste nur noch „kosmetisch, bewusst gelassen“ enthält; Leseprobe als Clara: nichts aus Bereichen, die sie nicht liest.
- [ ] **Schritt 4:** `docs/demo/final.md` fertig (ausgeführt und protokolliert wie die Demos der Meilensteine: Kommando, Datum, Ergebnis je Station), Bilder für README und Benutzung eingebunden. Commit `docs: walk through the whole app with the demo data`.

### Task 13: Gesamt-Review und Fix-Welle (A8)

**Files:**
- Create: `.superpowers/sdd/final/review-gesamt.md` (Befunde G-1 …), `.superpowers/sdd/final/recheck.md`

**Interfaces:**
- Consumes: alles; der Zweig mit Tasks 1 bis 12 gemischt.

- [ ] **Schritt 1: Review durch Fable, in fünf parallelen Blickwinkeln** (höchstens drei zugleich), jeder liest Code, nicht Berichte, und gibt Befunde mit Datei, Zeile, Fehlerbild und Schwere (kritisch, wichtig, klein):
  1. **Rechte und Sicht** über alle Module: jeder Lese- und Schreibweg gegen `core/access.py`, die 404-Regel, die privaten Pfade (`tests/test_private_path_*`), Admin-Macht nur auf dem benannten Weg, das neue Paket (Demo-Sitzung, Systemseite, Bibliothek).
  2. **Agenten und Außenwelt:** Lauf, Journal und Wiederholung, Freigaben, die Marken (persönlich, von außen), Richtlinie und `no_ai`, Ausgangsschutz bei jedem Netzweg, `/mcp`.
  3. **Daten und Betrieb:** Migrationen von `9e4b6d2f8a17` bis zum Kopf (auf einer Kopie mit Daten von 1.0.0: `upgrade`, Lauf der Tests der Aufbewahrung), Sperrreihenfolgen, Schleifen des Workers, Sicherung/Einspielen mit Demo-Daten, Metriken und Alarme gegen `check_alert_metrics.py`.
  4. **Oberfläche:** jede Route mit Lade-, Leer- und Fehlerzustand, Tastatur, Fokus nach Dialogen, Kontrast, i18n vollständig, keine Entscheidung aus Rollennamen, keine Fremdanfragen (CSP), die Bilder aus Task 12.
  5. **Dokumente und Lieferung:** jede Anleitung gegen den Code, `KONFIGURATION.md`, Freigabenotiz gegen `git log 9e4b6d2f8a17-Stand..HEAD`, Lizenzen und NOTICE, CI-Datei gegen die Prüfbefehle in CLAUDE.md.
- [ ] **Schritt 2:** Befunde zusammenführen, doppelte streichen, jede Behauptung an der Stelle nachprüfen (Skill receiving-code-review), Reihenfolge nach Schwere.
- [ ] **Schritt 3: Fix-Welle:** jeder kritische und wichtige Befund mit fehlschlagendem Test zuerst, je Befund ein Commit `<area>: <summary> (G-n)`; kleine Befunde gebündelt oder mit Grund gelassen (in der Datei vermerkt).
- [ ] **Schritt 4: Nachprüfung** durch einen frischen Prüfer nur gegen die Befundliste und die Diffs; neue Befunde gehen in eine zweite, kurze Welle. Ende: kein offener kritischer oder wichtiger Befund.

### Task 14: Freigabe 1.1.0 vorbereiten (A8)

**Files:**
- Modify: `backend/pyproject.toml` und `backend/uv.lock` (1.1.0), `frontend/package.json`, `collab/package.json`, `e2e/package.json` (sofern sie die Version führen), `deploy/helm/to-herd-cats-ai/Chart.yaml` (`version` und `appVersion` 1.1.0), `backend/alembic/RELEASED` (der Kopf nach Task 3), `docs/RELEASE-1.1.0.md`, `docs/RELEASE-NEXT.md` (geleert bis auf den Kopf), `README.md` („Freigaben und Updates“), `docs/STECKBRIEF.md` (Messwerte und Zählungen dieses Pakets), `docs/superpowers/specs/2026-11-12-to-herd-cats-ai-design.md` (Zeile „Schlusspaket“ in Abschnitt 14), `CLAUDE.md` (Abschluss: nur hier)

**Interfaces:**
- Consumes: Task 13 abgeschlossen.

- [ ] **Schritt 1:** Was dieses Paket bringt, in `RELEASE-NEXT.md` nachtragen (Aufgabe für Aufgabe), dann nach `RELEASE-1.1.0.md` übernehmen: Demo-Daten, Skill-Bibliothek (mit Herkunft und Lizenz), Systemseite und Hilfetexte, Referenz der Einstellungen, Diagramme, die neue Einstellung `HERD_DEMO_ENABLED`, die Migration `demo_load`; Abschnitt „Gegen Stubs belegt, gegen Google offen“ (J1, J6; Entscheidung 19); Abschnitt „Aktualisieren von 1.0.0“ (Reihenfolge, die Einschränkung R1-1).
- [ ] **Schritt 2:** Versionen setzen; `bash deploy/helm/scripts/check-chart-version.sh`; `RELEASED` auf den Kopf (`uv run alembic heads`), `uv run python -m scripts.check_migrations --require-released-head` grün.
- [ ] **Schritt 3: Alles, was CI prüft, einmal ganz und frisch** (jeder Befehl aus „Commands“ in CLAUDE.md, dazu `pip-audit`, `npm audit --audit-level=high` in `frontend`, `collab`, `e2e`, der ganze e2e-Lauf, `restore-rehearsal.sh`, die drei Smokes, `promtool`, `check_skill_library.py`): Ausgabe jedes Befehls mit Ausgang 0 in den Bericht (Skill verification-before-completion). Was im Container nicht laufen kann (Docker), ist namentlich genannt und bleibt der CI.
- [ ] **Schritt 4:** CLAUDE.md fortschreiben (Schlusspaket gebaut, 1.1.0 vorbereitet, neue Module und Prüfungen in je einem Absatz), Steckbrief, Spezifikation. Commit `release: prepare 1.1.0`.
- [ ] **Schritt 5: Übergabe an Jan** (kein Tag, kein Push durch die Ausführenden): die Schritte für ihn stehen am Ende von `RELEASE-1.1.0.md`: Zweig prüfen und nach `main` mischen, CI auf `main` grün abwarten, `git tag v1.1.0 && git push origin v1.1.0` (`release.yml` veröffentlicht Image und Chart und verweigert, wenn Tag, Versionen oder `RELEASED` nicht passen), danach `RELEASE-NEXT.md` für das Folgende.

## Reihenfolge und Parallelität

Höchstens drei Ausführende zugleich. Nach **jeder** Aufgabe ein Review mit Fix-Welle, bevor gemischt wird; gemischt wird der Reihe nach in den Paketzweig (Übersetzungsdateien und `adminRoutes` sind die Stellen mit Konflikten: jede Aufgabe hängt ihre Schlüssel in ihren eigenen Block und mischt den Paketzweig vor ihrem Review ein).

| Welle | Parallel | Voraussetzung |
|---|---|---|
| 1 | Task 1 (Aufräumen), Task 2 (Demo ins Image), Task 5 (Bibliothek: Inhalt) | — |
| 2 | Task 3 (Demo: Backend), Task 6 (Bibliothek: übernehmen), Task 7 (Durchgang: Liste) | 3 nach 2; 6 nach 5; 7 nach 1 |
| 3 | Task 4 (Demo: Oberfläche), Task 8 (Hilfetexte, Systemseite), Task 9 (Dokumente, Einstellungen) | 4 nach 3; 8 nach 7; 9 nach 3 und 7 (die Verweise auf `/admin/system` trägt 9 nach, wenn 8 gemischt ist) |
| — | **Modul-Review Funktionen** (Demo, Bibliothek, Systemseite: Tasks 2 bis 8 als Ganzes) mit Fix-Welle | Welle 3 gemischt |
| 4 | Task 10 (Diagramme), Task 11 (Bereitstellung), Task 12 (Rundgang) | 10 nach 9; 11 und 12 nach dem Modul-Review; der Demo-Schritt mit Bibliotheks-Skills (Task 6, Schritt 5) setzt 3 voraus und wird sonst in Welle 3 nachgezogen |
| 5 | Task 13 (Gesamt-Review, Fix-Welle, Nachprüfung) | alles gemischt |
| 6 | Task 14 (Freigabe vorbereiten) | Task 13 ohne offenen kritischen oder wichtigen Befund |
| — | Jan: mischen, Tag `v1.1.0` | Task 14, CI auf `main` grün |

## Abdeckung des Auftrags (Selbstprüfung)

| Auftrag | Aufgaben |
|---|---|
| A1 Demo-Daten aus der Verwaltung, sicher, auditiert, i18n; mit ihnen testen, Bildschirmfotos | 2, 3, 4, 11 (Schritt 3), 12 |
| A2 Konfiguration erreichbar, Hilfetexte: Liste und Behebung | 7, 8 |
| A3 README, Dokumente, Anleitungen, jede `HERD_*`-Einstellung | 9 |
| A4 Diagramme mit Archify, SVG/PNG | 10 |
| A5 Skills aus `knowledge-work-plugins` als Bibliothek, Lizenz, NOTICE, CI | 5, 6 |
| A6 Hostinger-Regeln | 9 (Schritt 5), 11; Invariante S7 |
| A7 Wackliger Test, Dateien über 300 Zeilen | 1 |
| A8 Gesamt-Review, Fix-Welle, CI grün, Versionen, `RELEASED`, Chart, Notiz, Tag zuletzt | 13, 14 |
