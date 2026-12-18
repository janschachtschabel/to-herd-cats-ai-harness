# Einrichtungsassistent — Umsetzungsplan

> **Für ausführende Agenten:** Arbeite nach den Superpowers-Skills (subagent-driven-development bzw. executing-plans, TDD, verification-before-completion). Jede Aufgabe: fehlschlagender Test zuerst → kleinste Umsetzung → Tests grün → ruff/mypy/oxlint/tsc sauber → Doku, wenn sich Verhalten ändert → Commit. `CLAUDE.md` gilt ohne Ausnahme; Arbeitsregeln wie `/home/claude/m11work/final-common-brief.md` (eigener Worktree, eigene Testdatenbank, nie pushen, CLAUDE.md nur als Patchdatei). Schritte tragen Kästchen (`- [ ]`).

**Ziel:** Eine frische Installation ohne jede Variable wird im Browser eingerichtet: Wer den Einrichtungscode aus dem Protokoll des Containers hat, legt Organisation und erste Inhaberin an und wird danach durch die ersten Schritte geführt. Danach ist der Assistent für immer zu. Installationen, die schon eine Person haben, sehen ihn nie, und ihr Start ändert sich nicht.

**Abnahme:** (a) Hostinger-Stack nur mit `DOMAIN`, ohne `ADMIN_*`: `https://DOMAIN` zeigt den Assistenten, der Code steht im Protokoll von `app`, nach dem Abschluss ist die Inhaberin angemeldet (`hostinger-smoke.sh`). (b) Danach antwortet jede schreibende Einrichtungsroute 404, auch nach Neustart, auch wenn später `ADMIN_*` gesetzt wird; der Code steht in keinem späteren Protokoll. (c) Eine Datenbank eines 1.0.0- oder 1.1.0-Stands mit mindestens einer Person ist nach der Migration geschlossen (Test auf der Migration), ihr Start gibt keinen Code aus. (d) Zwei Abschlüsse zugleich: genau eine Inhaberin, der andere 409. (e) Assistent und „Erste Schritte“ vollständig in de und en, jedes Feld mit Hilfetext.

**Architektur:** Ein neues Modul `backend/app/modules/setup/` (eine Tabelle `installation_setup` mit einer Zeile, Zustand, Code, drei Routen, die Protokollzeile) und eine geteilte Funktion in `orgs/service.py`, die Organisation und erste Inhaberin anlegt (heute der Rumpf von `ensure_bootstrap`). Im Frontend `features/setup/` (der Assistent vor der Anmeldung, die Seite „Erste Schritte“ danach, die nur bestehende Routen nutzt). Kein neuer Dienst im Stack, kein neues Volume, keine neue Variable im Hostinger-Stack.

**Tech Stack:** wie bisher. **Keine neue Abhängigkeit.**

**Spezifikation:** `docs/superpowers/specs/2026-11-12-to-herd-cats-ai-design.md` (Abschnitte 11 Betrieb, 12 Oberfläche) und Jans Auftrag vom 17.12.2026 (Assistent in beiden Sprachen, nach der Installation sicher abgeschaltet, keine Probleme beim Update des Images aus GHCR). Dieser Plan ist gegen `e40dd4d` geschrieben; der Abschnitt „Entscheidungen“ ist der Entwurf, der Closing-Task trägt ihn in die Spezifikation nach.

---

## Was schon da ist (Abgleich, geprüft an `e40dd4d`)

