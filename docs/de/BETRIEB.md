# Betrieb

[English](../OPERATIONS.md) · **Deutsch**

Hinweise für alle, die eine Installation betreiben: bekannte Grenzen, bewusste
Entscheidungen und was bei Freigaben und Updates zu beachten ist. Die Hinweise standen
bis zum Schlusspaket in der README. Jede Einstellung mit Standardwert steht in
[KONFIGURATION.md](KONFIGURATION.md), die Installationswege in
[INSTALLATION.md](INSTALLATION.md).

![Die Übersicht der Verwaltung: eine Karte für jeden Bereich, den eine Person öffnen darf](../images/tour/de/34-administration.webp)

## Betriebshinweise

Bekannte Grenzen und bewusste Entscheidungen aus M1 bis M11. Wer betreibt, sollte sie
kennen. Was beim Update auf eine neue Version zu beachten ist, steht unter
[Freigaben und Updates](#freigaben-und-updates).

Die Prüfung gegen OWASP ASVS 5.0 Stufe 2, die Betriebsvoraussetzungen der Sicherheit
(TLS am Ingress, eigener Hostname, Schutz der Protokolle) und die offenen Lücken stehen
in [`docs/SICHERHEIT.md`](SICHERHEIT.md).

- **Sicherung** (M9): `python -m app.ops backup create|verify|list` schreibt und prüft
  Archive des ganzen Datenstands (Datenbank und Anhänge aus einem Snapshot) nach
  `HERD_BACKUP_DIR`; `backup run` dazu mit Aufbewahrung und restic-Kopie, nach Zeitplan
  im Compose-Dienst `backup` bzw. im CronJob des Charts, mit Alarmen; `restore
  check|apply` spielt in eine leere Installation ein, `restore apply --replace --confirm
  "<Organisation>"` ersetzt eine laufende (Sicherheitsarchiv, Wartungsmodus mit 503,
  `python -m app.ops maintenance status|off`). Format, Schlüssel, Fehlercodes und
  Betrieb in [`docs/SICHERUNG.md`](SICHERUNG.md). Archive sind unverschlüsselt: das
  Volume schützen und `HERD_SECRET_KEY` getrennt aufbewahren.
- **Autoskalierung und Datenbankverbindungen** (M9): Jeder API- und Worker-Prozess hat
  einen Pool von 5 Verbindungen, der unter Last um bis zu 10 wächst, dazu eine für
  LISTEN: höchstens 16 je Pod, und das erreicht ein API-Pod unter Last auch (gemessen im
  Lasttest: 2 API und 1 Worker hielten bis 33 Verbindungen). Mit den Standardgrenzen der Autoscaler (API 6, Worker 3)
  sind das im Ruhezustand 54, in der Spitze 144 Verbindungen, mit Backup-Job und
  Migration rund 150. PostgreSQL hat ab Werk `max_connections = 100`: Für die vollen
  Grenzen eine externe Datenbank auf mindestens 160 setzen oder `maxReplicas` senken.
  Das mitgelieferte PostgreSQL des Charts startet mit `postgresql.maxConnections`
  (Standard 200), und das Chart rendert nicht, wenn 16 × (höchste Zahl der API- und
  Worker-Pods) + 10 darüber liegt. Einen Verbindungs-Pooler (PgBouncer) bringt das
  Chart nicht mit.
- **Datenbank-Passwort** nur über `HERD_DATABASE_PASSWORD` oder
  `HERD_DATABASE_PASSWORD_FILE` (beides zugleich ist ein Startfehler), nie in
  `HERD_DATABASE_URL`. Das Chart lehnt eine URL mit Passwort ab und legt das Passwort
  als Datei ein. Compose verbindet die App nie als Superuser: Der Dienst `db-owner` legt
  bei jedem Start die Rolle `herd_owner` an (Besitzerin der Datenbank und ihres Schemas,
  kein Superuser) und erzeugt ihr Passwort einmal ins Volume `secrets`; `POSTGRES_PASSWORD`
  braucht nur er ([`SICHERUNG.md`](SICHERUNG.md#was-ein-archiv-ausführen-darf)).
- **TLS zur Datenbank (seit M9b):** `HERD_DATABASE_SSLMODE` (libpq-Modi; empfohlen für
  eine externe Datenbank `verify-full`) und `HERD_DATABASE_SSLROOTCERT` (CA-Datei; leer:
  bei `verify-full` die CAs des Systems, für `pg_dump`/`pg_restore`/`psql` als
  `PGSSLROOTCERT=system`, was PostgreSQL 16 oder neuer verlangt; das Image bringt 17;
  `verify-ca` ohne CA-Datei ist ein Startfehler, weil libpq die CAs des Systems nur mit
  `verify-full` nimmt) gelten für jede Verbindung der
  App und für `pg_dump`/`pg_restore` der Sicherung; sie gewinnen über ein `ssl`/`sslmode`
  in der URL. Scheitert ein Werkzeug, steht seine Verbindungsfehlerzeile im Log
  (`backup.tool_failed`, Feld `reason`; ein SQL-Fehler nur als `query failed`). Chart
  `database.sslMode` und `database.caSecret` (Secret mit `ca.crt`).
- **Getrennte Datenbankrollen (seit M9b, optional):** `HERD_MIGRATE_DATABASE_URL`
  (+ `HERD_MIGRATE_DATABASE_PASSWORD[_FILE]`) für Migration, Sicherung und
  Wiederherstellung, `HERD_DATABASE_RUNTIME_ROLE` für die Rolle von
  `HERD_DATABASE_URL`, die nur Datenrechte bekommt. Standard: eine Rolle. Compose
  `compose.roles.yml`, Chart `database.migrate.*`; Einzelheiten:
  [`SICHERUNG.md`](SICHERUNG.md#getrennte-datenbankrollen-seit-m9b-optional).
- **Geheimnisse als Dateien:** Ebenso lesen `HERD_SECRET_KEY_FILE`,
  `HERD_INTERNAL_TOKEN_FILE`, `HERD_BOOTSTRAP_ADMIN_PASSWORD_FILE` und
  `HERD_S3_SECRET_ACCESS_KEY_FILE` den Wert aus einer Datei (ein Zeilenende am Schluss
  zählt nicht). Wert und Datei zugleich, eine unlesbare oder (bei Schlüsseln und
  Token) leere Datei sind Startfehler, die die Variable nennen, nie den Inhalt; ein
  leerer Wert neben der Datei (Compose: `${HERD_…:-}`) zählt als nicht gesetzt; eine
  leere Passwortdatei heißt „keine erste Person“. Die Regeln des Werts (Mindestlänge)
  gelten auch für die Datei. Der Docker-Server-Stack
  ([`docs/DOCKER-SERVER.md`](DOCKER-SERVER.md)) übergibt so jedes Geheimnis.
- **KI-Schlüssel** (M5): Verbindungen speichern den API-Schlüssel nie im Klartext,
  sondern als Verweis `env:HERD_AI_<NAME>` (Umgebungsvariable mit diesem Präfix; die
  eigenen Einstellungen mit dem Präfix wie `HERD_AI_EGRESS_PROXY` sind ausgenommen) oder
  verschlüsselt als `enc:` unter `HERD_SECRET_KEY` (mindestens 32 Zeichen, etwa
  `openssl rand -hex 32`; ohne ihn sind nur `env:`-Verweise möglich). Schlüsselwechsel:
  neuen Wert in `HERD_SECRET_KEY`, alten in `HERD_SECRET_KEY_PREVIOUS`, dann
  `cd backend && uv run python -m scripts.rotate_secrets`, danach
  `HERD_SECRET_KEY_PREVIOUS` entfernen. Das Skript ist nicht im Image: Es läuft aus
  einem Quellstand desselben Release gegen dieselbe Datenbank. Compose liest die
  Schlüssel aus `ai.env`, das Chart aus `ai.existingSecret`. Einzelheiten:
  [`docs/KI.md`](KI.md).
- **Ausgehende Aufrufe an KI-Anbieter** gehen nur über die SSRF-Sperre
  (`backend/app/core/egress.py`: nur https, für die Art `local` auch http und private
  Adressen; Link-Local und Metadaten nie; keine Weiterleitungen; Proxy-Variablen der
  Umgebung werden nicht beachtet) oder über `HERD_AI_EGRESS_PROXY`. Im Chart sperrt die
  NetworkPolicy sie, bis `networkPolicy.aiEgress` sie freigibt; ohne Freigabe melden
  Verbindungstests `timeout` oder `unreachable`, und Läufe enden mit `error`.
- **Läufe der Agenten** (M5, M6) laufen im Worker: höchstens `HERD_RUN_CONCURRENCY`
  (Standard 4) je Worker, dafür bis zu so vielen Datenbankverbindungen mehr plus drei;
  `max_concurrency` und `requests_per_minute` einer Verbindung gelten über alle
  Worker. Stirbt ein Worker, nimmt ein anderer seine Läufe nach der Sperrfrist
  `HERD_RUN_LEASE_SECONDS` (Standard 30) auf und setzt sie aus dem Journal fort; ein
  Rollout (SIGTERM) gibt sie ebenso ab. Ohne Worker warten Läufe (`HerdRunsQueued`). Auf
  Freigaben und Rückfragen wartet ein Lauf höchstens `HERD_AI_APPROVAL_HOURS` (Standard
  72) und hält so lange seinen Thread. Läufe und Journal (Prompts, Antworten,
  Werkzeugergebnisse vollständig) werden nicht automatisch gelöscht. Der Worker braucht
  mit Läufen mehr Speicher (gemessen 173 MiB im Leerlauf, bis rund 250 MiB unter Last,
  [Steckbrief](../STECKBRIEF.md#agenten-m6)). Alarme, Metriken, bekannte Grenzen und
  das Rolling Update: [`docs/AGENTEN.md`](AGENTEN.md#betrieb).
- **Aufgaben, Budgets, Prüffrist** (M7): Die Fälligkeits-Schleife jedes Workers sieht
  alle 5 Sekunden nach fälligen Aufgaben; mehrere Worker feuern jeden Termin genau
  einmal (Zeilensperre, eine Transaktion je Termin, eindeutiger Termin). Sie teilt sich
  den Prozess mit den Läufen: 1.000 gleichzeitig fällige Aufgaben waren mit einem
  Worker nach rund 100 Sekunden alle gefeuert, mit drei nach rund 50 bis 65
  ([Steckbrief](../STECKBRIEF.md#automatisierung-m7)); `HerdAutomationsLagging` meldet
  mehr als drei Minuten Rückstand. Höchstens `HERD_AI_AUTOMATIONS_MAX` Aufgaben je
  Person. Der Verlauf der Termine bleibt 90 Tage, aufgenommene Ereignisse 7 Tage;
  Ereignisse, die noch auf das Ende ihrer Ruhezeit warten, und alles, was ein offener
  Lauf noch liest, bleiben. Budgets gelten je UTC-Tag; jeder laufende Lauf kann eine
  Grenze um einen Aufruf überschreiten. Beim Update Worker zuerst ersetzen: Ein Worker
  des vorigen Releases lässt Herzschläge und Ereignisregeln fällig liegen. Einzelheiten:
  [`docs/AGENTEN.md`](AGENTEN.md#aufgaben-im-worker-m7), [`docs/KI.md`](KI.md),
  [`docs/WIKI.md`](WIKI.md).
- **Kalender** (M10): Keine Einstellung ist Pflicht (`HERD_CALENDAR_*` haben
  Standardwerte). Im Worker laufen neben den Erinnerungen (in der Fälligkeits-Schleife)
  zwei eigene Schleifen: der Abruf der Abos (2 zugleich, bis 3 Datenbankverbindungen)
  und der Abgleich verbundener Kalender (4 Konten zugleich, bis 5 Verbindungen); beide
  aus dem Pool des Workers, beide ohne Verbindung, solange sie auf einen Server draußen
  warten. Nach außen gehen sie über die SSRF-Sperre zu den Adressen der Abos, zur
  Google Calendar API und zu CalDAV-Servern (private Hosts nur aus
  `HERD_CALENDAR_ALLOWED_HOSTS`; im Chart erst mit `networkPolicy.aiEgress`). Abos,
  verbundene Konten und Feeds „nur belegt“ brauchen `HERD_SECRET_KEY`, die Google-App
  `HERD_PUBLIC_URL`. Metriken und die Alarme `HerdCalendarSyncFailing`,
  `HerdCalendarSyncLag`, `HerdCalendarRemindersLate` und
  `HerdCalendarSubscriptionsFailing`: [`docs/KALENDER.md`](KALENDER.md#betrieb).
- **Drive und Mail** (M11): Keine Einstellung ist Pflicht (`HERD_DRIVE_*`,
  `HERD_MAIL_*` haben Standardwerte, im Chart `drive.*` und `mail.*`); beide sind
  aus, bis die Verwaltung sie unter „Integrationen“ einschaltet. Verbindungen und
  Postfächer brauchen `HERD_SECRET_KEY`, Google-Apps `HERD_PUBLIC_URL` (je App eine
  eigene Rückruf-Adresse: mit Kalender drei bei Google einzutragen). API und Worker
  erreichen Google über die SSRF-Sperre (im Chart `networkPolicy.aiEgress`) und die
  Mailserver direkt über TCP auf 993, 143, 465 und 587 (private Hosts und andere Ports
  nur aus `HERD_MAIL_ALLOWED_HOSTS`; im Chart `mail.egress`), nie über den Proxy. Der
  Worker fragt Team-Postfächer mit eingeschaltetem Eingang (eine eigene Schleife, bis
  8 zugleich). Microsoft-Postfächer gehen nicht. Metriken und die Alarme
  `HerdMailPollLagging`, `HerdMailboxesFailing`, `HerdMailSendUnknown`,
  `HerdMailIntakeSkipping` und `HerdDriveAccountsFailing`:
  [`docs/MAIL.md`](MAIL.md#betrieb), [`docs/DRIVE.md`](DRIVE.md#betrieb).
- **MCP** (M8): `/mcp` ist zustandsloses Streamable HTTP (je `POST` eine JSON-Antwort,
  keine Sitzungen, keine Streams) auf dem öffentlichen Port der API; jeder Knoten
  bedient jede Anfrage. Der Proxy reicht `Authorization` durch und setzt kein `Origin`
  (Anfragen mit `Origin` lehnt `/mcp` ab). Ohne den Schalter der Organisation (KI-Verwaltung,
  Standard aus) hat niemand Token, `/mcp` antwortet 401. Je Token höchstens
  `HERD_MCP_RATE_PER_MINUTE` Aufrufe je Minute; gemessen rund 25–45 ms je Aufruf allein
  und 45–70 Aufrufe je Sekunde mit 10 Clients an einem Prozess
  ([Steckbrief](../STECKBRIEF.md#mcp-m8)). Ausgehend rufen API (Werkzeuglisten,
  OAuth-Erneuerung) und Worker (Läufe) externe MCP-Server nur über die SSRF-Sperre oder
  `HERD_AI_EGRESS_PROXY` auf; private Hosts nur, wenn `HERD_MCP_ALLOWED_HOSTS` sie nennt.
  OAuth braucht `HERD_PUBLIC_URL` und `HERD_SECRET_KEY`. Ein Lauf sendet höchstens
  `HERD_MCP_MAX_CALLS_PER_RUN` externe Aufrufe; sie zählen zu keinem Budget.
  Einzelheiten, Metriken und Alarme: [`docs/MCP.md`](MCP.md#betrieb).
- **Mitgeliefertes PostgreSQL im Chart** (`postgresql.enabled`, Standard `true`) ist
  zum Ausprobieren gedacht: ein Pod, keine Replikation, keine Sicherung. In Produktion
  `postgresql.enabled=false` und eine externe Datenbank setzen.
  Sein Passwort erzeugt das Chart einmal und liest es danach per `lookup` aus dem
  Cluster. Wer mit `helm template` ausrollt (Argo CD, Flux), bekommt dabei bei jedem
  Rendern ein neues Passwort, das nicht mehr zum Datenvolume passt: dort
  `database.existingSecret` auf ein selbst angelegtes Secret setzen.
- **Verklemmungen** (Deadlock, Serialisierungsfehler; SQLSTATE `40P01`, `40001`): Die
  Datenbank hat die Transaktion ganz zurückgerollt; die API antwortet 409
  `conflict.retry` mit `Retry-After: 1`, die Anfrage darf einfach wiederholt werden
  (Log `db.conflict_retry` mit dem SQLSTATE); die Weboberfläche wiederholt sie einmal
  von selbst (nach `Retry-After`, höchstens 2 s). Dieselbe Antwort gibt das Wegnehmen
  eines Tickets von einem Agenten, wenn ein Schritt seines Laufs dessen Zeile länger
  als 0,5 s hält. Ein Schritt eines Agentenlaufs wird bei einer Verklemmung einmal
  wiederholt (`runs.step_retried`).
- **Rollouts**: Ein API-Pod wartet beim Beenden 5 s (`preStop`), bis er aus den
  Endpunkten genommen ist, und hat dann bis zu 30 s, laufende Anfragen zu beenden
  (`terminationGracePeriodSeconds: 35`).
- **Migrations-Job**: Nur mit externer Datenbank ist er ein Helm-Hook
  (`pre-install,pre-upgrade`). Mit dem mitgelieferten PostgreSQL ist er ein normaler
  Job je Release-Revision, weil der Hook vor der Datenbank liefe; bis er fertig ist,
  sind die API-Pods nicht bereit (einer, der die Datenbank noch nicht erreicht, startet
  neu). Ein Pod, der vor der Migration startete, legt danach ohne Neustart die erste
  Inhaberin aus der Umgebung an oder öffnet die Einrichtung
  ([`ANMELDUNG.md`](ANMELDUNG.md#die-erste-person)).
- **Migrationen und `/ready`**: Ein Pod ist bereit, wenn die Datenbank auf dem Head
  seines Codes steht oder auf einer Revision, die sein Code nicht kennt (eine neuere
  Version hat vorab migriert). Nicht bereit ist er ohne Revision oder bei einer
  bekannten älteren. Deshalb müssen Migrationen mit der vorherigen Version verträglich
  sein: erst erweitern, frühestens eine Version später zurückbauen.
  `backend/alembic/RELEASED` nennt die Revision der letzten Freigabe (mit 1.7.0
  `f6c1b8d3e9a2`, mit 1.6.0 `b7d2f4a8c6e1`, mit 1.5.0 `d4b8f2a6c1e3`, mit 1.4.0 `a7c1e5d9f3b8`, mit 1.2.0 und 1.3.0 `a4c6e8b0d2f7`; beim Taggen auf den Head setzen,
  `release.yml` prüft es). `scripts/check_migrations.py` (CI-Job
  `backend`) lehnt in jeder späteren Revision Löschen, Umbenennen und Typwechsel ab
  (`drop_*`, `rename_table`, `alter_column(type_=…/new_column_name=…)`, `op.execute`
  mit `DROP`/`RENAME`), außer die Revision erklärt `contract_of = "<Revision>"` und
  diese gehört schon zur Freigabe; außerdem genau ein Head.
- **Alarm `HerdNotReady`** braucht kube-state-metrics (`kube_pod_status_ready`,
  `kube_pod_container_info`). Ohne kube-state-metrics feuert er nie.
- **Port 9090** (`/health`, `/ready`, `/metrics`) hat keine Anmeldung; ihn schützt nur
  das Netz (Compose veröffentlicht ihn nicht, im Chart kein Ingress, optional
  `networkPolicy.internalFrom`). Die interne Collab-Schnittstelle `/internal/*` auf
  demselben Port verlangt zusätzlich den Header `X-Herd-Internal-Token` gleich
  `HERD_INTERNAL_TOKEN` (mindestens 32 Zeichen, etwa `openssl rand -hex 32`; API und
  Collab-Prozess brauchen denselben Wert). Ohne gesetztes Token antwortet `/internal/*`
  immer mit 503 (`internal.disabled`), und die Live-Bearbeitung ist aus.
- **Metriken der Rolle `convert` unter Compose:** Mit `compose.convert.yml` ist ihr Port
  9090 nur aus dem Netz `convert` erreichbar, das keinen Weg hinaus hat; ein Prometheus im
  Standardnetz bekommt ihre Metriken nicht (wer sie will, nimmt es zusätzlich in `convert`
  auf). Rückstand und Verzug der Spur (`herd_conversion_docling_backlog`,
  `herd_conversion_docling_lag_seconds`) kommen vom Worker und bleiben, mit ihnen der
  Alarm `HerdDoclingLagging`.
- **Live-Bearbeitung**: Browser verbinden sich per WebSocket mit
  `/collab/<seiten-id>?generation=<collab_generation>` am öffentlichen Port; die API
  prüft Origin (gleich dem von `HERD_PUBLIC_URL`, ohne diese gleich dem angefragten
  Host; sonst HTTP 403), Sitzungs-Cookie, Sichtbarkeit, `page.edit` und die Generation
  wie die REST-API und reicht erst dann Frames an die Collab-Instanz weiter, an die die
  Seite gebunden ist (jede meldet ihre Adresse `HERD_COLLAB_ADVERTISE_URL`; in Rolle
  `all` der Kindprozess auf `127.0.0.1`; mehrere Instanzen: `docs/WIKI.md`, „Mehrere
  Collab-Instanzen“). Abgelehnt wird mit
  Schließcodes, die der Browser lesen kann: 4401 (keine gültige Sitzung), 4403 (kein
  Recht, oder Recht entzogen), 4404 (Seite nicht sichtbar), 4409 (die Generation ist
  beendet: Seite neu laden), 4413 (Zustand oder Markdown zu groß für die
  Live-Bearbeitung; der Browser bietet den Markdown-Editor an), 4400 (Speicherung aus
  anderem Grund abgelehnt), 4422 (`collab.not_roundtrip_safe`:
  der Live-Editor würde die Bedeutung des Markdowns ändern, siehe `docs/WIKI.md`; der
  Browser bietet den Markdown-Editor an), 4429 (zu viele Verbindungen dieser
  Anmeldung oder Person: höchstens 3 je Seite und 10 insgesamt je Anmeldung, 20 je
  Person über alle ihre Anmeldungen und nie mehr als ein Viertel aller 200, im
  Collab-Prozess einstellbar mit `HERD_COLLAB_MAX_PER_PAGE`,
  `HERD_COLLAB_MAX_PER_SESSION` und `HERD_COLLAB_MAX_PER_PERSON`), 4507 (der
  Collab-Prozess hält sein Speicherbudget: später erneut oder im Markdown-Editor; der
  Browser verbindet sich nicht selbst neu), 4502/4503
  (keine Collab-Instanz erreichbar, der Browser versucht es weiter, bzw. aus), 4504 (Prüfen und Verbinden dauerten
  länger als 10 s), 4408 (der Browser ist dem Dokument nicht binnen 10 s
  beigetreten, oder die Verbindung hat 15 Minuten lang nichts gesendet,
  `HERD_COLLAB_IDLE_MINUTES`; ein offener Editor meldet seine Anwesenheit alle 15 s), 1013 (später erneut versuchen); bei 4408, 4504 und 1013 verbindet
  sich der Browser selbst neu. Gespeichert wird höchstens alle
  2 s, spätestens nach 10 s; alle 5 s prüft der Collab-Prozess Generation und Rechte.
  Eine Speicherung im Markdown-Modus, Wiederherstellen, Verschieben und Papierkorb
  beenden die laufende Live-Sitzung (4409). Endet nur die Anmeldung (Abmelden,
  Ablauf), ist das kein Entzug: Was die Person getippt hat, wird sofort unter ihrem
  Namen gespeichert, dann wird nur ihre Verbindung mit 4401 getrennt; die anderen
  arbeiten in derselben Generation weiter. Dafür bleibt eine beendete Sitzung eine
  Stunde lang (abgelaufen) in `user_session` stehen, bevor eine Anmeldung sie
  aufräumt. Wer eine Seite mit ungespeicherten Änderungen verlässt, wird sofort
  gespeichert, und das Abmelden wartet bis zu 3 s, bis der Live-Editor alles
  übertragen hat. Verliert jemand das Recht (Rolle, Deaktivierung, Abmelden durch
  die Verwaltung oder ein Passwortwechsel), wird seine Verbindung mit 4403 getrennt;
  hatte er noch ungespeicherte Änderungen, endet die Generation, damit kein anderer
  Browser sie wieder einspielt (die anderen bekommen 4409, ihre ungespeicherten
  Änderungen gehen verloren). Ein Live-Zustand hat höchstens 5 MiB, ein WebSocket-Frame
  höchstens einen ganzen Zustand (5 MiB + 64 KiB), sein Markdown höchstens 200.000 Zeichen; das prüft der Collab-Prozess schon
  vor jeder Änderung, nicht erst beim Speichern: Wer eine Änderung schickt, die darüber
  führt, wird mit 4413 getrennt, die Änderung erreicht niemanden, die anderen arbeiten
  weiter. Der Zähler `herd_collab_connections` zeigt offene Verbindungen,
  `herd_collab_saves_total{result}` die Speicherungen (`unrepresentable`: ein Stand,
  der sich nicht als Markdown speichern ließ, siehe `docs/WIKI.md`).
- **Collab-Instanzen (seit M9b).** Ein Live-Dokument liegt im Speicher genau einer
  Collab-Instanz: Jede Seite ist in PostgreSQL an eine gebunden (`collab_page_owner`,
  ohne Redis), und das Relay der API schickt alle Verbindungen der Seite dorthin. Jede
  Instanz meldet sich alle 5 s mit `HERD_COLLAB_ADVERTISE_URL` an und gilt nach 15 s
  Schweigen als weg. Das Chart setzt `collab.replicas` (Standard 1, dann `Recreate`; ab
  2 `RollingUpdate` mit `maxUnavailable: 0` und einem PodDisruptionBudget),
  `compose.nodes.yml` startet `collab-a` und `collab-b`. Wird eine Instanz beendet
  (SIGTERM), speichert sie, schließt mit 1012 und gibt ihre Seiten frei; die Browser
  landen in rund einer Sekunde auf einer anderen. Stürzt sie ab, sind ihre Seiten nach
  15 s frei (gemessen bis zur neuen Bindung: [`docs/demo/m9.md`](../demo/m9.md));
  ungespeicherte Änderungen der letzten Sekunden (höchstens 10 s) spielt ein noch offener
  Browser beim Wiederverbinden erneut ein, ist er geschlossen, sind sie verloren.
  Einzelheiten: [`docs/WIKI.md`](WIKI.md#mehrere-collab-instanzen-seit-m9b). In Compose (`HERD_ROLE=all`) ist der Collab-Prozess ein Kindprozess der API;
  er erbt von ihrer Umgebung nur `PATH`, `HOME`, `LANG`, `LC_ALL`, `TZ`, `NODE_*` und
  `HERD_COLLAB_*` und bekommt dazu Token und öffentliche URL, nie die
  Datenbank-Zugangsdaten oder andere Geheimnisse der API. Endet dieser Kindprozess (etwa
  weil der Kernel ihn wegen Speichermangels beendet), beendet sich die ganze App mit
  Code 3, und der Orchestrator (`restart: unless-stopped`, Kubernetes) startet sie neu;
  so ist die Live-Bearbeitung nie still aus.
- **Speicher des Collab-Prozesses.** Eine live geöffnete große Seite kostet ihn ein
  Vielfaches ihres gespeicherten Umfangs (gemessen: 190.000 Zeichen Text rund 18 MB,
  5.000 Tabellenzellen rund 25 MB). Er lädt deshalb keine weitere Seite, wenn seine
  Schätzung der geladenen Dokumente `HERD_COLLAB_MEMORY_BUDGET_MB` (Standard 400)
  überschritte; wer sie öffnet, liest „Der visuelle Editor ist gerade ausgelastet“
  (4507) und kann neu laden oder den Markdown-Editor nehmen. Tabellen einer Seite haben live
  höchstens 5.000 Zellen. Jede Prüfung (Öffnen, Speichern) darf höchstens
  `HERD_COLLAB_CHECK_TIMEOUT_SECONDS` (10) dauern. Faustregel für das Speicherlimit:
  (130 MB + 250 MB je Prüf-Thread + Budget) / 0,8, mit den Standards 975 MB; Chart und
  `compose.nodes.yml` setzen 1Gi. Metriken: `herd_collab_memory_estimate_bytes`,
  `…_budget_bytes`, `…_refusals_total`, `herd_collab_documents` am Port des
  Collab-Prozesses (`/metrics`; in Rolle `all` mit auf 9090). Einzelheiten:
  [`docs/WIKI.md`](WIKI.md).
- **WebSocket hinter Ingress oder Reverse Proxy.** Die Live-Bearbeitung ist ein
  WebSocket auf `/collab/<seiten-id>` am öffentlichen Port; er bleibt offen, solange
  jemand bearbeitet. Die API schickt alle 20 s einen Ping, deshalb reicht jedes
  Leerlauf-Timeout ab 30 s. ingress-nginx und Traefik reichen das Upgrade ohne
  Einstellung durch (ingress-nginx: `proxy-read-timeout` Standard 60 s, passt);
  AWS ALB: Leerlauf 60 s, passt; HAProxy: `timeout tunnel` gilt, nicht `timeout
  client`. **GKE-Ingress** begrenzt über die BackendConfig (`timeoutSec`, Standard
  30 s) die gesamte Dauer einer WebSocket-Verbindung, nicht nur den Leerlauf: dort
  `timeoutSec` etwa auf 3600 setzen, sonst verbindet sich der Editor alle 30 s neu.
  Ein eigener nginx davor braucht `proxy_http_version 1.1` und die Header `Upgrade`
  und `Connection`. Beispiele: [`docs/WIKI.md`](WIKI.md#betrieb-hinter-einem-reverse-proxy).
  Diese Hinweise folgen den Dokumentationen der Controller; ausprobiert ist hier nur
  der direkte Zugriff und Compose.
- **Keep-Alive.** Die App schließt leerlaufende HTTP-Verbindungen erst nach
  `HERD_KEEP_ALIVE_SECONDS` (Standard 150, erlaubt 5 bis 3600; Uvicorn ab Werk: 5 s).
  Regel: **länger als das Leerlauf-Timeout des Proxys zu seinen Upstreams.** Mit 150 s
  passen nginx und ALB (60 s), Traefik (90 s) und Caddy (120 s); Google-Load-Balancer
  halten Backend-Verbindungen 600 s (dort etwa 620), ein hochgesetztes ALB-Timeout
  braucht einen Wert darüber. So schließt immer der Proxy zuerst, und keine Anfrage
  trifft eine Verbindung, die die App gerade schließt (sonst gelegentlich 502).
- **Größenlimits am Ingress:** Die App nimmt je Anfrage höchstens 1 MiB an
  (`HERD_MAX_BODY_BYTES`), Anhänge bis 25 MiB (`HERD_ATTACHMENT_MAX_BYTES`, nur
  `POST /api/pages/<id>/attachments`) und Importe bis 100 MiB (`HERD_IMPORT_MAX_BYTES`,
  nur `POST /api/spaces/<id>/import`). Ein Ingress davor muss mindestens das größte
  davon durchlassen, sonst antwortet er vor der App mit 413: ingress-nginx
  `nginx.ingress.kubernetes.io/proxy-body-size: 100m` (Standard 1m; so in
  `ci/production-values.yaml`), nginx `client_max_body_size 100m`. Die App prüft ihre
  Grenzen je Route selbst. Ein WebSocket-Frame der Live-Bearbeitung hat höchstens
  5 MiB + 64 KiB (ein ganzer Live-Zustand). Während der Körper eines Uploads oder Imports ankommt, hält die App keine
  Datenbankverbindung; kommt `HERD_BODY_READ_TIMEOUT_SECONDS` (Standard 30) lang kein
  weiteres Stück an oder dauert der ganze Körper länger als
  `HERD_BODY_TOTAL_TIMEOUT_SECONDS` (Standard 900), antwortet sie 408 `request.timeout`.
- **NetworkPolicy** ist standardmäßig aus. Eingeschaltet lässt ein leeres
  `networkPolicy.internalFrom` niemanden an Port 9090 außer dem Collab-Prozess, also
  auch Prometheus nicht: Prometheus dort eintragen. Den Collab-Prozess (Port 1234)
  erreichen nur die API-Pods; er selbst darf nur zu DNS und Port 9090 der API. Mit externer Datenbank braucht es eine Egress-Regel zu
  ihr (`networkPolicy.egress`), für KI-Anbieter `networkPolicy.aiEgress` (API und
  Worker), für OIDC-Anbieter `oidc.egress` (nur API), für die Offsite-Sicherung
  `backup.offsite.egress` (nur der Backup-Job).
- **Image nur für linux/amd64.** arm64 würde Cross-Builds der Node- und uv-Stufen
  brauchen.
- **Trivy** prüft das Image mit `ignore-unfixed`: Nicht behebbare CVEs der
  Debian-Basis lassen die CI nicht scheitern; behebbare HIGH/CRITICAL schon.
- **Werkzeugversionen der CI** (helm, kubeconform, promtool, pip-audit, uv) sind mit
  Prüfsummen festgelegt und werden von Hand angehoben; Renovate erfasst sie nicht.
- **CSP** erlaubt `style-src 'unsafe-inline'`, weil Radix (react-remove-scroll) ein
  `<style>` mit Laufzeitwerten einfügt. Skripte bleiben auf `'self'` beschränkt. Die
  WebSocket-Verbindung der Live-Bearbeitung geht an denselben Host und fällt unter
  `default-src 'self'` (in Chromium ohne Verletzung geprüft); die CSP bleibt unverändert.
  Jede andere Antwort (API, Fehler, Downloads) trägt eine eigene, strengere CSP
  (`default-src 'none'`, `frame-ancestors 'none'`, Anhänge zusätzlich `sandbox`); nur
  Swagger UI außerhalb der Produktion hat keine ([`SICHERHEIT.md`](SICHERHEIT.md)).
- **HSTS** (`max-age=31536000; includeSubDomains`) kommt nur auf Antworten über https
  (direkt oder über `X-Forwarded-Proto` eines vertrauten Proxys) und gilt auch für
  Subdomains des Hosts, unter dem die App läuft. Läuft sie direkt unter einer Domain,
  deren Subdomains noch http brauchen, gehört sie auf eine eigene Subdomain
  (`wiki.example.com`).
- **Anmeldelast**: Die Passwortprüfung (argon2id, 64 MiB, 4 Lanes) läuft in
  Worker-Threads, höchstens `HERD_PASSWORD_HASH_CONCURRENCY` (Standard 2) gleichzeitig
  je Prozess; jede braucht 64 MiB. Höchstens `HERD_PASSWORD_HASH_QUEUE` (Standard 16)
  Anfragen je Prozess warten auf einen Platz, weitere bekommen sofort 429
  (`server.busy`, `Retry-After: 1`). Wartende und prüfende Anfragen halten keine
  Datenbankverbindung und keine Sperre. Vor dieser Änderung (im Event-Loop) schaffte ein Pod
  auf der Messmaschine rund 15 Anmeldungen je Sekunde (siehe
  [Steckbrief](../STECKBRIEF.md)); neu gemessen ist das nicht.
- **Größe des Anfragekörpers**: höchstens `HERD_MAX_BODY_BYTES` (Standard 1048576,
  1 MiB) je Anfrage, für jeden Pfad; größere bekommen 413 (`request.too_large`), bevor
  irgendetwas den Körper puffert: sofort bei zu großem `Content-Length`, sonst (chunked)
  beim Lesen ab dem ersten Teil über der Grenze. Ein Ingress davor darf größer oder
  gleich eingestellt sein (ingress-nginx: `proxy-body-size`, Standard 1m); im Chart über
  `api.env` setzbar.
- **Anhänge**: Dateien liegen unter `HERD_DATA_DIR` (Standard `/data`; für die lokale
  Entwicklung auf ein beschreibbares Verzeichnis setzen), je Organisation und Inhalt
  einmal (`attachments/<org_id>/<sha256>`). Mehrere API-Replikas brauchen dasselbe
  Volume (Compose: `app-data`, Helm: `<release>-data`, siehe oben). Mit
  `HERD_STORAGE=s3` liegen sie stattdessen in einem S3-kompatiblen Bucket
  (`HERD_S3_ENDPOINT`, `HERD_S3_REGION`, `HERD_S3_BUCKET`, `HERD_S3_PREFIX`,
  `HERD_S3_ACCESS_KEY_ID`, `HERD_S3_SECRET_ACCESS_KEY[_FILE]`; Compose `compose.s3.yml`, Helm `s3.*`; Umzug mit `python -m app.ops
  storage copy --to s3`, siehe [`docs/SICHERUNG.md`](SICHERUNG.md#anhänge-in-s3)). Das Image legt
  `/data` mit dem Besitzer 10001 an, damit ein neues benanntes Volume dort beschreibbar
  ist; das Wurzeldateisystem bleibt nur lesbar. Ein Anhang hat
  höchstens `HERD_ATTACHMENT_MAX_BYTES` (Standard 26214400, 25 MiB); nur die
  Upload-Route nimmt so große Körper an, ein Ingress davor muss dort ebenso viel
  zulassen (ingress-nginx: `proxy-body-size`). Ein Upload wird bis 1 MiB im Speicher,
  darüber in einer temporären Datei unter `HERD_DATA_DIR/tmp` zwischengespeichert
  (nicht `TMPDIR`, das in Compose ein `tmpfs` im Arbeitsspeicher ist). Die Dateien sind
  namenlos oder sofort gelöscht; was trotzdem liegen bleibt, entfernt der Start, sobald
  es älter als 24 Stunden ist. Erlaubt sind PNG, JPEG, GIF, WebP, PDF, TXT, Markdown, CSV,
  JSON, HTML, DOCX, XLSX, PPTX und ZIP, erkannt am Inhalt; SVG wird abgelehnt, HTML nur
  als Download ausgeliefert (`application/octet-stream`, nie angezeigt; die Regel in
  [WIKI.md](WIKI.md#versionen-papierkorb-tags-anhänge-suche)). Der Worker wandelt
  Text-, Markdown-, CSV-, HTML-, PDF- und Office-Anhänge in Markdown um und schreibt sie dafür kurz
  nach `HERD_DATA_DIR/tmp`; im Chart hat er dort ohne gemeinsamen Dateien-Speicher ein
  eigenes `emptyDir` ([WIKI.md](WIKI.md#anhänge-als-markdown-seit-m5-rest)).
  Scans und Tabellen in PDFs liest die wahlfreie Rolle `convert`, ein eigener Container
  mit etwa 5 GiB Speicher (Einstellungen, Modelle, Alarm:
  [WIKI.md](WIKI.md#pdf--und-office-dateien-die-rolle-convert)).
  Eine Datei wird erst gelöscht, nachdem die Transaktion, die ihren letzten Anhang
  gelöscht hat, abgeschlossen ist; scheitert das Löschen danach, bleibt die Datei
  ungenutzt liegen (nie ein Anhang ohne Datei).
- **Import und Export**: Ein Bereich lässt sich als Markdown-ZIP exportieren (eine
  `.md` je Seite mit Front Matter `title`, `status`, `tags`, Anhänge unter
  `_attachments/`) und wieder importieren (Recht `space.manage`). Die ZIP-Datei darf
  gepackt höchstens `HERD_IMPORT_MAX_BYTES` (Standard 104857600, 100 MiB) groß sein
  (auch hier den Ingress anpassen), höchstens 2.000 Einträge und 200 MB entpackt
  enthalten; Einträge mit `..`, absolutem Pfad oder als Symlink werden übersprungen.
  Ein Import läuft in einer Transaktion; 2.000 Seiten brauchen gemessen etwa 11 s
  (ohne Anhänge, lokales PostgreSQL), ein Ingress-Timeout muss das abdecken.
  Import und Export nutzen dieselben temporären Dateien unter `HERD_DATA_DIR/tmp`.
  Der Export listet in
  `_attachments/manifest.json`, welcher Anhang jede Datei war; der Import lässt Links
  `/api/attachments/<id>` auf mitgebrachte Anhänge auf die neuen zeigen. Links auf
  andere Anhänge (nicht im Archiv, beim Import abgelehnt, anderer Host) bleiben.
- **Wiki-Diff**: Ein Vergleich zweier Seitenversionen vergleicht höchstens
  `HERD_DIFF_MAX_LINES` (Standard 20000) Zeilen, beide Versionen zusammen; darüber
  antwortet die API mit 422 (`page.diff_too_large`). Die Rechenzeit wächst mit den
  Zeilen und läuft in einem Worker-Thread.
- **Sitzungen und zweiter Faktor (seit M9b):** Eine Sitzung gilt höchstens
  `HERD_SESSION_TTL_HOURS` (168) und endet schon nach `HERD_SESSION_IDLE_HOURS` (24;
  `0` = aus) ohne Nutzung; Anfragen, die ein Tab ohne Eingabe von selbst stellt, zählen
  nicht (Chart `api.sessionIdleHours`). Jede Person sieht und beendet ihre Sitzungen im
  Profil („Angemeldete Geräte“). TOTP ist freiwillig; für eine Person mit TOTP
  antwortet `POST /api/auth/login` mit 202, die Sitzung öffnet erst
  `POST /api/auth/login/second-factor`. 10 falsche Codes in 24 Stunden sperren den
  zweiten Faktor für eine Stunde. TOTP braucht `HERD_SECRET_KEY`. Einzelheiten:
  [`docs/ANMELDUNG.md`](ANMELDUNG.md).
- **Wartungsmodus (seit M9b):** Während eines Einspielens antworten `/api/*` und `/mcp`
  mit 503 `maintenance.active` (`Retry-After: 30`), außer `GET /api/maintenance`; die
  Oberfläche zeigt eine Wartungsseite, der Worker pausiert, die Live-Bearbeitung
  schließt mit 4503. Hängt die Wartung nach einem Abbruch, beendet sie
  `python -m app.ops maintenance off` ([`docs/SICHERUNG.md`](SICHERUNG.md#einspielen-in-eine-laufende-installation-wartungsmodus)).
  Sicherungen in der Verwaltung brauchen `HERD_BACKUP_DIR` auch in API und Worker;
  hochgeladene Archive dürfen höchstens `HERD_BACKUP_UPLOAD_MAX_BYTES` (2 GiB) groß
  sein, ein Proxy davor muss das durchlassen.
- **Internes Token wechseln (seit M9b):** Die API nimmt während eines Wechsels auch
  `HERD_INTERNAL_TOKEN_PREVIOUS` (oder `…_PREVIOUS_FILE`); Ablauf in
  [`docs/WIKI.md`](WIKI.md#internes-token-wechseln).
- **Anmeldelimits**: je Client-Adresse `HERD_LOGIN_IP_RATE_LIMIT_PER_MINUTE` (Standard
  30) Versuche je Minute, gleich mit welcher E-Mail; je Adresse und E-Mail
  `HERD_LOGIN_RATE_LIMIT_PER_MINUTE` (Standard 5) fehlgeschlagene Versuche; es zählen
  nur abgeschlossene Fehlversuche, gleichzeitige richtige Anmeldungen kommen alle
  durch (ein Versuch wartet höchstens 5 s, bis die laufenden entschieden sind). Eine
  IPv6-Adresse zählt dabei mit ihrem /64-Präfix (ein Anschluss hat meist ein ganzes
  /64), eine IPv4-Adresse für sich; das Audit-Log hält die volle Adresse fest. Die
  Client-Adresse stimmt nur, wenn der Reverse Proxy in `HERD_FORWARDED_ALLOW_IPS`
  steht; sonst teilen sich alle Clients die Adresse des Proxys.
- **Einrichtungscode**: Falsche Codes des Einrichtungsassistenten (`/setup`, nur solange
  es noch niemanden gibt) zählen ebenso je Client-Adresse, höchstens
  `HERD_LOGIN_IP_RATE_LIMIT_PER_MINUTE` (Standard 30) je Minute, darüber 429
  `setup.limited`, auch für den richtigen Code; eine Grenze über alle Adressen gibt es
  bewusst nicht. Steht der Reverse Proxy nicht in `HERD_FORWARDED_ALLOW_IPS`, gibt er
  die Adresse der Menschen nicht weiter, und alle zählen als die Adresse des Proxys: Wer
  dann 30 falsche Codes in der Minute schickt, hält auch die Betreiberin mit dem
  richtigen Code draußen. Abhilfe: den Proxy in `HERD_FORWARDED_ALLOW_IPS` eintragen (der
  Docker-Server-Stack vertraut den privaten Netzen schon) oder die erste Person über
  `HERD_BOOTSTRAP_ADMIN_*` anlegen.
- **Schreibgrenze je Person (seit M9b):** je Person und Minute höchstens
  `HERD_WRITE_RATE_PER_MINUTE` (Standard 120) Schreibvorgänge an Inhalten (Seiten,
  Nachrichten, Reaktionen, Tickets, Vorschläge, Tags, Kalender) und getrennt davon
  `HERD_UPLOAD_RATE_PER_MINUTE` (Standard 30) Uploads (Anhänge, Kopien einer Drive-Datei
  als Anhang, Importe); gezählt in PostgreSQL über alle Knoten, darüber 429 `rate.limited`
  mit `Retry-After`. Ein Agent hat seinen eigenen Zähler, ebenso groß; ein Werkzeug
  darüber schreibt nichts und meldet `rate.limited`. Lesen, Lesemarken, Verwaltung und
  Einstellungen zählen nicht. Die Lasttest-Mischung (200 Personen) bleibt weit darunter;
  Skripte, die in Massen anlegen (Demo-Daten, `loadsetup.py`), warten bei 429 die genannte
  Zeit ab. Metrik `herd_rate_limited_total{area}` (`write`, `upload`); Chart
  `writeLimit.perMinute`, `writeLimit.uploadsPerMinute`. Einzelheiten:
  [`SICHERHEIT.md`](SICHERHEIT.md).
- **Virenscan (optional, seit M9b):** `HERD_CLAMAV_ADDRESS` (`host:port` eines eigenen
  `clamd`, nicht mitgeliefert; Chart `virusScan.clamavAddress`, Freigabe im Netz
  `virusScan.egress`) prüft Anhänge, Wiki- und Skill-Importe vor dem Speichern (nicht
  hochgeladene Sicherungsarchive); Fund 422, Scanner
  nicht verfügbar 503 (fail closed). Leer (Standard): kein Scan. Einzelheiten:
  [`WIKI.md`](WIKI.md).
- **Worker und Outbox (seit M3):** Jede ändernde Aktion schreibt in ihrer Transaktion
  ein Ereignis (nur IDs) in `event_outbox`; der Worker verteilt es an Benachrichtigungen,
  Systemmeldungen der Seiten- und Ticket-Diskussionen und die Live-Zustellung. Bis M7 ohne DBOS (Plan
  M3, Entscheidung 1). `HERD_ROLE=worker` hat nur den internen Port (`/ready` meldet, ob
  seine Schleife läuft, die Datenbank erreicht und innerhalb von vier Zeitgrenzen
  vorankommt); `HERD_ROLE=all` enthält den Worker und teilt
  mit ihm den Datenbank-Pool. Jeder Handler arbeitet eine eigene Bahn ab (seit Review M4
  P3): Ein hängender Handler hält die anderen nicht auf, ein Stapel ist eine Transaktion,
  ein Worker schafft gut 400 Ereignisse je Sekunde. Er braucht dafür bis zu eine
  Datenbankverbindung je Handler (zurzeit fünf) plus Verteilen, Metriken und LISTEN; ein
  Datenbank-Limit `max_connections` muss das je Worker-Replika einplanen. Mehrere Worker
  sind sicher (getrennte Zeilen, Zustellung mindestens einmal, Wirkung genau einmal,
  idempotente Handler). Ohne laufenden Worker gehen keine Nachrichten
  verloren, aber nichts kommt live an, Benachrichtigungen und Systemmeldungen bleiben aus,
  bis ein Worker läuft. Jeder Handler-Aufruf hat eine Zeitgrenze
  (`HERD_WORKER_HANDLER_TIMEOUT_SECONDS`, Standard 30 s; auch als `lock_timeout` und
  `statement_timeout` der Transaktion); eine Überschreitung zählt als gescheiterter
  Versuch. Scheiternde Handler werden je Ereignis mit Wartezeit (bis 5 Minuten)
  wiederholt, nach 10 Versuchen aufgegeben (`outbox.failed`). Metriken (nur von Prozessen mit Worker,
  alle 10 s aus der Datenbank): `herd_outbox_pending`,
  `herd_outbox_oldest_pending_seconds`, `herd_outbox_failed`,
  `herd_worker_last_pass_timestamp_seconds`, dazu
  `herd_outbox_dispatch_total{handler,result}`. Verteilte Ereignisse werden nach 7 Tagen
  gelöscht. Einzelheiten: [`docs/NACHRICHTEN.md`](NACHRICHTEN.md#worker-und-outbox).
- **Live-Zustellung (SSE) hinter Ingress oder Reverse Proxy:** `GET /api/stream` bleibt
  offen, solange der Tab offen ist. Der Proxy darf die Antwort nicht puffern oder
  komprimieren (die App sendet `X-Accel-Buffering: no`), sein Lese-Timeout muss über den
  15 s des Heartbeats liegen (empfohlen 1 h, ingress-nginx
  `nginx.ingress.kubernetes.io/proxy-read-timeout: "3600"`). Zum Browser HTTP/2, sonst
  belegt jeder Tab eine der 6 HTTP/1.1-Verbindungen je Host. Je Anmeldung höchstens 5
  und je Person höchstens 10 Verbindungen **je API-Prozess** (429
  `live.too_many_streams`); hinter einem Load Balancer gelten die Grenzen je Pod. Sticky
  Sessions sind nicht nötig: Jeder API-Pod lauscht mit einer eigenen Datenbankverbindung
  (außerhalb des Pools) auf `herd_live` und prüft je Stapel angekommener Ereignisse (bis
  200) mit höchstens zwei Abfragen, wer was sehen darf. Liegt das älteste wartende
  Ereignis länger als `HERD_LIVE_MAX_LAG_SECONDS` (Standard 5 s) zurück, verwirft der Pod
  die Warteschlange und schickt allen `resync` (Metriken `herd_live_queue_depth`,
  `herd_live_delivery_lag_seconds`, `herd_live_resyncs_total{reason}`). Bei SIGTERM beendet die API ihre
  Verbindungen zuerst, die Browser verbinden sich nach 5 s neu und laden nach; verpasste
  Ereignisse werden nicht nachgespielt. Beispiele:
  [`docs/NACHRICHTEN.md`](NACHRICHTEN.md#betrieb-hinter-einem-reverse-proxy).
- **Datenbankverbindungen:** Zum Pool kommt je API-Prozess eine dauerhafte
  LISTEN-Verbindung, je Worker eine weitere (Worker: zwei aus dem Pool während einer
  Verteilung). `max_connections` der Datenbank danach bemessen.
- **Live-Zustellung bei geänderten Rechten (M3):** Wer in einen Bereich aufgenommen, aus
  ihm entfernt oder in der Rolle geändert wird (direkt oder über eine Gruppe), bekommt
  sofort `access.changed` (ohne IDs) und lädt neu; die Teilnehmenden einer
  Direktnachricht, in die die Verwaltung Einsicht nimmt, bekommen sofort `dm.inspected`.
  Der Browser fasst Aktualisierungen 250 ms lang zusammen. Die Art eines Bereichs
  (offen/Team) ändert sich nie.
- **Einsicht in Direktnachrichten** (`dm.inspect`, nur Inhaber und Administratoren):
  Begründung 10 bis 500 Zeichen, 60 Minuten, nur lesend, nur für die Person, die sie
  begonnen hat; Audit `dm.admin_lookup` (Liste der Gespräche einer Person) und
  `dm.admin_access` (mit Begründung). Sonst haben Administratoren in fremden
  Direktnachrichten kein Recht, auch nicht in der Suche.
- **Administratoren in fremden Bereichen, ohne Vermerk in Listen:** Wer einen Team-
  oder persönlichen Bereich, dem sie nicht angehört, beim Namen öffnet (eine Seite, ein
  Ticket, ein Kanal, eine Suche mit `space_id`), wird vermerkt (`space.admin_access`,
  einmal je Admin, Bereich und Tag). Listen über alle Bereiche vermerken nichts (eine
  Entscheidung seit M1, `tests/test_audit.py`): Die globale Suche
  (`GET /api/search` ohne `space_id`) zeigt einer Administratorin Titel und Ausschnitte
  von Seiten, Nachrichten und Tickets solcher Bereiche, die Ticketliste
  (`GET /api/tickets`) deren Titel, ohne Eintrag im Audit. Kalender, Drive und Mail
  zeigen in Listen nur die eigenen Bereiche (Gesamt-Review G1-1; ob Suche und
  Ticketliste ebenso werden, ist eine offene Produktfrage).
- **Tickets (seit M4):** Schlüssel mit festem Präfix `HC`, Nummern je Organisation
  fortlaufend. Tickets werden nicht gelöscht, sondern verworfen (Status der Kategorie
  `cancelled`); mit ihrem Bereich verschwinden sie. Ein unsichtbares Ticket antwortet
  über seine Nummer genau wie eine freie Nummer (404 `ticket.not_found`). Kein Ticket
  schreibt in Kanäle oder Direktnachrichten. Ein Worker verarbeitet hier rund 90
  Ereignisse je Sekunde; Massenanlagen über die API (über 40 Tickets je Sekunde
  dauerhaft) lassen die Outbox wachsen, Systemmeldungen kommen dann später
  ([Steckbrief](../STECKBRIEF.md#tickets-m4)). Keine neuen Einstellungen. Einzelheiten:
  [`docs/TICKETS.md`](TICKETS.md#betrieb).
- **Sprints und Boards (seit M4b):** zwei Migrationen, beide nur erweiternd (Tabelle
  `sprint`, `work_item.sprint_id`, `work_item.status_changed_at` mit Trigger); keine neuen
  Einstellungen. Das Abschließen eines Sprints ist eine Transaktion mit einem Ereignis je
  verschobenem Ticket; der Worker arbeitet sie in der Bahn der Systemmeldungen ab,
  andere Handler warten nicht darauf (gemessen im
  [Steckbrief](../STECKBRIEF.md#sprints-und-boards-m4b)). „Seit dem letzten
  Arbeitstag“ rechnet in UTC, Montag bis Freitag.
- **Nachrichteninhalte** und Titel oder Beschreibungen von Tickets stehen nie im Log, in
  `NOTIFY`-Nutzlasten, in Ereignissen der Outbox oder in Metrik-Labels; Live-Ereignisse
  tragen nur IDs.

## Freigaben und Updates

Eine Freigabe ist ein Tag `vX.Y.Z` (`.github/workflows/release.yml`); er veröffentlicht
das Image `ghcr.io/<owner>/to-herd-cats-ai:X.Y.Z` und `:X.Y` und das Chart als OCI unter
`ghcr.io/<owner>/charts`. Das Abbild der Rolle `convert`,
`ghcr.io/<owner>/to-herd-cats-ai-convert` mit denselben zwei Tags, folgt, sobald
genau dieses Abbild auf dem Runner echte Dateien umgewandelt hat, in einem Job ohne das
Recht zu veröffentlichen; ein zweiter lädt es hoch, wenn seine Kennung dieselbe ist. Tag, Version in `backend/pyproject.toml` und `version` und
`appVersion` des Charts müssen gleich sein, und der Docker-Server-Stack (`docker-compose.yml`,
`.env.example`) muss als Standard `latest` nennen, das die Freigabe neben `X.Y.Z` und
`X.Y` veröffentlicht (`deploy/helm/scripts/check-chart-version.sh`).
Getaggt wird nur auf Jans Wort. Der Stand 1.0.0 ([`docs/RELEASE-1.0.0.md`](../RELEASE-1.0.0.md))
wurde nie getaggt: Jan hat am 18.11.2026 entschieden, dass der Tag erst kommt, wenn die
ganze App fertig ist. Die erste veröffentlichte Freigabe ist darum **1.1.0**
([`docs/RELEASE-1.1.0.md`](../RELEASE-1.1.0.md), Schlusspaket Entscheidung 18): Ihr Tag
`v1.1.0` steht seit dem 24.12.2026 auf dem Commit `f1d3b02`. Der von **1.2.0**
([`docs/RELEASE-1.2.0.md`](../RELEASE-1.2.0.md)) steht seit dem 25.12.2026 auf `4495eff`.
Der von **1.3.0** ([`docs/RELEASE-1.3.0.md`](../RELEASE-1.3.0.md)) steht seit demselben Tag
auf `6fc2d11`, der von **1.4.0** ([`docs/RELEASE-1.4.0.md`](../RELEASE-1.4.0.md)) seit dem
26.12.2026 auf `ee5948a`, der von **1.5.0** ([`docs/RELEASE-1.5.0.md`](../RELEASE-1.5.0.md)) seit dem
31.12.2026 auf `3a7cb11`, der von **1.6.0** ([`docs/RELEASE-1.6.0.md`](../RELEASE-1.6.0.md)) seit dem
01.01.2027 auf `86e92ce`. Die nächste ist **1.7.0**
([`docs/RELEASE-1.7.0.md`](../RELEASE-1.7.0.md)):
Versionen und Chart stehen darauf, `RELEASED` nennt `f6c1b8d3e9a2`; den Tag `v1.7.0` setzt
Jan auf den Commit von `main`, der sie trägt. Was danach dazukommt, sammelt
[`docs/RELEASE-NEXT.md`](../RELEASE-NEXT.md).

**Vor dem Taggen, von Hand:**

1. `backend/alembic/RELEASED` auf die Head-Revision setzen
   (`cd backend && uv run alembic heads`) und mit in den Commit nehmen, den der Tag
   trägt. `release.yml` setzt es nicht, prüft es aber: Nennt die Datei am Tag nicht den
   einen Head (`python -m scripts.check_migrations --require-released-head`), bricht die
   Freigabe ab, bevor etwas veröffentlicht wird.
2. Die vier Bibliotheken des Abbilds `convert` nachsehen, die kein Scanner nennt
   (`Dockerfile.convert`): Tesseract, Leptonica und `tini` auf eine neuere Fassung mit
   Sicherheitskorrekturen (Fassung, Hash und Lizenztext gehören zusammen), libxslt auf
   eine offene Debian-Meldung (die Quelle kommt beim Bau von Debian, es braucht nur einen
   frischen Bau; `/app/licenses/convert/besides/libxslt-SOURCE.txt` im Abbild nennt die Fassung).
3. Versionen anheben (pyproject, `Chart.yaml` `version` und `appVersion`), alle
   Prüfbefehle grün, dann taggen. Der Docker-Server-Stack folgt von selbst: Sein Standard
   ist `${HERD_IMAGE_TAG:-latest}`, und `release.yml` schiebt jede Freigabe auch als
   `latest`.

**Migrationsregel:** Ab einer Freigabe sind Migrationen nur erweiternd, damit ein Pod
der vorigen Version mit dem neuen Schema weiterläuft (`/ready` bleibt bereit, wenn die
Datenbank auf einer neueren, unbekannten Revision steht). `scripts/check_migrations.py`
lehnt in jeder Revision nach `RELEASED` Löschen, Umbenennen und Typwechsel ab
(`drop_*`, `rename_table`, `alter_column(type_=…/new_column_name=…)`, `op.execute` mit
`DROP`/`RENAME`). Zurückbauen geht frühestens eine Freigabe später, in einer Revision mit
`contract_of = "<Revision>"`, und nur für eine Revision, die schon zur Freigabe gehört.
Genau ein Head. **Es migriert immer nur ein Prozess zugleich** (der Migrations-Job, bzw.
der eine Container mit Rolle `all`): Ein zweites `alembic upgrade`, das auf die
Schemasperre wartet, endet mit dem gleichzeitigen Indexbau `CONCURRENTLY` in einem
Deadlock, und einer der beiden bricht ab (Gesamt-Review G3-3).

**Update einer Installation:**

1. Vorher sichern: `python -m app.ops backup run` (Compose:
   `docker compose exec backup python -m app.ops backup run`; Kubernetes: einen Job aus
   dem CronJob erzeugen, `kubectl create job --from=cronjob/<release>-backup …`).
2. Image bzw. Chart-Version wechseln. Compose: Das Image wird aus dem Checkout
   gebaut, keine Registry hält es. Also die Quellen der Freigabe holen (`git fetch --tags && git
   checkout vX.Y.Z`), dann in `deploy/compose` `docker compose up -d --build --wait`
   (der App-Container migriert beim Start); ein `docker compose pull` allein brächte
   nichts Neues. Docker-Server-Stack: `HERD_IMAGE_TAG` setzen oder leer lassen und neu
   bereitstellen (die Dienste holen das Image bei jeder Bereitstellung). Helm: `helm upgrade` (der
   Migrations-Job läuft vor den Pods bzw. als Job der Revision, siehe
   [Betriebshinweise](#betriebshinweise)). Worker zuerst ersetzen, wenn sie getrennt
   laufen.
3. Zurück zur vorigen Version geht es nur mit dem Archiv aus Schritt 1; die Schritte
   stehen im nächsten Abschnitt.

### Zurück auf die vorige Version

Brachte das Update eine Migration (die Freigabenotiz sagt es), startet die vorige Version
mit der neuen Datenbank nicht mehr. Zurück geht es nur mit der Sicherung von **vor** dem
Update, und einspielen muss sie die **vorige** Version: Die neue würde das Archiv beim
Einspielen auf ihren eigenen Stand heben, und `--replace` täte dasselbe. Was seit dem
Update entstanden ist, enthält diese Sicherung nicht.

1. Solange die neue Version noch läuft, den jetzigen Stand sichern (`backup run` wie oben).
   Danach geht es nicht mehr: Die vorige Version sichert eine neuere Datenbank nicht
   (`backup.schema_ahead`).
2. App und Sicherung anhalten: `docker compose stop app backup`.
3. Die vorige Version einstellen, ohne sie zu starten. Docker-Server-Stack: ihre Nummer in
   der `.env` eintragen (etwa `HERD_IMAGE_TAG=1.6.0`). Compose-Referenz: `git checkout
   v1.6.0`, dann in `deploy/compose` `docker compose build`.
4. Die Datenbank leeren, das Archiv von vor dem Update prüfen und einspielen, wie in
   [`SICHERUNG.md`](SICHERUNG.md#ablauf-in-compose) ab „Datenbank leeren“ bzw. in
   [`DOCKER-SERVER.md`](DOCKER-SERVER.md#wiederherstellen) in Schritt 5 beschrieben. Dessen
   Befehle laufen jetzt mit der vorigen Version.
5. Starten: `docker compose up -d`.

In Kubernetes ebenso: nach dem Anhalten zuerst das Image des Jobs, der einspielt, auf die
vorige Version setzen, danach `helm upgrade` mit dem Chart der vorigen Version.

**Einmal abgemeldet nach dem Update auf M9:** Über https heißen die Cookies seit M9
`__Host-herd_session` und `__Host-herd_oidc` (ASVS V3.3.3). Das alte Cookie
`herd_session` zählt dort nicht mehr; wer über https angemeldet war, wird nach dem
Update einmal abgemeldet und meldet sich neu an. Über reines http (zum Ausprobieren)
ändert sich nichts. Laufende Live-Bearbeitungen verbinden sich nach der neuen Anmeldung
neu; ungespeicherte Änderungen der letzten Sekunden können dabei verloren gehen, also
das Update nicht mitten in der Arbeitszeit einspielen. Ebenso neu seit M9: Ein Collab-
Prozess der vorigen Version lehnt jede Verbindung der neuen API ab (keine
Übergangsschicht); API und Collab-Prozess gehören zur selben Version.
