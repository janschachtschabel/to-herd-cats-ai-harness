# Einstellungen (Konfiguration)

[English](../CONFIGURATION.md) · **Deutsch**

Hier steht jede Einstellung der App an einer Stelle: ihr Name, ihr Standardwert, welcher
Teil der App sie liest, was sie bewirkt und wo man sie im jeweiligen Installationsweg
setzt. Die Fachdokumente (zum Beispiel [KALENDER.md](KALENDER.md) oder
[MAIL.md](MAIL.md)) erklären die Zusammenhänge und verweisen hierher.

Die meisten Installationen brauchen nur wenige Einstellungen. Alles andere hat einen
Standardwert, der für ein Team von bis zu einigen hundert Personen passt.

Welche Werte eine laufende Installation tatsächlich nutzt, zeigt die Verwaltung unter
**Verwaltung → System** (`/admin/system`, für Inhaberinnen und alle mit dem Recht, das
Protokoll zu lesen). Die Seite kennt nur, was der API-Prozess liest, der ihr antwortet:
Einstellungen, die nur der Worker, der Sicherungsdienst oder die Migration liest, zeigt
sie ohne Wert mit dem Hinweis, wo sie eingestellt werden (zum Beispiel „wird im Worker
eingestellt“); läuft alles in einem Prozess (Rolle `all`), zeigt sie auch die Werte des
Workers und der Migration. Geheime Werte erscheinen dort nie, nur ob sie gesetzt sind;
beim Sicherungsordner steht, ob er vorhanden und beschreibbar ist.

![Verwaltung → System: jede Einstellung des Betreibers, mit ihrem Namen und ob sie der Standard ist](../images/tour/de/37-system.webp)

## Das Wichtigste in Kürze

- **Eine Adresse:** `HERD_PUBLIC_URL` ist die Adresse, unter der Menschen die App
  öffnen. Hinter https gehört `HERD_COOKIE_SECURE=true` dazu.
- **Ein Schlüssel:** `HERD_SECRET_KEY` (mindestens 32 Zeichen, zum Beispiel
  `openssl rand -hex 32`) verschlüsselt gespeicherte Zugangsdaten. Wer ihn verliert, kann
  gespeicherte KI-Schlüssel, Kalender-, Drive- und Postfach-Zugänge nicht mehr lesen.
  Bewahren Sie ihn getrennt von den Sicherungen auf ([SICHERUNG.md](SICHERUNG.md)).
- **Die erste Person:** `HERD_BOOTSTRAP_ADMIN_EMAIL` und
  `HERD_BOOTSTRAP_ADMIN_PASSWORD` legen beim ersten Start die Inhaberin an.
- **Die Datenbank:** `HERD_DATABASE_URL` (ohne Kennwort) und das Kennwort in
  `HERD_DATABASE_PASSWORD_FILE`.

Die Docker-Server-Installation setzt all das selbst; dort tragen Sie nur Domain, E-Mail-Adresse
und Kennwort ein ([DOCKER-SERVER.md](DOCKER-SERVER.md)).

## So lesen Sie die Tabellen

- **Standard:** der Wert, wenn nichts gesetzt ist; „leer“ heißt: nicht gesetzt, die
  Funktion ist dann aus oder wird nicht gebraucht. Größen in KiB, MiB und GiB werden als
  Bytes angegeben (5 MiB = `5242880`). „erlaubt“ nennt den kleinsten und größten Wert; ein
  Wert außerhalb lässt die App nicht starten und nennt den Namen.
- **gelesen von:** welcher Teil der App den Wert liest.
  - **API:** der Teil, der Anfragen beantwortet.
  - **Worker:** der Teil, der im Hintergrund arbeitet (Agenten, Erinnerungen, Abgleiche,
    Postfach-Eingang).
  - **Collab:** der Prozess für gemeinsames Bearbeiten von Seiten.
  - **Befehle:** die Kommandos `python -m app.ops …` (Sicherung, Wiederherstellung) und
    `python -m app.stack …` (Einrichtung).

  Mit der Rolle `all` (Docker-Server und einfache Compose-Installation) laufen alle Teile in
  einem Container und lesen dieselben Werte.
- **Compose:** „ja“, wenn die Compose-Dateien in `deploy/compose/` den Wert aus der Datei
  `.env` übernehmen. Steht dort eine Datei in Klammern, gilt das nur für diesen Aufbau.
- **Chart:** der Wert im Helm-Chart (`values.yaml`), der die Einstellung setzt. „über
  `api.env`“ heißt: das Chart hat keinen eigenen Wert, Sie setzen die Variable selbst in
  `api.env`, `worker.env` oder `collab.env`. „fest“ heißt: das Chart setzt sie selbst.
- **Docker-Server:** „ja (`.env`)“, wenn Sie den Wert im Docker-Verwaltung eintragen können;
  „ja (fest …)“, wenn die Docker-Server-Datei ihn selbst setzt. Weitere Werte nimmt die
  Docker-Server-Installation absichtlich nicht an.

## Wo Sie Werte setzen

- **Docker-Server:** im Docker-Verwaltung unter den Umgebungsvariablen des Projekts (die Datei
  `.env`); die erlaubten Namen stehen in [`.env.example`](../../.env.example).
- **Docker Compose:** in `deploy/compose/.env` (Vorlage `.env.example` dort) und für
  KI-Schlüssel in `deploy/compose/ai.env`; danach `docker compose up -d`
  ([deploy/compose/README.md](../../deploy/compose/README.md)).
- **Helm:** in Ihrer `values.yaml` unter dem Wert der Spalte „Chart“, Geheimnisse nur als
  Verweis auf ein vorhandenes Kubernetes-Secret
  ([Chart-README](../../deploy/helm/to-herd-cats-ai/README.de.md)).
- **Selbst gestartet** (Entwicklung): als Umgebungsvariable oder in `backend/.env`.

Jede Einstellung beginnt mit `HERD_`. Nach einer Änderung starten Sie die betroffenen
Prozesse neu; die App liest die Werte nur beim Start.

## Namen, die Sie selbst wählen

Zwei Familien von Namen gibt es nicht fest, Sie legen sie selbst an:

- `HERD_AI_<NAME>`: ein Schlüssel eines KI-Anbieters, auf den eine KI-Verbindung als
  `env:HERD_AI_<NAME>` verweist (zum Beispiel `HERD_AI_OPENAI_KEY`). Der Schlüssel steht
  dann nur in der Umgebung, nie in der Datenbank. Namen, die schon eine Einstellung
  dieser Liste sind (etwa `HERD_AI_EGRESS_PROXY`), sind als Verweis gesperrt. Mehr in
  [KI.md](KI.md).
- `HERD_OIDC_<NAME>`: das Geheimnis eines Anmelde-Anbieters (zum Beispiel
  `HERD_OIDC_GOOGLE_SECRET`), auf das der Anbieter als `env:HERD_OIDC_<NAME>` verweist.
  Mehr in [ANMELDUNG.md](ANMELDUNG.md).

In Compose gehören beide in `deploy/compose/ai.env` (Vorlage `ai.env.example`), im Chart
in die Secrets `ai.existingSecret` und `oidc.existingSecret`. Die Docker-Server-Installation
nimmt sie nicht an; dort speichern Sie Schlüssel verschlüsselt in der Verwaltung.

## Was das Abbild vorgibt

Das Docker-Abbild setzt einige Werte anders als der Standard im Code, damit es ohne
weitere Angaben richtig läuft: `HERD_ENVIRONMENT=production`,
`HERD_STATIC_DIR=/app/static`, `HERD_PUBLIC_PORT=8080`, `HERD_INTERNAL_PORT=9090` und
`HERD_COLLAB_SCRIPT=/app/collab/server.mjs`. Ändern Sie sie nicht.

**Nie `HERD_ENVIRONMENT=test` im Betrieb:** dieser Wert schaltet Testrouten ein, mit denen
sich ohne Anmeldung Daten anlegen lassen.

## Grundlagen und Adresse

Welcher Teil der App in einem Prozess läuft, unter welcher Adresse sie erreichbar ist und was sie protokolliert.