- **Erste Inhaberin:** `orgs/service.ensure_bootstrap(session, settings)` läuft in `launch.bootstrap` vor dem Servieren (Rollen `api`, `all`), unter der Advisory-Sperre `bootstrap`: gibt es irgendeine Person (`UserRepository.exists_any`), geschieht nichts; sonst legt es aus `HERD_BOOTSTRAP_ADMIN_EMAIL`/`_PASSWORD` Organisation, Inhaberin, ihren persönlichen Bereich, „Allgemein“ und `#allgemein` an; fehlen die Werte, nur die Warnung `bootstrap.skipped`. Ein erratbares Passwort beendet den Start (Exit 4).
- **Hostinger:** `python -m app.stack init` prüft `DOMAIN`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`, überspringt fehlende Werte mit Exit 0 und erzeugt `secret_key`, `internal_token`, `db_owner_password`, `db_password` einmal. Der erste Start läuft ohne Variablen; **ohne `ADMIN_*` gibt es heute niemanden, der sich anmelden kann.** `HERD_SECRET_KEY_FILE` ist dort immer gesetzt. Die Compose-Referenz verlangt `HERD_BOOTSTRAP_ADMIN_PASSWORD` (`:?`), dort öffnet der Assistent also nie; im Chart sind beide Werte freiwillig.
- **Anmeldung:** `auth/service.AuthService.open_session(user)`, `auth/handover.hand_over(...)` setzt das Cookie; `/api` trägt `csrf_guard` (`X-Requested-With: herd`); öffentliche Routen stehen in `tests/route_table.py` als `public`; schreibende Routen sind `COUNTED` oder in `tests/test_write_limit_routes.EXEMPT`. Fehlversuche zählt `core/failure_limit.FailureLimiter` (Schlüssel je Adresse über `limit_key`, wie Anmeldung und Feeds).
- **Passwortregeln:** `core/password_rule.py` (Länge 10–200), `core/password_check.refuse_guessable` mit `context_words(org_name=, email=, name=)`.
- **Organisation:** `organization.name` (≤ 120); keine Route ändert ihn, keine Zeitzone der Organisation. Eine Person hat `locale` und `time_zone` (`PATCH /api/auth/me`).
- **Wartung:** `/api/*` antwortet in der Wartung 503 außer `GET /api/maintenance`; ein startender Prozess gilt bis zum ersten Lesen als in Wartung.
- **Demo:** `GET|POST /api/admin/demo` (nur Inhaberin), `features/backup/demo/DemoLoadDialog`; „frisch“ heißt u. a. keine Person außer der ersten Inhaberin.
- **Oberfläche:** `app/router/base.tsx` (`loginRoute`, `appRoute` leitet ohne `me` nach `/login`), `lib/i18n.ts` (`setLocale`, `herd.locale`), Hilfebausteine `features/shared/help/`, `features/shared/zones/ZoneOptions`, `features/admin/AdminHome.tsx` (Karten), `features/admin/help.test.tsx`.
- **Freigabe:** 1.1.0 ist vorbereitet, nicht getaggt; `backend/alembic/RELEASED` = `e7c3a1f5b9d2` (Kopf). e2e startet die App mit `HERD_BOOTSTRAP_ADMIN_*` (`e2e/global-setup.mjs`); der Rundgang (`e2e/walk/`) wertet jede fehlgeschlagene Anfrage und jeden Konsolenfehler als Befund.

## Entscheidungen dieses Plans

Ohne Rückfrage entschieden, jede mit Grund.

1. **Offen ist der Assistent genau dann, wenn alles gilt:** `HERD_SETUP_ENABLED` ist an, `HERD_SECRET_KEY` ist gesetzt, die Zeile `installation_setup` trägt kein `completed_at`, **und es gibt keine einzige Person** (`exists_any`, aktiv oder nicht). *Grund:* „keine aktive Inhaberin“ wäre ein Übernahmeweg (eine gesperrte Inhaberin öffnete ihn wieder); „niemand“ ist dieselbe Regel, nach der `ensure_bootstrap` heute handelt. Die Marke allein reichte nicht: Ein alter Prozess (1.0.0 während des Ausrollens) legt Personen an, ohne sie zu setzen; darum zählt beides, und jeder Start setzt die Marke nach, sobald er eine Person findet.
2. **Zu geht er für immer** durch `installation_setup.completed_at`: gesetzt in derselben Transaktion wie die erste Inhaberin (Assistent **und** Umgebungs-Bootstrap), von der Migration für jede Datenbank mit mindestens einer Person, und vom Start, der eine Person ohne Marke findet. Keine Route, kein Kommando und kein Dienst löscht sie. Auch wenn später jede Person verschwände (abgelehnte Selbstregistrierung), bleibt er zu. Wieder offen ist er nur in einer Datenbank ohne Marke und ohne Person, also nach dem Einspielen eines Archivs einer leeren Installation: Das ist eine leere Installation. Ein Prozess merkt sich „zu“ im Speicher (endgültig, darum unbedenklich; „offen“ wird jedes Mal gelesen), so dass eine eingerichtete Installation dafür keine Abfrage zahlt.
3. **Migration `f9d5b3a7c1e4` auf `e7c3a1f5b9d2`**, nur erweiternd (neue Tabelle, eine Zeile), kein `contract_of`: `installation_setup(id smallint PRIMARY KEY CHECK (id = 1), nonce bytea NOT NULL (16 Byte), completed_at timestamptz NULL)`; sie fügt die Zeile ein, mit `completed_at = now()` genau dann, wenn `EXISTS (SELECT 1 FROM app_user)`. **Kein `org_id`:** Die Zeile gehört der Installation, bevor es eine Organisation gibt (wie `rate_limit_hit`, dort begründet); Regel 2 gilt für Fachtabellen. Aufbewahrung `Keep`. Ein Stand vor dieser Migration ignoriert die Tabelle; zurück unter sie löscht sie. *Folge für die Freigabe:* 1.1.0 ist nicht getaggt, also zieht der Abschluss `RELEASED` auf `f9d5b3a7c1e4`.
4. **Der Einrichtungscode wird abgeleitet, nicht gespeichert:** `code = Base32(HMAC-SHA-256(HKDF(HERD_SECRET_KEY, info "to-herd-cats-ai setup code v1"), nonce))`, die ersten 100 Bit als vier Gruppen `XXXXX-XXXXX-XXXXX-XXXXX`. In der Datenbank steht nur die Nonce; verglichen wird mit `hmac.compare_digest` nach Normalisierung (Großschrift, ohne Leerzeichen und Striche). *Grund gegen die Alternativen:* (a) Ein von `init` erzeugter Code im Volume `secrets`: `init` läuft vor der Datenbank und wüsste nie, ob die Einrichtung vorbei ist, es müsste den Code bei jeder Bereitstellung ausgeben, und Hostingers Docker Manager zeigt Protokolle, keine Volume-Dateien. (b) Ein von der App erzeugter Code, als Hash gespeichert: Jeder Neustart müsste einen neuen erzeugen, um ihn noch einmal zeigen zu können, und zwei API-Knoten überschrieben sich gegenseitig. Abgeleitet zeigen alle Knoten und jeder Neustart denselben Code, und nichts Verwendbares liegt in Datenbank oder Sicherung. Ohne `HERD_SECRET_KEY` bleibt der Assistent zu (Warnung `setup.unavailable`, Grund `secret_key_missing`); der Hostinger-Stack hat den Schlüssel immer.
5. **Gezeigt wird der Code im Protokoll des Containers `app`:** Nach dem Bootstrap schreibt jeder API-Prozess (Rollen `api`, `all`), solange offen ist, einmal je Start zwei Zeilen mit `print` auf stdout, zweisprachig wie die Zeilen von `init`, **nicht** über das Logging (kein JSON-Feld, kein OTLP-Export):
   `setup: Einrichtung offen / setup is open: <HERD_PUBLIC_URL>/setup` und `setup: Einrichtungscode / setup code: XXXXX-XXXXX-XXXXX-XXXXX`.
   Danach nie wieder: nicht nach dem Abschluss, nicht in einer Fehlermeldung, einem Audit, einer Antwort. *Grund:* Die Betreiberin einer Hostinger-Installation hat das Protokoll im Docker Manager und sonst nichts; der Code ist kein Passwort, gilt nur, solange niemand existiert, und ist mit dem Abschluss wertlos. Das ist die eine begründete Ausnahme von „keine Geheimnisse in Logs“ und steht so in `docs/SICHERHEIT.md`.
6. **Wer darf:** nur wer den Code hat. Falsche Codes zählt `FailureLimiter` je Absenderadresse (`setup-code-fail-addr:<limit_key(address)>`, Grenze `login_ip_rate_limit_per_minute`, 30): 429 `setup.limited`. Keine Sperre über alle Adressen (damit könnte jemand die Betreiberin aussperren; 100 Bit sind online nicht zu raten). Das Passwort wird erst gehasht, wenn der Code stimmt.
7. **Zusammenspiel mit dem Umgebungs-Bootstrap:** Sind `HERD_BOOTSTRAP_ADMIN_*` (Hostinger: `ADMIN_*`) beim Start gesetzt und existiert niemand, entsteht die Inhaberin wie bisher **und** die Marke; der Assistent war nie offen. Fehlen sie, ist der Assistent der Weg. Werden sie gesetzt, während er offen ist, schließt der nächste Start ihn. Nach dem Abschluss bewirken sie nichts (wie heute). Exit 4 bei erratbarem Passwort bleibt.
8. **Wettlauf:** Der Abschluss nimmt dieselbe Advisory-Sperre `bootstrap` wie der Start und prüft darunter erneut. Der Verlierer bekommt 409 `setup.completed` („Die Einrichtung wurde gerade von jemand anderem abgeschlossen“), jede spätere Anfrage 404.
9. **Routen** (Router `modules/setup/router.py`, Präfix `/api/setup`, Wächter `setup` in `route_table.py`, `csrf_guard` wie ganz `/api`, in der Wartung 503 wie alles):
   - `GET /api/setup/status` → immer 200 `{"open": bool}`, sonst nichts. **Abweichung von „alles 404“, begründet:** Die Anmeldeseite fragt bei jedem Aufruf; ein 404 wäre in jedem Browser ein Konsolenfehler und im Rundgang ein Befund. Die Antwort verrät nichts (zu ist der Normalzustand jeder Installation).
   - `POST /api/setup/code` `{code}` → 204, 403 `setup.code_invalid`, 429.
   - `POST /api/setup` `{code, org_name, name, email, password, locale, time_zone}` → 201 `MeOut` mit Sitzungscookie.
   Beide POST hängen an der Abhängigkeit `setup_open`, die **vor** der Prüfung des Körpers 404 `setup.not_found` antwortet, sobald zu ist (Muster `demo_guard`, `SKILL_GATE`; gelesen und als JSON dekodiert hat FastAPI ihn da schon, Text, der kein JSON ist, ist darum zuerst 422, Review SB-2). Beide stehen in `EXEMPT` der Schreibgrenze (niemand ist angemeldet; die Fehlversuchsgrenze zählt). Keine Metrik.
10. **Was der Abschluss anlegt:** über `orgs/service.found_installation(session, *, org_name, email, name, password, locale, time_zone) -> User` dasselbe wie der Bootstrap (Organisation, Inhaberin, persönlicher Bereich, „Allgemein“, `#allgemein`), dazu Sprache und Zeitzone der Inhaberin; dann die Marke, ein Audit `setup.completed` (Akteurin die Inhaberin, Ziel sie selbst, Details nur `{"via": "wizard"}`; der Umgebungs-Bootstrap schreibt weiter keins, wie heute) und die Sitzung (`open_session`, `hand_over`). Prüfungen wie beim Anlegen einer Person: Adresse, Name 1–120, `org_name` 1–120, Passwortregeln mit den Kontextwörtern, `locale` de|en, `time_zone` IANA oder null; Codes der bestehenden Regeln, kein neuer. TOTP richtet sie später im Profil ein.
11. **Schritte im Browser** (`/setup`, vor der Anmeldung, drei kleine Schritte auf einer Karte): ① Sprache (Deutsch/English, wirkt sofort über `setLocale`) und Code (geprüft über `POST /code`, mit dem Hinweis, wo er steht: „im Protokoll des Containers app“); ② Organisation (Name), Konto (Name, E-Mail, Passwort mit der Länge aus `PASSWORD_MIN_LENGTH`), Zeitzone (`ZoneOptions`, vorbelegt mit der des Browsers); ③ Zusammenfassung und „Einrichten“. Der Code bleibt nur im Zustand der Komponente (kein Storage, Mutation `gcTime: 0`, Feld `autocomplete="off"`).
12. **Danach „Erste Schritte“** (`/welcome`, hinter der Anmeldung, nur mit `backup.manage`, also für Inhaber; sonst „nicht gefunden“): Karten mit Zustand aus bestehenden Abfragen und einem Knopf zur bestehenden Seite, jede überspringbar: Personen einladen (`/admin/users`), Anmeldung und Selbstregistrierung (`/admin/oidc`, Verweis `ANMELDUNG.md`), zweiter Faktor (Profil), KI-Verbindung (`/admin/ai`-Seite der Verbindungen), Sicherung (`/admin/backup`), Demo-Daten (öffnet den bestehenden `DemoLoadDialog`; fehlt bei 404), Dokumente (`HelpLink`). **Kein neuer Backend-Zustand, kein „erledigt“-Feld** (Regel 5); erreichbar bleibt die Seite über eine Karte „Erste Schritte“ in `AdminHome`. *Grund:* Jeder dieser Schritte hat schon eine geprüfte Seite mit Hilfetexten; ein zweites Formular je Schritt wäre ein zweiter Schreibweg.
13. **Schalter `HERD_SETUP_ENABLED`** (`core/config_setup.py`, Standard `true`, nur API): `false` schließt den Assistenten ganz (Status `open: false`, POST 404, keine Protokollzeile). In beiden Compose-Dateien, im Chart (`setup.enabled`, in `herd.apiOwnEnv`), in `system_info/listing.SHOWN`, `docs/KONFIGURATION.md`; **nicht** im Hostinger-Stack (dort gilt der Standard, der Assistent ist dort der einfachste Weg). *Grund:* Wer über die Umgebung einrichtet und zwischen Start und erstem Wert keinen offenen Weg will, nimmt ihn weg.
14. **Die SPA zeigt den Assistenten nur, wenn der Server „offen“ sagt:** `loginRoute.beforeLoad` fragt ohne `me` den Status (`setupQuery`, `staleTime` Infinity für „zu“) und leitet bei `open` nach `/setup`; `/setup` leitet bei „zu“ oder jedem Fehler nach `/login` (im Zweifel zu). Nach einem 404 oder 409 beim Abschluss zeigt die Seite „Die Einrichtung ist bereits abgeschlossen“ mit dem Weg zur Anmeldung.
15. **`hostinger-smoke.sh` geht den Weg ohne `ADMIN_*`:** Nach dem leeren ersten Start nur `DOMAIN`; Status offen, Code aus `compose logs app`, falscher Code 403, Abschluss 201, Status zu, zweiter Abschluss 404, Neustart ohne Codezeile; **dann** `ADMIN_*` einer anderen Adresse: niemand entsteht (deren Anmeldung 401), geleert ist die Passwortdatei wieder leer. Demo wie bisher mit der Inhaberin aus dem Assistenten. Dass `ADMIN_*` auf einer leeren Installation die Inhaberin anlegt, halten weiter die Backend-Tests und `deploy/compose/smoke.sh`.

## Invarianten

- **E1** Der Code steht nur in den zwei stdout-Zeilen eines Starts, solange offen ist; nie in Zeile, Log-Datensatz, Audit, Outbox, Antwort, Fehlertext. Das Passwort der Inhaberin nirgends außer als Hash. Beleg: `tests/test_private_path_setup.py`.
- **E2** Mit mindestens einer Person oder gesetzter Marke legt keine Route und kein Start eine Inhaberin an.
- **E3** Auf einer Datenbank mit Personen ändert dieses Paket am Start nichts außer der Migration und einem `UPDATE` der Marke, falls sie fehlt; kein neuer Exit-Code, keine neue Pflichtvariable.
- **E4** Die Wurzel-`docker-compose.yml` bekommt keine Variable, keinen Dienst, kein Volume (S7 des Schlusspakets).

## Global Constraints

- Postgres only; `router → service → repository`; Dateien ≤ 300 Zeilen; jedes gespeicherte Feld hat einen getesteten Leser (`nonce`: die Ableitung; `completed_at`: der Zustand).
- Fehlerform `{"error": {"code", "message", "trace_id"}}`; neue Codes `setup.not_found`, `setup.code_invalid`, `setup.limited`, `setup.completed`, jeder mit de/en-Text (`features/setup/errors.test.ts`, das die `setup.*`-Literale von `backend/app` liest, Muster `demo/errors.test.ts`).
- Jeder Text über i18n (`locales/{de,en}/setup.json`, `node scripts/check-i18n.mjs`); jedes Feld mit Hilfetext (`FieldHelp`, `aria-describedby`); Tastatur, Fokus je Schritt auf die Überschrift.
- Neue Einstellung: beide Compose-Dateien, Chart (Werte, Schema, Helfer, Chart-Regel), `docs/KONFIGURATION.md`, `system_info/listing`.
- Audit-Aktion `setup.completed` in `features/admin/audit/actions.ts` und `locales/*/audit.json` (`tests/test_audit_action_names.py`).
- Commits `<area>: <imperative summary>`, englisch, mit den Trailern des Briefs; nie pushen; CLAUDE.md nur als Patch `/home/claude/m11work/setup-claude.patch`.

## Review Focus

1. **Update einer lebenden Installation:** Image neu gezogen, Migration läuft, Start: kein Code im Protokoll, Status zu, Anmeldung wie zuvor. → Task 1, `test_a_database_with_people_is_closed_by_the_migration`; Task 2, `test_a_start_with_people_prints_nothing`.
2. **Ausrollen mit altem Prozess:** Die Migration lief auf leerer Datenbank (Marke offen), ein 1.0.0-Prozess legt die Inhaberin aus der Umgebung an. Erwartet: sofort zu (Personen zählen), der nächste Start setzt die Marke. → Task 1, `test_people_without_the_mark_close_it_and_the_start_sets_it`.
3. **Zwei Browser zugleich:** genau eine Inhaberin, eine Organisation, der andere 409. → Task 2, `test_two_completions_at_once_make_one_owner` (`real_db`).
4. **Kein `HERD_SECRET_KEY`** (Compose-Referenz, Chart): zu, eine klare Warnung, die Anmeldeseite wie heute. → Task 1, `test_without_a_secret_key_it_stays_closed`.
5. **Die Betreiberin verliert den Code oder startet neu:** derselbe Code steht im nächsten Start wieder da, auf jedem Knoten. → Task 2, `test_every_start_prints_the_same_code_while_open`.

---

## Aufgaben

### Task 1: Zustand, Marke und Bootstrap (Backend)

**Files:**
- Create: `backend/alembic/versions/20270425_f9d5b3a7c1e4_installation_setup.py`, `backend/app/core/config_setup.py`, `backend/app/modules/setup/{__init__,models,repository,state}.py`
- Modify: `backend/app/core/config.py` (Mixin), `backend/app/core/retention.py`, `backend/app/modules/orgs/service.py`, `backend/app/modules/system_info/listing.py`
- Test: `backend/tests/test_setup_migration.py`, `test_setup_state.py`, `test_bootstrap.py` (bzw. die Datei, die `ensure_bootstrap` heute prüft; erweitern), `test_retention.py`, `test_system_info.py`

**Interfaces (Produces):**
- `SetupRepository(session)`: `row() -> InstallationSetup | None`, `ensure_row() -> InstallationSetup` (legt sie mit `secrets.token_bytes(16)` an, `ON CONFLICT DO NOTHING`), `complete(now) -> None` (setzt `completed_at` nur, wenn NULL).
- `state.is_open(session, settings) -> bool` (Entscheidung 1; merkt sich „zu“ im Prozess: `state.closed_for_good()`/`state.forget()` nur für Tests) und `state.Standing` (`OPEN`, `CLOSED`, `UNAVAILABLE`).
- `orgs/service.found_installation(session, *, org_name: str, email: str, name: str, password: str, locale: str = "de", time_zone: str | None = None) -> User` (wirft `ValidationFailed` der Passwortprüfung; setzt die Marke über `SetupRepository.complete`; der Aufrufer hält die Sperre und committet).
- `orgs/service.ensure_bootstrap(session, settings) -> Standing`: wie heute, dazu: Person gefunden → Marke nachsetzen, `CLOSED`; aus der Umgebung angelegt → `CLOSED`; sonst Schalter an und Schlüssel da → `ensure_row`, `OPEN`; sonst `UNAVAILABLE` mit der Warnung `setup.unavailable` (`reason` `disabled`|`secret_key_missing`). `bootstrap.skipped` bleibt für `UNAVAILABLE`.

- [ ] **Schritt 1: Tests der Migration** (auf einer eigenen Datenbank, Muster der vorhandenen Migrationstests): `test_a_database_with_people_is_closed_by_the_migration` (auf `e7c3a1f5b9d2` eine Organisation und eine Person einfügen, `upgrade` → `completed_at IS NOT NULL`), `test_an_empty_database_stays_open` (Zeile da, `completed_at IS NULL`, Nonce 16 Byte), `test_downgrade_drops_the_table`. Laufen lassen: rot.
- [ ] **Schritt 2:** Migration und Modell schreiben, `retention.py` (`"installation_setup": Keep("one row: whether the installation was set up; never cleared")`). `uv run python -m scripts.check_migrations` grün (ein Kopf, nur erweiternd).
- [ ] **Schritt 3: Tests des Zustands:** `test_open_needs_no_person_no_mark_a_key_and_the_switch` (jede der vier Bedingungen einzeln gebrochen → zu), `test_without_a_secret_key_it_stays_closed`, `test_closed_is_remembered_and_open_is_read_again` (Zahl der Statements nach „zu“: 0), `test_people_without_the_mark_close_it_and_the_start_sets_it`.
- [ ] **Schritt 4: Tests des Bootstraps:** `test_the_env_bootstrap_sets_the_mark_with_the_owner` (eine Transaktion: Rollback nimmt beides), `test_a_start_without_credentials_opens_the_wizard` (`OPEN`, Zeile da, niemand angelegt), `test_with_the_switch_off_nothing_opens`, die bestehenden Bootstrap-Tests unverändert grün.
- [ ] **Schritt 5:** `config_setup.py` (`setup_enabled: bool = True`), `state.py`, `found_installation` aus dem Rumpf von `ensure_bootstrap` herauslösen, `ensure_bootstrap` darauf umstellen; `listing.SHOWN` um `setup_enabled` (`Show.VALUE`, Leser `api`).
- [ ] **Schritt 6:** Gates: `pytest` der berührten Dateien, `test_retention`, `test_system_info*`, `test_file_lengths`, ruff, mypy, `check_migrations`. Commit `setup: add the installation mark and open the wizard when nobody exists`.

### Task 2: Code, Routen, Protokollzeile (Backend)

**Files:**
- Create: `backend/app/modules/setup/{code,service,schemas,router,notice}.py`
- Modify: `backend/app/web/api_routes.py`, `backend/app/launch.py` (nach `bootstrap`: `notice.announce`), `backend/tests/route_table.py`, `backend/tests/test_write_limit_routes.py` (`EXEMPT` mit Grund), `frontend/src/features/admin/audit/actions.ts`, `frontend/src/locales/{de,en}/audit.json`
- Test: `backend/tests/factories_setup.py` (Fixture `fresh`: leere Datenbank mit Zeile, Schlüssel gesetzt, `state.forget()`; `code_of(session, settings)`), `test_setup_code.py`, `test_setup_routes.py`, `test_setup_races.py`, `test_setup_notice.py`, `test_private_path_setup.py`

**Interfaces:**
- Consumes: Task 1.
- Produces: `code.setup_code(secret_key: str, nonce: bytes) -> str` (Form `XXXXX-XXXXX-XXXXX-XXXXX`), `code.matches(given: str, expected: str) -> bool`; `SetupService(session, settings).check_code(code, address)` und `.complete(body, address) -> User`; `notice.announce(standing, settings, session_factory, out=sys.stdout)`; Schemas `SetupStatusOut{open}`, `SetupCodeIn{code}`, `SetupIn{code, org_name, name, email, password, locale, time_zone}`; Antwort des Abschlusses `MeOut`.

- [ ] **Schritt 1: Tests des Codes:** fester Vektor (Schlüssel und Nonce im Test, erwarteter Code als Literal, einmal berechnet und eingetragen), `test_another_nonce_or_key_gives_another_code`, `test_matching_ignores_case_spaces_and_dashes`, `test_matching_compares_in_constant_time` (`hmac.compare_digest` wird gerufen: monkeypatch zählt).
- [ ] **Schritt 2: Tests der Routen:**
  - `test_status_says_open_only_while_open` und `test_status_is_200_and_holds_nothing_else` (Schlüssel der Antwort genau `{"open"}`).
  - `test_a_wrong_code_is_403_and_counts` und `test_the_31st_wrong_code_from_one_address_is_429` (eine andere Adresse geht weiter).
  - `test_completing_makes_the_organisation_the_owner_and_her_session`: 201, `MeOut` mit `backup.manage`, Cookie gesetzt, `locale`/`time_zone` an der Person, „Allgemein“ und `#allgemein` da, Marke gesetzt, ein Audit `setup.completed` mit Details `{"via": "wizard"}`.
  - `test_a_guessable_or_short_password_is_refused_and_nothing_is_made` (Codes der bestehenden Regeln; danach noch offen).
  - `test_once_closed_both_posts_are_404_before_the_body_is_validated` (ein Körper, der die Prüfung nicht besteht → 404, nicht 422; Text, der kein JSON ist, bleibt 422, Review SB-2) für: nach dem Abschluss, mit einer Person, mit Schalter aus, ohne Schlüssel.
  - `test_in_maintenance_every_setup_route_is_503`, `test_without_the_csrf_header_a_post_is_403`.
  - `test_two_completions_at_once_make_one_owner` (`real_db`, zwei Sitzungen, `asyncio.gather`): Statuscodes `{201, 409}`, 409 trägt `setup.completed`, eine Person, eine Organisation.
