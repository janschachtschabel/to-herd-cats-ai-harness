# Helm-Chart für To Herd Cats

[English](README.md) · **Deutsch**

Dieses Chart installiert die App in einem Kubernetes-Cluster: API, Worker, den
Collab-Prozess für gemeinsames Bearbeiten, einen Job für die Migrationen und, wenn
gewünscht, einen CronJob für Sicherungen. Welcher Installationsweg wofür passt, steht in
[INSTALLATION.md](../../../docs/de/INSTALLATION.md). Jede Einstellung der App mit ihrem
Wert im Chart steht in [KONFIGURATION.md](../../../docs/de/KONFIGURATION.md) (Spalte
„Chart“), jeder Wert des Charts in [`values.yaml`](values.yaml).

## Installieren

```bash
helm install herd deploy/helm/to-herd-cats-ai \
  --set postgresql.enabled=false \
  --set database.url=postgresql+asyncpg://herd@db.example:5432/herd \
  --set database.existingSecret=herd-db \
  --set secrets.existingSecret=herd-env
```

Das Secret `herd-db` enthält das Datenbank-Passwort unter dem Schlüssel `password`,
`herd-env` die Variablen `HERD_BOOTSTRAP_ADMIN_EMAIL` und
`HERD_BOOTSTRAP_ADMIN_PASSWORD`. Ohne sie richtet man die frische Installation im Browser
unter `/setup` ein, sofern `HERD_SECRET_KEY` gesetzt ist (`ai.existingSecret`): den
Einrichtungscode schreibt jeder API-Pod beim Start in sein Protokoll (`kubectl logs`,
Zeile `setup code`), solange es niemanden gibt; `setup.enabled: false` nimmt diesen Weg
weg ([ANMELDUNG.md](../../../docs/de/ANMELDUNG.md)). Jeder Wert ist in [`values.yaml`](values.yaml) beschrieben;
`ci/production-values.yaml` ist ein vollständiges Beispiel (externe Datenbank, Ingress
mit TLS, NetworkPolicy, ServiceMonitor, PrometheusRule, Autoskalierung, Sicherung mit
Offsite, OIDC), `ci/full-values.yaml` schaltet alles zugleich ein. Vor dem Einsatz die
[Betriebshinweise](../../../docs/de/BETRIEB.md#betriebshinweise) lesen. Lokal ohne helm prüft
`cd backend && uv run python ../deploy/helm/scripts/check_values.py` jede Werte-Datei
gegen `values.schema.json` und jede `@param` gegen das Schema (auch als Test
`tests/test_chart_values.py`).

> **Wichtig – Volume für Anhänge:** Das Chart legt den PersistentVolumeClaim
> `<release>-data` (10Gi, `/data`) mit **`ReadWriteMany`** an, weil alle API-Replikas
> (Standard 2) dieselben Dateien lesen und schreiben. Gibt es im Cluster keine
> Speicherklasse mit ReadWriteMany (etwa NFS, CephFS, Azure Files, EFS), bleibt der
> Claim `Pending` und die API-Pods starten nicht. Dann
> `--set api.replicas=1 --set 'persistence.accessModes={ReadWriteOnce}'` setzen (mehr
> Replikas mit ReadWriteOnce lehnt das Chart ab) oder mit `persistence.existingClaim`
> einen eigenen Claim nutzen. Der Claim bleibt bei `helm uninstall` erhalten. Oder die
> Anhänge in einen S3-kompatiblen Speicher legen (`s3.enabled`, siehe
> [`docs/SICHERUNG.md`](../../../docs/de/SICHERUNG.md#anhänge-in-s3)); dann genügt
> `persistence.enabled=false`.

Das Chart legt außerdem an: den Collab-Prozess (`<release>-collab`, Live-Bearbeitung)
mit `collab.replicas` Pods (Standard 1, dann mit `strategy: Recreate`; ab 2 meldet sich
jeder Pod mit seiner Pod-IP, die API bindet jede Seite in PostgreSQL an genau einen
davon und leitet alle ihre Bearbeitenden dorthin, die Pods werden einzeln ersetzt, ein
beendeter speichert und gibt seine Seiten frei; siehe
[`docs/WIKI.md`](../../../docs/de/WIKI.md)), ein erzeugtes Secret `<release>-internal-token` mit dem Token, das API
und Collab-Prozess teilen (bleibt bei Upgrades und Deinstallation erhalten; mit `helm
template`/GitOps stattdessen `collab.internalToken.existingSecret` setzen), und einen
PersistentVolumeClaim `<release>-data` für die Anhänge unter `/data`. Ihn lesen und
schreiben alle API-Replikas, deshalb ist `ReadWriteMany` voreingestellt; ohne solche
Speicherklasse `api.replicas=1` und `persistence.accessModes={ReadWriteOnce}` setzen
(mehr Replikas mit `ReadWriteOnce` lehnt das Chart ab). Live-Bearbeitung ist ein
WebSocket unter `/collab/` am selben Service wie die API; der Ingress-Controller muss
das Upgrade durchreichen (ingress-nginx und Traefik tun es ohne Einstellung). Zu
Leerlauf-Timeouts und Größenlimits am Ingress siehe
[Betriebshinweise](../../../docs/de/BETRIEB.md#betriebshinweise).

Seit M3 gehört dazu der Worker der Outbox: ein Deployment `<release>-worker`
(`HERD_ROLE=worker`, nur Port 9090; `worker.replicas`, Standard 1, mehrere sind sicher;
`worker.env` für eigene Variablen, `api.env` gilt dort nicht; `worker.resources`,
voreingestellt Request 250m/320Mi, Limit 512Mi: der Lasttest und ein Kindprozess der
Umwandlung von Anhängen, siehe `convert.maxBytes`) mit einem headless Service
`<release>-worker`, über den der ServiceMonitor seine Metriken holt. Mit
`worker.replicas: 0` kommt nichts mehr live an; das meldet der Alarm `HerdWorkerAbsent`.
Die PrometheusRule hat vier neue Alarme: `HerdOutboxBacklog` (das älteste offene
Ereignis ist älter als 5 Minuten, kritisch), `HerdOutboxFailed` (die Zahl aufgegebener
Ereignisse in der Datenbank ist gestiegen, Warnung), `HerdWorkerStalled` (ein Worker hat
seit über 3 Minuten keinen Durchlauf abgeschlossen, Warnung) und `HerdWorkerAbsent`
(API-Pods laufen, aber kein Worker ihres Releases meldet sich, kritisch). Die Live-Zustellung (`/api/stream`, Server-Sent Events)
braucht am Ingress ungepufferte Antworten und ein Lese-Timeout von mindestens 1 h; das
Chart setzt keine Annotation dafür (Controller unterscheiden sich), `values.yaml`
beschreibt sie und `ci/production-values.yaml` setzt für ingress-nginx
`proxy-read-timeout` und `proxy-send-timeout` auf 3600.

Seit M5/M6 arbeitet der Worker auch die Läufe der Agenten ab, seit M7 auch die fälligen
Aufgaben. Die KI-Schlüssel kommen
aus einem eigenen Secret `ai.existingSecret` (Schlüssel = Variablennamen, etwa
`HERD_SECRET_KEY`, `HERD_AI_OPENAI_KEY`); es geht an API und Worker, nie an den
Migrations-Job. Die Grenzen stehen unter `ai.*` (`checkTimeoutSeconds`,
`personalAgentsMax` und `automationsMax` für die API; `approvalHours`, `runConcurrency`, `runLeaseSeconds`
für den Worker). Mit `networkPolicy.enabled` erreichen API und Worker keinen Anbieter,
bis `networkPolicy.aiEgress` Regeln nennt (zum Anbieter oder zum Proxy). Drei Alarme
kommen dazu: `HerdRunsStuck`, `HerdRunsQueued` und `HerdRunsFailing`, mit M7 zwei
weitere: `HerdAutomationsLagging` und `HerdAutomationsFailing` (alle Warnung).
Mit `convert.docling.enabled` (standardmäßig aus; seit M5-Rest) liest die Rolle `convert`
PDF-, DOCX-, XLSX- und PPTX-Anhänge anstelle des Workers, auch Scans und Tabellen in PDFs: ein
Deployment `<release>-convert` mit einem eigenen Abbild
(`<image.repository>-convert` oder `convert.docling.image`), ein Pod mit 5Gi Speicherlimit,
ohne Geheimnis außer denen der Datenbank und der Ablage, Dateien und Modelle nur lesbar.
Seine Modelle (etwa 365 MiB) holt ein eigener Job von huggingface.co in den Claim
`<release>-docling-models`, jede Datei an ihrem Hash geprüft; der Pod wartet darauf. Ohne
Internetzugang füllt man einen Claim selbst (`deploy/scripts/fetch-docling-models.sh`,
`convert.docling.models.existingClaim`, `convert.docling.models.fetch=false`). Mit
`networkPolicy.enabled` erreicht der Pod nur Datenbank und Ablage, der Job nur
`convert.docling.models.egress`. Einzelheiten:
[`docs/de/WIKI.md`](../../../docs/de/WIKI.md#pdf--und-office-dateien-die-rolle-convert).

Die Suche nach Bedeutung (seit M5-Rest, standardmäßig aus) braucht das Embedding-Modell in
einem eigenen Claim, `embedding.existingClaim` (rund 330 MB; nur lesbar unter `/models`
in API und Worker, `ReadWriteMany` oder `ReadOnlyMany`, wenn deren Pods auf mehreren
Knoten laufen). Mit `embedding.fetch=true` holt es ein Init-Container des Workers von
huggingface.co und prüft es an seinen Prüfsummen; der Claim muss dann beschreibbar sein,
und mit `networkPolicy.enabled` muss der Ausgang des Workers (`networkPolicy.aiEgress`)
das erlauben. Setzen Sie `worker.resources.limits.memory` auf 2Gi und
`api.resources.limits.memory` auf 2Gi: Unter 1,5Gi und 1,5Gi lehnt das Chart einen Claim
ab. (Der Knopf der Verwaltung, der das Modell installiert, ist für einen einzigen Prozess
da, nicht für dieses Chart.) Einzelheiten: [`docs/de/KI.md`](../../../docs/de/KI.md#der-semantische-index).

Seit M8 begrenzt `mcp.ratePerMinute` (`HERD_MCP_RATE_PER_MINUTE`, Standard 120) die
Aufrufe je Zugangstoken und Minute, gezählt in PostgreSQL über alle API-Pods;
`mcp.maxCallsPerRun` (Worker, Standard 20) die Aufrufe externer Werkzeuge je Lauf,
`mcp.allowedHosts` (API und Worker) die privaten Hosts externer MCP-Server und
`mcp.catalogConfigMap` (API) eine ConfigMap eigener Katalog-Vorlagen. `/mcp` geht mit
dem Standardpfad `/` des Ingress an die API und braucht keine Annotation (kurze
JSON-Antworten). Vier Alarme kommen dazu: `HerdExternalToolsFailing`,
`HerdOAuthRefreshFailing`, `HerdMcpAuthFailures` und `HerdMcpCatalogProblems` (alle
Warnung; [`docs/MCP.md`](../../../docs/de/MCP.md#betrieb)).
Einzelheiten: [`docs/AGENTEN.md`](../../../docs/de/AGENTEN.md#umgebungsvariablen).

Seit M9 skaliert das Chart auf Wunsch selbst und hält Pods bei Wartungen: Mit
`api.autoscaling.enabled` bzw. `worker.autoscaling.enabled` (Standard aus) legt es je
einen HorizontalPodAutoscaler (`autoscaling/v2`) auf CPU an, Ziel 70 % des
CPU-Requests, API 2 bis 6 Pods, Worker 1 bis 3; das Deployment nennt dann keine
`replicas` mehr. Das braucht metrics-server und einen CPU-Request (sonst bricht das
Chart ab; voreingestellt sind die im Lasttest gemessenen 500m für die API und 250m für
den Worker, siehe [Steckbrief](../../../docs/STECKBRIEF.md#empfehlung-request-und-limit)), mehr als ein API-Pod braucht die
Anhänge-PVC mit ReadWriteMany. Herunter geht es behutsam (ein Pod je 2 Minuten nach 5
ruhigen Minuten). Jeder Pod hält bis zu 16 Datenbankverbindungen; die Grenzen so
wählen, dass `max_connections` der Datenbank reicht (Rechnung im
[Steckbrief](../../../docs/STECKBRIEF.md#clusterfähigkeit)). Der Alarm `HerdAutoscalerAtMax`
meldet einen Autoscaler, der 30 Minuten am Maximum steht (braucht kube-state-metrics).
`podDisruptionBudget` (Standard an, `maxUnavailable: 1`) legt für API und Worker je ein
PodDisruptionBudget an, sobald sie mindestens zwei Pods haben (Replikas oder
`minReplicas`), ebenso der Collab-Prozess ab zwei Replikas; ein einzelner Pod bekommt keins,
damit ein Knoten-Drain nie hängt. Dazu kommen der Sicherungs-CronJob
([`docs/SICHERUNG.md`](../../../docs/de/SICHERUNG.md#betrieb-compose-und-helm); die API-Pods
bekommen `backup.schedule` und `backup.keep*` mit, damit die Verwaltung den Plan zeigt) und
die Sicherungen in der Verwaltung: Die PVC `<release>-backups`, die das Chart mit
ReadWriteOnce anlegt, hängt nur der CronJob ein. Dann zeigt **Verwaltung → System** den
Sicherungsordner als „nicht vorhanden“, „Jetzt sichern“ endet mit `backup.io`, und
Demo-Daten (`demo.enabled`) lädt nur eine frische Installation, ohne Sicherung davor;
eine mit Inhalten antwortet 409 `demo.backup_required`. Wer beides in der Verwaltung will,
gibt `backup.persistence.accessModes: [ReadWriteMany]` oder einen eigenen Claim
(`backup.persistence.existingClaim`,
[`docs/SICHERUNG.md`](../../../docs/de/SICHERUNG.md#in-der-verwaltung)). Dazu die Werte der
Anmeldung über OIDC (`oidc.*`, mit `oidc.egress` für die NetworkPolicy der API-Pods;
[`docs/ANMELDUNG.md`](../../../docs/de/ANMELDUNG.md)). Geheimnisse kommen nur aus Secrets: Das
Schema lehnt in `api.env`, `worker.env` und `collab.env` Namen mit `PASSWORD`, `SECRET`,
`TOKEN`, `EGRESS_PROXY` oder `OFFSITE` ab.

Drei Werte betreffen jeden Betrieb hinter einem Ingress:

- `api.cookieSecure` (Standard `true`): Das Sitzungs-Cookie trägt `Secure`, der Browser
  schickt es nur über https (und an `localhost`, etwa bei `kubectl port-forward`). Nur
  auf `false` setzen, wenn die App absichtlich über reines http erreicht wird.
- `api.forwardedAllowIps` (`HERD_FORWARDED_ALLOW_IPS`): die Adressen der
  Ingress-Controller-Pods, z. B. das Pod-Netz `10.0.0.0/8`. Nur deren
  `X-Forwarded-For`/`-Proto` glaubt die App. Ohne den Wert hätte jeder Client die
  Adresse des Ingress-Pods (im Audit und für die Anmeldelimits, die dann für alle
  zusammen gälten). Mit `ingress.enabled` ist der Wert Pflicht; das Chart bricht sonst
  mit einer Meldung ab.
- `publicUrl` (`HERD_PUBLIC_URL`): die Adresse, unter der Browser die App öffnen;
  WebSocket-Verbindungen der Live-Bearbeitung müssen von ihr kommen. Leer nimmt das
  Chart den ersten Ingress-Host (mit TLS als https). API und Worker bekommen sie (der
  Worker für den Verweis der Spiegelkopien auf ihren Termin, `docs/KALENDER.md`).

## Prüfen

Vor dem Einsatz und nach jeder Änderung an eigenen Werten:

```bash
helm lint --strict deploy/helm/to-herd-cats-ai -f meine-werte.yaml
helm template t deploy/helm/to-herd-cats-ai -f meine-werte.yaml | kubeconform -strict -summary
cd backend && uv run python ../deploy/helm/scripts/check_values.py   # Werte-Dateien gegen das Schema
```

Was im Betrieb zu beachten ist (Ingress, Rollouts, Migrationen, Speicher), steht in
[BETRIEB.md](../../../docs/de/BETRIEB.md), Sicherung und Wiederherstellung in
[SICHERUNG.md](../../../docs/de/SICHERUNG.md).
