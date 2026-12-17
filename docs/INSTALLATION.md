# Installation: welcher Weg passt?

Die App lässt sich auf drei Wegen installieren. Alle drei nutzen dasselbe Abbild und
dieselbe Datenbank (PostgreSQL); sie unterscheiden sich darin, wie viel Sie selbst
einrichten und wie weit die Installation wachsen kann.

| Weg | Für wen | Was Sie brauchen | Anleitung |
|---|---|---|---|
| **Hostinger-VPS** (der einfachste) | ein Team ohne eigene IT-Abteilung, das die App schnell nutzen will | einen Hostinger-VPS mit Docker Manager und eine eigene Domain; keine Kommandozeile | [HOSTINGER.md](HOSTINGER.md) |
| **Docker Compose** | wer einen eigenen Server mit Docker betreibt und Kommandozeile und Reverse Proxy kennt | einen Linux-Server mit Docker und Compose v2, einen Reverse Proxy mit TLS | [unten](#docker-compose-auf-einem-eigenen-server) und die [Compose-Referenz](../deploy/compose/README.md) |
| **Helm (Kubernetes)** | Organisationen mit einem Kubernetes-Cluster, die mehrere Knoten, Autoskalierung und Ausfallsicherheit wollen | einen Cluster, eine externe PostgreSQL-Datenbank, einen Ingress mit TLS | [Chart-README](../deploy/helm/to-herd-cats-ai/README.md) |

So sieht der einfachste Weg aus, eine Hostinger-Installation:

![Hostinger: Traefik vor dem Dienst app, dahinter die Datenbank db; init erzeugt die Geheimnisse, db-owner übergibt die Datenbank, backup sichert nach Zeitplan in das Volume backups](architektur/hostinger.svg)

Und so das Helm-Chart in einem Cluster:

![Cluster: Ingress und Service vor den API-Pods mit HPA und PDB, Collab, Worker, Migrations-Job, Sicherungs-CronJob, PostgreSQL, Secrets, NetworkPolicies und ServiceMonitor](architektur/cluster.svg)

## Wie Sie wählen

- **Sie wollen einfach anfangen?** Nehmen Sie Hostinger. Domain, E-Mail-Adresse und
  Kennwort eintragen, den Rest erledigt die Installation selbst: Geheimnisse, HTTPS,
  tägliche Sicherungen.
- **Sie haben schon einen Server mit Docker?** Nehmen Sie Docker Compose. Sie bekommen
  dieselben Teile wie bei Hostinger, setzen aber mehr selbst (Proxy, Geheimnisse) und
  können zusätzlich einen S3-Speicher, eine Kopie der Sicherungen außer Haus oder
  mehrere API-Knoten nutzen.
- **Sie betreiben Kubernetes?** Nehmen Sie das Helm-Chart. Es ist für viele Personen
  und für Betrieb rund um die Uhr gebaut, verlangt aber Erfahrung mit Clustern.

Später wechseln geht: Sichern Sie die alte Installation und spielen Sie das Archiv in
eine leere neue ein ([SICHERUNG.md](SICHERUNG.md#wiederherstellen-in-eine-leere-installation)).
Der Schlüssel `HERD_SECRET_KEY` muss dabei mit umziehen, sonst sind gespeicherte
Zugangsdaten nicht mehr lesbar.

## Was alle Wege gemeinsam haben

- **Eine erste Inhaberin** entsteht beim allerersten Start aus einer E-Mail-Adresse und
  einem Kennwort; danach legt sie alle weiteren Personen in der App an.
- **Ein geheimer Schlüssel** (`HERD_SECRET_KEY`) verschlüsselt gespeicherte
  Zugangsdaten. Bewahren Sie ihn getrennt von den Sicherungen auf.
- **Sicherungen** (Datenbank und Anhänge) laufen nach Zeitplan; einrichten,
  prüfen und zurückspielen beschreibt [SICHERUNG.md](SICHERUNG.md).
- **Einstellungen** sind Umgebungsvariablen mit `HERD_` am Anfang; alle mit Standardwert
  und Ort im jeweiligen Weg stehen in [KONFIGURATION.md](KONFIGURATION.md).

## Hostinger-VPS

Ohne Kommandozeile, ohne eigenen Proxy: Im Hostinger Docker Manager **Compose from URL**
mit `https://github.com/janschachtschabel/to-herd-cats-ai-harness` bereitstellen, dann
in der `.env` `DOMAIN`, `ADMIN_EMAIL` und `ADMIN_PASSWORD` eintragen und erneut
bereitstellen. Die [`docker-compose.yml`](../docker-compose.yml) im Hauptordner nimmt das
fertige Image von GHCR, erzeugt alle Geheimnisse beim ersten Start selbst und bekommt
HTTPS von Hostingers Traefik. Schritt für Schritt, die Felder der `.env`, DNS, Updates,
Sicherungen und Diagnose: [`docs/HOSTINGER.md`](HOSTINGER.md). Derselbe Stack läuft
auf jedem Server mit einem Traefik auf 80/443 (`docker compose up -d` im Hauptordner).

## Docker Compose auf einem eigenen Server

Voraussetzung: Docker mit Compose v2.

```bash
cd deploy/compose
cp .env.example .env          # jeden Wert ersetzen, z. B. mit `openssl rand -hex 24`
docker compose up -d --build --wait
```

Dann <http://127.0.0.1:8080> öffnen und mit `HERD_BOOTSTRAP_ADMIN_EMAIL` und
`HERD_BOOTSTRAP_ADMIN_PASSWORD` aus `.env` anmelden. Diese erste Person (Inhaberin)
entsteht nur beim allerersten Start. Ihr Passwort muss die Passwortregeln erfüllen
([`docs/ANMELDUNG.md`](ANMELDUNG.md): 10 bis 200 Zeichen, nicht auf der Liste
geleakter Passwörter, kein Wort aus Organisation oder Adresse); sonst bricht der Start
mit „bootstrap refused“ und Exit-Status 4 ab, und es wird nichts angelegt. Das Passwort
danach in der App ändern (Menü oben
rechts → „Profil und Einstellungen“; dort ändert jede Person ihr eigenes Passwort und
ihre Sprache).

`docker compose down` hält die Daten (Volumes `db-data` für die Datenbank, `app-data`
für die Anhänge unter `/data`), `down -v` löscht sie. Zwei Werte in `.env` betreffen
das Wiki:

- `HERD_INTERNAL_TOKEN` (Pflicht in Compose, mindestens 32 Zeichen, `openssl rand -hex
  32`): das gemeinsame Geheimnis von API und Collab-Prozess; es schaltet die
  Live-Bearbeitung ein (der Collab-Prozess läuft im selben Container).
- `HERD_PUBLIC_URL` (optional, z. B. `https://wiki.example`): die Adresse, unter der
  Browser die App öffnen. WebSocket-Verbindungen der Live-Bearbeitung werden nur von
  dieser Origin angenommen; leer muss die Origin zum angefragten Host passen. Hinter
  einem Reverse Proxy, der den Host umschreibt, also setzen.

In Compose läuft alles in einem App-Container (`HERD_ROLE=all`: API, Worker der
Outbox und der Läufe der Agenten, Collab-Prozess). KI-Schlüssel (`HERD_SECRET_KEY`,
Anbieterschlüssel `HERD_AI_<NAME>`, optional `HERD_AI_EGRESS_PROXY`) gehören in die
optionale Datei `deploy/compose/ai.env` (Vorlage `ai.env.example`); ohne sie startet
die App wie bisher, nur ohne verschlüsselte Schlüssel. Zum Ausprobieren mehrerer API-Knoten gibt es die Überlagerung
`compose.nodes.yml`: zwei API-Dienste (`api-a`, `api-b` auf `HERD_HOST_PORT` und
`HERD_HOST_PORT_B`, Standard 8081), ein eigener `worker`, zwei Collab-Dienste
(`collab-a`, `collab-b`) und ein einmaliger `migrate` statt `app`
(`docker compose -f compose.yml -f compose.nodes.yml up -d --wait`).

Sicherung, Wiederherstellung, Reverse-Proxy und alle Variablen:
[`deploy/compose/README.md`](../deploy/compose/README.md).

## Kubernetes mit Helm

Das Chart liegt unter `deploy/helm/to-herd-cats-ai`. Installation, die Werte für den
Betrieb hinter einem Ingress, Volumes, Worker, Autoskalierung und Alarme beschreibt die
[Chart-README](../deploy/helm/to-herd-cats-ai/README.md); jeder Wert ist in
[`values.yaml`](../deploy/helm/to-herd-cats-ai/values.yaml) erklärt.

## Nach der Installation

Melden Sie sich mit der ersten Inhaberin an und folgen Sie den
[ersten Schritten](../README.md#erste-schritte-nach-der-installation). Einen Rundgang
für alle, die die App benutzen, bietet [BENUTZUNG.md](BENUTZUNG.md). Was bei Updates zu
beachten ist, steht in [BETRIEB.md](BETRIEB.md#freigaben-und-updates).