- [ ] **Schritt 3: Tests der Protokollzeile:** `test_every_start_prints_the_same_code_while_open` (zweimal `announce` → zweimal dieselben zwei Zeilen, die zweite endet auf den Code von `code_of`, die erste nennt `<public_url>/setup`), `test_a_start_with_people_prints_nothing`, `test_unavailable_prints_nothing`, `test_the_code_never_reaches_the_logging` (caplog leer vom Code).
- [ ] **Schritt 4: `test_private_path_setup.py`:** nach einem ganzen Durchlauf (falsche Codes, Abschluss, zweiter Versuch) stehen Code und Passwort in keiner Zeile von `audit_entry`, `event_outbox`, `rate_limit_hit`, `installation_setup`, in keinem Log-Datensatz und keiner Antwort.
- [ ] **Schritt 5:** Umsetzen. `router.py`: Abhängigkeit `setup_open` am Router der beiden POST; die Adresse wie die Anmeldung (`request.client.host`). `service.complete`: Fehlversuchsplatz reservieren (`FailureLimiter.begin`, commit) → Code prüfen (`fail`/`end`) → `advisory_xact_lock("bootstrap")` → `is_open` erneut, sonst `Conflict("setup.completed")` → `found_installation` → Audit → `open_session`. `launch.bootstrap` gibt das `Standing` zurück; `serve` ruft `notice.announce` vor dem Bau der Server.
- [ ] **Schritt 6:** `route_table.py` (`GET /api/setup/status`, `POST /api/setup/code`, `POST /api/setup`: `public`, Wächter `setup`), `EXEMPT` („anonymous; bounded by the failure limiter, closed for good after the first owner“), Audit-Aktion mit Texten. `npm run generate:api`.
- [ ] **Schritt 7:** Gates: die neuen Tests, `test_route_guards`, `test_write_limit_routes`, `test_audit_action_names`, `test_launch`, `test_file_lengths`, ruff, mypy; Frontend `check:api`, `typecheck`. Commit `setup: serve the wizard's routes behind a one-time code`.

