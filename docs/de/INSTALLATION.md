# Installationsanleitung

[English](../INSTALLATION.md) · **Deutsch**

Diese Anleitung führt Sie von einem leeren Server zu einer laufenden Installation von
To Herd Cats, mit HTTPS, einem ersten Konto als Inhaberin und täglichen
Sicherungen. Wenn Sie noch nie einen Server betrieben haben, nehmen Sie den Weg über
eine Docker-Verwaltung und folgen Sie den nummerierten Schritten. Wenn Sie schon Server betreiben,
dienen die Abschnitte zum eigenen Server, zu Updates und zur Fehlersuche als
Nachschlagewerk.

Alle Wege nutzen dasselbe Abbild (`ghcr.io/janschachtschabel/to-herd-cats-ai`) und
dieselbe Datenbank (PostgreSQL). Sie unterscheiden sich darin, wie viel Sie selbst
einrichten und wie weit die Installation wachsen kann.

![Der Stack auf einem Server: Traefik vor dem Dienst app, dahinter die Datenbank db; init erzeugt die Geheimnisse, db-owner übergibt die Datenbank, backup sichert nach Zeitplan in das Volume backups](../architecture/docker-server.svg)

![Der zweite Schritt des Einrichtungsassistenten: die Organisation und das Konto der ersten Eigentümerin](../images/tour/de/02-setup-account.webp)

## Welcher Weg passt?

