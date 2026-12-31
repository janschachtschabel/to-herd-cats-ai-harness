# Helm chart for To Herd Cats

**English** · [Deutsch](README.de.md)

This chart installs the app in a Kubernetes cluster: API, worker, the collab process for
editing together, a job for the migrations and, if wanted, a CronJob for backups. Which
installation path suits what is described in
[INSTALLATION.md](../../../docs/INSTALLATION.md). Every setting of the app with its value
in the chart is listed in [CONFIGURATION.md](../../../docs/CONFIGURATION.md) (column
"Chart"), every value of the chart in [`values.yaml`](values.yaml).

## Installing

```bash
helm install herd deploy/helm/to-herd-cats-ai \
  --set postgresql.enabled=false \
  --set database.url=postgresql+asyncpg://herd@db.example:5432/herd \
  --set database.existingSecret=herd-db \
  --set secrets.existingSecret=herd-env
```

The Secret `herd-db` holds the database password under the key `password`, `herd-env`
the variables `HERD_BOOTSTRAP_ADMIN_EMAIL` and `HERD_BOOTSTRAP_ADMIN_PASSWORD`. Without
them you set up the fresh installation in the browser at `/setup`, provided
`HERD_SECRET_KEY` is set (`ai.existingSecret`): every API pod writes the setup code into
its log at start (`kubectl logs`, line `setup code`) as long as nobody exists yet;
`setup.enabled: false` takes this path away
([SIGN-IN.md](../../../docs/SIGN-IN.md)). Every value is described in
[`values.yaml`](values.yaml); `ci/production-values.yaml` is a complete example (external
database, ingress with TLS, NetworkPolicy, ServiceMonitor, PrometheusRule, autoscaling,
backup with offsite, OIDC), `ci/full-values.yaml` switches everything on at once. Read
the [operating notes](../../../docs/OPERATIONS.md#operating-notes) before deploying.
Locally, without helm,
`cd backend && uv run python ../deploy/helm/scripts/check_values.py` checks every values
file against `values.schema.json` and every `@param` against the schema (also as the
test `tests/test_chart_values.py`).

> **Important – volume for attachments:** The chart creates the PersistentVolumeClaim
> `<release>-data` (10Gi, `/data`) with **`ReadWriteMany`**, because all API replicas
> (default 2) read and write the same files. If the cluster has no storage class with
> ReadWriteMany (such as NFS, CephFS, Azure Files, EFS), the claim stays `Pending` and
> the API pods do not start. Then set
> `--set api.replicas=1 --set 'persistence.accessModes={ReadWriteOnce}'` (the chart
> refuses more replicas with ReadWriteOnce) or use a claim of your own with
> `persistence.existingClaim`. The claim is kept on `helm uninstall`. Or put the
> attachments into S3-compatible storage (`s3.enabled`, see
> [`docs/BACKUP.md`](../../../docs/BACKUP.md#attachments-in-s3)); then
> `persistence.enabled=false` is enough.

The chart also creates: the collab process (`<release>-collab`, live editing) with
`collab.replicas` pods (default 1, then with `strategy: Recreate`; from 2 on each pod
announces itself with its pod IP, the API binds each page in PostgreSQL to exactly one of
them and sends all its editors there, the pods are replaced one at a time, one that ends
saves and releases its pages; see [`docs/WIKI.md`](../../../docs/WIKI.md)), a generated
Secret `<release>-internal-token` with the token that the API and the collab process
share (kept across upgrades and uninstall; with `helm template`/GitOps set
`collab.internalToken.existingSecret` instead), and a PersistentVolumeClaim
`<release>-data` for the attachments under `/data`. All API replicas read and write it,
which is why `ReadWriteMany` is the default; without such a storage class set
`api.replicas=1` and `persistence.accessModes={ReadWriteOnce}` (the chart refuses more
replicas with `ReadWriteOnce`). Live editing is a WebSocket under `/collab/` on the same
Service as the API; the ingress controller must pass the upgrade through (ingress-nginx
and Traefik do so without any setting). For idle timeouts and size limits at the
ingress see the [operating notes](../../../docs/OPERATIONS.md#operating-notes).

Since M3 the outbox worker belongs to it: a Deployment `<release>-worker`
(`HERD_ROLE=worker`, port 9090 only; `worker.replicas`, default 1, several are safe;
`worker.env` for variables of your own, `api.env` does not apply there;
`worker.resources`, default request 250m/320Mi, limit 512Mi: the load test plus a child
process converting attachments, see `convert.maxBytes`)
with a headless Service `<release>-worker` through which the ServiceMonitor fetches its
metrics. With `worker.replicas: 0` nothing arrives live any more; the alert
`HerdWorkerAbsent` reports this. The PrometheusRule has four new alerts:
`HerdOutboxBacklog` (the oldest open event is older than 5 minutes, critical),
`HerdOutboxFailed` (the number of given-up events in the database has risen, warning),
`HerdWorkerStalled` (a worker has not finished a pass for over 3 minutes, warning) and
`HerdWorkerAbsent` (API pods are running, but no worker of their release reports,
critical). Live delivery (`/api/stream`, server-sent events) needs unbuffered responses
and a read timeout of at least 1 h at the ingress; the chart sets no annotation for it
(controllers differ), `values.yaml` describes them and `ci/production-values.yaml` sets
`proxy-read-timeout` and `proxy-send-timeout` to 3600 for ingress-nginx.

Since M5/M6 the worker also works off the agents' runs, since M7 also the due
automations. The AI keys come from a Secret of their own, `ai.existingSecret` (keys =
variable names, such as `HERD_SECRET_KEY`, `HERD_AI_OPENAI_KEY`); it goes to API and
worker, never to the migration job. The limits are under `ai.*`
(`checkTimeoutSeconds`, `personalAgentsMax` and `automationsMax` for the API;
`approvalHours`, `runConcurrency`, `runLeaseSeconds` for the worker). With
`networkPolicy.enabled`, API and worker reach no provider until
`networkPolicy.aiEgress` names rules (to the provider or to the proxy). Three alerts are
added: `HerdRunsStuck`, `HerdRunsQueued` and `HerdRunsFailing`, with M7 two more:
`HerdAutomationsLagging` and `HerdAutomationsFailing` (all warnings).
With `convert.docling.enabled` (off by default; since M5 rest) the role
`convert` reads PDF, DOCX, XLSX and PPTX attachments in the worker's place, scans and the
tables of PDFs included: a Deployment `<release>-convert` of an image of its own
(`<image.repository>-convert`, or `convert.docling.image`), one pod with a memory limit of
5Gi, no secret but the database's and the store's, files and models read-only. Its models
(about 365 MiB) are fetched from huggingface.co by a Job of its own into the claim
`<release>-docling-models`, each file checked by its hash; the pod waits for it. Without
internet access fill a claim yourself (`deploy/scripts/fetch-docling-models.sh`,
`convert.docling.models.existingClaim`, `convert.docling.models.fetch=false`). With
`networkPolicy.enabled` the pod reaches only the database and the store, the Job only
`convert.docling.models.egress`; without it (the default) nothing in the chart holds
either back. A changed value of the Job makes a Job of a new name, so an upgrade never
meets an unchangeable one. Details:
[`docs/WIKI.md`](../../../docs/WIKI.md#pdf-and-office-files-the-role-convert).

The search by meaning (since M5 rest, off by default) needs the embedding model in a claim
of your own, `embedding.existingClaim` (about 330 MB; read-only at `/models` in API and
worker, `ReadWriteMany` or `ReadOnlyMany` when their pods run on several nodes).
`embedding.fetch=true` lets an init container of the worker fetch it from huggingface.co,
checked against its hashes; the claim must then be writable, and with
`networkPolicy.enabled` the worker's egress (`networkPolicy.aiEgress`) must allow it.
Raise `worker.resources.limits.memory` to 2Gi and `api.resources.limits.memory` to
2Gi: the chart refuses less than 1.5Gi and 1.5Gi with a claim. (The button of the
administration that installs the model is for a single process, not for this chart.) Details:
[`docs/AI.md`](../../../docs/AI.md#the-semantic-index).

Since M8, `mcp.ratePerMinute` (`HERD_MCP_RATE_PER_MINUTE`, default 120) limits the calls
per access token and minute, counted in PostgreSQL across all API pods;
`mcp.maxCallsPerRun` (worker, default 20) the calls of external tools per run,
`mcp.allowedHosts` (API and worker) the private hosts of external MCP servers and
`mcp.catalogConfigMap` (API) a ConfigMap of your own catalogue templates. `/mcp` goes to
the API with the ingress's default path `/` and needs no annotation (short JSON
responses). Four alerts are added: `HerdExternalToolsFailing`,
`HerdOAuthRefreshFailing`, `HerdMcpAuthFailures` and `HerdMcpCatalogProblems` (all
warnings; [`docs/MCP.md`](../../../docs/MCP.md#operation)).
Details: [`docs/AI-AGENTS.md`](../../../docs/AI-AGENTS.md#environment-variables).

Since M9 the chart scales by itself if wanted and keeps pods during maintenance: with
`api.autoscaling.enabled` or `worker.autoscaling.enabled` (default off) it creates a
HorizontalPodAutoscaler (`autoscaling/v2`) on CPU for each, target 70 % of the CPU
request, API 2 to 6 pods, worker 1 to 3; the Deployment then names no `replicas` any
more. This needs metrics-server and a CPU request (otherwise the chart stops; the
defaults are the 500m for the API and 250m for the worker measured in the load test,
see the [fact sheet](../../../docs/STECKBRIEF.md#empfehlung-request-und-limit) (German)),
and more than one API pod needs the attachments PVC with ReadWriteMany. Scaling down is
gentle (one pod per 2 minutes after 5 quiet minutes). Each pod holds up to 16 database
connections; choose the limits so that the database's `max_connections` suffices
(calculation in the [fact sheet](../../../docs/STECKBRIEF.md#clusterfähigkeit)). The alert
`HerdAutoscalerAtMax` reports an autoscaler that has stood at its maximum for 30 minutes
(needs kube-state-metrics). `podDisruptionBudget` (default on, `maxUnavailable: 1`)
creates a PodDisruptionBudget each for API and worker as soon as they have at least two
pods (replicas or `minReplicas`), and likewise for the collab process from two replicas;
a single pod gets none, so that a node drain never hangs. Added to this are the backup
CronJob ([`docs/BACKUP.md`](../../../docs/BACKUP.md#operations-compose-and-helm); the API
pods get `backup.schedule` and `backup.keep*` as well, so that the administration shows
the plan) and the backups in the administration: the PVC `<release>-backups`, which the
chart creates with ReadWriteOnce, is mounted by the CronJob alone. Then
**Administration → System** shows the backup folder as "not present", "Back up now"
ends with `backup.io`, and demo data (`demo.enabled`) loads only into a fresh
installation, without a backup first; one with content answers 409
`demo.backup_required`. Anyone who wants both in the administration sets
`backup.persistence.accessModes: [ReadWriteMany]` or a claim of their own
(`backup.persistence.existingClaim`,
[`docs/BACKUP.md`](../../../docs/BACKUP.md#in-the-administration)). Then the values for
sign-in through OIDC (`oidc.*`, with `oidc.egress` for the NetworkPolicy of the API pods;
[`docs/SIGN-IN.md`](../../../docs/SIGN-IN.md)). Secrets come only from Secrets: the schema
refuses names with `PASSWORD`, `SECRET`, `TOKEN`, `EGRESS_PROXY` or `OFFSITE` in
`api.env`, `worker.env` and `collab.env`.

Three values concern every deployment behind an ingress:

- `api.cookieSecure` (default `true`): the session cookie carries `Secure`, the browser
  sends it only over https (and to `localhost`, for instance with `kubectl
  port-forward`). Set it to `false` only when the app is deliberately reached over plain
  http.
- `api.forwardedAllowIps` (`HERD_FORWARDED_ALLOW_IPS`): the addresses of the ingress
  controller pods, e.g. the pod network `10.0.0.0/8`. The app believes only their
  `X-Forwarded-For`/`-Proto`. Without the value every client would have the address of
  the ingress pod (in the audit and for the sign-in limits, which would then apply to
  everyone together). With `ingress.enabled` the value is required; otherwise the chart
  stops with a message.
- `publicUrl` (`HERD_PUBLIC_URL`): the address at which browsers open the app; WebSocket
  connections of live editing must come from it. If empty, the chart takes the first
  ingress host (with TLS as https). API and worker get it (the worker for the mirror
  copies' link to their event, `docs/CALENDAR.md`).

## Checking

Before deploying and after every change to your own values:

```bash
helm lint --strict deploy/helm/to-herd-cats-ai -f meine-werte.yaml
helm template t deploy/helm/to-herd-cats-ai -f meine-werte.yaml | kubeconform -strict -summary
cd backend && uv run python ../deploy/helm/scripts/check_values.py   # values files against the schema
```

What to watch in operation (ingress, rollouts, migrations, storage) is in
[OPERATIONS.md](../../../docs/OPERATIONS.md), backup and restore in
[BACKUP.md](../../../docs/BACKUP.md).