### Task 3: Der Assistent im Browser (Frontend)

**Files:**
- Create: `frontend/src/features/setup/{queries.ts,SetupPage.tsx,CodeStep.tsx,AccountStep.tsx,SummaryStep.tsx,form.ts,errors.test.ts,Setup.test.tsx,form.test.ts}`, `frontend/src/locales/{de,en}/setup.json`, `frontend/src/app/router/setupRoutes.tsx`
- Modify: `frontend/src/app/router/{base.tsx,routes.tsx}`, `frontend/src/lib/i18n.ts` (Namensraum-Datei einhängen), die Test-Grundausstattung (`src/test/…`: Standardantwort `GET /api/setup/status` → `{open: false}`), `frontend/src/locales/i18n.test.tsx`

**Interfaces:**
- Consumes: Task 2 (`SetupStatusOut`, `SetupIn`, Codes).
- Produces: `setupQuery` (Schlüssel `['setup','status']`; Fehler lesen sich als `{open: false}`), `useCheckSetupCode()`, `useCompleteSetup()` (beide `gcTime: 0`; der Erfolg setzt `meQuery` und `setupQuery` auf zu), Route `/setup`; `form.setupSchema` (zod, aus `openapi.json` abgeleitet, plus Passwortlänge aus der API-Konstante, wie das Formular der Demo).