| Name | Standard | gelesen von | Wirkung | Compose | Chart | Docker-Server |
|---|---|---|---|---|---|---|
| `HERD_ROLE` | `all`; erlaubt `api`, `migrate`, `all`, `collab`, `worker` | API, Worker, Collab-Start, Befehle | Welche Teile ein Prozess ausführt: `all` (alles in einem Container), `api`, `worker`, `collab` oder `migrate`. | ja | fest: je Deployment die passende Rolle | ja (fest: `all`) |
| `HERD_PUBLIC_URL` | leer | API, Collab | Die Adresse, unter der Menschen die App öffnen (`https://…`, ohne Pfad); nötig für Anmeldung über Google und andere Anbieter, Kalender und Rücksprünge. | ja | `publicUrl` | ja (fest: `https://` und `DOMAIN`) |
| `HERD_PUBLIC_PORT` | 8080 | API | Port, auf dem die App im Container Anfragen von außen annimmt. | – | fest: 8080 | – |
| `HERD_INTERNAL_PORT` | 9090 | API, Collab | Port für interne Abfragen: Bereitschaft, Messwerte und die Schnittstelle der Live-Bearbeitung; nie nach außen geben. | – | fest: 9090 | – |
| `HERD_KEEP_ALIVE_SECONDS` | 150; erlaubt 5 bis 3600 | API | Wie lange eine ruhende Verbindung offen bleibt; länger als die Wartezeit eines vorgeschalteten Proxys wählen. | – | über `api.env` | – |
| `HERD_FORWARDED_ALLOW_IPS` | `127.0.0.1` | API | Von welchen Adressen (Proxys) die App die mitgeschickte echte Adresse der Menschen übernimmt; wichtig für Sperren nach Fehlversuchen. | ja | `api.forwardedAllowIps` | ja (`.env`) |
| `HERD_COOKIE_SECURE` | `false` | API | Schickt das Anmelde-Cookie nur über https; hinter https immer einschalten (in Produktion mit https-Adresse Pflicht). | ja | `api.cookieSecure` | ja (fest: `true`) |
| `HERD_ENVIRONMENT` | `development`; das Abbild setzt `production` | API | Betriebsart; das Abbild setzt `production` (blendet die API-Dokumentation aus). `test` schaltet Testrouten ein: nie im Betrieb. | – | – (das Abbild setzt production) | – |
| `HERD_STATIC_DIR` | leer; das Abbild setzt `/app/static` | API | Ordner mit der gebauten Oberfläche, die die App selbst ausliefert; das Abbild setzt `/app/static`. | – | – (vom Abbild) | – |
| `HERD_LOG_FORMAT` | `json`; erlaubt `json`, `text` | API, Worker, Collab-Start, Befehle | Form der Protokollzeilen: `json` für Sammelsysteme, `text` zum Lesen am Bildschirm. | – | über `api.env` und `worker.env` | – |
| `HERD_LOG_LEVEL` | `INFO` | API, Worker, Collab-Start, Befehle | Wie ausführlich protokolliert wird (`DEBUG`, `INFO`, `WARNING`, `ERROR`). | ja | über `api.env` und `worker.env` | ja (`.env`) |
| `HERD_IMAGE_TAG` | Compose `local`, Docker-Server `latest` | Compose, Docker-Server | Welche Version des Abbilds gestartet wird. Docker-Server-Stack: leer die neueste Freigabe (`latest`), jede neue Bereitstellung holt sie; ein Wert wie `1.4` oder `1.4.0` hält eine Version fest. Compose: der Tag benennt nur das selbst gebaute Image; ein Update baut es aus den Quellen der Freigabe neu (`docker compose up -d --build`, [BETRIEB.md](BETRIEB.md#freigaben-und-updates)). | ja | – (`image.tag`) | ja (`.env`) |
| `HERD_BIND_ADDRESS` | `127.0.0.1` | Compose | Auf welcher Adresse des Servers die App lauscht; `127.0.0.1` heißt: nur ein Proxy auf demselben Server erreicht sie. | ja | – | – |
| `HERD_HOST_PORT` | 8080 | Compose | Port des Servers, auf den die App veröffentlicht wird. | ja | – | – |
| `HERD_HOST_PORT_B` | 8081 | Compose | Port des zweiten API-Knotens im Aufbau mit mehreren Knoten (`compose.nodes.yml`). | ja (`compose.nodes.yml`) | – | – |

## Datenbank

Wie die App PostgreSQL erreicht und mit welchen Rollen. Kennwörter stehen nie in der Adresse, sondern in einer Datei oder einem eigenen Wert.

| Name | Standard | gelesen von | Wirkung | Compose | Chart | Docker-Server |
|---|---|---|---|---|---|---|
| `HERD_DATABASE_URL` | `postgresql+asyncpg://herd:herd@localhost:5433/herd` | API, Worker, Collab-Start, Befehle | Adresse der Datenbank (`postgresql+asyncpg://benutzer@host:port/name`), ohne Kennwort. | ja | `database.url` (mit `postgresql.enabled` fest) | ja (fest: Rolle `herd_owner` auf `db`) |
| `HERD_DATABASE_PASSWORD` | leer | API, Worker, Collab-Start, Befehle | Kennwort der Datenbankrolle als Wert; nicht zusammen mit der Datei-Form setzen. | ja (`compose.roles.yml`) | – (`database.existingSecret` als Datei) | – |
| `HERD_DATABASE_PASSWORD_FILE` | leer | API, Worker, Collab-Start, Befehle | Datei, die das Kennwort der Datenbankrolle enthält; leer zählt als nicht gesetzt. | ja | `database.existingSecret` (Schlüssel password) | ja (fest: `/secrets/db_owner_password`) |
| `HERD_DATABASE_SSLMODE` | leer; erlaubt `disable`, `allow`, `prefer`, `require`, `verify-ca`, `verify-full` | API, Worker, Collab-Start, Befehle | Verschlüsselung zur Datenbank (`disable` bis `verify-full`); gilt auch für Sicherung und Wiederherstellung. | ja | `database.sslMode` | – |
| `HERD_DATABASE_SSLROOTCERT` | leer | API, Worker, Collab-Start, Befehle | Datei mit der Zertifizierungsstelle der Datenbank; mit `verify-ca` Pflicht. | ja | `database.caSecret` | – |
| `HERD_MIGRATE_DATABASE_URL` | leer | Migration, Befehle | Eigene Rolle, der das Schema gehört und die Migrationen ausführt; nur zusammen mit einer Laufzeitrolle. | ja | `database.migrate.url` | – |
| `HERD_MIGRATE_DATABASE_PASSWORD` | leer | Migration, Befehle | Kennwort der Migrationsrolle als Wert. | ja | – (`database.migrate.existingSecret` als Datei) | – |
| `HERD_MIGRATE_DATABASE_PASSWORD_FILE` | leer | Migration, Befehle | Datei mit dem Kennwort der Migrationsrolle. | ja (`compose.roles.yml`) | `database.migrate.existingSecret` | – |
| `HERD_DATABASE_RUNTIME_ROLE` | leer | Migration | Rolle, mit der die laufende App arbeitet; sie bekommt nach jeder Migration nur Datenrechte. | ja | `database.migrate.runtimeRole` | – |
| `HERD_APP_DB_PASSWORD` | leer (Pflicht mit `compose.roles.yml`) | Compose | Kennwort der getrennten Laufzeitrolle im Aufbau `compose.roles.yml` (`openssl rand -hex 24`). | ja (`compose.roles.yml`) | – | – |
| `HERD_DB_SUPERUSER_PASSWORD` | leer | Befehle (`app.stack db-owner`) | Kennwort des PostgreSQL-Verwalters, mit dem der Schritt `db-owner` die Rolle `herd_owner` anlegt; Compose setzt es aus `POSTGRES_PASSWORD`. | ja | – (das Chart nutzt sein eigenes Secret) | – |
| `HERD_TEST_DATABASE_URL` | `postgresql+asyncpg://herd:herd@localhost:5433/herd_test` | nur Tests | Datenbank der automatischen Tests; im Betrieb ohne Bedeutung. | – | – | – |

## Geheimnisse und Schlüssel

Jedes Geheimnis lässt sich als Wert oder, besser, als Datei angeben (`…_FILE`); beides zugleich ist ein Fehler beim Start.

| Name | Standard | gelesen von | Wirkung | Compose | Chart | Docker-Server |
|---|---|---|---|---|---|---|
| `HERD_SECRET_KEY` | leer; mindestens 32 Zeichen | API, Worker, Collab-Start, Befehle | Schlüssel, mit dem gespeicherte Zugangsdaten (KI-Schlüssel, Konten, Postfächer) verschlüsselt werden; mindestens 32 Zeichen, sicher aufbewahren. | ja | `ai.existingSecret` (Schlüssel HERD_SECRET_KEY) | – |
| `HERD_SECRET_KEY_FILE` | leer | API, Worker, Collab-Start, Befehle | Datei mit dem Schlüssel statt des Werts. | – | – | ja (fest: `/secrets/secret_key`) |
| `HERD_SECRET_KEY_PREVIOUS` | leer | API, Worker, Collab-Start, Befehle | Der vorige Schlüssel, nur während eines Schlüsselwechsels: Altes bleibt lesbar, bis es neu verschlüsselt ist. | ja | – (`ai.existingSecret`, Schlüssel HERD_SECRET_KEY_PREVIOUS) | – |
| `HERD_INTERNAL_TOKEN` | leer; mindestens 32 Zeichen | API, Collab | Gemeinsames Geheimnis von App und Live-Bearbeitung; mindestens 32 Zeichen. | ja | `collab.internalToken.existingSecret` (Schlüssel token) | – |
| `HERD_INTERNAL_TOKEN_FILE` | leer | API, Collab-Start | Datei mit dem internen Geheimnis statt des Werts. | – | – | ja (fest: `/secrets/internal_token`) |
| `HERD_INTERNAL_TOKEN_PREVIOUS` | leer | API | Das vorige interne Geheimnis, nur während eines Wechsels: die App nimmt beide an. | ja | `collab.internalToken.existingSecret` (Schlüssel previous) | – |
| `HERD_INTERNAL_TOKEN_PREVIOUS_FILE` | leer | API | Datei mit dem vorigen internen Geheimnis statt des Werts. | – | – | – |

## Erster Start

Was beim allerersten Start angelegt wird, solange es noch niemanden gibt; sonst legt
die Einrichtung im Browser die erste Person an ([Die erste Person](ANMELDUNG.md#die-erste-person)).

| Name | Standard | gelesen von | Wirkung | Compose | Chart | Docker-Server |
|---|---|---|---|---|---|---|
| `HERD_BOOTSTRAP_ADMIN_EMAIL` | leer | API (Start) | E-Mail-Adresse der ersten Inhaberin; leer: niemand wird angelegt (dann richtet man im Browser ein). Gesetzt, legt der Start sie an, und die Einrichtung im Browser ist zu. | ja | `secrets.existingSecret` | ja (fest: aus `ADMIN_EMAIL`) |
| `HERD_BOOTSTRAP_ADMIN_PASSWORD` | leer; 10 bis 200 Zeichen | API (Start) | Kennwort der ersten Inhaberin; es muss die Kennwortregeln erfüllen, sonst bricht der Start ab (Ende-Code 4). | ja | `secrets.existingSecret` | – |
| `HERD_BOOTSTRAP_ADMIN_PASSWORD_FILE` | leer | API (Start) | Datei mit dem Kennwort der ersten Inhaberin; eine leere Datei ist erlaubt. | – | – | ja (fest: aus `ADMIN_PASSWORD`) |
| `HERD_BOOTSTRAP_ORG_NAME` | `Meine Organisation` | API (Start) | Name der Organisation, die der erste Start aus der Umgebung anlegt (die Einrichtung im Browser fragt selbst danach); keine Oberfläche ändert ihn später. | – | über `api.env` | – |
| `HERD_SETUP_ENABLED` | `true` | API | Ob eine frische Installation, in der es noch niemanden gibt, im Browser unter `/setup` eingerichtet werden kann (mit dem Einrichtungscode aus dem Protokoll des Containers `app`; braucht `HERD_SECRET_KEY`); aus: nur über `HERD_BOOTSTRAP_ADMIN_*`. Nach der Einrichtung ohne Wirkung. Falsche Codes zählen je Client-Adresse; ohne den Proxy in `HERD_FORWARDED_ALLOW_IPS` ist das die des Proxys ([Betrieb](BETRIEB.md#betriebshinweise)). | ja | `setup.enabled` | – |

## Anmeldung und Sitzungen

Wie lange Anmeldungen gelten und wie Fehlversuche gebremst werden; mehr in [ANMELDUNG.md](ANMELDUNG.md).

| Name | Standard | gelesen von | Wirkung | Compose | Chart | Docker-Server |
|---|---|---|---|---|---|---|
| `HERD_SESSION_COOKIE_NAME` | `herd_session` | API | Name des Anmelde-Cookies. | – | über `api.env` | – |
| `HERD_SESSION_TTL_HOURS` | 168 | API | Höchste Dauer einer Anmeldung in Stunden, auch bei ständiger Nutzung. | – | über `api.env` | – |
| `HERD_SESSION_IDLE_HOURS` | 24; erlaubt 0 bis 8760 | API, Worker | Nach so vielen Stunden ohne eigene Nutzung endet eine Anmeldung; 0 schaltet das ab. | ja | `api.sessionIdleHours` | – |
| `HERD_LOGIN_RATE_LIMIT_PER_MINUTE` | 5 | API | Fehlversuche je Konto und Minute, bevor die Anmeldung gebremst wird. | – | über `api.env` | – |
| `HERD_LOGIN_IP_RATE_LIMIT_PER_MINUTE` | 30 | API | Fehlversuche je Adresse und Minute, bevor die Anmeldung gebremst wird. | – | über `api.env` | – |
| `HERD_PASSWORD_HASH_CONCURRENCY` | 2; mindestens 1 | API | Wie viele Kennwortprüfungen ein Prozess zugleich rechnet (je etwa 64 MiB Speicher). | – | über `api.env` | – |
| `HERD_PASSWORD_HASH_QUEUE` | 16; mindestens 0 | API | Wie viele Anmeldungen auf eine Prüfung warten dürfen; weitere bekommen sofort „zu viele Anfragen“. | – | über `api.env` | – |
| `HERD_OIDC_ALLOWED_HOSTS` | leer | API | Anbieter in privaten Netzen, die die App für die Anmeldung erreichen darf (Komma-Liste); öffentliche brauchen keinen Eintrag. | ja | `oidc.allowedHosts` | – |
| `HERD_OIDC_RATE_PER_MINUTE` | 30; erlaubt 1 bis 10.000 | API | Anmeldungen über einen Anbieter je Adresse und Minute. | ja | `oidc.ratePerMinute` | – |

## Grenzen und Schutz

Grenzen, die die App vor Überlast und schädlichen Dateien schützen; mehr in [SICHERHEIT.md](SICHERHEIT.md).

| Name | Standard | gelesen von | Wirkung | Compose | Chart | Docker-Server |
|---|---|---|---|---|---|---|
| `HERD_WRITE_RATE_PER_MINUTE` | 120; erlaubt 1 bis 100.000 | API, Worker | Schreibende Anfragen je Person oder Agent und Minute; darüber „zu viele Anfragen“. | ja | `writeLimit.perMinute` | – |
| `HERD_UPLOAD_RATE_PER_MINUTE` | 30; erlaubt 1 bis 100.000 | API | Hochgeladene Dateien je Person und Minute, Kopien einer Drive-Datei als Anhang mitgezählt, getrennt gezählt. | ja | `writeLimit.uploadsPerMinute` | – |
| `HERD_MAX_BODY_BYTES` | 1 MiB; mindestens 1 | API | Größte gewöhnliche Anfrage; Hochladen und Einlesen haben eigene Grenzen. | – | über `api.env` | – |
| `HERD_BODY_READ_TIMEOUT_SECONDS` | 30; über 0 | API | Längste Pause beim Empfang einer hochgeladenen Datei, bevor abgebrochen wird. | – | über `api.env` | – |
| `HERD_BODY_TOTAL_TIMEOUT_SECONDS` | 900; über 0 | API | Längste Gesamtdauer, die ein Hochladen oder Einlesen brauchen darf. | – | über `api.env` | – |
| `HERD_CLAMAV_ADDRESS` | leer | API | Adresse eines Virenscanners (clamd, `host:port`); gesetzt, wird jede hochgeladene Datei vorher geprüft. | ja | `virusScan.clamavAddress` | – |
| `HERD_DIFF_MAX_LINES` | 20.000; mindestens 1 | API | Wie viele Zeilen ein Vergleich zweier Seitenfassungen höchstens anschaut. | – | über `api.env` | – |

## Dateien und Anhänge

Wo Anhänge liegen: im Ordner `/data` oder in einem S3-kompatiblen Speicher; mehr in [SICHERUNG.md](SICHERUNG.md) und [BETRIEB.md](BETRIEB.md).

| Name | Standard | gelesen von | Wirkung | Compose | Chart | Docker-Server |
|---|---|---|---|---|---|---|
| `HERD_DATA_DIR` | `/data` | API, Worker, Befehle | Ordner für Anhänge (bei lokaler Ablage) und vorübergehende Dateien; alle API-Prozesse brauchen denselben. | – | `persistence` | – |
| `HERD_ATTACHMENT_MAX_BYTES` | 25 MiB; mindestens 1 | API | Größter einzelner Anhang. | – | über `api.env` | – |
| `HERD_IMPORT_MAX_BYTES` | 100 MiB; mindestens 1 | API | Größtes Markdown-ZIP, das ins Wiki eingelesen werden kann. | ja | über `api.env` | – |
| `HERD_STORAGE` | `local`; erlaubt `local`, `s3` | API, Worker, Befehle | Wo Anhänge liegen: `local` (Ordner) oder `s3` (S3-kompatibler Speicher). | ja | `s3.enabled` | – |
| `HERD_S3_ENDPOINT` | leer | API, Worker, Befehle | Adresse des S3-Speichers. | ja | `s3.endpoint` | – |
| `HERD_S3_REGION` | `us-east-1` | API, Worker, Befehle | Region des S3-Speichers, wie der Anbieter sie nennt. | ja | `s3.region` | – |
| `HERD_S3_BUCKET` | leer | API, Worker, Befehle | Name des Buckets, in dem die Anhänge liegen. | ja | `s3.bucket` | – |
| `HERD_S3_PREFIX` | leer | API, Worker, Befehle | Vorsilbe vor jedem Dateinamen, wenn sich mehrere Installationen einen Bucket teilen. | ja | `s3.prefix` | – |
| `HERD_S3_ACCESS_KEY_ID` | leer | API, Worker, Befehle | Kennung des Zugangsschlüssels zum S3-Speicher. | ja | `s3.existingSecret` (Schlüssel access-key-id) | – |
| `HERD_S3_SECRET_ACCESS_KEY` | leer | API, Worker, Befehle | Geheimer Zugangsschlüssel zum S3-Speicher als Wert. | ja | – (`s3.existingSecret` als Datei) | – |
| `HERD_S3_SECRET_ACCESS_KEY_FILE` | leer | API, Worker, Befehle | Datei mit dem geheimen S3-Schlüssel statt des Werts. | – | `s3.existingSecret` (Schlüssel secret-access-key) | – |
| `HERD_CONVERT_MAX_BYTES` | 5 MiB; erlaubt 64 KiB bis 25 MiB | Worker | Größter Textanhang (Text, Markdown, CSV, HTML), den der Worker in Markdown umwandelt; ein größerer bleibt ohne Text (`conversion.too_large`). Für PDF- und Office-Dateien gelten immer 25 MiB. | ja | `convert.maxBytes` | – |
| `HERD_CONVERT_CPU_SECONDS` | 20; erlaubt 1 bis 300 | Worker | Rechenzeit in Sekunden, die die Umwandlung eines Anhangs in ihrem eigenen Prozess brauchen darf; darüber gilt sie als zu aufwendig (`conversion.too_costly`). | ja | `convert.cpuSeconds` | – |
| `HERD_CONVERT_DOCLING` | `false` | API, Worker | Übergibt PDF-, DOCX-, XLSX- und PPTX-Anhänge der Rolle `convert`, die auch Scans und die Tabellen von PDFs liest ([WIKI.md](WIKI.md#pdf--und-office-dateien-die-rolle-convert)). Aus: Der Worker liest ihren Text selbst. An ohne diese Rolle: Sie würden nur warten. | ja | `convert.docling.enabled` | – |
| `HERD_CONVERT_DOCLING_MAX_BYTES` | 25 MiB; erlaubt 64 KiB bis 100 MiB | `convert` | Größte PDF- oder Office-Datei, die umgewandelt wird; eine größere bleibt ohne Text (`conversion.too_large`). | ja | `convert.docling.maxBytes` | – |
| `HERD_CONVERT_DOCLING_SECONDS` | 300; erlaubt 30 bis 3.600 | `convert` | Zeit in Sekunden, die eine PDF- oder Office-Datei brauchen darf; darüber gilt sie als zu aufwendig (`conversion.too_costly`). Für lange oder gescannte PDFs erhöhen. | ja | `convert.docling.seconds` | – |
| `HERD_CONVERT_DOCLING_MEMORY_MB` | 4.096; erlaubt 2.048 bis 32.768 | `convert` | Adressraum in MiB des Kindprozesses, der eine Datei umwandelt. Das Speicherlimit des Containers muss mindestens 512 MiB darüber liegen. | ja | `convert.docling.memoryMb` | – |
| `HERD_CONVERT_OCR` | `true` | `convert` | Liest PDF-Seiten ohne Text oder mit kaum welchem über einem Bild (Scans) mit Tesseract, deutsch und englisch, auf derselben Maschine. Aus: Ein gescanntes PDF endet ohne Text (`conversion.empty`). | ja | `convert.docling.ocr` | – |
| `HERD_CONVERT_DOCLING_PYTHON` | leer | `convert` | Wo das Abbild `convert` Docling hält. Setzt dieses Abbild, nie Sie. | – | – | – |

**Speicher des Workers für die Umwandlung.** Ein Worker wandelt immer nur einen Anhang
zugleich um, in einem eigenen Kindprozess neben sich. Die Speichergrenze des Workers muss
deshalb mindestens so groß sein wie der Worker selbst (im Leerlauf etwa 175 MiB, mit
16 Agenten-Läufen zugleich bis 250 MiB) plus die Spitze eines Kindprozesses bei
`HERD_CONVERT_MAX_BYTES`, mit etwas Reserve. Gemessen (18.12.2026, schlimmste Form:
HTML als ein einziger langer Absatz): bei 5 MiB (Standard) höchstens 151 MiB, bei
25 MiB höchstens 701 MiB; Text und CSV brauchen weniger als die Hälfte. Eine
PDF- oder Office-Datei bis 25 MiB bekommt nie mehr als 256 MiB; die schlimmste erprobte
brauchte 230 MiB (30.12.2026). Das Chart setzt
für den Worker Request 320Mi und Limit 512Mi (`worker.resources`); wer
`convert.maxBytes` auf 25 MiB setzt, gibt dem Worker mindestens 1Gi. Wird die Grenze
überschritten, beendet der Kernel den Container, und die Datei wird nach dem Ablauf
ihrer Sperre erneut versucht. Die Sperre einer Umwandlung reicht immer über die längste
erlaubte Laufzeit des Kindprozesses hinaus (zweimal `HERD_CONVERT_CPU_SECONDS` und
60 Sekunden, mindestens 5 Minuten), so dass auch bei 300 Sekunden ein Ergebnis
geschrieben wird, bevor ein anderer Worker die Datei nimmt. Mehr in
[WIKI.md](WIKI.md#anhänge-als-markdown-seit-m5-rest).

## Live-Bearbeitung, Live-Zustellung und Worker

Der Prozess für gemeinsames Bearbeiten (Collab), die Live-Zustellung von Neuigkeiten und der Worker im Hintergrund; mehr in [WIKI.md](WIKI.md) und [NACHRICHTEN.md](NACHRICHTEN.md).

| Name | Standard | gelesen von | Wirkung | Compose | Chart | Docker-Server |
|---|---|---|---|---|---|---|
| `HERD_COLLAB_PORT` | 1234 | Collab, Collab-Start | Port, auf dem der Collab-Prozess lauscht. | – | fest: 1234 | – |
| `HERD_COLLAB_HOST` | abhängig von der Rolle | Collab | Adresse, auf der der Collab-Prozess lauscht; ohne Wert `127.0.0.1` mit der Rolle `all`, sonst `0.0.0.0`. | – | – | – |
| `HERD_COLLAB_API_URL` | leer | Collab, Collab-Start | Wo der Collab-Prozess den internen Port der App erreicht; leer: derselbe Rechner. | ja (`compose.nodes.yml`) | fest: der interne Dienst der App | – |
| `HERD_COLLAB_ADVERTISE_URL` | leer (Pflicht) | Collab | Wo die App diesen Collab-Prozess erreicht (`ws://host:port`); Pflicht, die Rolle `all` und das Chart setzen ihn selbst. | ja (`compose.nodes.yml`) | fest: Pod-Adresse | – |
| `HERD_COLLAB_POD_IP` | leer | Chart | Hilfswert des Charts: die Adresse des Pods, aus der es die Collab-Adresse bildet. | – | fest: aus dem Pod | – |
| `HERD_COLLAB_SCRIPT` | der Pfad im Quellbaum | Collab-Start | Pfad zum Programm des Collab-Prozesses; das Abbild setzt `/app/collab/server.mjs`. | – | – (vom Abbild) | – |
| `HERD_COLLAB_MAX_PER_SESSION` | 10 | Collab | Wie viele Seiten eine Anmeldung zugleich live geöffnet haben darf. | – | über `collab.env` | – |
| `HERD_COLLAB_MAX_PER_PAGE` | 3 | Collab | Wie viele Verbindungen eine Anmeldung zu derselben Seite halten darf. | – | über `collab.env` | – |
| `HERD_COLLAB_MAX_PER_PERSON` | 20 | Collab | Wie viele Live-Verbindungen eine Person insgesamt halten darf. | – | über `collab.env` | – |
| `HERD_COLLAB_CHECK_WORKERS` | 1 | Collab | Wie viele Hilfsprozesse Seiten öffnen und prüfen (je bis 192 MB Speicher). | – | über `collab.env` | – |
| `HERD_COLLAB_CHECK_TIMEOUT_SECONDS` | 10 | Collab | Höchste Dauer einer Seitenprüfung; danach gilt die Seite als zu groß. | – | über `collab.env` | – |
| `HERD_COLLAB_MEMORY_BUDGET_MB` | 400 | Collab | Wie viel Speicher geladene Seiten belegen dürfen; darüber wird eine Seite mit „ausgelastet“ abgewiesen. | ja | über `collab.env` (mit `collab.resources` anpassen) | ja (`.env`) |
| `HERD_COLLAB_IDLE_MINUTES` | 15 | Collab | Nach so vielen Minuten ohne Lebenszeichen wird eine Live-Verbindung geschlossen. | – | über `collab.env` | – |
| `HERD_LIVE_MAX_LAG_SECONDS` | 5; über 0 | API | Hängt die Live-Zustellung so viele Sekunden hinterher, laden die offenen Fenster neu, statt Neuigkeiten einzeln zu bekommen. | – | über `api.env` | – |
| `HERD_WORKER_HANDLER_TIMEOUT_SECONDS` | 30; über 0 | Worker | Höchste Dauer, die der Worker für ein einzelnes Ereignis braucht, bevor er es später erneut versucht. | – | über `worker.env` | – |

## KI und Agenten

Verbindungen zu KI-Anbietern und die Grenzen für Agenten; mehr in [KI.md](KI.md) und [AGENTEN.md](AGENTEN.md).

| Name | Standard | gelesen von | Wirkung | Compose | Chart | Docker-Server |
|---|---|---|---|---|---|---|
| `HERD_AI_EGRESS_PROXY` | leer | API, Worker | Proxy, über den Anfragen an KI-Anbieter und Google gehen (`http://[benutzer:kennwort@]host:port`). | ja | `ai.existingSecret` (Schlüssel HERD_AI_EGRESS_PROXY) | – |
| `HERD_AI_CHECK_TIMEOUT_SECONDS` | 20; über 0 | API | Wie lange „Verbindung prüfen“ auf einen KI-Anbieter wartet. | ja | `ai.checkTimeoutSeconds` | – |
| `HERD_RUN_CONCURRENCY` | 4; erlaubt 1 bis 64 | Worker | Wie viele Agentenläufe ein Worker zugleich ausführt. | ja | `ai.runConcurrency` | ja (`.env`) |
| `HERD_RUN_LEASE_SECONDS` | 30; mindestens 3 | Worker | Wie lange ein Worker einen Lauf für sich hält, bevor ein anderer ihn nach einem Ausfall übernimmt. | ja | `ai.runLeaseSeconds` | – |
| `HERD_AI_PERSONAL_AGENTS_MAX` | 5; erlaubt 0 bis 100 | API | Wie viele persönliche Agenten eine Person höchstens anlegen kann. | ja | `ai.personalAgentsMax` | – |
| `HERD_AI_AUTOMATIONS_MAX` | 20; erlaubt 0 bis 1000 | API | Wie viele Automationen ein Besitzer höchstens hat. | ja | `ai.automationsMax` | – |
| `HERD_AI_APPROVAL_HOURS` | 72; erlaubt über 0 und höchstens 720 | Worker | Nach so vielen Stunden verfällt eine offene Freigabe-Anfrage eines Agenten. | ja | `ai.approvalHours` | – |
| `HERD_MODEL_DIR` | leer | API, Worker | Verzeichnis des festgelegten Embedding-Modells für den semantischen Index (`python -m app.stack fetch-embedding-model` legt es dort ab). Der Worker indexiert damit, die API sucht damit nach Bedeutung (etwa 770 MiB Speicher je Prozess zusätzlich zum eigenen). Leer: Wo ein Prozess alles tut (Rolle `all`), wird das Modell in der Verwaltung installiert und liegt im Datenverzeichnis; sonst gibt es keinen semantischen Index, die Suche arbeitet nur mit Volltext. Das Abbild `convert` setzt es auf /models, wo Doclings Modelle unter `docling/` liegen. | ja | `embedding.existingClaim` (dann /models) | – |
| `HERD_INDEX_BATCH` | 8; erlaubt 1 bis 256 | Worker | Wie viele Textstücke der Worker beim Aufbau des semantischen Index nacheinander einbettet, bevor er wieder prüft, ob er noch soll; mehr braucht nicht mehr Speicher. | ja | `embedding.indexBatch` | – |

Der semantische Index (Seiten, Tickets und umgewandelte Dateien in Stücke geschnitten
und mit einem lokalen Modell eingebettet, [KI.md](KI.md#der-semantische-index)) braucht
die PostgreSQL-Erweiterung `vector` und das Modell, in der Verwaltung installiert oder
nach `HERD_MODEL_DIR` geholt. Der Worker hält es im Speicher: mit dem Standardstapel
gemessen 997 MiB in der Spitze; geben Sie einem eigenen Worker ein Limit von 2 GiB.

## MCP

Zugriff anderer KI-Werkzeuge auf die App und Zugriff von Agenten auf fremde MCP-Server; mehr in [MCP.md](MCP.md).

| Name | Standard | gelesen von | Wirkung | Compose | Chart | Docker-Server |
|---|---|---|---|---|---|---|
| `HERD_MCP_RATE_PER_MINUTE` | 120; erlaubt 1 bis 10.000 | API | Aufrufe von `/mcp` je Zugangstoken und Minute. | ja | `mcp.ratePerMinute` | – |
| `HERD_MCP_ALLOWED_HOSTS` | leer | API, Worker | Externe MCP-Server und Anmeldedienste in privaten Netzen, die die App erreichen darf (Komma-Liste). | ja | `mcp.allowedHosts` | – |
| `HERD_MCP_CATALOG_DIR` | leer | API | Ordner mit eigenen Katalogdateien für MCP-Server, die die Verwaltung vorschlägt. | ja | `mcp.catalogConfigMap` | – |
| `HERD_MCP_MAX_CALLS_PER_RUN` | 20; erlaubt 1 bis 500 | Worker | Wie viele Aufrufe externer MCP-Werkzeuge ein Agentenlauf höchstens macht. | ja | `mcp.maxCallsPerRun` | – |

## Kalender

Einlesen, Abos und verbundene Kalender; mehr in [KALENDER.md](KALENDER.md#betrieb).

| Name | Standard | gelesen von | Wirkung | Compose | Chart | Docker-Server |
|---|---|---|---|---|---|---|
| `HERD_CALENDAR_IMPORT_MAX_BYTES` | 5 MiB; erlaubt 1 KiB bis 100 MiB | API, Worker | Größte `.ics`-Datei, die eingelesen oder als Abo abgerufen wird. | ja | `calendar.importMaxBytes` | – |
| `HERD_CALENDAR_PARSE_CPU_SECONDS` | 20; erlaubt 1 bis 300 | API, Worker | Rechenzeit, die das Lesen einer Kalenderdatei höchstens bekommt. | ja | `calendar.parseCpuSeconds` | – |
| `HERD_CALENDAR_ALLOWED_HOSTS` | leer | API, Worker | Kalenderserver in privaten Netzen (Abos, CalDAV), die die App erreichen darf (Komma-Liste). | ja | `calendar.allowedHosts` | – |
| `HERD_CALENDAR_SUBSCRIPTION_MINUTES` | 60; erlaubt 15 bis 1440 | Worker | Wie oft abonnierte Kalender neu abgerufen werden (Minuten). | ja | `calendar.subscriptionMinutes` | – |
| `HERD_CALENDAR_SYNC_MINUTES` | 5; erlaubt 1 bis 1440 | Worker | Wie oft verbundene Kalender (Google, CalDAV) abgeglichen werden (Minuten). | ja | `calendar.syncMinutes` | – |

## Google Drive

Dateien aus Google Drive lesen und als Seite übernehmen; mehr in [DRIVE.md](DRIVE.md).

| Name | Standard | gelesen von | Wirkung | Compose | Chart | Docker-Server |
|---|---|---|---|---|---|---|
| `HERD_DRIVE_READ_MAX_BYTES` | 5 MiB; erlaubt 64 KiB bis 25 MiB | API, Worker | Größte Drive-Datei, die als Seite übernommen oder von einem Agenten gelesen wird. | ja | `drive.readMaxBytes` | – |
| `HERD_DRIVE_MAX_READS_PER_RUN` | 30; erlaubt 1 bis 1000 | Worker | Wie oft ein Agentenlauf Drive höchstens befragt. | ja | `drive.maxReadsPerRun` | – |

## E-Mail

Postfächer, Versand und der Eingang von Team-Postfächern; mehr in [MAIL.md](MAIL.md).

| Name | Standard | gelesen von | Wirkung | Compose | Chart | Docker-Server |
|---|---|---|---|---|---|---|
| `HERD_MAIL_ALLOWED_HOSTS` | leer | API, Worker | Mailserver in privaten Netzen oder auf anderen Ports, die die App erreichen darf (Komma-Liste). | ja | `mail.allowedHosts` | – |
| `HERD_MAIL_MAX_BYTES` | 25 MiB; erlaubt 1 MiB bis 30 MiB | API, Worker | Größte E-Mail, die ganz gelesen wird; größere zeigen nur ihren Kopf. | ja | `mail.maxBytes` | – |
| `HERD_MAIL_TEXT_FETCH_BYTES` | 2 MiB; erlaubt 64 KiB bis 8 MiB | API, Worker | Wie viel einer E-Mail für die Anzeige ihres Texts geholt wird. | ja | `mail.textFetchBytes` | – |
| `HERD_MAIL_PARSE_CPU_SECONDS` | 10; erlaubt 1 bis 300 | API, Worker | Rechenzeit, die das Lesen einer E-Mail höchstens bekommt. | ja | `mail.parseCpuSeconds` | – |
| `HERD_MAIL_SEND_PER_DAY` | 200; erlaubt 1 bis 10.000 | API, Worker | Wie viele E-Mails ein Postfach in 24 Stunden höchstens versendet. | ja | `mail.sendPerDay` | – |
| `HERD_MAIL_POLL_MINUTES` | 5; erlaubt 1 bis 1440 | Worker | Wie oft der Eingang von Team-Postfächern nach neuer Post sieht (Minuten). | ja | `mail.pollMinutes` | – |
| `HERD_MAIL_MAX_READS_PER_RUN` | 50; erlaubt 1 bis 1000 | Worker | Wie oft ein Agentenlauf ein Postfach höchstens befragt. | ja | `mail.maxReadsPerRun` | – |
| `HERD_MAIL_MAX_SENDS_PER_RUN` | 5; erlaubt 1 bis 100 | Worker | Wie viele E-Mails ein Agentenlauf nach Freigabe höchstens versendet. | ja | `mail.maxSendsPerRun` | – |

## Sicherung

Wann und wohin gesichert wird und wie lange Sicherungen bleiben; mehr in [SICHERUNG.md](SICHERUNG.md).

| Name | Standard | gelesen von | Wirkung | Compose | Chart | Docker-Server |
|---|---|---|---|---|---|---|
| `HERD_BACKUP_DIR` | `/backups` | API, Worker, Befehle | Ordner, in dem die Sicherungsarchive liegen; leer gesetzt gilt der Standard. Die Verwaltung sichert (und lädt Demo-Daten in eine benutzte Installation) nur, wenn er vorhanden und beschreibbar ist. | ja | fest: /backups (`backup.persistence`) | ja (fest: `/backups`) |
| `HERD_BACKUP_SCHEDULE` | `30 2 * * *` | Befehle (`backup schedule`), API (zeigt den Plan) | Wann gesichert wird, als Cron-Ausdruck in UTC. | ja | `backup.schedule` (auch der Zeitplan des CronJobs) | ja (`.env`) |
| `HERD_BACKUP_KEEP_DAILY` | 7; erlaubt 0 bis 1000 | Befehle, Worker, API (zeigt den Plan) | Wie viele tägliche Sicherungen bleiben. | ja | `backup.keepDaily` | ja (`.env`) |
| `HERD_BACKUP_KEEP_WEEKLY` | 4; erlaubt 0 bis 1000 | Befehle, Worker, API (zeigt den Plan) | Wie viele wöchentliche Sicherungen bleiben. | ja | `backup.keepWeekly` | ja (`.env`) |
| `HERD_BACKUP_KEEP_MONTHLY` | 6; erlaubt 0 bis 1000 | Befehle, Worker, API (zeigt den Plan) | Wie viele monatliche Sicherungen bleiben. | ja | `backup.keepMonthly` | ja (`.env`) |
| `HERD_BACKUP_OFFSITE_REPOSITORY` | leer | Befehle (Sicherungsdienst) | Ziel einer zusätzlichen Kopie außer Haus mit restic; leer: keine. | ja | `backup.offsite.existingSecret` | – |
| `HERD_BACKUP_OFFSITE_PASSWORD` | leer | Befehle (Sicherungsdienst) | Kennwort des restic-Ziels. | ja | `backup.offsite.existingSecret` | – |
| `HERD_BACKUP_ALERT_AFTER_HOURS` | 26; erlaubt über 0 und höchstens 1440 | Worker | Nach so vielen Stunden ohne gelungene Sicherung schlägt die Überwachung Alarm. | ja | `backup.alertAfterHours` | ja (`.env`) |
| `HERD_BACKUP_UPLOAD_MAX_BYTES` | 2 GiB; mindestens 1 | API | Größtes Archiv, das in der Verwaltung hochgeladen werden kann. | ja | `backup.uploadMaxBytes` | ja (`.env`) |

## Demo-Daten

Beispieldaten zum Ausprobieren; nie auf einer Installation mit echten Daten.

| Name | Standard | gelesen von | Wirkung | Compose | Chart | Docker-Server |
|---|---|---|---|---|---|---|
| `HERD_DEMO_ENABLED` | `true` | API | Ob eine Inhaberin in der Verwaltung („Sicherung“) Demo-Daten laden kann; aus: der Abschnitt fehlt. | ja | `demo.enabled` | – |
| `HERD_DEMO_ADMIN_PASSWORD` | leer (Pflicht) | Demo-Skript | Kennwort der Verwaltung, mit dem `scripts.demo_seed` sich anmeldet; nur aus der Umgebung, nie ausgegeben. | – | – | – |
| `HERD_DEMO_PASSWORD` | leer (Pflicht); mindestens 10 Zeichen | Demo-Skript | Kennwort, das die Demo-Personen bekommen. | – | – | – |
| `HERD_DEMO_AI_KIND` | leer | Demo-Skript | Schaltet die KI-Teile der Demo ein: `local`, `openai` oder `openai_compatible`; leer: ohne Agenten. | – | – | – |
| `HERD_DEMO_AI_URL` | leer | Demo-Skript | Adresse des Modells der Demo (außer bei `openai` Pflicht). | – | – | – |
| `HERD_DEMO_AI_MODEL` | `gpt-6-luna` | Demo-Skript | Name des Modells, das die Demo-Agenten nutzen. | – | – | – |
| `HERD_DEMO_AI_KEY_ENV` | leer | Demo-Skript | Name der `HERD_AI_…`-Variable der App, die den Schlüssel hält; der Schlüssel selbst geht nie durch die Demo. | – | – | – |
| `HERD_DEMO_AI_STUB` | leer | Demo-Skript | Adresse des Test-Modells der Tests; die Demo gibt ihm dann jede Antwort vor. | – | – | – |
| `HERD_OIDC_STUB_SECRET` | leer | API (Demo mit `--oidc-stub`) | Geheimnis des Test-Anmeldedienstes, auf das der Demo-Anbieter als `env:HERD_OIDC_STUB_SECRET` verweist. | – | – | – |
