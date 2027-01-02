# Installation auf einem Server mit Docker

[English](../DOCKER-SERVER.md) · **Deutsch**

Der einfachste Weg zu einer eigenen Installation: ein Server (ein virtueller Server bei
einem Hosting-Anbieter oder ein eigener) mit Docker, die Datei
[`docker-compose.yml`](../../docker-compose.yml) aus dem Hauptordner dieses Repositorys
und ein paar Einträge in einer Einstellungsdatei. Er nimmt das fertige Image, auf dem
Server wird nichts gebaut. Viele Hosting-Anbieter bieten eine Server-Vorlage mit Docker,
eine Docker-Verwaltung im Kundenbereich, die eine Compose-Datei von einer Git-Adresse
bereitstellt, und einen Traefik davor, der HTTPS übernimmt; damit braucht es keine
Kommandozeile und kein Zertifikat von Hand. Ohne eine solche Verwaltung geht dasselbe mit
`docker compose` auf der Kommandozeile.

Der Stack läuft auch auf einem Server ohne Traefik: Mit `COMPOSE_PROFILES` in der `.env`
bringt er einen eigenen Caddy mit HTTPS auf Ports deiner Wahl mit oder gibt die App für
deinen eigenen Proxy auf einem Port frei ([Ports](#ports-ohne-traefik-auf-dem-server)). Wer selbst baut, Sicherungen außer Haus
(restic) oder mehrere API-Knoten möchte, nimmt die Referenz unter [`deploy/compose/`](../../deploy/compose/README.md)
oder das Helm-Chart ([`deploy/helm/to-herd-cats-ai/README.md`](../../deploy/helm/to-herd-cats-ai/README.de.md)).
Die drei Wege im Vergleich stehen in [INSTALLATION.md](INSTALLATION.md), jede
Einstellung mit Standard und Wirkung in [KONFIGURATION.md](KONFIGURATION.md).

![Der Stack auf einem Server: Traefik vor dem Dienst app, dahinter die Datenbank db; init erzeugt die Geheimnisse, db-owner übergibt die Datenbank, backup sichert nach Zeitplan in das Volume backups](../architecture/docker-server.svg)

![Nach dem ersten Deploy: der Einrichtungsassistent fragt nach dem Code aus dem Log des Containers app](../images/tour/de/01-setup-code.webp)

![„Erste Schritte“ nach der Einrichtung: Personen, Anmeldung, zweiter Faktor, KI, Sicherung und Demo-Daten](../images/tour/de/03-first-steps.webp)

## Was du brauchst

- Einen Server mit **Docker und Compose** (Version 2), aus dem Internet erreichbar, und
  entweder eine Docker-Verwaltung im Kundenbereich deines Anbieters oder eine Shell auf
  dem Server (SSH oder eine Webkonsole). Für HTTPS einen Traefik auf dem Server, der
  Docker-Labels liest und das Netz der App erreicht (er läuft im Netz des Rechners, oder
  `TRAEFIK_NETWORK` nennt das Netz, in dem er steckt), oder die Ports 80 und 443 frei für
  den eigenen Caddy des Stacks ([Ports](#ports-ohne-traefik-auf-dem-server)).
  Speicher: mindestens 2 GB RAM, besser 4 GB (App mit Worker und Live-Bearbeitung
  plus PostgreSQL; Messwerte im [Steckbrief](../STECKBRIEF.md)).
- Einen Namen für die App: eine eigene (Sub-)Domain wie `wiki.meine-firma.de`, deren
  DNS du ändern kannst, **oder** den Hostnamen, den dein Anbieter dem Server gegeben hat,
  wenn er schon DNS hat. Der bekommt ebenfalls ein Zertifikat.
- Eine E-Mail-Adresse und ein Passwort für die erste Person (die Inhaberin). Du gibst
  sie im Browser ein, im Einrichtungsassistenten; in die `.env` gehören sie nicht.

Das Image `ghcr.io/janschachtschabel/to-herd-cats-ai` ist seit der Freigabe 1.1.0
veröffentlicht (Tag `v1.1.0`, 24.12.2026; siehe [BETRIEB.md](BETRIEB.md#freigaben-und-updates));
`HERD_IMAGE_TAG` (Standard `latest`) nimmt die neueste Freigabe. Was sie enthält, steht in
[`RELEASE-1.7.0.md`](../RELEASE-1.7.0.md). Die Suche nach Bedeutung
installiert ein Knopf in der App („Die Suche nach Bedeutung“, unten); den Text von
PDF- und Office-Dateien liest die App ohne jede Einstellung. Nur Scans brauchen einen eigenen
Dienst und mehr Speicher; den betreibt dieser Stack nicht.

## Schritt für Schritt

### 1. Bereitstellen ohne Werte

**Mit einer Docker-Verwaltung:** ein neues Projekt von einer Git-Adresse anlegen (oft
„Compose from URL“ oder „aus einem Repository“ genannt):

- URL: `https://github.com/janschachtschabel/to-herd-cats-ai-harness`
- Projektname: den Vorschlag übernehmen (z. B. `to-herd-cats-ai-harness`; unten
  `<projekt>`).
- Bereitstellen.

Die Verwaltung nimmt die `docker-compose.yml` aus dem Hauptordner (Zweig `main`); legt
sie die `.env` nicht selbst aus `.env.example` an, lege sie dort mit demselben Inhalt an.

**Auf der Kommandozeile:**

```bash
git clone https://github.com/janschachtschabel/to-herd-cats-ai-harness.git <projekt>
cd <projekt>
cp .env.example .env
docker compose up -d
```

Unten heißt „erneut bereitstellen“ das Neu-Bereitstellen der Verwaltung oder
`docker compose up -d` in diesem Ordner; „der Ordner des Projekts“ ist dieser Ordner oder
der, in dem deine Verwaltung das Projekt ablegt.

Der erste Start kommt ganz ohne Werte aus: Der Dienst
`init` erzeugt einmalig die Datenbankpasswörter und die Schlüssel der App und legt sie in
eigene Volumes; Domain und erste Person überspringt er, solange sie fehlen. Danach legt
`db-owner` die Datenbankrolle der App an. Es laufen `db`, `app` und `backup`; `init` und
`db-owner` stehen auf „beendet“ (Exit 0) – das ist richtig so.

### 2. `DOMAIN` eintragen und neu bereitstellen

In der Verwaltung beim Projekt die `.env` bearbeiten (oder auf der Kommandozeile `nano .env`):

```
DOMAIN=wiki.meine-firma.de
```

`DOMAIN` klein geschrieben, ohne `https://`. Die beiden Felder `ADMIN_EMAIL` und
`ADMIN_PASSWORD` bleiben leer: Die erste Person legst du in Schritt 4 im Browser an.

Dann **erneut bereitstellen**. `init` prüft die Werte zuerst. Ist etwas falsch,
schlägt die Bereitstellung fehl und das Protokoll von `init` sagt, was (siehe
[Diagnose](#diagnose)). **Wichtig:** Docker hält dabei zuerst `app`, `db` und
`backup` an. Sie bleiben gestoppt, bis der Wert korrigiert und erneut bereitgestellt
ist; die App ist so lange nicht erreichbar. Daten gehen dabei nicht verloren. Alle
Felder: [Die Felder der `.env`](#die-felder-der-env).

### 3. DNS: der Name zeigt auf den Server

Bei deinem Domain-Anbieter einen **A-Eintrag** für den Namen aus `DOMAIN` anlegen, der
auf die IPv4-Adresse des Servers zeigt (nennt dein Anbieter). Mit IPv6 zusätzlich einen
AAAA-Eintrag. Sobald der Eintrag wirkt (Minuten bis wenige Stunden), holt Traefik (oder
der Caddy des Stacks) das Zertifikat von Let's Encrypt von selbst. Mit einem Hostnamen,
der schon DNS hat, entfällt dieser Schritt.

Prüfen: `https://wiki.meine-firma.de` öffnen. Eine Seite „404 page not found“ mit einem
Zertifikat „TRAEFIK DEFAULT CERT“ heißt: DNS wirkt noch nicht, oder `DOMAIN` passt
nicht (siehe Diagnose).

### 4. Im Browser einrichten

`https://wiki.meine-firma.de` öffnen. Solange es in der Installation noch niemanden gibt,
zeigt sie statt der Anmeldung die **Einrichtung** (`/setup`), in Deutsch oder Englisch:

1. **Sprache und Einrichtungscode.** Den Code liest du im Protokoll des Containers `app`:
   in der Verwaltung beim Projekt → Container `app` → Logs (oder im Ordner des Projekts
   `docker compose logs app | grep "setup code"`). Die Zeile
   lautet `setup: Einrichtungscode / setup code: XXXXX-XXXXX-XXXXX-XXXXX`; darüber steht
   `setup: Einrichtung offen / setup is open: https://wiki.meine-firma.de/setup`. Groß-
   und Kleinschreibung, Leerzeichen und Striche zählen beim Eintippen nicht.
2. **Organisation und Konto:** Name der Organisation, dein Name, deine E-Mail-Adresse,
   dein Passwort (mindestens 10 Zeichen, nicht auf der Liste geleakter Passwörter, ohne
   deinen Namen, deine Adresse oder die Organisation) und deine Zeitzone.
3. **Zusammenfassung** → „Einrichten“. Die App legt die Organisation, dich als
   Inhaberin, deinen persönlichen Bereich und den Bereich „Allgemein“ an und meldet dich
   an.

Danach ist die Einrichtung **für immer geschlossen**: `/setup` führt zur Anmeldung,
der Code gilt nicht mehr und steht in keinem späteren Protokoll. Jeder Neustart vorher
zeigt denselben Code noch einmal; wer ihn nicht hat, kommt nicht hinein (falsche Codes
zählen je Absender-Adresse, höchstens 30 je Minute).

Du landest auf **„Erste Schritte“**: Personen einladen, Anmeldung über einen Anbieter,
zweiter Faktor, KI-Verbindung, Sicherung, Demo-Daten, jeweils mit einem Knopf zur Seite,
die es erledigt; jede Karte kannst du überspringen und später über Verwaltung → „Erste
Schritte“ wieder öffnen. Weitere Personen legst du unter Verwaltung → Personen →
„Person anlegen“ an. Wer erst einmal mit Beispielinhalt ausprobieren will:
[Ausprobieren mit Demo-Daten](#ausprobieren-mit-demo-daten).

**Kein Code im Protokoll?** Dann ist die Einrichtung zu, und das ist richtig, sobald es
eine Person gibt (auch eine, die `ADMIN_*` angelegt hat). Steht im Protokoll
`setup.unavailable` mit `secret_key_missing`, fehlt der Schlüssel der App: `init` hat
ihn nicht erzeugen können (siehe [Diagnose](#diagnose)). Die Seite zeigt die Anmeldung
und nicht die Einrichtung, solange die App die Einrichtung für zu hält.

**Wer zuerst kommt:** Die Einrichtung ist offen, bis jemand den Code eingibt und
abschließt. Den Code hat nur, wer das Protokoll lesen kann; schließe die Einrichtung
trotzdem bald nach dem Bereitstellen ab.

### Der zweite Weg: die erste Person aus der `.env`

Statt im Browser kann die erste Person auch beim Start entstehen, ganz ohne
Einrichtung:

```
ADMIN_EMAIL=chefin@meine-firma.de
ADMIN_PASSWORD='ein langes eigenes Passwort'
```

- Das Passwort **in einfachen Anführungszeichen** `'…'`. Nur so kommt es genau so an,
  wie du es getippt hast. Ohne Anführungszeichen schneidet Docker Compose es still ab:
  ab ` #` (Leerzeichen und Raute) gilt der Rest als Kommentar, und ein `$` wird als
  Variable gelesen. Aus `Gruene Wiese #7` würde `Gruene Wiese`, und mit diesem
  verkürzten Passwort entstünde die erste Person. Ein `'` darf im Passwort selbst
  nicht vorkommen.
- Erneut bereitstellen und mit `ADMIN_EMAIL` und `ADMIN_PASSWORD` anmelden. Diese erste
  Person entsteht nur, solange es noch niemanden gibt; ein späteres Ändern der beiden
  Werte legt niemanden mehr an.
- **Beides zugleich:** Stehen die beiden Werte beim Start in der `.env` und gibt es noch
  niemanden, entsteht die Person daraus, und die Einrichtung im Browser ist damit
  geschlossen (auch eine schon offene). Hat jemand die Einrichtung im Browser
  abgeschlossen, bewirken die Werte nichts mehr.

Danach:

1. Das Passwort in der App ändern (Menü oben rechts → „Profil und Einstellungen“).
2. In der `.env` `ADMIN_PASSWORD=` wieder **leeren** (die E-Mail darf stehen bleiben)
   und neu bereitstellen. `init` leert dann auch die Kopie des Passworts im Volume.

**Ausgesperrt, gleich nach der Installation?** Klappt die Anmeldung mit dem Passwort
nicht (z. B. weil es ohne Anführungszeichen abgeschnitten wurde), hilft ein neues
`ADMIN_PASSWORD` nicht mehr: Die erste Person gibt es dann schon. Solange die
Installation noch **keine Daten** hat, fängst du im Ordner des Projekts einfach neu an:

```bash
docker compose down -v      # löscht ALLE Daten dieses Projekts: Datenbank, Anhänge, Sicherungen, Schlüssel
```

Dann erneut bereitstellen und die
Einrichtung im Browser nehmen, oder die `.env` richtig ausfüllen (Passwort in `'…'`).
Hat die Installation schon Inhalte, **nicht** so vorgehen: `down -v` würde sie löschen.

## Die Felder der `.env`

Alle Felder dürfen leer sein; leer gilt der genannte Standard. Die Werte stehen ohne
Anführungszeichen, **außer `ADMIN_PASSWORD`**: das in einfache Anführungszeichen
setzen (`ADMIN_PASSWORD='…'`), sonst schneidet Compose es bei ` #` ab und liest `$` als
Variable (siehe [den zweiten Weg](#der-zweite-weg-die-erste-person-aus-der-env)).

| Feld | Bedeutung | Leer |
|---|---|---|
| `DOMAIN` | Der Name der App, **nur der Hostname** und **klein geschrieben**: `wiki.meine-firma.de`, nicht `https://wiki.meine-firma.de` oder `Wiki.Meine-Firma.de`, ohne `/` am Ende, ohne Port. Keine IP-Adresse und kein Name ohne Punkt (dafür gibt es kein Zertifikat). Ein Name mit Umlauten steht in der `xn--`-Form (aus `müller.de` wird `xn--mller-kva.de`; `init` nennt sie dir). Daraus werden die Traefik-Regel und die öffentliche Adresse der App (`https://<DOMAIN>`, nötig für die Live-Bearbeitung, die Anmeldung über OIDC und OAuth-Konnektoren). | App läuft, ist von außen nicht erreichbar |
| `ADMIN_EMAIL` | E-Mail der ersten Person (Inhaberin, alle Rechte), nur für den [zweiten Weg](#der-zweite-weg-die-erste-person-aus-der-env). | die erste Person entsteht im Browser ([Schritt 4](#4-im-browser-einrichten)) |
| `ADMIN_PASSWORD` | Ihr erstes Passwort, **in einfachen Anführungszeichen** (`'…'`, ohne `'` darin): 10 bis 200 Zeichen, nicht auf der Liste geleakter Passwörter, ohne Wörter aus der E-Mail-Adresse oder dem Produktnamen. Nach der ersten Anmeldung leeren. | die erste Person entsteht im Browser |
| `TRAEFIK_NETWORK` | Docker-Netz, über das Traefik die App erreicht; wird angelegt, wenn es fehlt. | `herd-web` |
| `TRAEFIK_ENTRYPOINT` | Name des HTTPS-Entrypoints des Traefik auf dem Server. | `websecure` |
| `TRAEFIK_CERTRESOLVER` | Name des Zertifikat-Resolvers des Traefik auf dem Server. | `letsencrypt` |
| `COMPOSE_PROFILES` | Nur für einen Server **ohne** Traefik: `caddy` (eigenes HTTPS) oder `port` (die App als HTTP für deinen eigenen Proxy), siehe [Ports](#ports-ohne-traefik-auf-dem-server). Compose liest diese Zeile selbst. | keiner: Traefik bedient die App, kein Port wird veröffentlicht |
| `HTTP_PORT`, `HTTPS_PORT` | Mit `caddy`: die Ports des Servers für HTTP (leitet auf HTTPS um) und HTTPS. | `80`, `443` |
| `APP_BIND`, `APP_PORT` | Mit `port`: Adresse und Port, auf denen die App als HTTP erreichbar ist. | `127.0.0.1`, `8080` |
| `HERD_IMAGE_TAG` | Version des Images (`ghcr.io/janschachtschabel/to-herd-cats-ai`): leer `latest`, die neueste Freigabe (jede Bereitstellung holt sie neu); `1.7` folgt jeder `1.7.x`, `1.7.0` bleibt genau dort. | `latest` |
| `HERD_BACKUP_SCHEDULE` | Wann gesichert wird, Cron mit fünf Feldern in UTC. | `30 2 * * *` (täglich 02:30 UTC) |
| `HERD_BACKUP_KEEP_DAILY`, `…_WEEKLY`, `…_MONTHLY` | Wie viele Sicherungen bleiben (die neueste je Tag, Woche, Monat). | 7, 4, 6 |
| `HERD_BACKUP_UPLOAD_MAX_BYTES` | Wie groß ein Archiv sein darf, das ein Inhaber unter Verwaltung → Sicherung hochlädt (Bytes). | 2147483648 (2 GiB) |
| `HERD_BACKUP_ALERT_AFTER_HOURS` | Ab wie vielen Stunden ohne gute Sicherung der Alarm `HerdBackupTooOld` anschlägt. **Nur mit einem eigenen Prometheus sichtbar**, den dieser Stack nicht mitbringt; ob die Sicherungen gelingen, zeigt hier `backup list` (siehe [Sicherungen](#sicherungen)). | 26 |
| `HERD_COLLAB_MEMORY_BUDGET_MB` | Speicher für Seiten in der Live-Bearbeitung; auf 2 GB RAM z. B. `200`. | 400 |
| `HERD_RUN_CONCURRENCY` | KI-Agenten-Läufe gleichzeitig. | 4 |
| `HERD_LOG_LEVEL` | `DEBUG`, `INFO`, `WARNING` oder `ERROR`. | `INFO` |
| `HERD_FORWARDED_ALLOW_IPS` | Wessen Angabe zur Absender-Adresse (`X-Forwarded-For`) die App glaubt: die des Proxys davor. Besser enger setzen, siehe [unten](#absender-adressen-enger-fassen). | `172.16.0.0/12,10.0.0.0/8,192.168.0.0/16` |

### Absender-Adressen enger fassen

Die App merkt sich zu Anmeldungen und Änderungen die Adresse des Absenders (Protokoll,
Grenzen für Anmeldeversuche je Adresse). Der Traefik davor reicht sie weiter. Der
Standard glaubt diese Angabe aber **jedem Container im Netz `herd-web`**, nicht nur
Traefik. Teilen sich andere Anwendungen auf dem Server dieses Netz, könnte eine von ihnen
eine falsche Adresse vorgeben. Enger geht es so: Auf dem Server die Adresse des
Netzes nachsehen, über die Traefik kommt (das „Gateway“),

```bash
docker network inspect herd-web --format '{{range .IPAM.Config}}{{.Gateway}}{{end}}'
```

und genau sie eintragen, z. B. `HERD_FORWARDED_ALLOW_IPS=172.18.0.1`, dann neu
bereitstellen. Diese Adresse bleibt gleich, solange es das Netz gibt. Wird es gelöscht
und neu angelegt (z. B. nach `docker compose down`), kann sie sich ändern; dann glaubt
die App keiner Angabe mehr und protokolliert die Adresse von Traefik. Also danach kurz
wieder nachsehen.

### Was nicht in die `.env` gehört

**Nicht in die `.env`:** die Datenbankpasswörter, `HERD_SECRET_KEY` und das interne Token
der Live-Bearbeitung. Sie erzeugt `init` beim ersten Start (je 256 Zufallsbits) und legt
sie in die Volumes `<projekt>_secrets` und `<projekt>_db-secret`; die Dienste lesen sie
als Dateien (`HERD_*_FILE`, `POSTGRES_PASSWORD_FILE`). Das Passwort des Superusers der
Datenbank (`db-secret`) kennen nur `db` und `db-owner`; die App und die Sicherung
verbinden sich als `herd_owner` mit `/secrets/db_owner_password`. Sie bleiben bei jeder weiteren
Bereitstellung gleich. **KI-Schlüssel** und **Client-Secrets** (OIDC, OAuth) trägst du
in der App ein; gespeichert werden sie verschlüsselt unter diesem `HERD_SECRET_KEY`
([`KI.md`](KI.md)).

## Was läuft

| Dienst | Aufgabe |
|---|---|
| `init` | einmal je Bereitstellung: Geheimnisse erzeugen (nur beim ersten Mal), `DOMAIN` und die Einmal-Werte prüfen; endet mit Exit 0 |
| `db-owner` | einmal je Bereitstellung, nach `init` und `db`: legt die Datenbankrolle der App `herd_owner` an (Besitzerin der Datenbank, kein Superuser) und übergibt ihr die Datenbank und alles darin; endet mit Exit 0 |
| `db` | PostgreSQL 17 mit pgvector; nur im internen Netz des Projekts |
| `app` | die ganze App in einem Container (`HERD_ROLE=all`): beim Start die Migrationen, dann API und Oberfläche, Worker (Benachrichtigungen, Agenten, Automationen) und die Live-Bearbeitung (unter `/collab` über die API); solange es niemanden gibt, schreibt er bei jedem Start den Einrichtungscode in sein Protokoll |
| `backup` | Sicherungen nach `HERD_BACKUP_SCHEDULE` in das Volume `<projekt>_backups` |

Ohne Profil belegt kein Dienst einen Port des Servers; Traefik erreicht die App über das Netz
`herd-web` (Labels am Dienst `app`, Router und Dienst `herd-app`). Die beiden
Dienste `caddy` und `port` laufen nur, wenn `COMPOSE_PROFILES` sie nennt (nächster
Abschnitt).

## Ports ohne Traefik auf dem Server

Mit einem Traefik auf dem Server bleibt `COMPOSE_PROFILES` leer: Traefik hält die Ports
80 und 443, und der Stack veröffentlicht keinen Port. Auf einem Server ohne Traefik
schaltet eine Zeile in der `.env` einen von zwei Diensten zu (beide nehmen das Image
`caddy`, Apache-2.0, ohne Konfigurationsdatei):

| `COMPOSE_PROFILES` | Was läuft | Werte |
|---|---|---|
| `caddy` | Caddy vor der App holt selbst ein Let's-Encrypt-Zertifikat für `DOMAIN` und bedient `https://DOMAIN`. Der DNS-Eintrag von `DOMAIN` muss auf den Server zeigen, und die Ports 80 und 443 müssen von außen erreichbar sein (sonst scheitert das Zertifikat; leitet ein Router andere Ports weiter, hier deren Nummern eintragen). Die Zertifikate bleiben im Volume `caddy-data`. | `HTTP_PORT` (80), `HTTPS_PORT` (443) |
| `port` | Die App als einfaches HTTP auf `APP_BIND:APP_PORT`, für einen eigenen Reverse-Proxy (nginx, Apache, ein Tunnel), der `https://DOMAIN` bedient. Der Proxy muss WebSockets unter `/collab/` durchreichen und `/api/stream` ungepuffert mit einer Lesezeit von mindestens einer Stunde weitergeben ([`deploy/compose/README.md`](../../deploy/compose/README.md)). | `APP_BIND` (`127.0.0.1`: nur dieser Server), `APP_PORT` (8080) |

`DOMAIN` bleibt in beiden Fällen Pflicht: Die App kennt sich als `https://DOMAIN`
(Anmeldung, Live-Bearbeitung, Rücksprünge). `APP_BIND=0.0.0.0` macht die App ohne
HTTPS im ganzen Netz erreichbar; die Anmeldung braucht HTTPS (sichere Cookies), außer
im Browser auf demselben Rechner unter `http://localhost`. Nie `caddy`, solange ein
anderer Proxy auf demselben Server 80 und 443 hält: Die Bereitstellung scheitert dann
am belegten Port.

## Updates

1. Vorher sichern (siehe unten): `docker compose exec backup python -m app.ops backup run`.
2. Mit leerem `HERD_IMAGE_TAG` (Standard `latest`): in der Verwaltung beim Projekt neu
   bereitstellen (oder im Ordner des Projekts `docker compose up -d`).
   Jede Bereitstellung holt das Image neu (`pull_policy: always`), also die neueste
   Freigabe. Wer eine Version festhalten will, trägt sie ein: `1.7` holt nur noch
   `1.7.x`, `1.7.0` bleibt genau dort; für eine neuere den Wert ändern und neu
   bereitstellen. Ist die Registry (GHCR) gerade nicht erreichbar, schlägt die
   Bereitstellung fehl; die laufende App bleibt dabei, wie sie ist. Später erneut
   versuchen.
3. Die App migriert beim Start selbst. Zurück auf eine ältere Version nur mit der
   Sicherung aus Schritt 1, in fester Reihenfolge
   ([BETRIEB.md](BETRIEB.md#zurück-auf-die-vorige-version)).
   Ein Stack von 1.0.0, in dem die App noch als Superuser verbunden war, zieht dabei
   ohne Schritt von Hand um: `init` erzeugt `db_owner_password`, `db-owner` legt
   `herd_owner` an und übergibt ihr alles, die App verbindet sich danach als
   `herd_owner`.
4. Die Einrichtung im Browser bleibt bei einem Update zu, sobald es eine Person gibt:
   Die Migration merkt sich das, kein Start schreibt einen Code, die Anmeldung ist wie
   zuvor. Nur ein Stack, in dem es noch niemanden gibt, zeigt nach dem Update die
   Einrichtung ([Schritt 4](#4-im-browser-einrichten)).

## Sicherungen

Der Dienst `backup` sichert Datenbank und Anhänge nach `HERD_BACKUP_SCHEDULE` als
geprüftes Archiv in das Volume **`<projekt>_backups`**, auf dem Server unter
`/var/lib/docker/volumes/<projekt>_backups/_data/`. Zu jeder Sicherung gehören **zwei
Dateien**: das Archiv `herd-<zeit>-<version>.tar` und seine Beschreibung
`herd-<zeit>-<version>.manifest.json`. Alte Sicherungen räumt er nach den
`HERD_BACKUP_KEEP_*`-Werten ab. Einfacher geht es in der App: **Verwaltung →
Sicherung** (nur Inhaber) zeigt die Sicherungen, sichert auf Knopfdruck, lädt Archive
herunter und hoch, prüft und spielt sie ein ([`SICHERUNG.md`](SICHERUNG.md#in-der-verwaltung)).
Im Ordner des Projekts:

```bash
docker compose exec backup python -m app.ops backup run    # jetzt sichern
docker compose exec backup python -m app.ops backup list   # die letzten Sicherungen
ls -l /var/lib/docker/volumes/<projekt>_backups/_data/     # die Dateien
```

**Gelingen die Sicherungen?** Einen Alarm, der dich benachrichtigt, bringt dieser Stack
nicht mit. Schau deshalb ab und zu mit `backup list` nach: In der Spalte `state` muss
bei der neuesten Zeile `ok` stehen, und ihr Datum (`started`, UTC) darf nicht älter
als einen Tag sein. `failed` heißt: Die Sicherung ist gescheitert; den Grund nennen die
Spalte `error` und `docker compose logs --tail 50 backup`.

### Sicherungen und Schlüssel außer Haus

Die Archive liegen auf demselben Server. Geht der Server verloren, sind sie mit weg.

**Von selbst, nach Google Drive:** Verbinde unter Verwaltung → Sicherung, „Kopien in Google
Drive“, ein Google-Konto; jede neue Sicherung wird dann verschlüsselt dorthin kopiert. Eine
Variable in der `.env` braucht es nicht
([Kopien in Google Drive](SICHERUNG.md#kopien-in-google-drive)).

**Von Hand:** Kopiere sie regelmäßig auf deinen eigenen Rechner, **immer beide Dateien** jeder
Sicherung (`.tar` und `.manifest.json`; ohne die Beschreibung lässt sich das Archiv
nicht einspielen). Auf deinem Rechner (Linux, macOS oder Windows mit PowerShell), mit
der IP-Adresse des Servers:

```bash
mkdir herd-sicherungen
scp 'root@<server-IP>:/var/lib/docker/volumes/<projekt>_backups/_data/herd-*' herd-sicherungen/
```

Bewahre außerdem **einmal** den Schlüssel `HERD_SECRET_KEY` auf, getrennt von den
Archiven (z. B. im Passwort-Manager). Ohne ihn sind nach einer Wiederherstellung auf
einem neuen Server die gespeicherten KI-Schlüssel und Client-Secrets unlesbar. Im Ordner
des Projekts anzeigen:

```bash
docker compose exec app cat /secrets/secret_key   # sicher aufbewahren, nicht weitergeben
```

Die Archive sind nicht verschlüsselt und enthalten alle Inhalte; das Volume ist nur für
root lesbar. Behandle die Kopien entsprechend. Sicherungen außer Haus mit restic bietet
dieser Stack nicht; dafür die Referenz unter `deploy/compose/` nehmen.

### Wiederherstellen

**Auf demselben Server, solange die App läuft,** geht es am einfachsten in der App:
**Verwaltung → Sicherung**, beim Archiv „Einspielen …“ (nur Inhaber; zur Bestätigung den
Namen der Organisation eintippen). Die App sichert vorher den jetzigen Stand
(`pre_restore`), zeigt allen die Wartungsseite, ersetzt Datenbank und Anhänge und meldet
danach alle ab. Im Ordner des Projekts dasselbe:

```bash
docker compose exec app python -m app.ops restore apply /backups/<archiv>.tar \
  --replace --confirm '<Name der Organisation>'
```

Die Einzelheiten stehen in [`SICHERUNG.md`](SICHERUNG.md) („Einspielen in eine
laufende Installation“, „In der Verwaltung“).

**Der Server ist verloren, und die Sicherungen wurden nach Google Drive kopiert?** Dann ist
der Weg über die Verwaltung kürzer: [Server verloren, Kopien in Google
Drive](SICHERUNG.md#server-verloren-kopien-in-google-drive).

**Auf einem neuen Server** (oder wenn die App nicht mehr startet) wird in eine **leere**
Datenbank eingespielt; die Schritte unten leeren sie. Die Einzelheiten und alle Meldungen stehen in [`SICHERUNG.md`](SICHERUNG.md)
(„Wiederherstellen“). Zurück auf eine ältere Version geht es in der Reihenfolge aus
[BETRIEB.md](BETRIEB.md#zurück-auf-die-vorige-version). Im Ordner des Projekts, `<projekt>` ist der Projektname,
`<archiv>` der Dateiname der Sicherung (z. B. `herd-20261116T023000Z-1.0.2`):

1. **Auf einem neuen Server:** zuerst den Stack wie oben in Schritt 1 bereitstellen (ohne
   Werte). Dann von deinem Rechner aus beide Dateien der Sicherung ins Volume kopieren
   und sie dem Benutzer der App (10001) geben:

   ```bash
   scp herd-sicherungen/<archiv>.tar herd-sicherungen/<archiv>.manifest.json \
     'root@<server-IP>:/var/lib/docker/volumes/<projekt>_backups/_data/'
   ```

   ```bash
   chown 10001:10001 /var/lib/docker/volumes/<projekt>_backups/_data/herd-*
   ```

   **Auf demselben Server** liegen die Archive schon dort; dann vorher noch den jetzigen
   Stand sichern, als Weg zurück:
   `docker compose exec backup python -m app.ops backup run`.

2. App und Sicherung anhalten (die Datenbank läuft weiter):

   ```bash
   docker compose stop app backup
   ```

3. **Nur auf einem neuen Server:** den aufbewahrten Schlüssel zurückspielen. Der Befehl
   fragt nach ihm; einfügen und Enter drücken (die Eingabe bleibt unsichtbar):

   ```bash
   docker compose run --rm --no-deps init set-secret-key
   ```

   Er antwortet mit `HERD_SECRET_KEY written (key id …)`. Ein Schlüssel kürzer als 32
   Zeichen oder mit Leerzeichen wird abgelehnt, und nichts ändert sich.

4. Prüfen. Erwartet wird jetzt genau eine Meldung, `restore.target_not_empty` (die
   Datenbank ist noch nicht leer). Steht dort auch `restore.secret_key_mismatch`, passt
   der Schlüssel nicht: Schritt 3 mit dem richtigen Schlüssel wiederholen.

   ```bash
   docker compose run --rm --no-deps -v <projekt>_backups:/backups \
     --entrypoint "python -m app.ops" app restore check /backups/<archiv>.tar
   ```

   Wichtig ist `<projekt>_backups` vor dem Doppelpunkt, mit dem Projektnamen davor.
   Mit nur `backups` hängt Docker ein neues, leeres Volume ein, und die Prüfung meldet
   `archive.format_unknown`.

5. Datenbank leeren, noch einmal prüfen (jetzt: `ok`), dann einspielen:

   ```bash
   docker compose exec db psql -U herd -d postgres \
     -c 'DROP DATABASE herd WITH (FORCE)' -c 'CREATE DATABASE herd OWNER herd_owner' \
     -c '\connect herd' -c 'CREATE SCHEMA herd_vector' \
     -c 'CREATE EXTENSION vector SCHEMA herd_vector' -c 'GRANT USAGE ON SCHEMA herd_vector TO PUBLIC'
   docker compose run --rm --no-deps -v <projekt>_backups:/backups \
     --entrypoint "python -m app.ops" app restore check /backups/<archiv>.tar
   docker compose run --rm --no-deps -v <projekt>_backups:/backups \
     --entrypoint "python -m app.ops" app restore apply /backups/<archiv>.tar
   ```

6. Wieder starten: `docker compose up -d` (oder in der Verwaltung neu bereitstellen).
   Alle melden sich neu an, mit ihren Passwörtern aus der Sicherung.

Spiele nur Archive ein, die aus deiner eigenen Installation stammen: Ein Archiv läuft
beim Einspielen als Skript mit der Datenbankrolle der App. In diesem Stack ist das
`herd_owner`, kein Superuser: Auch ein manipuliertes Archiv startet so keine Programme
auf dem Datenbankserver, kann aber die Daten der App verändern ([Was ein Archiv
ausführen darf](SICHERUNG.md#was-ein-archiv-ausführen-darf)).
Ein Dump mit mehr als dem Schema der App lehnt die Prüfung ab
(`archive.dump_foreign`).

Scheitert das Einspielen (`failed <code>`), bleibt die Datenbank leer. Dann mit einer
anderen Sicherung ab Schritt 4 wiederholen (auf demselben Server z. B. mit der aus
Schritt 1).

## Diagnose

Im Ordner des Projekts (eine Verwaltung, die ein Build-Protokoll führt, nennt dort die
echte Ursache einer fehlgeschlagenen Bereitstellung):

```bash
docker compose config -q && echo CONFIG-OK
docker compose ps -a                                 # init: exited (0), die anderen: running
docker compose logs init                             # was init geprüft und übersprungen hat
docker compose logs db-owner                         # role herd_owner created/kept: owns database herd …
docker compose logs --tail 50 app                    # Start, Migrationen, Fehler der App
docker network ls                                    # herd-web ist da
ss -tlnp | grep -E ':(80|443) '                      # Traefik hält 80/443 (Host-Modus)
docker logs $(docker ps -q --filter name=traefik) --tail 40 2>&1   # Router- und Zertifikatsfehler
```

Meldungen von `init`. Bei Exit 2 bricht die Bereitstellung ab. Docker hat `app`, `db`
und `backup` dann schon angehalten, und sie bleiben gestoppt, bis der Wert in der
`.env` korrigiert und erneut bereitgestellt ist. Die Daten bleiben erhalten. Was
`init` gemeldet hat, zeigt `docker compose logs init`.

| Meldung | Bedeutung, Abhilfe |
|---|---|
| `DOMAIN must be a bare host name …` | In `DOMAIN` steht eine Adresse statt eines Namens (`https://…`, `/` am Ende, Port, Leerzeichen). Nur den Hostnamen eintragen. Bei Umlauten nennt die Meldung die `xn--`-Form, die stattdessen hineingehört. |
| `DOMAIN must be written in lower case …` | Großbuchstaben im Namen. Klein schreiben, wie die Meldung es vorschlägt; sonst verbindet die Live-Bearbeitung nie. |
| `DOMAIN must be a full name with a dot …` | Ein Name ohne Punkt (z. B. `localhost`). Den vollen Namen eintragen, z. B. `wiki.meine-firma.de`. |
| `DOMAIN must be a name, not an IP address …` | Für eine IP-Adresse gibt es kein Zertifikat. Den Hostnamen des Servers oder die eigene Domain eintragen. |
| `ADMIN_PASSWORD is set but ADMIN_EMAIL is empty` | Beide zusammen setzen (oder beide leer lassen). |
| `ADMIN_EMAIL must be an e-mail address …` | Tippfehler in der Adresse. |
| `ADMIN_PASSWORD must be 10 to 200 characters long` | Längeres Passwort wählen. |
| `ADMIN_PASSWORD is easy to guess (auth.password_common)` | Das Passwort steht auf einer Liste geleakter Passwörter: ein anderes wählen. |
| `ADMIN_PASSWORD is easy to guess (auth.password_context)` | Es enthält ein Wort aus der E-Mail-Adresse oder dem Produktnamen: ein anderes wählen. |
| `… is empty: the volume is broken` (Exit 1) | Eine Geheimnis-Datei im Volume ist leer. Aus einer Kopie zurückholen; ein neues Datenbankpasswort würde die App aus ihrer Datenbank aussperren. |
| `db-owner: cannot reach herd on db:5432 as herd: …` (Exit 1) | Die Datenbank antwortete nicht binnen 60 Sekunden, oder ihr Passwort im Volume `db-secret` passt nicht mehr zum Datenbank-Volume. Erneut bereitstellen; hilft das nicht, `docker compose logs db` lesen. |
| `/secrets/secret_key: Permission denied. The stack's secret files must be files of user 10001 …` (Exit 1) | Die Schlüsseldatei wurde von Hand (als root) ins Volume gelegt. Mit `docker compose run --rm --no-deps init set-secret-key` neu schreiben (siehe [Wiederherstellen](#wiederherstellen)), dann neu bereitstellen. |

Hinweise (Exit 0): `DOMAIN is empty: skipped` ist beim ersten Start richtig.
`ADMIN_PASSWORD is empty: the setup wizard at https://<DOMAIN>/setup makes the first
person if nobody has been set up yet (code: log of app)` steht bei jeder Bereitstellung
ohne `ADMIN_PASSWORD`, auch auf einer längst eingerichteten Installation: `init` läuft vor
der Datenbank und weiß nicht, ob schon jemand eingerichtet ist. Ist das geschehen, ist
der Assistent zu und die Zeile ohne Bedeutung.

Häufige Fälle:

- **„404 page not found“ mit „TRAEFIK DEFAULT CERT“:** DNS zeigt noch nicht auf den
  Server, `DOMAIN` passt nicht zur aufgerufenen Adresse, oder Entrypoint/Resolver heißen in
  der Konfiguration deines Traefik anders (dann `TRAEFIK_ENTRYPOINT` bzw.
  `TRAEFIK_CERTRESOLVER` setzen). Das Traefik-Protokoll nennt den Grund.
- **Anmeldung klappt nicht:** `docker compose logs app | grep -E "bootstrap|setup"`.
  Steht dort die Zeile `setup code`, gibt es noch niemanden: `https://<DOMAIN>` öffnen
  und einrichten ([Schritt 4](#4-im-browser-einrichten)). Gibt es schon eine Person,
  legt weder der Start noch die Einrichtung jemanden an. Stand das Passwort des
  [zweiten Wegs](#der-zweite-weg-die-erste-person-aus-der-env) ohne Anführungszeichen
  in der `.env`, wurde es womöglich abgeschnitten: siehe „Ausgesperrt, gleich nach der
  Installation?“ dort.
- **Live-Bearbeitung verbindet nicht:** `DOMAIN` muss genau der Name sein, unter dem
  die App im Browser geöffnet wird (klein geschrieben).
- **Die App ist nach einer Änderung der `.env` weg:** `docker compose ps -a` zeigt
  `init` mit Exit 2 und die anderen gestoppt. `docker compose logs init` nennt den
  Wert; korrigieren und neu bereitstellen.

## Kalender

Für den Kalender trägst du **nichts** in die `.env` ein: Alle seine Einstellungen
haben Standardwerte und lassen sich in diesem Stack nicht ändern (Abos alle 60
Minuten, verbundene Kalender alle 5 Minuten, Importe bis 5 MiB;
[`KALENDER.md`](KALENDER.md#betrieb)). Abos, Feeds und verbundene Kalender laufen,
denn `init` hat `HERD_SECRET_KEY` erzeugt und die öffentliche Adresse ergibt sich aus
`DOMAIN`. Die Schleifen dafür laufen im Dienst `app` mit (Rolle `all`).

- **Google Kalender:** Die Verwaltung legt in der App unter Verwaltung →
  Kalender-Einstellungen eine Google-App an ([`KALENDER.md`](KALENDER.md), „Für die
  Verwaltung: eine Google-App einrichten“). Die Weiterleitungs-URI, die bei Google
  einzutragen ist, lautet `https://<DOMAIN>/api/ai/oauth/<ID der App>/callback`; die
  App zeigt sie nach dem Anlegen mit einer Schaltfläche zum Kopieren. Ändert sich
  `DOMAIN` später, ändert sich auch diese Adresse: dann bei Google die neue eintragen.
- **CalDAV-Server und Abos** erreicht die App nur unter öffentlichen Adressen über
  `https://`. Einen Server im eigenen Netz (eine private Adresse oder `http://`)
  erlaubt erst `HERD_CALENDAR_ALLOWED_HOSTS`, das dieser Stack nicht anbietet; dafür
  die Referenz unter `deploy/compose/` oder das Chart nehmen.
- Die **Alarme** des Kalenders gibt es nur mit Prometheus (Chart); hier melden sich
  gescheiterte Abos ihren Moderatoren und Konten ihren Personen in der Aktivität.

## Die Suche nach Bedeutung

Von Haus aus findet die Suche Wörter. Damit sie auch findet, was gemeint ist, öffnen Sie
**Verwaltung → KI-Einstellungen → Semantischer Index** und drücken **„Modell installieren“**. Die Seite
sagt vorher, was kommt (etwa 313 MB von huggingface.co) und ob der Server Platte und
Speicher dafür hat: Etwa 1 GB Speicher müssen frei sein. Danach geht alles von selbst:
Die App prüft die Dateien, legt sie im Volume `app-data` ab und baut den Index im
Hintergrund auf; nichts muss eingestellt, neu bereitgestellt oder neu gestartet werden,
und Updates behalten das Modell. Die Texte verlassen den Server nicht. „Modell entfernen“
nimmt es wieder weg. Mehr: [KI.md](KI.md#der-semantische-index).

## Grenzen

- Ein zweites Exemplar dieses Stacks auf demselben Server bräuchte andere Namen für den
  Traefik-Router (`herd-app` ist fest); dafür die Referenz unter `deploy/compose/`
  nehmen.
- Anhänge liegen im Volume `app-data`; einen S3-Speicher (`HERD_STORAGE=s3`,
  [`SICHERUNG.md`](SICHERUNG.md), „Anhänge in S3“) bietet dieser Stack nicht an: Sein
  Schlüssel wäre ein Wert in der `.env`, und der Dienst `backup` hat keinen Weg nach
  draußen. Dafür die Referenz unter `deploy/compose/` (`compose.s3.yml`) oder das
  Chart nehmen.
- **Gesucht wird nach Wörtern** (Volltext über Seiten, Tickets, Nachrichten und Dateien),
  bis Sie das Modell für die Suche nach Bedeutung installieren (oben). PDF-, Word-,
  Excel-, PowerPoint-, Text-, Markdown-, CSV- und HTML-Anhänge werden hier in Text
  umgewandelt, und die Suche findet ihre Wörter. Scans bleiben Dateien zum Herunterladen,
  ohne Text, und eine Tabelle in einem PDF wird als Zeilen gelesen; dafür nehmen Sie `deploy/compose/` mit `compose.convert.yml` oder das Chart: etwa 5 GiB
  Speicher mehr, ein Abbild von etwa 2 GB und 365 MiB Modelle.
- Einen Wechsel des Schlüssels `HERD_SECRET_KEY` bietet dieser Stack nicht an: Das
  Werkzeug dafür (`scripts.rotate_secrets`, [BETRIEB.md](BETRIEB.md)) ist nicht im
  Image, braucht `HERD_SECRET_KEY_PREVIOUS` und einen Weg zur Datenbank, und beides hat
  dieser Stack nicht. Ist der Schlüssel bekannt geworden, bleibt hier nur, einen neuen
  mit `set-secret-key` zu schreiben und danach alles neu einzurichten, was unter dem
  alten verschlüsselt lag (KI-Schlüssel, Client-Secrets, verbundene Konten, zweite
  Faktoren: diese Werte sind dann unlesbar), oder auf die Referenz unter
  `deploy/compose/` zu wechseln (Gesamt-Review G5-8).
- Die Schutzschichten aus M9b sind mit ihren Standardwerten an und lassen sich in diesem
  Stack nicht einstellen: Sitzungen enden nach 24 Stunden ohne Nutzung
  (`HERD_SESSION_IDLE_HOURS`), je Person höchstens 120 Schreibvorgänge und 30 Uploads
  je Minute (`HERD_WRITE_RATE_PER_MINUTE`, `HERD_UPLOAD_RATE_PER_MINUTE`). Ohne
  Gegenstück bleiben: der Virenscan (`HERD_CLAMAV_ADDRESS`), TLS zur Datenbank
  (`HERD_DATABASE_SSLMODE`; die Datenbank liegt hier im internen Netz des Projekts) und
  getrennte Datenbankrollen (`HERD_MIGRATE_DATABASE_URL`). Wer sie braucht, nimmt die
  Referenz unter `deploy/compose/` oder das Chart ([INSTALLATION.md](INSTALLATION.md)).
- Sehr große Uploads (bis 25 MB je Anhang, 100 MB je Import) über eine langsame
  Leitung können an Zeitgrenzen des Traefik davor scheitern; die stehen in dessen eigener
  Konfiguration, nicht in diesem Stack.
- Die Compose-Datei ist für Web-Editoren schlicht gehalten (keine Tabs, Anker oder
  verschachtelten Variablen); ein Test prüft das und die übrigen Regeln, die CI startet
  den Stack.

## Ausprobieren mit Demo-Daten

Wer die App erst einmal mit Inhalt sehen will, lädt nach Schritt 4 die Demo-Daten:
eine kleine Firma mit sechs Personen und zwei Teams, „Team Nord“ und „Kundenservice“, mit
Seiten, Kanälen, Gesprächen, Aufgaben, Sprints, einem Whiteboard und Kalendern. Das geht nur für die Inhaberin (die erste Person, aus der
Einrichtung oder aus `ADMIN_EMAIL`), in der App, ohne Kommandozeile. Der Weg ist für beide
derselbe, auch für eine Inhaberin aus `ADMIN_EMAIL`, die den Einrichtungsdialog nie
gesehen hat; kürzer geht es über die Karte „Demo-Daten“ der „Ersten Schritte“, die in den
**Bereichen** oben steht, solange die Installation leer ist:

1. Als Inhaberin anmelden, **Verwaltung → Sicherung** öffnen.
2. Im Abschnitt „Demo-Daten“ auf **„Demo-Daten laden …“** klicken.
3. Die Sprache der Demo-Daten wählen, Deutsch oder Englisch (voreingestellt ist die
   Sprache deines Profils; umstellen lässt sie sich danach nicht mehr).
4. Ein Passwort für die sechs Demo-Personen eintippen (mindestens 10 Zeichen; es gilt
   für alle sechs und wird nirgends gespeichert außer als Hash an den Konten) und
   **„Demo-Daten laden“** klicken.

Auf einer frischen Installation (noch keine Aufgabe, keine Nachricht, kein weiterer
Bereich, keine weitere Person) reicht das. Hat die Installation schon Inhalte, verlangt
der Dialog zusätzlich das Wort `demo.example` zur Bestätigung; die Demo-Daten kommen
dann zu den vorhandenen dazu.

**Was dabei passiert:** Zuerst sichert die App die Installation in das Volume
`<projekt>_backups` (dieser Stack hat eines; das Archiv erscheint auch unter
`docker compose exec backup python -m app.ops backup list`). Danach legt sie Personen und
Inhalte an; die Seite zeigt den Schritt (Sicherung, Personen, Seiten, Nachrichten,
Aufgaben, Sprints, Whiteboard, Kalender, Zweites Team und Alltag der Firma, Agenten). Das dauert einige Minuten. Die Arbeit macht der
Dienst `app` selbst (Rolle `all`: API und Worker in einem Container); es muss nichts
zusätzlich gestartet werden.

**Danach anmelden** mit dem eben getippten Passwort:

| Person | Anmeldung | Rolle in „Team Nord“ | Rolle in „Kundenservice“ |
|---|---|---|---|
| Anna Nord | `anna.nord@demo.example` | Moderator | Leser |
| Ben Berg | `ben.berg@demo.example` | Autor | keine, sieht ihn nicht |
| Clara Klein | `clara.klein@demo.example` | Leser | keine, sieht ihn nicht |
| David Demir | `david.demir@demo.example` | Leser | Moderator |
| Eva Engel | `eva.engel@demo.example` | Autor | Autor |
| Farid Faris | `farid.faris@demo.example` | Autor | keine, sieht ihn nicht |

Die Adressen unter `demo.example` empfangen keine Post; das ist Absicht. Drei Agenten
(Hilda und Otto in „Team Nord“, Selma im „Kundenservice“, ohne Lauf, jeder mit Skills aus
der mitgelieferten Bibliothek, die zu seiner Arbeit passen) entstehen nur, wenn vorher ein KI-Modell allen zugewiesen wurde (Verwaltung → KI-Einstellungen → Zuordnung,
„Standard der Organisation“); sonst sagt die
Seite „Agenten übersprungen“. Agentenläufe, Verbindungen nach außen oder umgelegte
Schalter gibt es nicht.

**Wieder loswerden:** Ein gezieltes Löschen der Demo-Daten gibt es nicht. Auf derselben
Seite stehen zwei Wege:

- **„Stand vor den Demo-Daten einspielen …“** spielt die Sicherung von eben ein; alles,
  was seither in der Installation geschah, geht dabei verloren.
- **„Demo-Personen sperren“** sperrt die sechs Demo-Personen (ihre Inhalte bleiben; in
  Verwaltung → Personen wieder entsperrbar).

**Wenn es hakt:**

- Bricht das Laden mit „kein Worker“ (`demo.worker_missing`) ab, läuft der Worker im
  Dienst `app` nicht richtig: `docker compose logs --tail 50 app` zeigt, warum. Was bis
  dahin entstand, bleibt; die Seite bietet die Sicherung von davor an.
- Zeigt die Seite länger als eine Stunde „lädt“, wurde der Dienst `app` mitten im Laden
  neu gestartet (etwa durch ein erneutes Bereitstellen); danach heißt es „unterbrochen“.
- Ausschalten lässt sich die Möglichkeit in diesem Stack nicht (`HERD_DEMO_ENABLED`
  steht nicht in der `.env`); sie ist nur für die Inhaberin sichtbar. Wer sie
  abschalten will, nimmt die Referenz unter `deploy/compose/` oder das Chart.

Alle Regeln im Einzelnen (wann geladen werden darf, Zustände, Codes) stehen in
[`SICHERUNG.md`](SICHERUNG.md#demo-daten). Die CI spielt genau diesen Ablauf auf dem
Stack durch.
