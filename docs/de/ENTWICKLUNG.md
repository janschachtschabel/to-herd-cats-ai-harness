# Entwicklung

[English](../DEVELOPMENT.md) · **Deutsch**

Wie die App aus einem Checkout läuft, wie Demo-Daten geladen werden, wie sich KI ohne
Anbieter ausprobieren lässt und wie die Prüfungen laufen. Die Regeln für Beiträge stehen
in [`CLAUDE.md`](../../CLAUDE.md).

## Wie die App gebaut ist

Ein modularer Monolith auf PostgreSQL: Ein Image führt die API, den Worker (Outbox,
Agentenläufe, Zeitpläne, Abgleich und E-Mail-Eingang) und den Live-Editor aus, als ein
Prozess oder als getrennte Rollen. Alles, was nach außen geht, passiert eine Sperre.

![Überblick: Browser und Reverse-Proxy vor der API; API, Worker und Collab mit PostgreSQL, Dateien und Sicherungen; Modellanbieter, MCP, Google, IMAP/SMTP und OIDC nur über die Egress-Sperre](../architecture/overview.svg)

Im Code: Router → Service → Repository; Ereignisse gehen über die Outbox zu den Handlern
des Workers und über NOTIFY und SSE in den Browser; nur `app/runtime/` spricht mit
Pydantic AI. Python 3.13 mit FastAPI und SQLAlchemy, React 19 mit TypeScript, ein
Node-Prozess für das Live-Bearbeiten.

![Schichten: Router, Service, Repository und PostgreSQL; Outbox, Worker-Handler, NOTIFY und SSE zurück zum Browser; die Laufschleife ruft Modelle nur über app/runtime/](../architecture/layers.svg)

Alle sieben Diagramme (englisch beschriftet) und wie sie entstehen:
[die Architektur](architektur/README.md).

## Aus einem Checkout starten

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
Standardwert in [`docs/KONFIGURATION.md`](KONFIGURATION.md), die Zusammenhänge in
den Dokumenten ihres Bereichs. Grundeinstellungen der Prozesse, die selten
zu ändern sind:

| Variable | Standard | Wirkung |
|---|---|---|
| `HERD_PUBLIC_PORT` | `8080` | Port der API und der Weboberfläche (`/api`, `/mcp`, `/collab`) |
| `HERD_INTERNAL_PORT` | `9090` | Port für Proben (`/health`, `/ready`), Metriken (`/metrics`) und die Rückrufe des Collab-Prozesses (`/internal/*`); nie nach außen freigeben |
| `HERD_BOOTSTRAP_ORG_NAME` | `Meine Organisation` | Name der Organisation, die der allererste Start aus der Umgebung anlegt (die Einrichtung im Browser fragt selbst danach; die Oberfläche ändert ihn danach nicht; `restore apply --replace` verlangt ihn als Bestätigung); ein Wort daraus darf nicht im Passwort der ersten Inhaberin stehen |
| `HERD_SESSION_COOKIE_NAME` | `herd_session` | Name des Sitzungs-Cookies; über https mit dem Präfix `__Host-` ([`docs/ANMELDUNG.md`](ANMELDUNG.md)) |
| `HERD_COLLAB_API_URL` | `http://127.0.0.1:<HERD_INTERNAL_PORT>` | Wo der Collab-Prozess die API erreicht (ihren internen Port); nur für die Rolle `collab` in einem eigenen Container oder Pod nötig (Compose und Chart setzen sie) |
| `HERD_COLLAB_SCRIPT` | `collab/server.mjs` des Quellstands (im Image `/app/collab/server.mjs`) | Das Skript, das `node` als Collab-Prozess startet; nur für eigene Pfade |
| `HERD_COLLAB_ADVERTISE_URL` | in Rolle `all` `ws://127.0.0.1:<HERD_COLLAB_PORT>` | Wo die API eine Collab-Instanz erreicht (`ws://host:port`); Pflicht für die Rolle `collab` (ohne startet sie nicht; Chart: Pod-IP, Compose: Containername); in Rolle `all` setzt die App sie selbst ([`docs/WIKI.md`](WIKI.md), „Mehrere Collab-Instanzen“) |

Nach Änderungen an der API `npm run generate:api` im Frontend ausführen.