- [ ] **Schritt 1: Tests** (`Setup.test.tsx`, mit `renderApp`):
  - `shows the wizard instead of the login while the server says open` und `an installed system never shows it` (Status zu: `/setup` leitet nach `/login`; Status-Fehler 503: ebenso).
  - `the language choice switches every text at once` (English → Überschrift englisch, `herd.locale` gesetzt, `locale: 'en'` im Abschluss).
  - `a wrong code stays on the first step and says so`, `too many tries are worded` (429).
  - `completing signs her in and leads to the first steps` (POST-Körper geprüft, Navigation `/welcome`).
  - `a setup someone else finished says so and offers the sign-in` (409 und 404).
  - `every field has its help text` (jedes Eingabefeld hat `aria-describedby` auf einen nicht leeren Text), `each step moves the focus to its heading`.
  - `the code is kept nowhere but in the page` (`localStorage` und `sessionStorage` nach dem Durchlauf ohne den Code).
  `errors.test.ts`: jedes `setup.*`-Literal aus `backend/app` ist in beiden Sprachen worded.
- [ ] **Schritt 2:** Umsetzen nach Entscheidung 11 und 14. `loginRoute.beforeLoad`: nach `me` der Status; `setupRoute.beforeLoad`: `me` → `/spaces`, zu → `/login`. Texte: Titel „Einrichtung“/„Setup“, der Hinweis zum Code nennt den Container `app`, Hostingers Docker Manager und `docker compose logs app`, mit `HelpLink` auf `HOSTINGER.md`. Zeitzone über `ZoneOptions`.
- [ ] **Schritt 3:** Gates: `npm run lint`, `typecheck`, die neuen vitest-Dateien, `LoginPage.test.tsx`, `locales/i18n.test.tsx` (rendert `/setup`), `node scripts/check-i18n.mjs`, `test_file_lengths`. Commit `setup: add the wizard before the sign-in`.