| Weg | Für wen | Was Sie brauchen | Anleitung |
|---|---|---|---|
| **Auf dem eigenen Rechner** (zum Ausprobieren) | die App allein ausprobieren, ohne Domain | Docker mit Compose v2, git | [Auf dem eigenen Rechner ausprobieren](#auf-dem-eigenen-rechner-ausprobieren) |
| **Ein Server mit Docker-Verwaltung** (der einfachste) | ein Team ohne eigene IT-Abteilung, das schnell anfangen will | einen Server bei einem Hosting-Anbieter, dessen Kundenbereich Compose von einer Git-Adresse bereitstellt, mit einem Traefik davor, und eine Domain; keine Kommandozeile | [Mit einer Docker-Verwaltung, Schritt für Schritt](#mit-einer-docker-verwaltung-schritt-für-schritt) |
| **Eigener Server mit Traefik** | ein Server, auf dem schon ein Traefik die Ports 80 und 443 bedient | Docker mit Compose v2, die `docker-compose.yml` aus dem Hauptordner | [a) Ein vorhandener Traefik](#a-ein-vorhandener-traefik) |
| **Eigener Server ohne Traefik** (Profil `caddy`) | ein Server, auf dem nichts die Ports 80 und 443 belegt | Docker mit Compose v2; die Ports 80 und 443 aus dem Internet erreichbar | [b) Caddy mit eigenem Zertifikat](#b-caddy-mit-eigenem-zertifikat-profil-caddy) |
| **Hinter Ihrem eigenen Proxy** (Profil `port`) | ein Server, auf dem nginx, Apache oder ein anderer Proxy schon HTTPS bedient | Docker mit Compose v2, Ihr Proxy mit einem Zertifikat für die Domain | [c) Ihr eigener Reverse-Proxy](#c-ihr-eigener-reverse-proxy-profil-port) |
| **Docker-Compose-Referenz** (`deploy/compose/`) | wer das Abbild selbst baut, Sicherungen außer Haus mit restic, einen S3-Speicher oder mehrere API-Knoten will | Docker mit Compose v2, ein Checkout des Repositorys, für den echten Betrieb einen TLS-Proxy | [Die Compose-Referenz](#die-compose-referenz) |
| **Helm (Kubernetes)** | Organisationen mit einem Cluster, die mehrere Knoten, Autoskalierung und Ausfallsicherheit wollen | einen Kubernetes-Cluster, eine PostgreSQL-Datenbank, einen Ingress mit TLS | [Helm](#helm-kubernetes) |

Die ersten vier Wege nutzen dieselbe Datei, die
[`docker-compose.yml`](../../docker-compose.yml) im Hauptordner. Sie nimmt das
veröffentlichte Abbild, erzeugt beim ersten Start alle Geheimnisse und sichert täglich.
Nur der Weg, auf dem HTTPS zur App kommt, ist verschieden.

Später wechseln geht: Sichern Sie die alte Installation und spielen Sie das Archiv in
eine leere neue ein ([SICHERUNG.md](SICHERUNG.md#wiederherstellen-in-eine-leere-installation)).
Der Schlüssel `HERD_SECRET_KEY` muss dabei mit umziehen, sonst sind gespeicherte
Zugangsdaten nicht mehr lesbar.

Jede Freigabe veröffentlicht das Abbild `ghcr.io/janschachtschabel/to-herd-cats-ai` unter
ihrer Nummer, 1.4.0 als `1.4.0` und `1.4`, und die neueste als `latest`. Was eine Freigabe
enthält, steht in ihrer Notiz: [RELEASE-1.4.0.md](../RELEASE-1.4.0.md) und
[RELEASE-1.1.0.md](../RELEASE-1.1.0.md), die erste veröffentlichte. Zwei Dinge in 1.4.0 sind
aus, bis Sie sie einschalten, weil sie mehr Speicher brauchen: der Text aus PDF- und
Office-Dateien, der ein eigenes Abbild hat, `to-herd-cats-ai-convert`
([WIKI.md](WIKI.md#pdf--und-office-dateien-die-rolle-convert)), und die Suche nach
Bedeutung, deren Modell Sie in der Verwaltung installieren
([KI.md](KI.md#der-semantische-index)).

## Auf dem eigenen Rechner ausprobieren

Um die App auf einem Laptop oder Arbeitsplatzrechner auszuprobieren, ohne Domain und
HTTPS, nehmen Sie die Compose-Referenz: Sie baut das Abbild aus dem Checkout und enthält
darum alles, was auf `main` liegt. Sie brauchen Docker mit Compose v2 (Docker Desktop
unter Windows und macOS, Docker Engine unter Linux), git, 4 GB freien Arbeitsspeicher
(2 GB reichen) und etwa 10 GB Platz für das Abbild und seinen Bau.

1. **Die Dateien holen und die beiden Einstellungsdateien ausfüllen.**

   ```bash
   git clone https://github.com/janschachtschabel/to-herd-cats-ai-harness.git
   cd to-herd-cats-ai-harness/deploy/compose
   cp .env.example .env
   cp ai.env.example ai.env
   ```

   Ersetzen Sie in `.env` jedes `replace-with-random-hex` durch einen Zufallswert
   (`openssl rand -hex 24`; `HERD_INTERNAL_TOKEN` mindestens 32 Zeichen, `openssl rand
   -hex 32`), und tragen Sie in `HERD_BOOTSTRAP_ADMIN_EMAIL` Ihre Adresse und in
   `HERD_BOOTSTRAP_ADMIN_PASSWORD` ein Kennwort mit mindestens 10 Zeichen ein: Das ist
   die erste Eigentümerin. Setzen Sie in `ai.env` `HERD_SECRET_KEY` (`openssl rand -hex
   32`); ohne ihn läuft die App, kann aber keinen Schlüssel eines KI-Anbieters speichern
   und keine Google-App einrichten. Heben Sie beide Dateien auf: Ohne den Schlüssel ist
   nicht mehr lesbar, was damit gespeichert wurde.

2. **Bauen und starten.** `docker compose up -d --build --wait`. Der erste Bau dauert
   einige Minuten; `--wait` kehrt zurück, sobald die App antwortet.

3. **Anmelden.** Öffnen Sie <http://127.0.0.1:8080> und melden Sie sich mit Adresse und
   Kennwort aus der `.env` an. Der Einrichtungsassistent öffnet sich hier nicht, denn die
   Eigentümerin gibt es schon. Danach im Menü oben rechts **Profil und Einstellungen**:
   Sprache, Zeitzone und, wenn Sie mögen, ein zweiter Faktor.

4. **Die Demo-Daten laden** unter **Verwaltung → Sicherung → Demo-Daten**: eine kleine
   Firma mit sechs Personen und zwei Teams, mit Seiten, Tickets, Gesprächen und Kalendern
   ([SICHERUNG.md](SICHERUNG.md#demo-daten)).

5. **Ein Sprachmodell verbinden** unter **Verwaltung → KI-Einstellungen**: einen Schlüssel von OpenAI
   oder ein Modell auf demselben Rechner mit Ollama oder LM Studio, aus dem Container
   erreicht als `http://host.docker.internal:11434/v1`
   ([KI.md](KI.md#ein-sprachmodell-anbinden)).

Anhalten: `docker compose down` (die Daten bleiben in den Volumes); wieder starten:
`docker compose up -d --wait`; alles wegwerfen: `docker compose down -v`. Text aus PDF-
und Office-Dateien braucht `compose.convert.yml` ([Die Compose-Referenz](#die-compose-referenz));
die Suche nach Bedeutung schalten Sie in der App ein, unter Verwaltung → KI-Einstellungen → Semantischer
Index. Dieser Versuch bedient einfaches HTTP nur
auf `127.0.0.1`; damit andere ihn nutzen, nehmen Sie einen der Wege oben.

## Voraussetzungen

- **Server:** Linux auf 64-Bit-x86. Das Abbild gibt es nur für `linux/amd64`.
- **Arbeitsspeicher:** mindestens 2 GB RAM, besser 4 GB (App mit Worker und
  Live-Bearbeitung plus PostgreSQL). Bei 2 GB setzen Sie in der `.env`
  `HERD_COLLAB_MEMORY_BUDGET_MB=200`. Messwerte stehen im
  [Steckbrief](../STECKBRIEF.md).
- **Festplatte:** Das Abbild ist entpackt rund 540 MB groß (komprimiert rund 126 MB).
  Dazu kommen die Datenbank, die Anhänge (je bis 25 MiB) und die Sicherungen, die auf
  demselben Server liegen (ab Werk die neueste der letzten 7 Tage, 4 Wochen und 6
  Monate).
- **Ein Name für die App:** eine Domain oder Subdomain wie `wiki.meine-firma.de`, deren
  DNS Sie ändern können. Legen Sie für diesen Namen einen DNS-**A-Eintrag** an, der auf
  die IPv4-Adresse des Servers zeigt, und einen AAAA-Eintrag, wenn der Server IPv6 hat.
  Ein Hostname, den Ihr Anbieter dem Server gegeben hat, geht stattdessen, wenn er
  schon DNS hat. Eine IP-Adresse allein geht nicht: Dafür gibt es kein Zertifikat.
- **Docker mit Compose v2** (`docker compose`, nicht `docker-compose`). Viele
  Hosting-Anbieter bieten eine Server-Vorlage mit Docker, die beides mitbringt.
- **Ports:**

  | Weg | Ports auf dem Server |
  |---|---|
  | Ein Traefik auf dem Server | Traefik hält 80 und 443; der Stack veröffentlicht keinen Port |
  | Profil `caddy` | `HTTP_PORT` und `HTTPS_PORT` (Standard 80 und 443), von außen erreichbar |
  | Profil `port` | `APP_BIND:APP_PORT` (Standard `127.0.0.1:8080`), dazu 80 und 443 für Ihren Proxy |

- **Verbindungen nach außen:** Der Server muss die Registry `ghcr.io` erreichen, um das
  Abbild zu holen, und Let's Encrypt, um ein Zertifikat zu holen.
- **PostgreSQL mit pgvector:** Jeder mitgelieferte Stack bringt ein pgvector-Abbild
  (`pgvector/pgvector:pg17`) mit und legt die Erweiterung `vector` selbst an. Bei einer
  eigenen Datenbank (Helm mit `postgresql.enabled=false`) braucht der Server pgvector,
  und ein Superuser muss die Erweiterung einmal in der Datenbank der App anlegen
  (Anweisungen in [KI.md](KI.md#der-semantische-index)); ohne sie bricht die Migration
  mit `migrate.vector_missing` ab.
- **Eine E-Mail-Adresse und ein Passwort** für die erste Person, die Inhaberin. Sie
  tippen beides bei der Einrichtung im Browser ein; in eine Datei gehört es nicht.

## Mit einer Docker-Verwaltung, Schritt für Schritt

Viele Hosting-Anbieter bieten im Kundenbereich eine Docker-Verwaltung, die eine
Compose-Datei von einer Git-Adresse bereitstellt, mit einem Traefik davor. Dann brauchen
Sie keine Kommandozeile, keinen eigenen Proxy und keine Zertifikate von Hand: HTTPS
übernimmt dieser Traefik.

1. In der Docker-Verwaltung ein Projekt von einer Git-Adresse anlegen (oft „Compose
   from URL“ genannt). URL: `https://github.com/janschachtschabel/to-herd-cats-ai-harness`.
   Den vorgeschlagenen Namen übernehmen; er wird zum Projektnamen (unten `<projekt>`).
   Bereitstellen. Der erste Start braucht keine Werte. `db`, `app` und `backup`
   laufen; `init` und `db-owner` stehen auf „beendet“ mit Code 0, das ist richtig so.
2. Die `.env` des Projekts bearbeiten (hat die Verwaltung sie nicht aus `.env.example`
   angelegt, mit diesem Inhalt anlegen) und den Namen der App eintragen:

   ```
   DOMAIN=wiki.meine-firma.de
   ```

   Nur den Hostnamen, klein geschrieben, ohne `https://`, ohne Schrägstrich, ohne Port.
   `ADMIN_EMAIL` und `ADMIN_PASSWORD` bleiben leer.
3. **Erneut bereitstellen.** `init` prüft die Werte zuerst. Ist einer falsch, schlägt
   die Bereitstellung fehl, und das Protokoll von `init` nennt ihn
   ([Fehlersuche](#fehlersuche)).
4. Beim Domain-Anbieter den **A-Eintrag** für den Namen aus `DOMAIN` anlegen, der auf
   die IPv4-Adresse des Servers zeigt (nennt Ihr Anbieter). Mit einem Hostnamen, der
   schon DNS hat, entfällt dieser Schritt. Sobald der Eintrag wirkt (Minuten bis wenige Stunden), holt
   Traefik das Zertifikat von selbst.
5. `https://wiki.meine-firma.de` öffnen und die Installation im Browser einrichten,
   mit dem Einrichtungscode aus dem Protokoll des Containers `app`
   ([Erste Anmeldung](#erste-anmeldung)).

Alle Felder der `.env`, Sicherungen, Wiederherstellen, Demo-Daten, Grenzen und
Diagnose im Einzelnen: [DOCKER-SERVER.md](DOCKER-SERVER.md).

<a id="docker-compose-auf-einem-eigenen-server"></a>

## Eigener Server mit Docker

Die `docker-compose.yml` aus dem Hauptordner läuft auf jedem Linux-Server mit Docker.
Sie startet diese Dienste:

| Dienst | Aufgabe |
|---|---|
| `init` | einmal je Start: erzeugt die Geheimnisse (nur beim ersten Mal), prüft `DOMAIN` und die Einmal-Werte; endet mit Code 0 |
| `db-owner` | einmal je Start, nach `init` und `db`: legt die Datenbankrolle der App `herd_owner` an (Besitzerin der Datenbank, kein Superuser); endet mit Code 0 |
| `db` | PostgreSQL 17, nur im internen Netz des Projekts |
| `app` | die ganze App in einem Container: beim Start die Migrationen, dann API und Oberfläche, der Worker und die Live-Bearbeitung |
| `backup` | Sicherungen nach `HERD_BACKUP_SCHEDULE` in das Volume `backups` |
| `caddy`, `port` | nur, wenn `COMPOSE_PROFILES` sie nennt (Schritt 3) |

### 1. Die Dateien holen

Wählen Sie ein Verzeichnis; sein Name wird der Projektname (hier `herd`), und die
Volumes heißen danach, etwa `herd_backups`. Entweder laden Sie die beiden Dateien:

```bash
mkdir herd && cd herd
curl -fsSLo docker-compose.yml https://raw.githubusercontent.com/janschachtschabel/to-herd-cats-ai-harness/main/docker-compose.yml
curl -fsSLo .env https://raw.githubusercontent.com/janschachtschabel/to-herd-cats-ai-harness/main/.env.example
```

oder Sie klonen das Repository und arbeiten in seinem Hauptordner:

```bash
git clone https://github.com/janschachtschabel/to-herd-cats-ai-harness.git
cd to-herd-cats-ai-harness
cp .env.example .env
```

Jedes Feld der `.env` darf leer bleiben; leer gilt der dort genannte Standard. Werte
stehen ohne Anführungszeichen. Das Datenbankpasswort, `HERD_SECRET_KEY` und das
interne Token gehören nie in die `.env`: `init` erzeugt sie beim ersten Start in die
Volumes `secrets` und `db-secret`.

### 2. `DOMAIN` eintragen

In der `.env` den Namen der App eintragen:

```
DOMAIN=wiki.meine-firma.de
```

Nur den Hostnamen, klein geschrieben: kein `https://`, kein Schrägstrich am Ende, kein
Port, keine IP-Adresse, kein Name ohne Punkt. Ein Name mit Umlauten steht in der
`xn--`-Form; `init` nennt sie Ihnen. Die App kennt sich als `https://DOMAIN`
(Anmeldung, Live-Bearbeitung, Rücksprünge); jeder Weg unten muss also genau diese
Adresse über HTTPS bedienen.

### 3. Wählen, wie HTTPS zur App kommt

#### a) Ein vorhandener Traefik

`COMPOSE_PROFILES` bleibt leer. Der Container `app` trägt Traefik-Labels (Router und
Dienst `herd-app`, Regel `Host(DOMAIN)`), die ein Traefik mit Docker-Provider liest.
Der Stack veröffentlicht keinen Port. Drei Felder passen die Labels an Ihren Traefik an:

| Feld | Bedeutung | Leer |
|---|---|---|
| `TRAEFIK_NETWORK` | das Docker-Netz, über das Traefik die App erreicht; wird angelegt, wenn es fehlt, und geteilt, wenn es da ist | `herd-web` |
| `TRAEFIK_ENTRYPOINT` | der Name des HTTPS-Entrypoints von Traefik | `websecure` |
| `TRAEFIK_CERTRESOLVER` | der Name des Zertifikat-Resolvers von Traefik | `letsencrypt` |

Die Namen stehen in der Konfiguration Ihres Traefik. Ihr Traefik muss das Netz
`TRAEFIK_NETWORK` erreichen (oder im Netz des Hosts laufen, wie der Traefik der meisten Hosting-Anbieter).

#### b) Caddy mit eigenem Zertifikat (Profil `caddy`)

Für einen Server ganz ohne Proxy. In der `.env`:

```
COMPOSE_PROFILES=caddy
```

Ein Caddy des Stacks holt dann selbst ein Let's-Encrypt-Zertifikat für `DOMAIN` und
bedient `https://DOMAIN`; HTTP leitet auf HTTPS um. Let's Encrypt braucht:

- den DNS-Eintrag von `DOMAIN` auf diesem Server und
- die Ports 80 und 443 aus dem Internet erreichbar (in der Firewall öffnen).

`HTTP_PORT` und `HTTPS_PORT` (Standard 80 und 443) sind die Ports auf dem Server.
Ändern Sie sie nur, wenn ein Router die Ports 80 und 443 von außen auf andere Ports
dieses Servers weiterleitet; dann tragen Sie deren Nummern ein. Die Zertifikate bleiben
im Volume `caddy-data`. Nehmen Sie nie `caddy`, solange ein anderer Proxy auf demselben
Server 80 und 443 hält: Der Start scheitert dann am belegten Port.

#### c) Ihr eigener Reverse-Proxy (Profil `port`)

Für einen Server, auf dem nginx, Apache oder ein Tunnel schon HTTPS bedient. In der
`.env`:

```
COMPOSE_PROFILES=port
```

Die App antwortet dann als einfaches HTTP auf `APP_BIND:APP_PORT`, Standard
`127.0.0.1:8080` (nur dieser Server erreicht sie). `APP_BIND=0.0.0.0` macht sie ohne
HTTPS im ganzen Netz erreichbar; das sollten Sie vermeiden. Die Anmeldung braucht HTTPS
(sichere Cookies), außer im Browser auf demselben Rechner unter `http://localhost`.
Ihr Proxy muss also `https://DOMAIN` mit einem Zertifikat für diesen Namen bedienen.

Ihr Proxy muss:

- WebSocket-Upgrades durchreichen (Header `Upgrade` und `Connection`, HTTP/1.1 zur
  App); die Live-Bearbeitung ist ein WebSocket auf `/collab/`;
- `/api/stream` (Live-Zustellung als Server-Sent Events) ungepuffert weitergeben, mit
  einer Lesezeit von mindestens einer Stunde;
- Anfragen bis 100 MiB durchlassen (Anhänge bis 25 MiB, Importe bis 100 MiB);
- den Header `Host` sowie `X-Forwarded-For` und `X-Forwarded-Proto` mitschicken.

Der kleine Proxy des Profils behält dein `X-Forwarded-For` und hängt die Adresse an,
von der die Anfrage kam; so begrenzt die App Anmeldeversuche je Besucherin und nicht
für alle zugleich. Solchen Angaben glaubt sie nur von den Adressen in
`HERD_FORWARDED_ALLOW_IPS` (vorgegeben die privaten Netze, darunter das von Docker).

Ein knappes Beispiel für nginx (das `map` gehört in den `http`-Kontext, etwa in eine
Datei unter `/etc/nginx/conf.d/`):

```nginx
map $http_upgrade $connection_upgrade {
    default upgrade;
    ''      close;
}

server {
    listen 443 ssl;
    http2 on;
    server_name wiki.meine-firma.de;

    ssl_certificate     /pfad/zu/fullchain.pem;
    ssl_certificate_key /pfad/zu/privkey.pem;

    client_max_body_size 100m;

    # Live-Zustellung: ungepuffert, lange Lesezeit
    location /api/stream {
        proxy_pass http://127.0.0.1:8080;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_buffering off;
        gzip off;
        proxy_read_timeout 1h;
    }

    # Alles andere, auch der WebSocket der Live-Bearbeitung unter /collab/
    location / {
        proxy_pass http://127.0.0.1:8080;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection $connection_upgrade;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 120s;
    }
}
```

`http2 on` (nginx ab 1.25.1) ist wichtig: Über HTTP/1.1 öffnet ein Browser nur sechs
Verbindungen je Host, und jeder Tab hält eine davon für die Live-Zustellung. Header und
Zeitgrenzen stammen aus
[WIKI.md](WIKI.md#betrieb-hinter-einem-reverse-proxy) und
[NACHRICHTEN.md](NACHRICHTEN.md#betrieb-hinter-einem-reverse-proxy); mehr zu Proxys in
den [Betriebshinweisen](BETRIEB.md#betriebshinweise).

### 4. Starten

```bash
docker compose up -d
```

Der erste Start lädt das Abbild und dauert einige Minuten. `COMPOSE_PROFILES` liest
Compose selbst aus der `.env`.

### 5. Prüfen

```bash
docker compose ps -a        # init und db-owner: exited (0); db, app, backup: running
docker compose logs init    # was init geprüft und übersprungen hat
docker compose logs app     # Start, Migrationen, der Einrichtungscode
```

Mit dem Profil `caddy` läuft auch `caddy`, mit `port` auch `port`. Dann
`https://DOMAIN` öffnen.

## Erste Anmeldung

Solange es in der Installation noch niemanden gibt, zeigt `https://DOMAIN` statt der
Anmeldung die **Einrichtung** (`/setup`), in Deutsch oder Englisch. Zur ersten Person,
der Inhaberin mit allen Rechten, führen zwei Wege.

**Die Einrichtung im Browser (empfohlen).** `ADMIN_EMAIL` und `ADMIN_PASSWORD` bleiben
leer.

1. Den Einrichtungscode im Protokoll des Containers `app` lesen: in einer
   Docker-Verwaltung beim Projekt → Container `app` → Protokolle; auf der Kommandozeile mit

   ```bash
   docker compose logs app | grep "setup code"
   ```

   Die beiden Zeilen lauten:

   ```
   setup: Einrichtung offen / setup is open: https://wiki.meine-firma.de/setup
   setup: Einrichtungscode / setup code: XXXXX-XXXXX-XXXXX-XXXXX
   ```

   Groß- und Kleinschreibung, Leerzeichen und Striche zählen beim Eintippen nicht. Jeder
   Neustart vor der Einrichtung zeigt denselben Code.
2. **Sprache und Code:** Sprache wählen, den **Einrichtungscode** eingeben, **Weiter**.
3. **Organisation und Konto:** Name der Organisation, Ihr Name, Ihre E-Mail-Adresse,
   Ihr Passwort (mindestens 10 Zeichen, nicht auf der Liste geleakter Passwörter, ohne
   Ihren Namen, Ihre Adresse oder die Organisation) und Ihre Zeitzone.
4. **Zusammenfassung:** prüfen und **Einrichten** klicken. Die App legt die
   Organisation, Sie als Inhaberin, Ihren persönlichen Bereich und den Bereich
   „Allgemein“ an und meldet Sie an.

Danach ist die Einrichtung **für immer geschlossen**: `/setup` führt zur Anmeldung, der
Code gilt nicht mehr und steht in keinem späteren Protokoll. Falsche Codes zählen je
Absender-Adresse, höchstens 30 je Minute. Wer den Code hat, kann die Installation
einrichten; schließen Sie die Einrichtung deshalb bald nach dem ersten Start ab.

**Stattdessen aus der `.env`.** Beide Felder ausfüllen, das Passwort in einfachen
Anführungszeichen:

```
ADMIN_EMAIL=chefin@meine-firma.de
ADMIN_PASSWORD='ein langes eigenes Passwort'
```

Ohne Anführungszeichen schneidet Compose das Passwort still ab: Ab ` #` gilt der Rest
als Kommentar, und ein `$` wird als Variable gelesen. Ein `'` darf im Passwort nicht
vorkommen; es braucht 10 bis 200 Zeichen, steht nicht auf der Liste geleakter
Passwörter und enthält keine Wörter aus der E-Mail-Adresse. Erneut bereitstellen
(eigener Server: `docker compose up -d`) und anmelden. Die Person entsteht nur, solange
es noch niemanden gibt. Danach das Passwort in der App ändern (Menü oben rechts →
**Profil und Einstellungen**), in der `.env` `ADMIN_PASSWORD=` wieder leeren und noch
einmal bereitstellen.

**Danach: Erste Schritte.** Nach der Einrichtung landen Sie auf **Erste Schritte**:
Personen einladen, Anmeldung über einen Anbieter, zweiter Faktor, KI-Verbindung,
Sicherung, Demo-Daten, jeweils mit einem Knopf zur Seite, die es erledigt. Jede Karte
können Sie überspringen und später unter **Verwaltung** → **Erste Schritte** wieder
öffnen. Weitere Personen legen Sie unter **Verwaltung** → **Personen** → **Person
anlegen** an. Mehr zur ersten Person und zur Anmeldung:
[ANMELDUNG.md](ANMELDUNG.md#die-erste-person).

## Updates

**Was `latest` heißt.** Mit leerem `HERD_IMAGE_TAG` läuft das Abbild `latest`, die
neueste Freigabe. Jeder Dienst holt das Abbild bei jeder Bereitstellung neu
(`pull_policy: always`); eine neue Bereitstellung bringt also die neueste Freigabe. Die
App migriert die Datenbank beim Start selbst.

**So aktualisieren Sie:**

1. Vorher sichern:

   ```bash
   docker compose exec backup python -m app.ops backup run
   ```

2. Aktualisieren:
   - **Docker-Verwaltung:** das Projekt neu bereitstellen.
   - **Eigener Server:** im Verzeichnis des Projekts

     ```bash
     docker compose pull && docker compose up -d
     ```

   Ist die Registry (GHCR) nicht erreichbar, schlägt die Bereitstellung fehl, und die
   laufende App bleibt, wie sie ist. Später erneut versuchen.

**Eine Version festhalten.** In der `.env` eintragen und neu bereitstellen:

```
HERD_IMAGE_TAG=1.4
```

`1.4` folgt jeder `1.4.x`, `1.4.0` bleibt genau dort. Für eine neuere Version den Wert
ändern und neu bereitstellen.

**Zurück.** Migrationen sind von einer Freigabe zur nächsten nur erweiternd; ein
Prozess der vorigen Version läuft also mit dem neuen Schema weiter, während ein Update
ausgerollt wird. Auf Dauer zurück zu einer älteren Version geht nur mit der Sicherung
aus Schritt 1, eingespielt in eine leere Datenbank
([SICHERUNG.md](SICHERUNG.md#wiederherstellen-in-eine-leere-installation)). Das Archiv
einer neueren Version lässt sich nicht in eine ältere einspielen. Die Schritte
in ihrer Reihenfolge: [BETRIEB.md](BETRIEB.md#zurück-auf-die-vorige-version).

Gibt es noch niemanden, öffnet sich die Einrichtung nach einem Update wie zuvor; gibt
es eine Person, bleibt sie zu.

## Sicherung und Wiederherstellung

Der Dienst `backup` sichert Datenbank und Anhänge zusammen, täglich um 02:30 UTC
(`HERD_BACKUP_SCHEDULE`), als geprüftes Archiv in das Volume `<projekt>_backups`, auf
dem Server unter `/var/lib/docker/volumes/<projekt>_backups/_data/`. Jede Sicherung
besteht aus **zwei Dateien**: dem Archiv `herd-<zeit>-<version>.tar` und seiner
Beschreibung `herd-<zeit>-<version>.manifest.json`. Es bleibt die neueste der letzten 7
Tage, 4 Wochen und 6 Monate (`HERD_BACKUP_KEEP_*`).

In der App: **Verwaltung** → **Sicherung** (nur Inhaber) zeigt die Sicherungen, sichert
auf Knopfdruck (**Jetzt sichern**), lädt Archive herunter und hoch, prüft und spielt
sie ein ([SICHERUNG.md](SICHERUNG.md#in-der-verwaltung)). In der Kommandozeile:

```bash
docker compose exec backup python -m app.ops backup run    # jetzt sichern
docker compose exec backup python -m app.ops backup list   # die letzten Sicherungen
```

In `backup list` muss bei der neuesten Zeile in der Spalte `state` `ok` stehen, und ihr
Datum (`started`, UTC) darf nicht älter als einen Tag sein. Einen eigenen Alarm bringt
dieser Stack nicht mit; schauen Sie also ab und zu nach.

Zweierlei einmal erledigen:

- **Die Archive vom Server kopieren**, regelmäßig und immer beide Dateien jeder
  Sicherung. Geht der Server verloren, sind die Archive darauf mit weg.
- **Den Schlüssel `HERD_SECRET_KEY` aufbewahren**, getrennt von den Archiven, etwa im
  Passwort-Manager. Ohne ihn sind nach einer Wiederherstellung auf einem neuen Server
  gespeicherte KI-Schlüssel und Client-Secrets unlesbar. Anzeigen mit

  ```bash
  docker compose exec app cat /secrets/secret_key
  ```

Die Archive sind nicht verschlüsselt und enthalten alle Inhalte; behandeln Sie Kopien
entsprechend. Wie Sie in die laufende Installation oder auf einen neuen Server
einspielen, Schritt für Schritt: [DOCKER-SERVER.md](DOCKER-SERVER.md#wiederherstellen) (gilt
auch für den eigenen Server) und [SICHERUNG.md](SICHERUNG.md).

## Compose-Referenz und Helm

### Die Compose-Referenz

`deploy/compose/` baut das Abbild aus dem Checkout und ist die Referenz für den Betrieb:
Kopien der Sicherungen außer Haus mit restic, Anhänge in S3 (`compose.s3.yml`), mehrere
API-Knoten (`compose.nodes.yml`), getrennte Datenbankrollen (`compose.roles.yml`) und Text
aus PDF- und Office-Anhängen, auch gescannten (`compose.convert.yml`; etwa 5 GiB Speicher
mehr, [WIKI.md](WIKI.md#pdf--und-office-dateien-die-rolle-convert)). Die Suche nach
Bedeutung installieren Sie in der App (Verwaltung → KI-Einstellungen → Semantischer Index; etwa 1 GB
freier Speicher, 330 MB Platte). Mit `compose.nodes.yml` oder ohne Weg von der App zu
huggingface.co holen Sie das Modell stattdessen mit einem Kommando: `docker compose
--profile embedding run --rm fetch-embedding-model`, dann `HERD_MODEL_DIR=/models` in die
`.env` und `docker compose up -d --wait` ([KI.md](KI.md#der-semantische-index)).

```bash
git clone https://github.com/janschachtschabel/to-herd-cats-ai-harness.git
cd to-herd-cats-ai-harness/deploy/compose
cp .env.example .env          # jeden Wert ersetzen, z. B. mit `openssl rand -hex 24`
docker compose up -d --build --wait
```

Dann <http://127.0.0.1:8080> öffnen und mit `HERD_BOOTSTRAP_ADMIN_EMAIL` und
`HERD_BOOTSTRAP_ADMIN_PASSWORD` aus der `.env` anmelden. Diese Variante verlangt das
Passwort, die Einrichtung im Browser öffnet sich hier also nie. Sie bedient zum
Ausprobieren einfaches HTTP; hinter einem TLS-Proxy setzen Sie `HERD_PUBLIC_URL`,
`HERD_FORWARDED_ALLOW_IPS` und `HERD_COOKIE_SECURE=true`. Ein Update baut die Quellen
der Freigabe (`git checkout vX.Y.Z`, dann `docker compose up -d --build --wait`); ein
`docker compose pull` allein bringt nichts Neues. Alles Weitere:
[deploy/compose/README.md](../../deploy/compose/README.md) (Englisch).

### Helm (Kubernetes)

Das Chart unter `deploy/helm/to-herd-cats-ai` installiert API, Worker, den Prozess der
Live-Bearbeitung, einen Job für die Migrationen und, wenn gewünscht, einen CronJob für
Sicherungen:

![Cluster: Ingress und Service vor den API-Pods mit HPA und PDB, Collab, Worker, Migrations-Job, Sicherungs-CronJob, PostgreSQL, Secrets, NetworkPolicies und ServiceMonitor](../architecture/cluster.svg)

```bash
helm install herd deploy/helm/to-herd-cats-ai \
  --set postgresql.enabled=false \
  --set database.url=postgresql+asyncpg://herd@db.example:5432/herd \
  --set database.existingSecret=herd-db \
  --set secrets.existingSecret=herd-env
```

Die erste Person entsteht aus `HERD_BOOTSTRAP_ADMIN_*` im Secret oder, ohne sie, über
die Einrichtung im Browser; die braucht `HERD_SECRET_KEY` (`ai.existingSecret`). Den
Einrichtungscode schreibt jeder API-Pod in sein Protokoll (`kubectl logs`, Zeile
`setup code`). Das Volume für Anhänge braucht `ReadWriteMany`, sobald mehr als ein
API-Pod läuft. Das Modell des semantischen Index kommt aus einem eigenen Claim
(`embedding.existingClaim`, [KI.md](KI.md#der-semantische-index)). `convert.docling.enabled=true` fügt den Pod hinzu,
der aus PDF- und Office-Anhängen Text macht. Alles Weitere: [Chart-README](../../deploy/helm/to-herd-cats-ai/README.de.md).

## Fehlersuche

Sie arbeiten auf dem Server im Verzeichnis des Projekts (eine Docker-Verwaltung bietet
dafür oft eine Webkonsole). Diese Befehle zeigen die meisten
Probleme:

```bash
docker compose ps -a              # init: exited (0), die anderen: running
docker compose logs init          # was init geprüft hat
docker compose logs --tail 50 app # Start, Migrationen, Fehler der App
```

| Problem | Ursache und Abhilfe |
|---|---|
| Die Bereitstellung scheitert sofort, `init` endet mit Code 2 | Ein Wert in der `.env` ist falsch; `docker compose logs init` nennt ihn. Docker hat `app`, `db` und `backup` dann schon angehalten; sie bleiben gestoppt, bis der Wert korrigiert und erneut bereitgestellt ist. Daten gehen nicht verloren. |
| `DOMAIN must be a bare host name …` | In `DOMAIN` steht eine Adresse (`https://…`, ein `/` am Ende, ein Port, ein Leerzeichen). Nur den Hostnamen eintragen. |
| `DOMAIN must be written in lower case …` | Den Namen klein schreiben, wie die Meldung es vorschlägt; sonst verbindet die Live-Bearbeitung nie. |
| `DOMAIN must be a full name with a dot …` oder `… not an IP address …` | Den vollen Namen eintragen, etwa `wiki.meine-firma.de`. |
| „404 page not found“ mit dem Zertifikat „TRAEFIK DEFAULT CERT“ | DNS zeigt noch nicht auf den Server, `DOMAIN` passt nicht zur aufgerufenen Adresse, oder Entrypoint oder Resolver von Traefik heißen anders (`TRAEFIK_ENTRYPOINT` bzw. `TRAEFIK_CERTRESOLVER` setzen). Das Protokoll von Traefik nennt den Grund: `docker logs $(docker ps -q --filter name=traefik) --tail 40`. |
| Kein Zertifikat mit dem Profil `caddy` | Der DNS-Eintrag von `DOMAIN` muss auf diesen Server zeigen, und die Ports 80 und 443 müssen von außen erreichbar sein (Firewall, Router). `docker compose logs caddy` nennt den Grund. |
| `caddy` oder `port` startet nicht, weil ein Port schon belegt ist | Ein anderes Programm hält den Port. Mit `caddy`: Ein anderer Proxy hält 80 oder 443; dahinter das Profil `port` nehmen, oder Traefik. Mit `port`: einen anderen `APP_PORT` wählen. `ss -tlnp` zeigt, wer welchen Port hält. |
| Die Einrichtung fragt nach einem Code, den Sie nicht finden | Der Code steht nur im Protokoll von `app`, solange es niemanden gibt: `docker compose logs app \| grep "setup code"`. Kein Code im Protokoll heißt: Die Einrichtung ist zu, und das ist richtig, sobald es eine Person gibt. `setup.unavailable` mit `secret_key_missing` heißt: `init` konnte den Schlüssel nicht erzeugen. |
| Anmeldung scheitert gleich nach der Installation mit `ADMIN_PASSWORD` | Das Passwort wurde vermutlich abgeschnitten, weil es ohne einfache Anführungszeichen stand. Ein neues `ADMIN_PASSWORD` hilft nicht mehr, sobald die Person existiert. Solange die Installation keine Daten hat: mit `docker compose down -v` (löscht **alle** Daten des Projekts) und `docker compose up -d` neu anfangen. |
| Die Live-Bearbeitung verbindet nicht | `DOMAIN` muss genau der Name sein, unter dem die App geöffnet wird, klein geschrieben. Hinter dem eigenen Proxy: Das WebSocket-Upgrade auf `/collab/` kommt nicht durch. |
| Eine Docker-Verwaltung meldet eine gescheiterte Bereitstellung ohne klaren Grund (etwa „Docker project not found“) | Das Build-Protokoll der Verwaltung, wenn sie eines führt, nennt die eigentliche Ursache. `docker compose config -q && echo CONFIG-OK` im Verzeichnis des Projekts prüft die Datei. |

Weitere Meldungen von `init` und ihre Abhilfe: [DOCKER-SERVER.md](DOCKER-SERVER.md#diagnose).

## Wie es weitergeht

- Die App benutzen, Bereich für Bereich: [BENUTZUNG.md](BENUTZUNG.md)
- Jede Einstellung mit ihrem Standard: [KONFIGURATION.md](KONFIGURATION.md)
- Betrieb, Proxys, Freigaben und Updates: [BETRIEB.md](BETRIEB.md)
- Sicherung und Wiederherstellung im Einzelnen: [SICHERUNG.md](SICHERUNG.md)
- Anmeldung, zweiter Faktor und OIDC-Anbieter: [ANMELDUNG.md](ANMELDUNG.md)
- Sicherheitsprüfung und was der Betrieb beitragen muss: [SICHERHEIT.md](SICHERHEIT.md)