Demodaten für eine frische Test-Installation (drei Personen, der Bereich „Team Nord“
mit zwei Seiten, Kanäle mit Threads, Erwähnungen und Reaktionen, eine Direktnachricht,
eine Seiten-Diskussion mit Systemmeldungen, dazu elf Tickets: ein Epic mit Stories,
Aufgaben und einem Fehler in mehreren Status samt einem eigenen Status „Blockiert“,
Zuweisungen, Tags, eine verknüpfte Seite, Kommentare und ein Ticket-Schlüssel im Kanal;
drei Sprints: „Sprint 45“ abgeschlossen mit Bilanz, „Sprint 46“ laufend, „Sprint 47“
geplant, und ein Vorrat; ein Whiteboard mit Ideen für den
Kick-off; und drum herum eine kleine Firma, `backend/app/demo/company/`:
drei weitere Personen, ein zweites Team „Kundenservice“ mit eigenem Bereich, ein Handbuch
aus mehreren Seiten, weitere Tickets, Gespräche und Termine; der Worker muss laufen). Das Kommando ist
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
([Demo M9](../demo/m9.md)). Ohne diese Schalter erreicht die Demo kein fremdes Netz.
Mit `--totp-file <Datei>` meldet sich Ben mit zweitem Faktor an: Das Skript richtet TOTP
für ihn über die API ein und schreibt den Schlüssel (für eine Authenticator-App) und
seine zehn Wiederherstellungscodes in die neue Datei (nur für ihre Besitzerin lesbar,
Modus 0600; eine vorhandene Datei überschreibt es nie). Ausgegeben wird davon nichts.
Kalender legt das Skript immer an (den Kalender „Team Nord“ mit einer Wochenrunde,
einen Kick-off, einen ganztägigen Ausflug und Bens private Termine); mit
`--calendar-stub <URL>` verbindet Anna außerdem den CalDAV-Stub der Tests
(`python -m tests.support.caldav_stub_process`; die App braucht dessen Host in
`HERD_CALENDAR_ALLOWED_HOSTS`, sein Zertifikat in `SSL_CERT_FILE` und
`HERD_SECRET_KEY`), Einzelheiten in [Demo M10](../demo/m10.md).
Mit `--drive-stub <URL>` (der OAuth-Stub der Tests) verbindet Anna „Team Nord“ mit dem
Drive-Stub und hängt einen Ordner und ein Dokument an; mit `--mail-stub <URL>` (die
Steuerung des Mail-Stubs, `python -m tests.support.mail_stub_process`) verbindet sie das
Team-Postfach „Team Nord Post“ mit Eingang, eine Kundenmail kommt an, ein Angebot bleibt
Entwurf. Beides nur gegen Stubs (echtes Google: Frage J1), Einzelheiten und nötige
Einstellungen in [Demo M11](../demo/m11.md).

### KI ausprobieren

Ohne echten Anbieter geht es mit dem Stub aus den Tests (`backend/tests/support/openai_stub.py`;
Testcode, nicht im Image):

```bash
cd backend && uv run python -m tests.support.openai_stub --port 8099
```

Dann in der App (Verwaltung → KI-Einstellungen): eine Verbindung der Art `local` mit
`http://127.0.0.1:8099/v1` einrichten (ohne Schlüssel), „Modelle abrufen“ oder das
Modell `gpt-6-luna` eintragen, testen und unter der Zuordnung als „Standard der
Organisation“ wählen. Danach unter
Verwaltung → Agenten einen Agenten anlegen (aktiv, mit verantwortlicher Person) und ihm
eine Direktnachricht schreiben; der Worker muss laufen (`HERD_ROLE=all` oder ein
eigener `worker`). Der Stub antwortet „stub reply“; was er sagen oder welche Werkzeuge
er aufrufen soll, legt `POST /_stub/script` fest ([`docs/KI.md`](KI.md#testen-ohne-anbieter)).
In Compose läuft der Stub nicht mit; die Verbindung braucht dort eine Adresse, unter der
der App-Container den Stub erreicht (Stub mit `--host 0.0.0.0`). Diesen Weg hat hier
niemand geprüft.

Regeln für Beiträge: [`CLAUDE.md`](../../CLAUDE.md) (Schichten, `org_id`, Paginierung,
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