### Task 4: „Erste Schritte“ (Frontend)

**Files:**
- Create: `frontend/src/features/setup/welcome/{WelcomePage.tsx,cards.ts,StepCard.tsx,Welcome.test.tsx}`
- Modify: `frontend/src/app/router/setupRoutes.tsx`, `frontend/src/features/admin/AdminHome.tsx` (+ Test), `frontend/src/locales/{de,en}/setup.json`, `frontend/src/features/admin/help.test.tsx` (falls die Seite Formularfelder zeigt: keine geplant)

**Interfaces:**
- Consumes: bestehende Hooks (`useDemo`, Personenliste, OIDC-Anbieter, KI-Verbindungen, `useTotpStatus`, Sicherungsliste), `DemoLoadDialog`, `HelpLink`/`docs.ts`.
- Produces: Route `/welcome`; `cards.cardsFor(me, data) -> Card[]` (rein: welche Karten, welcher Zustand `open`|`done`|`unavailable`).

- [ ] **Schritt 1: Tests:** `cards.test` in `Welcome.test.tsx`: `only an owner gets the page` (ohne `backup.manage` „nicht gefunden“), `a card reads done from what exists` (zweite Person → Personen erledigt; ein Anbieter → Anmeldung; `enabled_at` → zweiter Faktor; eine Verbindung → KI; ein Archiv → Sicherung; `load.state == done` → Demo), `the demo card is absent when the demo is switched off` (404), `the demo card opens the existing dialog`, `every card links the page and the document it names`, `the page works in English`; `AdminHome`: Karte „Erste Schritte“ nur mit `backup.manage`.
- [ ] **Schritt 2:** Umsetzen nach Entscheidung 12. Karten als Liste mit Überschrift je Karte, Zustand als Text (nicht nur Farbe), Knopf als Link. Hinweistexte zur Selbstregistrierung (nur über einen Anbieter, der die Adresse bestätigt, und erst nach Freigabe) aus `ANMELDUNG.md` in einem Satz.
- [ ] **Schritt 3:** Gates wie Task 3. Commit `setup: lead the first owner through the first steps`.

### Task 5: Bereitstellung — Schalter, Hostinger, Rauchtests

**Files:**
- Modify: `deploy/compose/compose.yml`, `deploy/compose/compose.nodes.yml`, `deploy/helm/to-herd-cats-ai/{values.yaml,values.schema.json,templates/_helpers.tpl,README.md}`, `deploy/helm/scripts/chart-rules-admin.sh`, `.env.example` (nur Kommentare), `docker-compose.yml` (nur Kommentare), `backend/app/stack/init.py` (die Zeile für leeres `ADMIN_PASSWORD`), `deploy/scripts/hostinger-smoke.sh`, `backend/tests/test_hostinger_compose.py`, `backend/tests/test_stack_init*.py`
- Create: `backend/tests/test_setup_settings_deploy.py` (Muster `test_demo_settings_deploy.py`)

- [ ] **Schritt 1: Tests:** `test_setup_settings_deploy.py` (`HERD_SETUP_ENABLED` in beiden Compose-Dateien am API-Dienst, im Chart nur an der API, Standard gleich dem des Codes, nicht im Hostinger-Stack); in `test_hostinger_compose.py`: `test_the_wizard_needs_no_variable` (die Datei nennt weder `HERD_SETUP_*` noch ein neues Volume oder einen neuen Dienst; `app` liest `HERD_SECRET_KEY_FILE`; `.env.example` sagt bei `ADMIN_EMAIL`, dass leer der Assistent gilt); `init`: bei leerem `ADMIN_PASSWORD` lautet die Zeile `ADMIN_PASSWORD is empty: the setup wizard at https://<DOMAIN>/setup makes the first person (code: log of app)` und nennt nie einen Code.
- [ ] **Schritt 2:** Schalter in Compose und Chart (`setup.enabled`, Chart-Regel: gesetzt nur an der API, `false` kommt als `"false"` an), `check_values.py`, `helm lint --strict`, `check-chart-rules.sh` grün.
- [ ] **Schritt 3: `hostinger-smoke.sh`** nach Entscheidung 15 umbauen. Der Code wird mit `compose logs app | sed -n 's/^.*setup code: //p' | tail -1` gelesen und nie ausgegeben (`set +x` um die Stelle). Neue Prüfzeilen am Ende jedes Schritts („wizard ok: …“). Lokal laufen lassen, wenn Docker da ist; sonst im Bericht sagen, dass nur CI es belegt.
- [ ] **Schritt 4:** `deploy/compose/smoke.sh` bleibt beim Umgebungs-Bootstrap und prüft zusätzlich: Status `open: false`, keine Zeile `setup code` im Protokoll.
- [ ] **Schritt 5:** Gates: `test_hostinger_compose`, `test_setup_settings_deploy`, `test_settings_doc` (rot bis Task 7, dort grün; hier die Zeile in `KONFIGURATION.md` gleich mitschreiben), Chart-Prüfungen. Commit `deploy: let the Hostinger stack start through the wizard`.

### Task 6: Browsertest

**Files:**
- Create: `e2e/setup/setup.config.mjs`, `e2e/setup/setup-wizard.spec.mjs`, `e2e/setup/setup-helpers.mjs`
- Modify: `e2e/global-setup.mjs` (mit `HERD_E2E_NO_OWNER=1`: ohne `HERD_BOOTSTRAP_*`, ohne die Schritte, die sich als Inhaberin anmelden; das stdout der App zusätzlich in die Datei `HERD_E2E_APP_LOG`), `e2e/package.json` (`npm run setup-wizard`), `.github/workflows/ci.yml` (ein Schritt im Job der Browsertests)

- [ ] **Schritt 1: Spec schreiben** (rot, solange `global-setup` die Variable nicht kennt): die leere Installation leitet `/` und `/login` nach `/setup`; ein falscher Code wird abgelehnt; der Code aus dem Protokoll (`setup-helpers.codeFromLog`) geht; English gewählt, Organisation, Konto, Zeitzone; nach „Set up“ steht „First steps“ und die Seitenleiste; `/setup` leitet nun nach `/spaces`; abgemeldet zeigt `/setup` die Anmeldung; ein zweiter Browserkontext mit dem alten Code bekommt beim direkten `POST /api/setup` 404; „Erste Schritte“ → Demo-Karte öffnet den Dialog (nicht laden). Keine festen Wartezeiten; kein Konsolenfehler und keine fehlgeschlagene Anfrage außer den erwarteten 403/404 (wie die Befundliste des Rundgangs).
- [ ] **Schritt 2:** `global-setup.mjs` erweitern, eigene Ports und Datenbank wie der Rundgang; die übrigen Specs und der Rundgang unverändert grün (Stichprobe: `demo-data.spec.mjs`, `totp.spec.mjs`, `npm run walk` ohne neuen Befund durch `GET /api/setup/status`).
- [ ] **Schritt 3:** `npm run check`, der neue Lauf dreimal in Folge grün. Commit `e2e: walk a fresh installation through the wizard`.

### Task 7: Abschluss — Dokumente, Spezifikation, Freigabe

**Files:**
- Modify: `docs/HOSTINGER.md`, `docs/INSTALLATION.md`, `README.md` (erste Schritte), `docs/ANMELDUNG.md`, `docs/SICHERHEIT.md` (+ `tests/test_security_doc.py`), `docs/KONFIGURATION.md`, `docs/BETRIEB.md` (Updates: nichts zu tun), `deploy/compose/README.md`, `docs/RELEASE-1.1.0.md`, `docs/RELEASE-NEXT.md`, `docs/STECKBRIEF.md`, `docs/superpowers/specs/2026-11-12-to-herd-cats-ai-design.md`, `backend/alembic/RELEASED`, ggf. `docs/bilder/` (höchstens ein Bild des Assistenten, die Grenze von zwölf bleibt)
- Create: `/home/claude/m11work/setup-claude.patch`

- [ ] **Schritt 1: Dokumente.** `HOSTINGER.md`: der empfohlene Weg wird „bereitstellen → `DOMAIN` eintragen → neu bereitstellen → `https://DOMAIN` öffnen → Code aus dem Protokoll von `app` (Docker Manager → Container → Logs, Zeile `setup code`) → einrichten“; `ADMIN_*` als zweiter Weg ohne Assistenten, samt dem Satz, was gilt, wenn beides gesetzt ist; Fehlerhilfe („kein Code im Protokoll“: es gibt schon eine Person, oder der Assistent ist abgeschaltet). `INSTALLATION.md`: je Weg, wie die erste Person entsteht (Hostinger: Assistent; Compose: Umgebung, Assistent nur ohne die Pflichtvariable nicht erreichbar; Helm: Umgebung oder Assistent mit `kubectl logs`, `HERD_SECRET_KEY` nötig). `ANMELDUNG.md`: die drei Wege zur ersten Person. `SICHERHEIT.md`: Zeile zum Assistenten (Code abgeleitet, 100 Bit, Vergleich in konstanter Zeit, Fehlversuchsgrenze, die Protokollzeile als begründete Ausnahme, endgültig zu, Schalter). `KONFIGURATION.md`: `HERD_SETUP_ENABLED`. README: Checkliste der ersten Schritte verweist auf „Erste Schritte“.
- [ ] **Schritt 2: Freigabe.** `RELEASE-1.1.0.md` und `RELEASE-NEXT.md`: der Assistent, die Migration `f9d5b3a7c1e4` („für bestehende Installationen ohne Wirkung; kein Handgriff“), der Schalter; `backend/alembic/RELEASED` auf `f9d5b3a7c1e4`; `uv run python -m scripts.check_migrations --require-released-head` grün; Versionen bleiben 1.1.0. Die Probe nach `deploy/scripts/restore-rehearsal.sh` (ein Archiv von vor der Migration eingespielt: danach geschlossen) laufen lassen oder als CI-belegt melden.
- [ ] **Schritt 3: Spezifikation und Steckbrief** um den Assistenten ergänzen (Abschnitt Betrieb: die Regel aus Entscheidung 1 und 2 in zwei Absätzen).
- [ ] **Schritt 4: CLAUDE.md-Patch** (`REPLACE:/WITH:/END`, mit `/home/claude/m11work/apply_blocks.py` auf einer Kopie geprüft): ein Punkt „Setup wizard“ im Stack (Modul, Regel, Code, Routen, Protokollzeile, Tests), die Aufzählung im Kopf (Kopf der Migrationen, `RELEASED`), `docs/…`-Liste, e2e-Absatz, Hostinger-Absatz, Konventionen („`installation_setup` ist die eine Tabelle neben `rate_limit_hit` ohne `org_id`“).
- [ ] **Schritt 5: Ganzer Lauf.** Backend in Stücken (alle Tests), ruff, mypy, `check_migrations`, Lizenzen unverändert; Frontend `lint`, `typecheck`, `npm test`, `build`, `check:api`, `check-i18n`; `test_doc_links`, `test_settings_doc`, `test_security_doc`, `test_file_lengths`; Chart-Prüfungen; e2e `setup-wizard` und eine Stichprobe der übrigen. Commit `docs: describe the setup wizard and move RELEASED to its migration`.
- [ ] **Schritt 6: Review** über das ganze Paket (ein frischer Prüfer, Schwerpunkt die fünf Fälle des Review Focus und E1 bis E4), Fix-Welle, erneuter Lauf der betroffenen Gates.

## Reihenfolge und Parallelität

Task 1 → Task 2 nacheinander. Danach Task 3 und Task 5 nebeneinander (Task 3 braucht `openapi.json` aus Task 2); Task 4 nach Task 3; Task 6 nach Task 3 bis 5; Task 7 zuletzt. Geteilte Dateien: `locales/*/setup.json` und `setupRoutes.tsx` (Task 3, dann 4), `docs/KONFIGURATION.md` (Task 5, dann 7).

## Risiken

- **Der Code im Protokoll** ist eine bewusste Ausnahme (Entscheidung 5). Wer Protokolle an Dritte weiterleitet, bevor er einrichtet, gibt ihn mit; `SICHERHEIT.md` sagt das, der Schalter und `ADMIN_*` sind die Auswege.
- **Hostingers Docker Manager** muss stdout des Containers `app` zeigen; belegt ist das nur über `docker compose logs` im Rauchtest. Jans Abnahme an einem echten VPS bleibt offen (wie J1).
- **Eine eingespielte leere Datenbank in einem laufenden Prozess** liest sich bis zum Neustart als „zu“ (Entscheidung 2). Unkritisch (im Zweifel zu), dokumentiert.
- **Der Status bleibt als eine Route erreichbar** (`{"open": false}`), entgegen der Vorgabe „nichts erreichbar“; begründet in Entscheidung 9. Wer das nicht will: die Alternative ist ein Kopffeld an der 401-Antwort von `/api/auth/me`, nur solange offen; das ändert Task 2 und 3, sonst nichts.

## Abdeckung des Auftrags (Selbstprüfung)

| Auftrag | Wo |
|---|---|
| Wann offen, wie endgültig zu, Migration, `RELEASED` | Entscheidungen 1–3, Task 1, Task 7 |
| Wer darf, Code, Protokoll, Wettlauf, Umgebungs-Bootstrap | Entscheidungen 4–8, Task 2 |
| Schritte, Hilfetexte, beide Sprachen | Entscheidungen 10–12, Tasks 3, 4 |
| Routen, 404 vor der Prüfung des Körpers, Wartung, Schreibgrenze, CSRF, Audit, keine Metrik | Entscheidung 9, 10, Task 2 |
| Dokumente, CLAUDE.md-Patch, Hostinger-Tests, Rauchtest, e2e | Tasks 5, 6, 7 |
| Update aus GHCR ohne Wirkung | E3, Review Focus 1 und 2, Task 7 Schritt 2 |
