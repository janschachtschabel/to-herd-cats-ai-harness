# Sicherheit: Prüfung gegen OWASP ASVS 5.0, Stufe 2

[English](../SECURITY.md) · **Deutsch**

Stand 18.11.2026 (M9, Task 9; Jans Antworten und die Planung der Lücken mit Task 11
nachgetragen; der zweite Faktor mit M9b Task 16, die Lücken J7 bis J14 mit M9b
Task 18). Geprüft wurde To Herd Cats gegen den **OWASP
Application Security Verification Standard 5.0.0** (Mai 2025), Stufe 2 (L2). Jede
Anforderung der Stufen 1 und 2 hat unten eine Zeile; die Stufe 3 ist nicht geprüft.

- Quelle: die maschinenlesbare Fassung des Standards,
  <https://raw.githubusercontent.com/OWASP/ASVS/v5.0.0/5.0/docs_en/OWASP_Application_Security_Verification_Standard_5.0.0_en.csv>
  (Tag `v5.0.0`, SHA-256 `98c8fe911b9edb403af8ee05d3ce8201ecac2659e313b053890a62847cdcf680`),
  Lizenz CC BY-SA 4.0. Die Spalte „Thema“ ist eine eigene deutsche Kurzfassung, nicht der
  Wortlaut; maßgeblich ist der Text des Standards zur jeweiligen Nummer.
- Umfang: 345 Anforderungen, davon 253 in den Stufen 1 und 2 (70 L1, 183 L2).
- Ergebnis: **198 erfüllt**, **51 nicht anwendbar**, **4 Lücke** (L1: 61 erfüllt,
  9 nicht anwendbar, 0 Lücke; L2: 137 erfüllt, 42 nicht anwendbar, 4 Lücke). Mit
  M9b Task 16 (TOTP) sind V6.4.4 und V6.5.1 bis V6.5.5 erfüllt, mit M9b Task 18
  V2.4.1, V7.3.1, V7.5.1, V7.5.2, V10.2.2, V12.3.1, V13.2.1 und V13.2.2, mit M10
  Task 15 (CalDAV) V1.5.1, mit M11 (Mail) V1.3.11, das vorher nicht anwendbar war. Die vier
  übrigen Lücken sind dokumentierte Abweichungen (unten).
- `backend/tests/test_security_doc.py` prüft, dass diese Liste jede Nummer genau einmal
  enthält, nur die drei Status nutzt und jede Lücke ihrer Frage (J3, J7 bis J14) und
  entweder der Aufgabe, die sie schließt (Task 16, Task 18), oder einer dokumentierten
  Abweichung zuordnet.

Status: **erfüllt** heißt, die Anforderung ist umgesetzt und der Beleg zeigt wo (Datei,
meist auch der Test). **Nicht anwendbar** heißt, es gibt die Funktion nicht (kein LDAP,
kein GraphQL) oder sie liegt beim Betrieb (dann mit Betriebsvoraussetzung B1 bis B3).
**Lücke** heißt, es fehlt etwas; jede Lücke hat eine Frage an Jan und ist entweder für
M9b geplant (Task 16, Task 18) oder eine dokumentierte Abweichung (unten).

Pfade in den Belegen sind gekürzt: `core/`, `web/`, `ops/`, `mcp/`, `worker/` liegen unter
`backend/app/`, Modulnamen wie `auth/`, `oidc/`, `users/` unter `backend/app/modules/`,
`tests/` unter `backend/`; Dateien des Frontends (`.tsx`) unter `frontend/src/`
(meist `features/`). `datei.funktion` nennt eine Funktion in der Datei, `datei::test`
einen Test.

![Das Profil: Passwortregeln, Anmeldung mit zweitem Faktor (TOTP) und die angemeldeten Geräte mit ihrer Leerlaufzeit](../images/tour/de/29-profile.webp)

## Behoben in dieser Prüfung

Lücken, die in höchstens einem halben Tag zu schließen waren, sind behoben, jede zuerst
mit einem Test und in einem eigenen Commit:

| Anforderung | Was | Commit |
|---|---|---|
| V2.2.1 | Die Routen des Frontends (`validateSearch`) behalten keinen ungeprüften Suchparameter mehr | `security: keep no unchecked search value in any route` |
| V3.4.1, V3.4.3 | HSTS mit `includeSubDomains`; jede Antwort hat eine CSP (die API `default-src 'none'`), `base-uri 'none'` | `security: send a CSP on every answer and HSTS for subdomains` |
| V14.2.2, V14.3.2 | `Cache-Control: no-store` für `/api` und `/mcp` | `security: keep API answers out of browser and proxy caches` |
| V3.3.1, V3.3.3 | Sitzungs- und OIDC-Cookie unter https mit dem Präfix `__Host-` | `security: bind the sign-in cookies to the host with __Host-` |
| V3.3.1, V13.4.2 | Der Produktionsstart verweigert `HERD_COOKIE_SECURE=false` bei einer https-Adresse | `security: refuse a production start with insecure cookies behind https` |
| V16.5.1 | Eine 422 nennt nur Felder der API, nie gesendete Schlüssel oder Werte | `security: name only the API's own fields in a validation error` |
| V6.2.4, V6.2.11, V6.2.12 | Häufige, geleakte und kontextbezogene Passwörter werden abgelehnt | `security: refuse breached and context passwords` |
| V16.3.1 | Jeder Anmeldeversuch und jede Abmeldung hat eine Protokollzeile | `security: log every sign-in attempt and sign-out` |
| V7.2.4 | Eine Anmeldung beendet die Sitzung, die sie ersetzt | `security: end the session a sign-in replaces` |
| V11.2.2 | Passwort-Hashes mit alten Parametern werden beim Login erneuert | `security: rehash a password made with old parameters at login` |
| V7.4.3 | Das Lösen einer OIDC-Verknüpfung beendet die anderen Sitzungen der Person | `security: end the other sessions when a sign-in identity is unlinked` |
| V7.4.5 | Admins melden eine Person überall ab | `security: let administrators sign a person out everywhere` |
| V13.4.4 | Test: TRACE wird nicht unterstützt | mit diesem Dokument |

## Offene Lücken: Entscheidungen und Planung

Diese Lücken waren größer als ein halber Tag oder brauchten eine Entscheidung. J3 hat
Jan am 15.11.2026 beantwortet; J7 bis J14 sind Fragen der Sicherheitstechnik, nicht des
Produkts: Claude hat sie entschieden (Jan kann widersprechen), gebaut sind sie mit
**M9b Task 18** (Plan `docs/superpowers/plans/2026-11-15-m9-produktion.md`). Drei Teile
bleiben dokumentierte Abweichungen: MFA für lokale Passwortkonten (J3, V6.3.3), TLS
zwischen API und Collab-Prozess (J12 b, V12.3.3 und V12.3.4) und der Virenscan ohne
eingestellten Scanner (J11, V5.4.3: gebaut, aber Standard aus).

**J3 – Mehr-Faktor-Anmeldung (V6.3.3). Abweichung.** Jans Antwort: TOTP vorerst **nur
optional**, auch für Owner und Admins, ohne Pflicht. M9b Task 16 hat TOTP für
Passwortkonten als freiwilligen zweiten Faktor gebaut (`backend/app/modules/totp/`,
[`ANMELDUNG.md`](ANMELDUNG.md#zweiter-faktor-totp)) und erfüllt damit V6.4.4 und V6.5.1
bis V6.5.5 (Wiederherstellung bei Verlust, Codes nur einmal, Wiederherstellungscodes
gehasht, Seeds aus CSPRNG, Lebensdauer); für Personen mit TOTP verlangen das Anlegen von
Zugangstoken und eine Anmeldung über OIDC den zweiten Faktor ebenfalls (V6.3.4). Weil
niemand ihn einrichten muss, bleibt V6.3.3 eine **dokumentierte Abweichung von ASVS L2**
für lokale Passwortkonten.
Konten, die sich über OIDC anmelden, bekommen den zweiten Faktor vom Anbieter (Google
Workspace, Entra ID, Keycloak …); wer ASVS L2 ohne Abweichung braucht, meldet sich nur
über einen Anbieter mit Pflicht-MFA an und vergibt keine Passwörter.

**J7 – Inaktivitätsgrenze (V7.3.1). Gebaut, M9b Task 18.** Eine Sitzung galt 7 Tage,
auch wenn niemand sie nutzte. *Entscheidung:* bauen. `HERD_SESSION_IDLE_HOURS` (Standard
24, 0 = aus); die Sitzung merkt `last_used_at`, bei der Auflösung höchstens einmal je
Minute geschrieben; danach 401 `auth.session_invalid`. Die offene Live-Verbindung (SSE)
zählt nicht als Nutzung, ebenso wenig die Anfragen, die die App ohne Eingabe der Person
stellt: Nach über 60 Sekunden ohne Eingabe im Tab tragen sie `X-Herd-Unattended: 1`
(`frontend/src/lib/attention.ts`, `auth/deps.current_auth`); wer nur im Live-Editor
tippt, hält die Sitzung mit `POST /api/auth/me/touch` (höchstens alle 5 Minuten) am
Leben. Das Ende durch Inaktivität wird an der Sitzung vermerkt (Anfrage, Abmeldung oder
Worker), eine spätere längere Grenze belebt sie nicht. Einstellung in Compose, Chart und
Doku.

**J8 – Eigene Sitzungen sehen und beenden (V7.5.2). Gebaut, M9b Task 18.**
*Entscheidung:* bauen, im Profil: Liste der eigenen Sitzungen (Gerätehinweis aus dem
gekürzten User-Agent, Anmeldezeit, letzte Nutzung aus J7) mit „Abmelden“ je Sitzung und
„Alle anderen abmelden“; `GET /api/auth/me/sessions` (paginiert),
`DELETE /api/auth/me/sessions/{session_id}` und
`POST /api/auth/me/sessions/sign-out-others` (beide mit Audit).

**J9 – Erneute Anmeldung vor sensiblen Änderungen (V7.5.1). Gebaut, M9b Task 18.**
*Entscheidung:* bauen. Vor dem Verknüpfen einer neuen OIDC-Identität im Profil fragt die
App das Passwort ab; Personen ohne Passwort brauchen eine Anmeldung über einen schon
verknüpften Anbieter, die höchstens 10 Minuten alt ist (an der Sitzung gemerkt). Diese
Anmeldung verlangt vom Anbieter eine frische Eingabe (`prompt=login`, `max_age=600`,
`oidc/fresh.py`); ein `auth_time` im ID-Token muss in diesen 10 Minuten liegen. Eine
gewöhnliche Anmeldung über einen Anbieter zählt nicht, weil sie bei einer laufenden
Sitzung beim Anbieter stumm gelingen kann. *Grenze:* Ein ID-Token ohne `auth_time` gilt
als frisch; ein Anbieter, der `prompt=login` und `max_age` übergeht und kein
`auth_time` schickt, lässt also auch eine stille Anmeldung gelten. Google (die Vorlage)
schickt `auth_time` vermutlich nie.

**J10 – Anti-Automatisierung für gewöhnliche Schreibvorgänge (V2.4.1). Gebaut, M9b
Task 18.** *Entscheidung:* bauen. Eine Grenze je Person in PostgreSQL (wie
`core/ratelimit.py`) für Nachrichten, Seiten, Tickets und Uploads, großzügige Standards
(etwa 120 Schreibvorgänge und 30 Uploads je Minute), 429 `rate.limited` mit
`Retry-After`; Agenten zählen wie Personen. Der Lasttest (Task 10) darf nicht anschlagen.
Gezählt wird je Route, nie nach dem Pfad: `COUNTED` am Router oder an der Route
(`auth/write_limits.py`), Uploads tragen dazu `UPLOAD`. Jede unsichere `/api`-Route ist
gezählt oder steht mit Grund auf der Ausnahmeliste von
`tests/test_write_limit_routes.py` (Anmeldung und eigenes Konto, Lesemarken,
Verwaltung, KI-Konfiguration, Einstellungen eines Bereichs, Einrichtung von
Automationen, Entscheidungen über die Arbeit eines Agenten); eine neue Route ohne
Entscheidung lässt den Test scheitern.

**J11 – Virenscan (V5.4.3). Gebaut, M9b Task 18 (optional).** *Entscheidung:* optional
bauen. ClamAV (`clamd`, vom Betrieb als eigener Dienst betrieben und über TCP mit
`zINSTREAM` angesprochen; eigener Client in `core/virus_scan.py`, nichts gelinkt, nichts
mitgeliefert) über `HERD_CLAMAV_ADDRESS` (`host:port`), Standard leer = aus (dann wie
bisher). Ist er eingestellt, werden Anhänge, Wiki-Importe (das ganze Archiv) und
Skill-Importe (SKILL.md oder ZIP) vor dem Speichern geprüft, ohne dass dabei eine
Transaktion und damit eine Datenbankverbindung offen ist (die Rechte werden danach erneut
geprüft); ein Fund lehnt mit 422 `attachment.rejected_by_scan` ab, ein nicht
erreichbarer, mit Fehler antwortender oder nach 120 s nicht fertiger Scanner mit 503
`attachment.scan_unavailable` (fail closed); gespeichert wird dann nichts. Gezählt wird
nur das Ergebnis (`herd_virus_scans_total{outcome}`), nie Name oder Inhalt. Nicht
geprüft werden hochgeladene Sicherungsarchive (Verwaltung → Sicherungen): Nur Owner
dürfen sie hochladen, sie sind ein Datenbankabzug mit Dateien, werden wie
`backup verify` geprüft und nie an andere ausgeliefert ([`SICHERUNG.md`](SICHERUNG.md)).
Ohne eingestellten Scanner bleibt V5.4.3 eine **dokumentierte Abweichung**; das ist eine
Entscheidung des Betriebs.

**J12 – Verschlüsselung und Authentisierung im Cluster (V12.3.1, V12.3.3, V12.3.4,
V13.2.1). (a) und (c) gebaut, M9b Task 18; (b) Abweichung.** *Entscheidung:* (a) TLS zur
Datenbank: `HERD_DATABASE_SSLMODE` (libpq-Modi, gewinnt über die URL) und
`HERD_DATABASE_SSLROOTCERT` (CA-Datei) erreichen jede Verbindung der App (asyncpg über
die Engine und die LISTEN-Verbindung, `core/db_tls.py`) und `pg_dump`/`pg_restore`
(`PGSSLMODE`/`PGSSLROOTCERT`, `ops/pgtools.child_env`; mit `verify-full` ohne CA-Datei
prüfen beide gegen die CAs des Systems, die Werkzeuge mit `PGSSLROOTCERT=system`;
`verify-ca` ohne CA-Datei lehnen Start und Chart ab, weil libpq `system` nur mit
`verify-full` nimmt); im Chart `database.sslMode` und
`database.caSecret` (CA aus einem Secret, in API, Worker, Migration und Sicherung
eingehängt). Empfohlen ist `verify-full`; das mitgelieferte PostgreSQL (Test und Staging)
spricht kein TLS, das Chart lehnt mit ihm die Modi ab, die TLS verlangen (V12.3.1).
(b) API ↔ Collab-Prozess: **dokumentierte Abweichung**; die App leistet kein TLS im
Cluster, Betriebsvoraussetzung ist ein Service-Mesh mit mTLS oder die NetworkPolicy des
Charts (V12.3.3, V12.3.4). (c) Das interne Token ist rotierbar: Die API nimmt neben
`HERD_INTERNAL_TOKEN` während eines Wechsels auch `HERD_INTERNAL_TOKEN_PREVIOUS` (beide
in konstanter Zeit verglichen), der Collab-Prozess sendet nur das aktuelle; im Chart der
optionale Schlüssel `previous` im Secret des Tokens (V13.2.1, Ablauf in
[`WIKI.md`](WIKI.md#internes-token-wechseln)).

**J13 – Mix-up-Schutz für den OAuth-Client der Konnektoren (V10.2.2). Gebaut, M9b
Task 18.** OIDC war schon geschützt (eigene Rückruf-Adresse je Anbieter, `iss` im
ID-Token exakt). *Entscheidung:* bauen. Jede OAuth-App hat eine eigene Rückruf-Adresse
(`/api/ai/oauth/<id>/callback`, `oauth/callbacks.py`); eine Antwort beendet nur den
Ablauf, der mit genau dieser Adresse begann. `iss` in der Autorisierungsantwort
(RFC 9207) wird mit dem Aussteller der App verglichen, wenn der Server ihn schickt;
hat er ihn zugesagt (`authorization_response_iss_parameter_supported`, beim Ermitteln
übernommen), muss er ihn schicken. Sonst `issuer_mismatch`, und kein Code wird
eingelöst. Die gemeinsame Adresse früherer Versionen beendet nur Abläufe, die mit ihr
begannen. Bestehende Registrierungen brauchen die neue Rückruf-Adresse (Hinweis in
[`MCP.md`](MCP.md)).

**J14 – Getrennte Datenbankrollen (V13.2.2). Gebaut, M9b Task 18 (Option).**
*Entscheidung:* bauen, als Option. Eine Migrationsrolle (`HERD_MIGRATE_DATABASE_URL`)
besitzt das Schema; Migration, Sicherung und Wiederherstellung verbinden sich mit ihr.
Die Laufzeitrolle (`HERD_DATABASE_RUNTIME_ROLE`, die Rolle von `HERD_DATABASE_URL`)
bekommt am Ende jeder Migration nur Datenrechte auf alle Tabellen und Sequenzen und per
`ALTER DEFAULT PRIVILEGES` auf künftige (`core/db_roles.py`); Schemaänderungen sind ihr
verwehrt, `alembic_version` darf sie nur lesen. Compose (`compose.roles.yml`) und Chart
(`database.migrate.*`) können zwei Rollen nutzen. Im Chart und in `compose.nodes.yml`
kennen nur Migration und Sicherung die Migrationsrolle; in `compose.roles.yml` migriert
der Dienst `app` selbst und kennt ihr Passwort: Dort schützt die Trennung vor
SQL-Injection, nicht vor Code, der im Container läuft. Der Standard bleibt eine Rolle für
kleine Installationen
([`SICHERUNG.md`](SICHERUNG.md#getrennte-datenbankrollen-seit-m9b-optional)); auch
diese eine Rolle ist in den mitgelieferten Stacks kein Superuser, sondern `herd_owner`
(review M9b F2-1, [`SICHERUNG.md`](SICHERUNG.md#was-ein-archiv-ausführen-darf)).

## Betriebsvoraussetzungen und Hinweise

Einige Anforderungen erfüllt nicht die Anwendung, sondern ihr Betrieb. Sie stehen in den
Zeilen als „nicht anwendbar“ mit Verweis hierher:

- **B1 – TLS am Eingang.** TLS (1.2 oder 1.3, empfohlene Cipher Suites, öffentlich
  vertrautes Zertifikat) endet am Ingress oder Reverse Proxy. Er leitet http nur für die
  Oberfläche auf https um, nicht für `/api` und `/mcp` (dort antwortet er auf http mit
  einem Fehler oder gar nicht), und steht in `HERD_FORWARDED_ALLOW_IPS`. Mit
  `HERD_PUBLIC_URL=https://…` verlangt der Produktionsstart `HERD_COOKIE_SECURE=true`.
- **B2 – Eigener Hostname.** To Herd Cats läuft unter einem eigenen Hostnamen, den
  keine andere Anwendung teilt (Oberfläche, API und Live-Bearbeitung sind ein Ursprung).
- **B3 – Schutz der Protokolle.** Die App schreibt Protokolle nur nach stdout. Sammeln,
  Zugriffsschutz, Unveränderlichkeit und Aufbewahrung leistet die Log-Plattform des
  Betriebs, getrennt von der App.

Hinweise:

- **H1 – Vollständige Leak-Prüfung.** Neue Passwörter werden gegen die 142.518
  häufigsten Passwörter mit 10 bis 200 Zeichen aus Leak-Sammlungen geprüft (offline).
  Eine Abfrage eines vollständigen Leak-Bestands (Have I Been Pwned, k-Anonymität) wäre
  ein Aufruf nach außen bei jedem Passwortwechsel und ist bewusst nicht eingebaut; über
  OIDC angemeldete Personen betrifft das nicht.
- **H2 – Administratoren und Listen.** Das Öffnen eines fremden Team- oder persönlichen
  Bereichs beim Namen wird vermerkt (`space.admin_access`), Listen über alle Bereiche
  nicht: Die globale Suche ohne `space_id` und `GET /api/tickets` zeigen einer
  Administratorin Inhalte solcher Bereiche ohne Audit-Eintrag (Entscheidung seit M1,
  `tests/test_audit.py::test_admin_access_is_not_audited_for_lists`; Gesamt-Review
  G1-1, [`BETRIEB.md`](BETRIEB.md#betriebshinweise)).

## Vertrauensbereich Collab-Prozess

(Aus dem Steckbrief hierher verschoben; Review M2 R14, umgesetzt in M9.) Das
Sitzungs-Cookie verlässt die API nicht. Für jede Live-Verbindung stellt das Relay eine
Berechtigung aus, die nur für genau eine Seite und Generation gilt, zehn Minuten ab der
letzten Prüfung, und nur als SHA-256 gespeichert ist. Ein übernommener Collab-Prozess
kann damit nur die Seiten lesen und überschreiben, die gerade in ihm offen sind, im
Namen der dort verbundenen Personen, solange sie die Seite bearbeiten dürfen; er hält
keine Anmeldung, mit der er die öffentliche API aufrufen könnte, erreicht keine andere
Seite, und mit erfundenen oder fremden Berechtigungen beendet er keine Live-Sitzung. Im
Chart trennt die NetworkPolicy den Collab-Pod zusätzlich von der öffentlichen API; in
Compose laufen beide im selben Container ([`WIKI.md`](WIKI.md), „Berechtigungen des
Collab-Prozesses“). Offen bleibt das statische interne Token (J12).

## Eingaben und Grenzen

Jede Eingabe prüft das Backend gegen ein Pydantic-Schema (Typ, Länge, Muster,
Aufzählung, bei Änderungen keine unbekannten Felder); das OpenAPI-Dokument
(`frontend/openapi.json`) beschreibt sie vollständig, das Frontend leitet seine
Formularprüfung nur daraus ab. NUL-Zeichen werden überall abgelehnt. Grenzen, die über
einzelne Felder hinausgehen:

| Grenze | Standard | Einstellung |
|---|---|---|
| Größe eines Anfragekörpers | 1 MiB | `HERD_MAX_BODY_BYTES` |
| Anhang | 25 MiB | `HERD_ATTACHMENT_MAX_BYTES` |
| Import (ZIP) | 100 MiB gepackt, 200 MiB entpackt, 2.000 Einträge | `HERD_IMPORT_MAX_BYTES` |
| Skill (SKILL.md oder ZIP) | 10 MiB | – |
| Kalender-Import (`.ics`) | 5 MiB, 5.000 Termine, gezählte Arbeit; gelesen in einem Kindprozess mit CPU- und Speichergrenze, sonst 422 `calendar.import_too_costly` | `HERD_CALENDAR_IMPORT_MAX_BYTES`, `HERD_CALENDAR_PARSE_CPU_SECONDS` |
| PDF- oder Office-Anhang, den der Worker liest | 25 MiB, 20 s Rechenzeit, 256 MiB Adressraum, 5 Versuche; Einträge (5.000) und entpackte Größe (200 MiB) einer Office-Datei gezählt, bevor sie geöffnet wird, eine DTD abgelehnt; eine zugleich | `HERD_CONVERT_CPU_SECONDS`, sonst fest |
| Umgewandelter PDF- oder Office-Anhang (Rolle `convert`) | 25 MiB, 200 PDF-Seiten, Folien oder Blätter (eine Word-Datei hat keine zählbaren Seiten), 300 s, 4 GiB Adressraum, 5 Versuche; Einträge und entpackte Größen einer Office-Datei gezählt, bevor sie geöffnet wird; eine zugleich | `HERD_CONVERT_DOCLING_MAX_BYTES`, `HERD_CONVERT_DOCLING_SECONDS`, `HERD_CONVERT_DOCLING_MEMORY_MB` |
| Kalender-Abo (Abruf im Worker) | wie der Import, die Antwort gepackt und entpackt gezählt, Daten hinter dem Ende eines gepackten Stroms abgelehnt (`subscription.encoding`); 3 Weiterleitungen, 30 s je Schritt, 90 s insgesamt; 2 Abrufe je Worker zugleich; alle 60 Minuten | `HERD_CALENDAR_IMPORT_MAX_BYTES`, `HERD_CALENDAR_PARSE_CPU_SECONDS`, `HERD_CALENDAR_SUBSCRIPTION_MINUTES` |
| Listen | `limit` höchstens 100, Cursor | – |
| Vergleich zweier Seitenversionen | 20.000 Zeilen | `HERD_DIFF_MAX_LINES` |
| Passwort | 10 bis 200 Zeichen | – |
| Anmeldeversuche | 30 je Adresse und Minute, 5 Fehlversuche je Adresse und E-Mail | `HERD_LOGIN_IP_RATE_LIMIT_PER_MINUTE`, `HERD_LOGIN_RATE_LIMIT_PER_MINUTE` |
| Abruf eines Kalender-Feeds | 5 falsche Token je Feed und Adresse und Minute, dann für diese Adresse gesperrt (401 wie jede Ablehnung) | `HERD_LOGIN_RATE_LIMIT_PER_MINUTE` |
| Abruf eines Kalender-Feeds mit richtigem Token | 30 je Feed in 10 Minuten, sonst 429 mit `Retry-After`, ohne Körper | – |
| Kalender-Feeds | 10 nicht widerrufene je Person, sonst 409 `calendar.feed_limit` | – |
| Obsidian-Verbindungen | 10 nicht beendete je Person, sonst 409 `obsidian.connection_limit` | – |
| Aufrufe mit einem Obsidian-Schlüssel | 600 je Schlüssel und Minute, sonst 429 `obsidian.limited` mit `Retry-After` (anstelle der Schreibgrenze: ein erster Abgleich sind Tausende Schreibzugriffe) | – |
| Falsche Obsidian-Schlüssel | 30 je Adresse und Minute, dann 429 | `HERD_LOGIN_IP_RATE_LIMIT_PER_MINUTE` |
| Falsches altes Passwort im Profil | wie Fehlversuche je Person | – |
| OIDC-Starts und Rückrufe | 30 je Adresse und Minute | `HERD_OIDC_RATE_PER_MINUTE` |
| Gleichzeitiges Passwort-Hashing | 2 je Prozess, 16 wartend, sonst 429 `server.busy` | `HERD_PASSWORD_HASH_CONCURRENCY`, `HERD_PASSWORD_HASH_QUEUE` |
| Gleichzeitige Kalender-Importe | je Prozess 2 lesend und 1 schreibend, je 4 wartend (höchstens 10 s), sonst 429 `calendar.import_busy` mit `Retry-After` | – |
| `/mcp` | 120 Aufrufe je Token und Minute | `HERD_MCP_RATE_PER_MINUTE` |
| Schreibvorgänge an Inhalten (Seiten, Nachrichten, Tickets, Kalender …) | 120 je Person oder Agent und Minute, sonst 429 `rate.limited` mit `Retry-After` | `HERD_WRITE_RATE_PER_MINUTE` |
| Uploads (Anhänge, Kopien einer Drive-Datei als Anhang, Importe) | 30 je Person und Minute, getrennt gezählt | `HERD_UPLOAD_RATE_PER_MINUTE` |
| Externe Aufrufe je Lauf | 20 | `HERD_MCP_MAX_CALLS_PER_RUN` |
| Persönliche Agenten je Person | 5 | `HERD_AI_PERSONAL_AGENTS_MAX` |
| Automatisierungen je Person | 20 | `HERD_AI_AUTOMATIONS_MAX` |
| KI-Kosten | Budgets je Organisation, Person und Agent und UTC-Tag | Verwaltung, [`AGENTEN.md`](AGENTEN.md) |

Zusammenhänge zwischen Feldern (Ticket-Hierarchie, Sprint gehört zum Bereich,
Statuskategorien) beschreibt [`TICKETS.md`](TICKETS.md), Rollen und Rechte der Bereiche
[`WIKI.md`](WIKI.md); was Zeit und Geld kostet, der [Steckbrief](../STECKBRIEF.md)
(„Funktionen mit Laufzeit und Kosten“). Gewöhnliche Schreibvorgänge zählt eine Grenze
je Person und je Agent (M9b Task 18, J10; `core/write_limit.py`, `auth/write_limits.py`,
`agents/toolbox/writing.effect`): eine Anfrage zählt, bevor sie etwas tut, ein Werkzeug
in der Transaktion seines Schritts; Metrik `herd_rate_limited_total{area}`.

## Dateien

Hochgeladen werden Anhänge (Wiki, Nachrichten, Tickets), Wiki-Importe (ZIP) und Skills
(SKILL.md oder ZIP). Der Typ wird am Inhalt erkannt (Magic Bytes, Office-Formate an den
ZIP-Einträgen, Text als gültiges UTF-8) und muss zur Endung passen;
ausführbare Formate werden abgelehnt. SVG (nur als `.svg`), Ton- und Filmdateien und
Obsidians Canvas-Dateien gibt es nur zum Herunterladen, immer als
`application/octet-stream`. HTML-Dateien (seit M5 Rest Task 2, Frage F-A,
bestätigt von Jan am 18.12.2026) sind als Anhang erlaubt, aber nur zum Herunterladen: Der
Text muss ein HTML-Dokument öffnen und `.html`/`.htm` heißen, und ausgeliefert wird er
immer als `application/octet-stream` mit `Content-Disposition: attachment` (auch mit
`?inline=1`), `nosniff` und `sandbox` in der CSP, so dass er im Ursprung der App nie
ausgeführt wird (`filetypes.served_mime`; `tests/test_attachment_html.py`); die
Oberfläche verlinkt ihn nur als Download und zeigt ihn nie an. Archive werden vor dem Entpacken an ihrem
Verzeichnis geprüft (Anzahl, entpackte Größe, kein Zip64, keine Pfade nach oben).
Gespeichert wird inhaltsadressiert (`attachments/<org_id>/<sha256>` unter
`HERD_DATA_DIR`), der Dateiname ist nur Metadatum. Ausgeliefert wird jede Datei mit
`Content-Disposition` nach RFC 6266, `nosniff` und einer CSP mit `sandbox`; nur
Rasterbilder zeigt die Seite `inline`, alles andere ist ein Download.
Ein Virenscan ist optional (J11): mit `HERD_CLAMAV_ADDRESS` prüft ein `clamd` des Betriebs
Anhänge, Wiki- und Skill-Importe vor dem Speichern (Fund 422, Scanner nicht verfügbar 503;
hochgeladene Sicherungsarchive nicht, siehe J11). Einzelheiten: [`WIKI.md`](WIKI.md) (Anhänge, Import),
[`AGENTEN.md`](AGENTEN.md) (Skills).
Den Text von PDF- und Office-Anhängen liest der Worker mit reinem Python (`pypdf` und eigene
Leser über der Standardbibliothek) in einem Kindprozess ohne Einstellungen und Geheimnisse,
mit Grenzen für Zeit und Speicher (`conversion/bounded.py`); er stellt nichts dar, führt kein
Makro aus und folgt keinem Link. Die wahlfreie Rolle `convert` (M5-Rest Task 8) nutzt
Bibliotheken, die fremde Dateien in C++ lesen, und steht deshalb abseits: ein
eigenes Abbild; keine Sitzung, kein internes Token, kein `HERD_SECRET_KEY`, nur der Zugang
zur Datenbank und zur Ablage; Anhänge und Modelle nur lesbar eingehängt; in Compose ein
Netz ohne Weg hinaus (`internal`; eine S3-Ablage außerhalb der Dateien braucht zusätzlich
das gewöhnliche), im Chart nur mit `networkPolicy.enabled` kein Weg hinaus außer zu
Datenbank und Ablage. Jede Datei liest ein Kindprozess (`conversion/docling_bounded.py`)
mit geleerter Umgebung und Grenzen für Zeit, Adressraum und Dateigröße, der mit allem
endet, was er gestartet hat; Makros, Skripte und Links einer Datei werden nie ausgeführt
oder verfolgt. Das Kind läuft als derselbe Benutzer wie die Rolle, darum trennen es zwei
weitere Dinge ab (`conversion/confinement.py`): Der Prozess der Rolle ist nicht
auslesbar (sein Speicher und seine Umgebung unter `/proc` sind dem Kind verschlossen, auf
jedem Kernel), und
Landlock (ab Linux 5.13) lässt das Kind nur die Programme, die Modelle und seine Kopie der
Datei lesen, nur in sein eigenes Verzeichnis schreiben und ab Linux 6.7 keine
TCP-Verbindung öffnen. Fehlt Landlock im Kernel oder im Seccomp-Profil, schreibt die Rolle
beim Start `convert.landlock_missing` ins Log und wandelt trotzdem um: Ein von einer Datei
übernommenes Kind könnte dann jeden Anhang und eine eingehängte Passwortdatei lesen, sich
mit der Datenbank verbinden und die Einstellungen der Rolle doch lesen: Der erste Prozess
des Containers (`tini`) und seine Gesundheitsprüfung tragen dieselbe Umgebung, mit der
Adresse der Datenbank, einem darin genannten Passwort und dem geheimen Schlüssel der
Ablage. Regeln, die der Kernel kennt, aber ablehnt, findet ein Kind beim Start der Rolle;
sie stehen als `convert.landlock_refused` im Log (ein Fehler: Umgewandelt wird dann
nichts). Was ein Kind gestartet und zurückgelassen hat, auch außerhalb seiner
Prozessgruppe, endet mit ihm, binnen 5 Sekunden; was selbst dem entkommt
(`conversion.child_left`), lebt höchstens so lange wie der Container und in dessen
Grenzen. Die Modelle holt ein anderer,
einmaliger Container, jede Datei gegen einen festen Hash geprüft. Der Text gilt wie der
jedes Anhangs als nicht vertrauenswürdig.
Kalender-Importe (`.ics`, M10 Task 7b) werden ebenso gescannt, bevor eine Transaktion
wartet, und nie gespeichert: Gelesen wird die Datei nachsichtig, aber in einem
Kindprozess (`calendars/ical_bounded.py`: nur `PATH` und `LC_ALL` in der Umgebung,
CPU-Zeit und 1 GiB Adressraum begrenzt, höchstens zwei zugleich und vier wartend), der
nur geprüfte Entwürfe zurückgibt; geschrieben wird je Prozess ein Import zugleich
(`calendars/import_gate.py`); Einzelheiten in [`KALENDER.md`](KALENDER.md#import).
Kalender-Abos (M10 Task 8b) gehen denselben Weg, nur abgerufen vom Worker: die Adresse
`enc:` gespeichert und nur als Host gezeigt (sie trägt oft einen Schlüssel), der Abruf
über `core/egress.py` (private Ziele nur per `HERD_CALENDAR_ALLOWED_HOSTS`) mit eigener
Weiterleitungsschleife, ohne offene Transaktion; Fehler werden als Code gespeichert,
nie als Text der Antwort ([`KALENDER.md`](KALENDER.md#abos-icalendar-adressen)).

## Anmeldung

Wege, auf denen sich jemand gegenüber der App ausweist (es gibt keine weiteren):

| Weg | Wer | Wo | Nachweis |
|---|---|---|---|
| E-Mail und Passwort | Personen mit lokalem Passwort | `POST /api/auth/login` (mit TOTP danach `POST /api/auth/login/second-factor`) | Sitzungs-Cookie |
| OIDC (Google, allgemeiner Anbieter) | Personen mit verknüpfter Identität | `/api/auth/oidc/<Schlüssel>/…`, [`ANMELDUNG.md`](ANMELDUNG.md) | Sitzungs-Cookie |
| Zugangstoken `herd_pat_`/`herd_agt_` | Personen und externe Agenten | nur `/mcp`, [`MCP.md`](MCP.md) | `Authorization: Bearer` |
| Feed-Token `herd_cal_` | Kalenderprogramme einer Person | nur `GET /api/calendar/feeds/<id>.ics`, [`KALENDER.md`](KALENDER.md#feeds-abruf-aus-anderen-kalenderprogrammen) | HTTP Basic (Token als Passwort) |
| Obsidian-Schlüssel `herd_obs_` | Obsidian-Vault einer Person, für einen Bereich | nur `/api/obsidian/vault…`, [`OBSIDIAN.md`](OBSIDIAN.md) | `Authorization: Bearer` |
| Collab-Berechtigung `herd_cg_` | der Collab-Prozess im Namen einer Person | nur `/internal/collab/*` | `Authorization: Bearer` |
| Internes Token | Collab-Prozess, Proben | nur der interne Port | `X-Herd-Internal-Token` |

Das Sitzungs-Cookie nehmen nur die öffentliche API (mit `/api/stream`) und das Relay
`/collab` an; `/mcp` nimmt nur Zugangstoken, der Abruf eines Feeds nur sein Feed-Token
(kein Cookie, eine Ablehnung ist immer dieselbe 401 ohne Körper), der interne Port nur
das interne Token. Es gibt keine
Standardkonten: das erste Konto entsteht nur aus `HERD_BOOTSTRAP_ADMIN_EMAIL` und
`HERD_BOOTSTRAP_ADMIN_PASSWORD` oder über die [Einrichtung](#einrichtung) mit dem
Einrichtungscode, solange es keine Person gibt.

**Schutz gegen Raten.** Je Client-Adresse (IPv6 je /64) höchstens 30 Versuche je Minute,
je Adresse und E-Mail 5 Fehlversuche; gezählt in PostgreSQL über alle Knoten, ein
unbekanntes Konto kostet dieselbe Hash-Arbeit (Dummy-Hash). Es gibt keine Kontosperre,
die ein Fremder auslösen könnte: eine andere Adresse kommt weiter durch. OIDC-Starts und
Rückrufe sind je Adresse begrenzt, falsche alte Passwörter im Profil je Person, falsche
TOTP- und Wiederherstellungscodes je Person (5 je Minute) und je wartender Anmeldung
(nach 5 ist sie beendet); 10 falsche Codes in 24 Stunden sperren den zweiten Faktor für
eine Stunde (Audit, Hinweis an die Person). Diese Sperre kann nur auslösen, wer das
Passwort kennt.

**Zweiter Faktor.** Freiwillig mit TOTP (RFC 6238, eigener Code auf `hmac`), für jede
Person mit Passwort; Einzelheiten in [`ANMELDUNG.md`](ANMELDUNG.md#zweiter-faktor-totp).
Das Passwort allein öffnet dann keine Sitzung, nur eine wartende Anmeldung (5 Minuten,
einmal, an ein HttpOnly-Cookie gebunden, nur ihr Hash in PostgreSQL).

**Passwortregeln.** 10 bis 200 Zeichen, sonst keine Regeln zur Zusammensetzung; das
Passwort wird unverändert gehasht (kein Kürzen, kein Trimmen). Abgelehnt wird ein neues
Passwort (Anlegen und Ändern durch Admins, eigener Wechsel), wenn es

- ohne Groß- und Kleinschreibung in der Liste der 142.518 häufigsten Passwörter mit 10
  bis 200 Zeichen steht (`backend/app/core/common_passwords.txt.gz`, aus der
  Top-Million von Pwdb-Public, MIT, Hinweise in `common_passwords.LICENSE`):
  422 `auth.password_common`;
- ein **Kontextwort** enthält: den Produktnamen (`toherdcats`, `herdcats`), den Namen
  der Organisation, den lokalen Teil der E-Mail-Adresse und seine Teile zwischen
  Punkten, den ersten Teil ihrer Domain (`beispiel` aus `beispiel.de`), den Namen der
  Person und seine Teile; jedes Wort ab 4 Buchstaben oder Ziffern, verglichen ohne
  Groß- und Kleinschreibung, Leer- und Satzzeichen: 422 `auth.password_context`.

Passwörter laufen nicht ab. Es gibt keinen Selbstbedienungs-Reset: ein Admin setzt ein
neues Passwort, dann enden alle Sitzungen der Person.

**Föderierte Anmeldung.** Eine Identität ist `(Anbieter, sub)`; über die E-Mail
verknüpft wird nur, wenn der Anbieter für die Adresse maßgeblich ist. ID-Token werden
mit dem JWKS des Anbieters geprüft (nur RS256 und ES256), dazu `iss`, `aud`, `azp`,
`exp`, `iat`, `nbf` und `nonce`. Die App wertet `acr` und `amr` nicht aus und verlangt
für keine Funktion eine bestimmte Stärke: eine OIDC-Anmeldung zählt wie ein Faktor; ob
der Anbieter einen zweiten Faktor verlangt, entscheidet seine Verwaltung.

### Einrichtung

Eine frische Installation ohne Person öffnet unter `/setup` die Einrichtung
([`ANMELDUNG.md`](ANMELDUNG.md#die-erste-person)). Sie ist der einzige Weg ohne
Anmeldung, der ein Konto anlegt, und so gesichert:

- **Code statt offener Tür.** Wer die Adresse zuerst erreicht, kommt ohne den
  Einrichtungscode nicht weiter. Der Code sind die ersten 100 Bit von
  HMAC-SHA-256 unter einem Schlüssel, den HKDF aus `HERD_SECRET_KEY` ableitet, über eine
  zufällige Nonce in `installation_setup`; weder die Datenbank noch eine Sicherung
  enthält etwas, das die Einrichtung öffnet. Verglichen wird in konstanter Zeit
  (`setup/code.py`). Ohne `HERD_SECRET_KEY` bleibt die Einrichtung zu.
- **Raten.** Falsche Codes zählen je Client-Adresse (IPv6 je /64) wie die Anmeldung,
  `HERD_LOGIN_IP_RATE_LIMIT_PER_MINUTE` je Minute, gezählt in PostgreSQL über alle
  Knoten (429 `setup.limited`). Bei 100 Bit trägt das auch ohne Grenze über alle
  Adressen. Hinter einem Proxy zählt die Adresse nur richtig, wenn
  `HERD_FORWARDED_ALLOW_IPS` ihn nennt ([`BETRIEB.md`](BETRIEB.md#betriebshinweise)).
- **Der Code in der Ausgabe** ist eine begründete Ausnahme von „keine Geheimnisse in
  Protokollen“: Jeder Start eines API-Prozesses schreibt, solange die Einrichtung offen
  ist, zwei Zeilen `setup:` auf stdout, nie über das Logging (kein JSON-Eintrag, kein
  OTLP-Export), in keinen Fehler, kein Audit und keine Antwort (`setup/notice.py`). Nur
  wer den Server betreibt, liest diese Ausgabe, und der Code gilt nur bis zum Abschluss.
  Wer die Ausgabe der Container vor der Einrichtung an einen fremden Dienst
  weiterleitet, gibt ihn dorthin weiter: dann vorher einrichten oder die erste Person
  aus der Umgebung anlegen und `HERD_SETUP_ENABLED=false` setzen.
- **Für immer zu.** Mit der ersten Person (Einrichtung oder Umgebung) merkt sich die
  Installation den Abschluss; danach antworten die schreibenden Einrichtungsrouten 404
  `setup.not_found` vor jeder Prüfung des Inhalts, auch wenn später jede Person gelöscht
  wird. Zwei gleichzeitige Abschlüsse: einer gewinnt, der andere hört 409
  `setup.completed`. Ein Start vor der Migration öffnet nichts, bis die Tabellen da
  sind; dann holt der Prozess beim ersten Aufruf einer Einrichtungsroute, einer
  Anmeldung mit Passwort oder des Starts einer Anmeldung über einen Anbieter nach, was
  ein Start danach täte (`setup.caught_up`, unter derselben Sperre); ein leicht zu
  erratendes Passwort aus der Umgebung legt niemanden an, und er wartet weiter.
- Die neue Inhaberin durchläuft dieselben Passwortregeln wie jedes Konto; der Abschluss
  wird auditiert (`setup.completed`) und öffnet ihre Sitzung über dieselbe Übergabe wie
  die Anmeldung (`auth/handover.py`).
- Belegt in `tests/test_setup_code.py`, `test_setup_routes.py`, `test_setup_races.py`,
  `test_setup_notice.py`, `test_setup_unmigrated.py` und `test_private_path_setup.py`.

## Sitzungen

- Eine Sitzung ist ein zufälliges 256-Bit-Token im Cookie `herd_session` (unter https
  `__Host-herd_session`, `HttpOnly`, `Secure`, `SameSite=Lax`, `Path=/`); gespeichert
  ist nur sein SHA-256. Jede Anfrage löst es in PostgreSQL auf.
- **Absolute Dauer** 7 Tage (`HERD_SESSION_TTL_HOURS`, Standard 168), nie verlängert,
  auch nicht durch Nutzung. **Inaktivitätsgrenze** 24 Stunden
  (`HERD_SESSION_IDLE_HOURS`, `0` = aus; M9b Task 18, J7): Jede Anfrage merkt die
  letzte Nutzung (höchstens einmal je Minute geschrieben, ohne auf eine gesperrte Zeile
  zu warten), danach 401 `auth.session_invalid`. Das Öffnen der Live-Verbindung zählt
  nicht als Nutzung; eine schon offene Live-Verbindung liefert bis zu ihrem Ende weiter
  nur Kennungen, nie Inhalte. Das weicht von NIST SP 800-63B-4 ab (AAL2: erneute
  Anmeldung spätestens nach 24 Stunden und nach 1 Stunde Inaktivität): gewählt für ein
  Arbeitswerkzeug, das man täglich offen hat;
  ausgeglichen durch Abmelden überall durch Admins, Ende aller Sitzungen bei Passwort-
  wechsel, Deaktivierung und Lösen einer OIDC-Verknüpfung.
- **Gleichzeitige Sitzungen:** keine Höchstzahl; jedes Gerät und jeder Browser hat
  eine eigene. Eine neue Anmeldung im selben Browser beendet die vorige.
- **Föderierte Sitzungen:** die Sitzung der App ist unabhängig von der beim Anbieter.
  Sie entsteht nur nach dem Klick auf den Anbieter, gilt höchstens
  `HERD_SESSION_TTL_HOURS` und endet nicht, wenn man sich beim Anbieter abmeldet (kein
  Single Logout); danach führt die Anmeldeseite wieder zum Anbieter.
- **Ende:** Abmelden (setzt den Ablauf in der Datenbank auf jetzt), Ablauf,
  Passwortwechsel (alle anderen), Lösen einer OIDC-Verknüpfung (alle anderen),
  Deaktivieren (alle), „Überall abmelden“ in der Personenverwaltung (alle, Audit
  `user.signed_out`). Eine offene Live-Bearbeitung speichert ihre letzten Änderungen
  noch bis zu einer Stunde, lässt aber niemanden neu zu (Review M2 R2).

## Kryptografie

Inventar (eigener Code verwendet nur diese Verfahren, alle aus erprobten Bibliotheken):

| Zweck | Verfahren | Schlüssel bzw. Zufall | Code |
|---|---|---|---|
| Passwörter | argon2id, Bibliotheksstandard (RFC 9106: 64 MiB, t=3, p=4), Rehash bei neuen Parametern | Salz je Hash | `core/security.py` (`argon2-cffi`) |
| Sitzungs-, Zugangs-, Feed-, Collab-Token | 256 Bit aus `secrets`, gespeichert als SHA-256, Vergleich in konstanter Zeit | – | `core/security.py`, `tokens/values.py`, `calendars/feeds.py`, `wiki/collab_grants.py` |
| Gespeicherte Geheimnisse (`enc:`) | Fernet (AES-128-CBC, HMAC-SHA256) | aus `HERD_SECRET_KEY` per HKDF-SHA256 | `core/secrets.py` (`cryptography`) |
| OIDC `state`, `nonce`, PKCE, Bindungs-Cookie | 256 Bit aus `secrets`, S256 | – | `oidc/flow.py` |
| OAuth der Konnektoren | `state` und PKCE S256 | – | `oauth/flow.py`, `oauth/protocol.py` |
| ID-Token | RS256, ES256 prüfen | JWKS des Anbieters | `oidc/id_token.py` (PyJWT) |
| Prüfsummen, Fingerabdrücke | SHA-256 | – | Anhänge, Sicherung, MCP-Werkzeuge |
| Sicherung offsite | restic (AES-256, Poly1305) | `HERD_BACKUP_OFFSITE_PASSWORD` | `ops/offsite.py` |
| Sicherungskopien in Google Drive | AES-256-GCM in Stücken von 1 MiB, jedes an seinen Platz und das Ende der Datei gebunden | ein Wiederherstellungsschlüssel aus 160 Zufallsbits, gespeichert als `enc:`; je Datei ein eigener Schlüssel per HKDF-SHA256 mit zufälligem Salz | `ops/sealing.py` (`cryptography`) |
| Transport | TLS am Ingress (B1), https nach außen | – | `core/egress.py` |

**Lebenszyklus von `HERD_SECRET_KEY`:** ein zufälliger Wert von mindestens 32 Zeichen
(`openssl rand -hex 32`), nur in der Umgebung bzw. einem Kubernetes-Secret, nie in der
Datenbank. Rotation: neuen Schlüssel setzen, alten als `HERD_SECRET_KEY_PREVIOUS`, mit
`scripts/rotate_secrets.py` alle `enc:`-Werte neu verschlüsseln, dann den alten
entfernen ([`KI.md`](KI.md)). Das Sicherungsmanifest nennt die Schlüsselkennung, damit
eine Wiederherstellung den passenden Schlüssel findet ([`SICHERUNG.md`](SICHERUNG.md)).
Ein verlorener Schlüssel macht nur die `enc:`-Werte unbrauchbar (neu eintragen; wer
TOTP eingerichtet hat, meldet sich mit einem Wiederherstellungscode an oder lässt TOTP
von einem Admin zurücksetzen).

## Verbindungen

| Von | Nach | Protokoll | Authentisierung |
|---|---|---|---|
| Browser | Ingress → API, öffentlicher Port 8080 (`/`, `/api`, `/api/stream`) | https (B1) | Sitzungs-Cookie, CSRF-Prüfung |
| Browser | Relay `/collab` → Collab-Prozess | wss (B1), im Cluster ws | Sitzungs-Cookie am Relay, dann Collab-Berechtigung |
| MCP-Clients | `/mcp` | https (B1) | Zugangstoken |
| Kalenderprogramme | Feed `GET /api/calendar/feeds/<id>.ics` | https (B1) | HTTP Basic: Benutzer die Feed-ID, Passwort das Feed-Token (`herd_cal_…`, nur sein SHA-256 gespeichert); Fehlversuche je Adresse und je Feed begrenzt wie die Anmeldung, danach 30 Abrufe je Feed in 10 Minuten (`calendars/feed_auth.py`) |
| Obsidian-Plugin | `/api/obsidian/vault…` | https (B1); das Plugin warnt vor einer Adresse mit `http://` | Bearer-Schlüssel (`herd_obs_…`, 256 zufällige Bit, nur sein SHA-256 gespeichert) mit den Rechten seiner Person in diesem Moment, auf einen Bereich begrenzt (`obsidian/auth.py`); im Vault liegt er im lokalen Speicher des Geräts |
| Collab-Prozess | API, interner Port 9090 (`/internal/collab/*`) | http im Cluster (J12 b, Abweichung) | internes Token (rotierbar, J12 c) und Collab-Berechtigung |
| Prometheus, Kubelet | interner Port 9090 (`/metrics`, `/live`, `/ready`) | http im Cluster | keine; nur aus dem Cluster erreichbar (NetworkPolicy) |
| API, Worker, Migration, Sicherung | PostgreSQL | TLS nach `HERD_DATABASE_SSLMODE` (empfohlen `verify-full`, CA aus `HERD_DATABASE_SSLROOTCERT`; J12 a) | Passwort (`HERD_DATABASE_PASSWORD_FILE`) |
| API, Worker | KI-Anbieter, MCP-Server, OIDC-Anbieter, OAuth-Server | https über `core/egress.py` (KI optional über `HERD_AI_EGRESS_PROXY`) | Schlüssel bzw. Token des Ziels, nur an seinen Ursprung |
| Worker | Adressen der Kalender-Abos | https über `core/egress.py` (optional über `HERD_AI_EGRESS_PROXY`) | keine; ein Schlüssel steckt allenfalls in der gespeicherten Adresse |
| Worker (Abgleich), API (Kalender eines Kontos auflisten und verknüpfen) | Google Calendar API | https über `core/egress.py` (optional über `HERD_AI_EGRESS_PROXY`), keine Weiterleitungen | OAuth-Zugriffstoken der Person, nur an die Ursprünge ihres Zugangs (`calendar_sync.origin_refused` sonst, nichts gesendet) |
| Worker (Abgleich), API (Suche, Verbinden, Kalender eines Kontos) | CalDAV-Server, die Personen nennen | https über `core/egress.py` (optional über `HERD_AI_EGRESS_PROXY`); `http://` nur zu einem Host aus `HERD_CALENDAR_ALLOWED_HOSTS`; höchstens 3 Weiterleitungen, jede neu geprüft | HTTP Basic mit dem App-Passwort der Person, nur an die bestätigten Ursprünge (`calendar_sync.href_outside` sonst, nichts gesendet); die Suche über `/.well-known/caldav` ohne Zugangsdaten |
| API, Worker (Werkzeuge der Agenten) | Google Drive API, Gmail API | https über `core/egress.py` (optional über `HERD_AI_EGRESS_PROXY`), keine Weiterleitungen | OAuth-Zugriffstoken der Verbindung, nur an die Ursprünge ihres Zugangs (`google.origin_refused` sonst, nichts gesendet) |
| API, Worker (Eingang, Werkzeuge der Agenten) | IMAP- und SMTP-Server der Postfächer | TCP über `core/egress_tcp.py` (nie über den Proxy), TLS oder STARTTLS; nur Ports 993, 143, 465, 587 und öffentliche Adressen, außer für Hosts aus `HERD_MAIL_ALLOWED_HOSTS`; im Chart `mail.egress` | Benutzername und Passwort des Postfachs als `AUTH PLAIN`, nur im verschlüsselten Kanal |
| App (Rolle `all`, nur nach „Modell installieren“), das Kommando `fetch-embedding-model` | huggingface.co und seine Dateiserver | https; die App über `HERD_AI_EGRESS_PROXY`, wo gesetzt; feste Adressen einer festgelegten Fassung, jede Datei an ihrem SHA-256 geprüft | keine; nichts aus der Installation wird gesendet |
| Worker (Kopien), API (Kopien auflisten) | Google Drive API, nur für Sicherungskopien ([`SICHERUNG.md`](SICHERUNG.md#kopien-in-google-drive)) | https über `core/egress.py` (optional über `HERD_AI_EGRESS_PROXY`), keine Weiterleitungen | OAuth-Zugriffstoken der einen Verbindung (`drive.file`: nur Dateien, die die App angelegt hat), nur an Googles Ursprung; Inhalte gehen nur verschlüsselt hinaus |
| Worker | restic-Repository | Protokoll des Repositorys | `HERD_BACKUP_OFFSITE_PASSWORD` und Zugangsdaten des Speichers |
| alle Prozesse | OTLP-Collector (optional) | `OTEL_EXPORTER_OTLP_ENDPOINT` | nach Betrieb |

Ziele nach außen trägt die Verwaltung ein, mit zwei Ausnahmen aus dem Kalender:
Moderatoren eines Bereichs tragen die Adressen ihrer Abos ein, und jede Person mit
`calendar.sync` nennt den CalDAV-Server ihres Kontos (höchstens 30 solche Anfragen in
10 Minuten); seit M11 nennen Personen und Moderatoren eines Bereichs die IMAP- und
SMTP-Server ihrer Postfächer (geprüft wie oben, höchstens 10 Prüfungen je Person in
10 Minuten). Die Egress-Sperre lässt nur https zu öffentlichen Adressen zu (private
nur aus `HERD_MCP_ALLOWED_HOSTS`, `HERD_OIDC_ALLOWED_HOSTS` bzw.
`HERD_CALENDAR_ALLOWED_HOSTS`, Metadaten-Adressen nie) und folgt keinen
Weiterleitungen; Abos und CalDAV folgen höchstens drei, jede wieder durch dieselbe
Prüfung.

## Datenklassen

| Klasse | Beispiele | Schutz |
|---|---|---|
| Anmeldegeheimnisse | Passwörter, Sitzungs-, Zugangs-, Feed- und Collab-Token, internes Token, `HERD_SECRET_KEY` | Nur Hash gespeichert (argon2id bzw. SHA-256) oder nur in der Umgebung; nie in Protokollen, URLs, Fehlern oder dem Audit; Zugangs- und Feed-Token einmal angezeigt |
| Zugangsdaten Dritter | KI-Schlüssel, Client-Secrets, Token der Konnektoren; im Kalender die Adressen der Abos, CalDAV-App-Passwörter und Google-Token der Kalenderzugänge, Clientschlüssel der Google-Apps; seit M11 Passwörter der Postfächer und Google-Token für Drive und Gmail; das Google-Token der Sicherungskopien | `enc:` (Fernet) oder `env:`-Verweis; Klartext nur im Moment des Aufrufs und nur an den eingetragenen Ursprung; von einem Abo zeigt die App nur den Host, von einem Konto nie die Kennung (nur eine HMAC-Prüfsumme, `calendar_account.identity_digest`) |
| Inhalte | Seiten, Nachrichten und DMs, Tickets, Anhänge, Läufe, Skills, Gedächtnis; seit M11 Mails (nie gespeichert, nur übernommene als Ticket oder Nachricht und Entwürfe) und Titel von Drive-Verweisen | Je Organisation, Rechte in SQL gefiltert; nie in Protokollen, Outbox, `NOTIFY` oder Metriken; an KI nur nach Richtlinie und `no_ai`; Admin-Einsicht in DMs nur auditiert; Sicherungen im Volume unverschlüsselt (Datenträger des Betriebs), offsite und in Google Drive verschlüsselt |
| Personenbezogene Stammdaten | Name, E-Mail, Rollen, OIDC-Subjekt, Adressen im Audit | Je Organisation; Protokolle nennen nur IDs; Aufbewahrung nach dem Katalog `core/retention.py` |
| Betriebsdaten | Protokolle, Metriken, Traces | Nur IDs, Codes, Zahlen, Routen-Vorlagen; Pfade mit `code`/`state` sind vom Tracing ausgenommen |

## Abhängigkeiten

Alle Abhängigkeiten sind mit Hashes gesperrt (`backend/uv.lock`, die `package-lock.json`
von frontend, collab und e2e), ihre Lizenzen prüft `backend/scripts/check_licenses.py`.
Die CI führt bei jedem Lauf `pip-audit`, `npm audit --audit-level=high` und Trivy für
das Image aus. Stand 15.11.2026 (lokal ausgeführt, damals startete die CI kontoseitig
keine Jobs): `pip-audit` für die Laufzeitabhängigkeiten ohne Befund, `npm audit` in
allen drei Paketen 0 Schwachstellen. Am 19.11.2026 bestand ein Lauf der CI alle Jobs, `pip-audit`, `npm audit` und Trivy eingeschlossen (Lauf
44428037881 auf `94e4c3a`).

Das Abbild `convert` hat eine eigene Sperrdatei (`backend/convert/uv.lock`, PyTorchs
CPU-Pakete mit Hash in `torch-cpu.txt`) und eine eigene Lizenzliste (`check_licenses.py
convert`, läuft in seinem Bau); `pip-audit` liest beide in der CI, Trivy das Abbild im
Workflow Models und noch einmal in der Freigabe, bevor genau dieses Abbild hochgeladen wird
(von einem eigenen Job: Der, der es baut und ausprobiert, darf nichts veröffentlichen).
Vier Bibliotheken darin sind von Hand gebaut oder geholt, ihre Lücken nennt darum weder
`pip-audit` noch Trivy: libxslt (aus dem Quellpaket der Debian-Ausgabe des Abbilds, mit
Debians Korrekturen, in lxml gebunden), Tesseract, Leptonica und `tini` (jeweils Fassung
und Hash fest in `Dockerfile.convert`; `tini` auch im Abbild der App). Sie werden vor
jeder Freigabe von Hand geprüft ([BETRIEB.md](BETRIEB.md#freigaben-und-updates)).
Abgewogen am 23.12.2026: CVE-2026-137940 in Pillow 13.0.0 (Absturz in
`ImageMath`, noch keine behobene Fassung). Nichts in dieser Umgebung nutzt `ImageMath`,
und ein Absturz beendete den Kindprozess einer Datei; die Ausnahme der CI entfällt mit
Pillows nächster Fassung.

**Fristen (von Jan bestätigt, 16.11.2026):** eine bekannte Schwachstelle in einer
Laufzeitabhängigkeit oder dem Image wird behoben – kritisch (CVSS ≥ 9) binnen 7 Tagen,
hoch (≥ 7) binnen 30 Tagen, mittel binnen 90 Tagen, niedrig mit dem nächsten
regulären Update. Werkzeuge nur für Entwicklung und Tests (dev-Abhängigkeiten, e2e)
binnen 90 Tagen. Ohne Fix: Abwägung und Eintrag hier.

## Protokolle

![Verwaltung → Protokoll: wer wann was geändert hat, filterbar nach Person und Aktion](../images/tour/de/48-audit.webp)

Neben den Protokollen unten führt die App ein **Audit-Protokoll** in der Datenbank, das
Administratoren unter Verwaltung → Protokoll lesen.

Alle Prozesse schreiben JSON-Zeilen nach stdout (`HERD_LOG_FORMAT=json`), jede mit
`timestamp` (UTC), `level`, `logger`, `message`, `service` (`to-herd-cats-ai`),
`trace_id` und `span_id`. Ziele: nur stdout, optional Traces über OTLP. Inhalte,
Kopfzeilenwerte, Cookies, Passwörter, Token und Körper stehen nie darin.

| Ereignis | Logger | Felder |
|---|---|---|
| `http.request` (jede Anfrage) | `app.request` | Methode, Routen-Vorlage, Status, Dauer, `org_id` und `actor`, falls angemeldet, `client_trace_id` |
| `auth.sign_in` (jeder Anmeldeversuch; Warnung, wenn abgelehnt) | `app.auth` | Weg (`password`, `oidc`), Ergebnis (Wort oder Code), Client-Adresse, Anbieter, bei Erfolg `user_id` |
| `auth.sign_out` | `app.auth` | `user_id` |
| `unhandled exception` | `app.core.errors` | Ausnahme ohne gebundene Werte (Datenbankfehler ohne Parameter) |
| `db.conflict_retry` | `app.core.errors` | SQLSTATE |
| Worker, Läufe, Fälligkeiten (`runs.*`, `outbox.*`, `automations.*`) | `app.worker.*` | IDs, Codes, Zähler |
| Live-Zustellung (`live.*`) | `app.modules.messaging.*` | IDs, Codes |
| MCP, Anbieter (`mcp.tool_failed` u. a.) | `app.modules.*` | IDs, Codes |
| Kalender (`calendar.fetch_failed`, `calendar.sync_failed`, `calendar.reminder_failed`, `calendar.*_pass_failed` u. a.) | `app.worker.*`, `app.modules.calendars.*` | IDs, Codes, Fehlerart; nie eine Abo-Adresse, ein Titel oder eine Antwort des Anbieters |
| Sicherung (`backup.*`), Bootstrap (`bootstrap.*`) | `app.ops.*`, `app.modules.orgs.service` | Dateinamen, Größen, Codes, IDs |

Was jemand mit Rechten getan hat (Rollen, Personen, Einsichten in DMs, Verbindungen,
Abmelden überall), steht zusätzlich im Audit-Log der Organisation (Datenbank, lesbar nur mit dem Recht
`audit.read`). Sammlung, Schutz und Aufbewahrung der Protokolle liegen beim Betrieb
(B3).

## Anforderungen im Einzelnen


### V1 Encoding and Sanitization

| Kapitel | Nummer | Stufe | Thema | Status | Beleg |
|---|---|---|---|---|---|
| V1.1 | V1.1.1 | L2 | Eingaben nur einmal dekodieren | erfüllt | FastAPI/Starlette dekodieren Pfad, Query und JSON genau einmal vor der Pydantic-Prüfung; keine eigene Nachdekodierung (`core/nul_guard.py` prüft danach nur auf NUL). `tests/test_nul_input.py` |
| V1.1 | V1.1.2 | L2 | Kodierung erst am Ziel | erfüllt | React kodiert beim Rendern, `JSONResponse` beim Serialisieren, SQLAlchemy bindet Parameter, `core/downloads.content_disposition` kodiert Dateinamen im Header. |
| V1.2 | V1.2.1 | L1 | Kontextgerechte Ausgabekodierung | erfüllt | JSX-Textknoten, JSON, RFC-6266-Dateinamen (`core/downloads.py`); kein `dangerouslySetInnerHTML` im Frontend. `tests/test_wiki_attachments.py` |
| V1.2 | V1.2.2 | L1 | URLs sicher bauen, nur sichere Protokolle | erfüllt | Pfadparameter über openapi-fetch (kodiert); Links in Markdown nur http(s)/mailto/App-Pfade (`urlTransform` in `frontend/src/features/wiki/MarkdownContent.tsx`, `messaging/MessageMarkdown.tsx`; Tests `MarkdownContent.test.tsx`, `MessageMarkdown.test.tsx`). |
| V1.2 | V1.2.3 | L1 | JS/JSON-Injektion | erfüllt | JSON nur über `json`/`JSONResponse` bzw. `JSON.stringify`; kein dynamisch gebautes JavaScript; CSP ohne `unsafe-eval`, zod `jitless` (`frontend/src/lib/schemas.ts`). |
| V1.2 | V1.2.4 | L1 | SQL-Injektion | erfüllt | SQLAlchemy mit gebundenen Parametern; die wenigen `text(f"…")` setzen nur Konstanten oder zitierte Bezeichner ein (`ops/snapshot.py`, `audit/models.py`); LIKE mit `autoescape`/`escape` (`skills/repository.py`, `agents/past_runs_repository.py`). `tests/test_hostile_cursors.py`. Der Dump eines Sicherungsarchivs (SQL aus dem Archiv) läuft nur mit erlaubtem Inhaltsverzeichnis (`ops/dump_toc.py`), in `\restrict` und in einer Transaktion, deren Ende geprüft wird (`ops/swap.py`, `docs/SICHERUNG.md` „Was ein Archiv ausführen darf“). `tests/test_dump_toc.py`, `tests/test_swap_outcome.py`, `tests/test_review_m9b_swap_hostile_dump.py` |
| V1.2 | V1.2.5 | L1 | OS-Befehls-Injektion | erfüllt | Kindprozesse nur mit Argumentlisten, nie über eine Shell (`pg_dump`/`pg_restore`, `restic`, `node`): `app/ops/`, `app/launch.py`; kein `shell=True`/`os.system` im Code. |
| V1.2 | V1.2.6 | L2 | LDAP-Injektion | nicht anwendbar | Kein LDAP. |
| V1.2 | V1.2.7 | L2 | XPath-Injektion | nicht anwendbar | Kein XPath; XML (CalDAV, S3) wird als Baum gelesen, nie mit Ausdrücken aus Eingaben abgefragt. |
| V1.2 | V1.2.8 | L2 | LaTeX-Injektion | nicht anwendbar | Kein LaTeX-Prozessor. |
| V1.2 | V1.2.9 | L2 | Sonderzeichen in regulären Ausdrücken | erfüllt | Reguläre Ausdrücke werden nur aus Konstanten gebaut (`frontend/src/features/tickets/refs.ts`); Nutzereingaben gehen in Postgres-Volltextsuche (`websearch_to_tsquery`) oder LIKE mit Escape, nie in einen Regex. |
| V1.3 | V1.3.1 | L1 | HTML aus WYSIWYG-Editoren | erfüllt | Der Live-Editor kennt nur das Schema `collab/schema.mjs` (ProseMirror verwirft alles andere, auch eingefügtes HTML: `collab/tables.mjs`), gespeichert wird Markdown; angezeigt ohne rohes HTML (react-markdown ohne rehype-raw). HTML aus Mails und Drive-Dateien (seit M11) wird nie als HTML weitergegeben: `core/html_text.py` macht daraus Text oder maskiertes Markdown (Skripte, Stile, Formulare, Medien samt Inhalt verworfen, Links nur `https`, `http`, `mailto`, Knoten und Tiefe gezählt). `tests/test_html_text.py`, `tests/test_mail_hostile.py`. |
| V1.3 | V1.3.2 | L1 | Kein eval | erfüllt | Kein `eval`/`new Function` (zod `jitless`, CSP ohne `unsafe-eval`: `web/spa.py`, `tests/test_spa.py::test_csp_starts_from_self_and_forbids_framing`). |
| V1.3 | V1.3.3 | L2 | Daten für gefährliche Ziele bereinigen | erfüllt | Längen- und Musterprüfung aller Eingaben (Pydantic-Schemas), NUL-Sperre (`core/nul_guard.py`), Argumentlisten für Kindprozesse, Egress-Prüfung für URLs. |
| V1.3 | V1.3.4 | L2 | SVG-Inhalte | erfüllt | SVG wird nur als Datei `.svg` und nur zum Herunterladen angenommen, nie als Bild ausgeliefert (`modules/wiki/filetypes.py`, `media.py`; `tests/test_vault_filetypes.py`); HTML ist seit M5 Rest Task 2 nur als Download erlaubt und wird nie als HTML ausgeliefert (`application/octet-stream`, `attachment`, `nosniff`, CSP `sandbox`; `filetypes.served_mime`). `tests/test_wiki_filetypes.py`, `tests/test_wiki_attachments.py`, `tests/test_attachment_html.py`. |
| V1.3 | V1.3.5 | L2 | Markdown und andere Skriptsprachen | erfüllt | Markdown ohne rohes HTML und mit Link-Filter (`MarkdownContent.tsx`, `MessageMarkdown.tsx` und Tests); kein CSS/XSL/BBCode von Nutzern. |
| V1.3 | V1.3.6 | L2 | SSRF | erfüllt | Jeder Aufruf nach außen (KI, MCP, OAuth, OIDC, Kalender-Abos, verknüpfte Kalender: Google und CalDAV) geht über `core/egress.py`: https, nur öffentliche Adressen (private nur per `HERD_MCP_ALLOWED_HOSTS`/`HERD_OIDC_ALLOWED_HOSTS`/`HERD_CALENDAR_ALLOWED_HOSTS`), Auflösung beim Verbinden geprüft, keine Weiterleitungen (Abos und CalDAV: höchstens drei, jede wie die erste geprüft; CalDAV-Zugangsdaten nur an die bestätigten Ursprünge, `caldav/hrefs.within`); Google (Kalender, Drive, Gmail) nur an die Ursprünge des Zugangs. IMAP und SMTP (seit M11) über `core/egress_tcp.py`: jede Adresse der Auflösung geprüft, genau die geprüfte gewählt, nur die Ports 993, 143, 465 und 587 und keine privaten Adressen, außer für einen in `HERD_MAIL_ALLOWED_HOSTS` gelisteten Host. Ausnahme: CalDAV darf einen in `HERD_CALENDAR_ALLOWED_HOSTS` gelisteten Host auch über `http` erreichen (siehe V12.3.1). `tests/test_egress_tcp.py::test_a_private_address_is_never_dialled`, `test_only_mail_ports_unless_the_host_is_allowed`, `tests/test_drive_client.py`, `tests/test_google_api.py`, `tests/test_egress.py`, `test_egress_allowance.py`, `test_mcp_egress.py`, `test_calendar_subscription_fetch.py`, `test_caldav_hrefs.py`, `test_caldav_discovery.py`, `test_caldav_provider.py`, `test_google_provider.py`. |
| V1.3 | V1.3.7 | L2 | Template-Injektion | nicht anwendbar | Keine Template-Engine; Texte für Modelle werden als Daten gerahmt (`app/runtime/untrusted.py`), nicht als Vorlage ausgewertet. |
| V1.3 | V1.3.8 | L2 | JNDI | nicht anwendbar | Kein Java/JNDI. |
| V1.3 | V1.3.9 | L2 | Memcache | nicht anwendbar | Kein Memcache (Zustand nur in Postgres, ADR 0007). |
| V1.3 | V1.3.10 | L2 | Formatstrings | erfüllt | Protokolle mit festen Nachrichten und `extra`-Feldern; keine Formatstrings aus Eingaben; i18next interpoliert nur benannte Werte, React kodiert. |
| V1.3 | V1.3.11 | L2 | SMTP/IMAP-Injektion | erfüllt | Seit M11 liest die App Postfächer (IMAP, Gmail) und sendet Entwürfe (SMTP, Gmail). Kopfzeilen schreibt nur `mail/mime/writing.compose`: ein Zeilenumbruch oder Steuerzeichen in einer Kopfzeile ist `mail.header_invalid`, Adressen nur als ASCII ohne `=?`, Namen und Betreff mit `=?` als eigene kodierte Wörter. SMTP spricht `MAIL`, `RCPT` und `DATA` Schritt für Schritt, der Umschlag sind genau die geprüften Empfänger (`wire/smtp_send.envelope`, `mail/outgoing.py`), der Text mit CRLF und verdoppelten führenden Punkten; IMAP-Befehle tragen Suchtexte und Ordnernamen nur als Literale, Kennungen nur in festen Formen (`mail/remote_ids.py`). `tests/test_mail_writing.py::test_a_line_break_in_a_header_is_refused`, `tests/test_mail_drafts.py::test_a_line_break_in_a_header_is_refused`, `tests/test_mail_imap.py::test_a_remote_id_with_a_line_break_is_refused`, `tests/test_mail_smtp.py::test_exactly_the_given_recipients_and_the_mailboxs_sender_reach_the_server`. |
| V1.4 | V1.4.1 | L2 | Speichersichere Strings | nicht anwendbar | Kein eigener nativer Code (Python, TypeScript). |
| V1.4 | V1.4.2 | L2 | Ganzzahlüberläufe | erfüllt | Zahlen mit Grenzen in den Schemas (`ge`/`le`, z. B. `limit` ≤ 100, Generation ≤ 9 Ziffern in `web/collab_proxy.py`); Python-Ganzzahlen laufen nicht über. |
| V1.4 | V1.4.3 | L2 | Freigabe von Speicher | nicht anwendbar | Speicherverwaltung durch Python/Node; kein eigener nativer Code. |
| V1.5 | V1.5.1 | L1 | XML/XXE | erfüllt | Antworten von CalDAV-Servern liest `calendars/sync/caldav_xml.py` mit expat der Standardbibliothek: DOCTYPE, Entitätsdeklarationen und externe Entitäten werden abgelehnt, höchstens 8 MiB, Tiefe 32, 250.000 Elemente, der behaltene Text einer Antwort höchstens so groß wie die Antwort (in Stücken gepuffert, Review R15-2); gelesen in einem Thread, nie auf der Ereignisschleife. Sonst importiert nur der eigene S3-Client einen XML-Parser; er liest allein Antworten des konfigurierten Speichers, dem der Betrieb vertraut (vertraut, nicht gehärtet). Office-Dateien werden nur an ihren ZIP-Einträgen erkannt (`modules/wiki/filetypes.py`). `tests/test_caldav_xml.py`. |
| V1.5 | V1.5.2 | L2 | Unsichere Deserialisierung | erfüllt | Nur JSON (Pydantic) und YAML mit `SafeLoader` (`modules/skills/format.py`); kein pickle. |

### V2 Validation and Business Logic

| Kapitel | Nummer | Stufe | Thema | Status | Beleg |
|---|---|---|---|---|---|
| V2.1 | V2.1.1 | L1 | Eingaberegeln dokumentiert | erfüllt | Das OpenAPI-Dokument (`frontend/openapi.json`, geprüft mit `npm run check:api`) beschreibt jedes Feld mit Typ, Länge, Muster und Grenzen; Abschnitt „Eingaben und Grenzen“. |
| V2.1 | V2.1.2 | L2 | Zusammenhänge kombinierter Daten dokumentiert | erfüllt | Spezifikation und Bedienungsdokus (Ticket-Hierarchie, Sprint gehört zum Bereich, Statuskategorien: `docs/TICKETS.md`; Bereichsrollen: `docs/WIKI.md`). |
| V2.1 | V2.1.3 | L2 | Grenzen der Geschäftslogik dokumentiert | erfüllt | Abschnitt „Eingaben und Grenzen“ dieses Dokuments, Einstellungen in `docs/KONFIGURATION.md`, `docs/AGENTEN.md`, `docs/MCP.md`, `docs/STECKBRIEF.md`. |
| V2.2 | V2.2.1 | L1 | Positive Prüfung aller Eingaben | erfüllt | Jede Route nimmt Pydantic-Schemas mit Typ, Länge, Muster, Aufzählung (`extra="forbid"` bei Änderungen); `tests/test_errors.py`, `tests/test_nul_input.py`, `tests/test_hostile_cursors.py`. Im Frontend lassen die Routen nur geprüfte Suchparameter durch (`frontend/src/app/router/search.ts`, `search.test.ts`). |
| V2.2 | V2.2.2 | L1 | Prüfung auf vertrauenswürdiger Schicht | erfüllt | Prüfung in Schemas und Services des Backends; das Frontend leitet seine zod-Schemas nur aus `openapi.json` ab (Bequemlichkeit, keine Sicherheitsgrenze). |
| V2.2 | V2.2.3 | L2 | Kombinationen plausibel | erfüllt | Services prüfen Zusammenhänge (Sprint gehört zum Bereich per Fremdschlüssel `(sprint_id, space_id)`, Hierarchie, Generation der Live-Bearbeitung); z. B. `tests/test_sprints*.py`, `tests/test_collab_grants.py`. |
| V2.3 | V2.3.1 | L1 | Abläufe nur in Reihenfolge | erfüllt | OIDC/OAuth-Abläufe einmalig und gebunden (`oidc/flow.py`, `oauth/flow.py`: `take` mit DELETE…RETURNING), Freigaben/Fragen/Vorschläge mit Zustandsautomaten und `version`. `tests/test_oidc_flow.py`, `tests/test_oauth_flow.py`. |
| V2.3 | V2.3.2 | L2 | Grenzen umgesetzt | erfüllt | Budgets je Organisation/Person/Agent (`ai/budgets.py`), Höchstzahlen (persönliche Agenten, Automatisierungen, externe Aufrufe je Lauf), Größen (`HERD_MAX_BODY_BYTES`, Anhänge, Importe). `tests/test_ai_budgets.py`, `tests/test_body_limit.py`. |
| V2.3 | V2.3.3 | L2 | Transaktionen | erfüllt | Eine Transaktion je Anfrage (`core/db.py`, `auth/deps.py` SessionDep), je Termin, je Ereignis-Charge; Fehler rollen ganz zurück. `tests/test_errors.py::test_a_deadlock_or_serialization_failure_asks_to_try_again`. |
| V2.3 | V2.3.4 | L2 | Sperren gegen Doppelbuchung | erfüllt | `version`-Spalten mit 409, Zeilensperren (`FOR UPDATE`, `SKIP LOCKED`), eindeutige Schlüssel (z. B. `(automation_id, due_at)`, Ticketnummern). `tests/test_concurrency.py`, `tests/test_budget_races.py`. |
| V2.4 | V2.4.1 | L2 | Anti-Automatisierung | erfüllt | Begrenzt sind Anmeldung, OIDC, `/mcp` je Token, KI-Kosten (Budgets), Hash-Warteschlange, Größen und gewöhnliche Schreibvorgänge je Person und Agent (120 je Minute, Uploads 30 getrennt; 429 `rate.limited` mit `Retry-After`; `core/write_limit.py`; M9b Task 18, J10). `tests/test_write_limit.py::test_writes_beyond_the_limit_answer_429_with_retry_after`, `test_agents_count_like_people`; `tests/test_write_limit_routes.py::test_every_unsafe_route_is_counted_or_exempt`. |

### V3 Web Frontend Security

| Kapitel | Nummer | Stufe | Thema | Status | Beleg |
|---|---|---|---|---|---|
| V3.2 | V3.2.1 | L1 | Inhalte nicht im falschen Kontext | erfüllt | API-Antworten mit CSP `default-src 'none'`, Anhänge als `attachment` mit CSP `sandbox` und `nosniff` (inline nur Rasterbilder). `tests/test_security_headers.py::test_security_headers_on_every_public_route`, `tests/test_wiki_attachments.py`. |
| V3.2 | V3.2.2 | L1 | Text als Text darstellen | erfüllt | React rendert Texte als Textknoten; kein `dangerouslySetInnerHTML`, kein `innerHTML` im Frontend. |
| V3.3 | V3.3.1 | L1 | Cookies Secure mit Präfix | erfüllt | Über https und mit `HERD_COOKIE_SECURE` heißen die Cookies `__Host-herd_session`/`__Host-herd_oidc` und sind Secure (`modules/auth/cookies.py`). `tests/test_cookie_security.py::test_cookies_are_httponly_samesite_and_secure_in_production`; Produktion mit https-Adresse startet nicht ohne `HERD_COOKIE_SECURE` (`tests/test_config.py::test_production_start_refuses_unsafe_settings`). |
| V3.3 | V3.3.2 | L2 | SameSite passend | erfüllt | Beide Cookies `SameSite=Lax` (Navigation vom IdP zurück muss das Bindungs-Cookie tragen); dazu die CSRF-Kopfzeile für schreibende Anfragen. `tests/test_cookie_security.py`. |
| V3.3 | V3.3.3 | L2 | `__Host-`-Präfix | erfüllt | Wie V3.3.1; über https wird nur der Name mit Präfix gelesen (`tests/test_cookie_security.py::test_a_plain_session_cookie_counts_nothing_over_https`). Über reines http (Ausprobieren) bleiben die Namen ohne Präfix, weil Browser dort keine Präfix-Cookies annehmen. |
| V3.3 | V3.3.4 | L2 | HttpOnly, Token nur per Set-Cookie | erfüllt | Sitzungs- und Bindungs-Cookie HttpOnly; das Sitzungstoken steht nur in `Set-Cookie` (nie im Body, nie in einer URL). `tests/test_cookie_security.py`, `tests/test_auth.py`. |
| V3.4 | V3.4.1 | L1 | HSTS ein Jahr mit Subdomains | erfüllt | `max-age=31536000; includeSubDomains` auf jeder Antwort über https (`core/security_headers.py`). `tests/test_security_headers.py::test_security_headers_on_every_public_route`, `test_hsts_only_over_https`. |
| V3.4 | V3.4.2 | L1 | CORS | erfüllt | Kein CORS: die App setzt nie `Access-Control-Allow-Origin` (keine CORS-Middleware), fremde Ursprünge bekommen keine Freigabe. |
| V3.4 | V3.4.3 | L2 | Content-Security-Policy | erfüllt | SPA: `default-src 'self'`, `object-src 'none'`, `base-uri 'none'`, `frame-ancestors 'none'` (`web/spa.py`); jede andere Antwort `default-src 'none'` u. a. (`core/security_headers.API_POLICY`). `tests/test_spa.py`, `tests/test_security_headers.py`. Swagger UI nur außerhalb der Produktion ohne CSP. |
| V3.4 | V3.4.4 | L2 | nosniff | erfüllt | Auf jeder Antwort (`core/security_headers.py`). `tests/test_security_headers.py`. |
| V3.4 | V3.4.5 | L2 | Referrer-Policy | erfüllt | `Referrer-Policy: same-origin` auf jeder Antwort. `tests/test_security_headers.py`. |
| V3.4 | V3.4.6 | L2 | frame-ancestors | erfüllt | `frame-ancestors 'none'` auf jeder Antwort (SPA, API, Fehler, Anhänge). `tests/test_security_headers.py::test_security_headers_on_every_public_route`. |
| V3.5 | V3.5.1 | L1 | CSRF | erfüllt | Schreibende Methoden unter `/api` brauchen `X-Requested-With: herd` (`auth/deps.csrf_guard`, für alle `/api`-Routen in `web/public.py`); `/mcp` nutzt Bearer-Token statt Cookies. `tests/test_auth.py::test_csrf_header_required_for_unsafe_methods`. |
| V3.5 | V3.5.2 | L1 | Kein Umgehen des Preflights | erfüllt | Die verlangte Kopfzeile ist nicht CORS-safelisted, löst also immer einen Preflight aus, den die App nie freigibt (V3.4.2). |
| V3.5 | V3.5.3 | L1 | Keine Wirkung über sichere Methoden | erfüllt | Zustandsänderungen nur über POST/PUT/PATCH/DELETE; die GET-Routen `…/oidc/{key}/start` und die Rückrufe sind Navigationsschritte von Anmeldeabläufen (einmalig, gebunden, V2.3.1). |
| V3.5 | V3.5.4 | L2 | Getrennte Anwendungen auf eigenen Hostnamen | erfüllt | SPA, API und Live-Bearbeitung sind eine Anwendung unter einem Ursprung; Betriebsvoraussetzung B2: ein eigener Hostname, nicht mit anderen Anwendungen geteilt. |
| V3.5 | V3.5.5 | L2 | postMessage | nicht anwendbar | Das Frontend nutzt `postMessage` nicht (nur der Collab-Prozess zwischen eigenen Worker-Threads in Node). |
| V3.7 | V3.7.1 | L2 | Nur unterstützte Client-Technik | erfüllt | React 19, kein Plugin (Flash, Applets o. ä.). |
| V3.7 | V3.7.2 | L2 | Weiterleitungen nur an erlaubte Ziele | erfüllt | Nach der Anmeldung nur App-Pfade (`safeRedirect`, `frontend/src/app/router/search.ts`); nach außen nur zu den von Admins eingetragenen Anbietern (OIDC, OAuth). `frontend/src/app/router/search.test.ts`. |

### V4 API and Web Service

| Kapitel | Nummer | Stufe | Thema | Status | Beleg |
|---|---|---|---|---|---|
| V4.1 | V4.1.1 | L1 | Content-Type mit Zeichensatz | erfüllt | JSON als `application/json` (UTF-8 laut RFC 8259), HTML/Text mit `charset=utf-8` (Starlette), Downloads mit dem erkannten Typ (Text mit `charset=utf-8`; HTML und alles Unbekannte als `application/octet-stream`) und `nosniff`. |
| V4.1 | V4.1.2 | L2 | http→https nur für Browser-Endpunkte | nicht anwendbar | Die App leitet nie um; TLS und Umleitung macht der Ingress (Betriebsvoraussetzung B1: Umleitung nur für die Oberfläche, nicht für `/api` und `/mcp`). |
| V4.1 | V4.1.3 | L2 | Kopfzeilen von Zwischenstationen nicht fälschbar | erfüllt | `X-Forwarded-For/-Proto` gelten nur von `HERD_FORWARDED_ALLOW_IPS` (Standard `127.0.0.1`, uvicorn `forwarded_allow_ips`); keine anderen Identitäts-Kopfzeilen. `README.md` Betriebshinweise. |
| V4.2 | V4.2.1 | L2 | Request Smuggling | erfüllt | Nachrichtengrenzen bestimmt der HTTP-Parser von uvicorn (h11/httptools nach RFC 9112); vor der App steht der Ingress. Kein eigener Parser, kein eigener Test. |
| V4.3 | V4.3.1 | L2 | GraphQL-Kosten | nicht anwendbar | Kein GraphQL. |
| V4.3 | V4.3.2 | L2 | GraphQL-Introspektion | nicht anwendbar | Kein GraphQL. |
| V4.4 | V4.4.1 | L1 | WebSocket über TLS | erfüllt | Die Seite wählt `wss` unter https (`frontend/src/features/wiki/collab/connect.ts`); der einzige WebSocket ist das Relay `/collab` hinter demselben TLS-Endpunkt. |
| V4.4 | V4.4.2 | L2 | Origin beim Handshake | erfüllt | Das Relay prüft `Origin` gegen `HERD_PUBLIC_URL` bzw. den Host (`web/collab_proxy.py`). `tests/test_collab_proxy.py::test_rejects_foreign_origin`, `test_origin_without_public_url_must_match_the_host`. |
| V4.4 | V4.4.3 | L2 | Eigene Token für WebSockets | erfüllt | Der Browser nutzt die normale Sitzung; zum Collab-Prozess geht je Verbindung eine Berechtigung `herd_cg_…` (256 Bit, nur SHA-256 gespeichert, 10 Minuten, an Seite und Generation gebunden: `modules/wiki/collab_grants.py`). `tests/test_collab_grants.py`. |
| V4.4 | V4.4.4 | L2 | WebSocket-Token aus der angemeldeten Sitzung | erfüllt | Die Berechtigung entsteht erst, nachdem das Relay Sitzungs-Cookie, Seite und `page.edit` geprüft hat. `tests/test_collab_proxy.py::test_checks_session_and_page_edit_like_the_api`, `test_the_relay_sends_no_cookie_upstream`. |

### V5 File Handling

| Kapitel | Nummer | Stufe | Thema | Status | Beleg |
|---|---|---|---|---|---|
| V5.1 | V5.1.1 | L2 | Dateitypen und Größen dokumentiert | erfüllt | `docs/WIKI.md` (Anhänge: Typen, 25 MiB; Import: ZIP, 100 MiB gepackt, 200 MiB entpackt, 2.000 Einträge), `docs/AGENTEN.md` (Skills: SKILL.md/ZIP, 10 MiB), Abschnitt „Dateien“. |
| V5.2 | V5.2.1 | L1 | Größengrenzen | erfüllt | `HERD_MAX_BODY_BYTES`, `HERD_ATTACHMENT_MAX_BYTES`, `HERD_IMPORT_MAX_BYTES`, Zeitgrenzen für Körper (`core/body_limit.py`, `core/uploads.py`). `tests/test_body_limit.py`. |
| V5.2 | V5.2.2 | L1 | Endung und Inhalt passen | erfüllt | Der Typ wird am Inhalt erkannt (Magic Bytes, Office/ZIP an den Einträgen, Text als UTF-8) und muss zur Endung passen (`modules/wiki/filetypes.py`). `tests/test_wiki_filetypes.py`, `tests/test_wiki_attachments.py`. |
| V5.2 | V5.2.3 | L2 | Archive vor dem Entpacken prüfen | erfüllt | Anzahl und entpackte Größe aus dem Verzeichnis, Zip64 abgelehnt, bevor `zipfile` liest (`modules/wiki/archive.py`; Skills nutzen dieselben Grenzen). `tests/test_wiki_archive_limits.py`, `tests/test_wiki_import_scale.py`. Sicherungsarchive (Hochladen, Prüfen): Manifest höchstens 64 MiB, nie ganz gelesen, wenn größer; „sparse“ Mitglieder und solche, deren Größe nicht in die Datei passt, ungelesen abgelehnt (`ops/archive.py`). `tests/test_backup_archive.py`. |
| V5.3 | V5.3.1 | L1 | Hochgeladenes nie ausführen | erfüllt | Dateien liegen inhaltsadressiert unter `HERD_DATA_DIR` außerhalb des SPA-Verzeichnisses (`core/storage.py`) und werden nur mit `nosniff` und einer CSP mit `sandbox` ausgeliefert (Rasterbilder auf Wunsch `inline`, alles andere als Download). |
| V5.3 | V5.3.2 | L1 | Pfade nicht aus Dateinamen | erfüllt | Speicherschlüssel `attachments/<org_id>/<sha256>` (`core/storage.py`); der Name ist nur Metadatum. SPA-Pfade ohne `..`/Symlinks (`web/spa.py`, `tests/test_spa.py`). |
| V5.4 | V5.4.1 | L2 | Dateiname im Content-Disposition | erfüllt | Immer `Content-Disposition` mit dem gespeicherten Namen (`core/downloads.content_disposition`); Namen aus der Anfrage werden ignoriert. |
| V5.4 | V5.4.2 | L2 | Dateinamen kodiert (RFC 6266) | erfüllt | ASCII-Ersatz ohne Anführungszeichen und Steuerzeichen plus `filename*=UTF-8''…` (`core/downloads.py`). |
| V5.4 | V5.4.3 | L2 | Virenscan | Lücke | Optional gebaut (M9b Task 18, J11): mit `HERD_CLAMAV_ADDRESS` prüft ein `clamd` des Betriebs Anhänge, Wiki- und Skill-Importe vor dem Speichern, fail closed, ohne offene Datenbankverbindung während des Scans; seit M11 auch jeden Anhang einer Mail, bevor er heruntergeladen wird (`mail/attachments.py`, `tests/test_mail_inbox.py::test_an_attachment_is_spooled_cut_by_the_child_scanned_and_always_a_download`); hochgeladene Sicherungsarchive (nur Owner, Datenbankabzug) bleiben ungeprüft (`core/virus_scan.py`; `tests/test_virus_scan.py::test_an_infected_upload_is_refused`, `test_an_unreachable_scanner_refuses_uploads_when_configured`; `tests/test_virus_scan_connection.py`). Standard aus: ohne eingestellten Scanner dokumentierte Abweichung (Entscheidung des Betriebs). |

### V6 Authentication

| Kapitel | Nummer | Stufe | Thema | Status | Beleg |
|---|---|---|---|---|---|
| V6.1 | V6.1.1 | L1 | Schutz gegen Raten dokumentiert | erfüllt | Abschnitt „Anmeldung“: Grenzen je Adresse und je Adresse+Konto, Ausgang ohne fremde Sperre, Einstellungen; Feed-Token je Feed und Adresse (Tabelle „Grenzen“). |
| V6.1 | V6.1.2 | L2 | Liste kontextbezogener Wörter dokumentiert | erfüllt | Abschnitt „Anmeldung“, Passwortregeln. |
| V6.1 | V6.1.3 | L2 | Alle Anmeldewege dokumentiert | erfüllt | Abschnitt „Anmeldung“ (Passwort mit optionalem TOTP, OIDC, Zugangstoken für `/mcp`, Feed-Token für den Abruf eines Kalender-Feeds, Schlüssel eines Obsidian-Vaults, Collab-Berechtigung, internes Token); `docs/ANMELDUNG.md`, `docs/MCP.md`, `docs/KALENDER.md`. |
| V6.2 | V6.2.1 | L1 | Mindestens 8 Zeichen | erfüllt | Mindestens 10 (`core/password_rule.py`). `tests/test_users.py::test_create_validates_input`. |
| V6.2 | V6.2.2 | L1 | Passwort änderbar | erfüllt | `POST /api/auth/me/password` und Profil (`users/profile.py`, `features/profile/PasswordForm.tsx`). `tests/test_profile.py`. |
| V6.2 | V6.2.3 | L1 | Änderung braucht altes und neues Passwort | erfüllt | `PasswordChangeIn` verlangt beide; falsches altes 422 `auth.wrong_password`, Fehlversuche begrenzt. `tests/test_profile.py`. |
| V6.2 | V6.2.4 | L1 | Gegen die häufigsten Passwörter prüfen | erfüllt | 142.518 häufigste Passwörter mit 10 bis 200 Zeichen (Pwdb-Public, MIT) in `core/common_passwords.txt.gz`, ohne Groß/Klein (`core/password_check.py`); jedes Passwort, das Personen oder Admins setzen, und das der ersten Inhaberin (`HERD_BOOTSTRAP_ADMIN_PASSWORD`). `tests/test_password_guessing.py`, `tests/test_bootstrap_password.py`. |
| V6.2 | V6.2.5 | L1 | Keine Zusammensetzungsregeln | erfüllt | Nur Länge 10 bis 200; jedes Zeichen erlaubt. `tests/test_password_guessing.py::test_any_composition_of_an_unguessable_password_is_accepted`. |
| V6.2 | V6.2.6 | L1 | Passwortfelder maskiert | erfüllt | `type="password"` in Anmeldung, Profil, Personenverwaltung (`LoginPage.tsx`, `PasswordForm.tsx`, `CreateUserDialog.tsx`, `EditUserDialog.tsx`). |
| V6.2 | V6.2.7 | L1 | Einfügen und Passwortmanager erlaubt | erfüllt | Kein Abfangen von Einfügen; `autoComplete="current-password"`/`"new-password"`. |
| V6.2 | V6.2.8 | L1 | Passwort exakt prüfen | erfüllt | argon2 über den unveränderten String (kein Kürzen, kein Trimmen, keine Umwandlung; über 200 Zeichen wird abgelehnt, nicht gekürzt): `core/security.py`, `auth/schemas.py`. |
| V6.2 | V6.2.9 | L2 | Mindestens 64 Zeichen erlaubt | erfüllt | Bis 200 Zeichen (`core/password_rule.py`). |
| V6.2 | V6.2.10 | L2 | Kein erzwungener Wechsel | erfüllt | Passwörter laufen nicht ab. |
| V6.2 | V6.2.11 | L2 | Kontextwörter verhindern | erfüllt | Produkt, Organisation, E-Mail (lokaler Teil, Domain), Name (`core/password_check.context_words`); auch für das Passwort der ersten Inhaberin aus `HERD_BOOTSTRAP_ADMIN_PASSWORD` (sonst bricht der Start ab). `tests/test_password_guessing.py::test_a_guessable_new_password_is_refused`, `tests/test_bootstrap_password.py`. |
| V6.2 | V6.2.12 | L2 | Gegen geleakte Passwörter prüfen | erfüllt | Die Liste aus V6.2.4 stammt aus Leak-Sammlungen (Top-Million von Pwdb-Public). Nicht abgefragt wird ein vollständiger Leak-Bestand (etwa Have I Been Pwned per k-Anonymität): das wäre ein Aufruf nach außen bei jedem Passwortwechsel (Hinweis H1). |
| V6.3 | V6.3.1 | L1 | Schutz gegen Credential Stuffing umgesetzt | erfüllt | `auth/service.py` (Grenzen je Adresse und je Adresse+Konto, Dummy-Hash bei unbekannten Konten), OIDC je Adresse. `tests/test_login_limits.py`, `tests/test_auth.py::test_login_is_rate_limited`. Der zweite Faktor: 5 falsche Codes je Minute, 10 in 24 Stunden sperren ihn für eine Stunde (`totp/factor.py`). `tests/test_totp_lock.py`. |
| V6.3 | V6.3.2 | L1 | Keine Standardkonten | erfüllt | Das erste Konto entsteht nur aus `HERD_BOOTSTRAP_ADMIN_EMAIL`/`_PASSWORD` (Compose verlangt das Passwort, kein Standardwert) oder, solange es niemanden gibt, über die [Einrichtung](#einrichtung) mit dem Einrichtungscode (100 Bit aus `HERD_SECRET_KEY`, falsche Codes je Adresse begrenzt, danach für immer zu). `tests/test_auth.py::test_bootstrap_without_credentials_creates_nothing`, `tests/test_setup_routes.py::test_the_31st_wrong_code_from_one_address_is_429`, `::test_after_the_completion_both_posts_are_404`. |
| V6.3 | V6.3.3 | L2 | Mehr-Faktor-Anmeldung | Lücke | TOTP gibt es für jede Person mit Passwort (M9b Task 16, `totp/`), aber freiwillig: Jans Antwort J3 (nur optional, auch für Owner und Admins). Über OIDC leistet den zweiten Faktor der Anbieter. Dokumentierte Abweichung. |
| V6.3 | V6.3.4 | L2 | Keine undokumentierten Wege, gleiche Stärke | erfüllt | Abschnitt „Anmeldung“ nennt alle Wege; `/mcp` nimmt nur Zugangstoken, der Abruf eines Feeds nur sein Feed-Token, `/internal` nur das interne Token, alles andere nur die Sitzung. Wer TOTP eingeschaltet hat, gibt den Code nach dem Passwort und nach einem OIDC-Anbieter, und für jedes neue Zugangstoken und jeden neuen Feed (`totp/gate.py`). Ein Feed-Token zählt Fehlversuche wie die Anmeldung und antwortet auf jede Ablehnung gleich (`calendars/feed_auth.py`). `tests/test_totp_oidc.py`, `tests/test_totp_tokens.py`, `tests/test_calendar_feeds.py`, `tests/test_calendar_feed_fetch.py`. |
| V6.4 | V6.4.1 | L1 | Erstpasswörter | nicht anwendbar | Das System erzeugt keine Erstpasswörter oder Aktivierungscodes (Admins setzen ein Passwort, oder die Person meldet sich über OIDC an). |
| V6.4 | V6.4.2 | L1 | Keine Passworthinweise/Sicherheitsfragen | erfüllt | Gibt es nicht. |
| V6.4 | V6.4.3 | L2 | Sicheres Zurücksetzen | erfüllt | Kein Selbstbedienungs-Reset; ein Admin (`user.manage`, das Passwort eines Owners nur ein Owner) setzt ein neues, alle Sitzungen enden, Audit `user.password_changed` (`users/service.py`). `tests/test_users.py`. |
| V6.4 | V6.4.4 | L2 | Verlorener zweiter Faktor | erfüllt | Wiederherstellungscodes (einmal je Code) oder Zurücksetzen durch einen Admin (`user.manage`, den eines Owners nur ein Owner) mit Audit `user.totp_reset`; die Doku verlangt dieselbe Identitätsprüfung wie beim Anlegen des Kontos (`users/service.reset_totp`, `docs/ANMELDUNG.md`). `tests/test_totp_admin.py`. |
| V6.5 | V6.5.1 | L2 | Einmalcodes nur einmal | erfüllt | Ein TOTP-Schritt gilt nur, wenn er neuer ist als der zuletzt angenommene (eine Anweisung, `totp/repository.use_step`); ein Wiederherstellungscode wird von der Anweisung gelöscht, die ihn annimmt. `tests/test_totp_setup.py::test_the_code_that_confirmed_cannot_turn_it_off`, `::test_an_earlier_step_is_refused_after_a_later_one`, `tests/test_totp_sign_in.py::test_a_recovery_code_opens_the_session_once`, `::test_a_used_step_is_refused_at_sign_in`. |
| V6.5 | V6.5.2 | L2 | Wiederherstellungscodes gehasht | erfüllt | Je 120 Zufallsbits (über 112), daher SHA-256 ohne Salz zulässig; nur der Hash steht in `totp_recovery_code` (`totp/recovery.py`). `tests/test_totp_setup.py::test_confirming_turns_it_on_with_ten_hashed_recovery_codes`. |
| V6.5 | V6.5.3 | L2 | Seeds aus CSPRNG | erfüllt | TOTP-Schlüssel 160 Bit und Wiederherstellungscodes aus `secrets.token_bytes` (`totp/codes.new_secret`, `totp/recovery.new_codes`); der Schlüssel liegt `enc:` unter `HERD_SECRET_KEY`. `tests/test_totp_codes.py::test_new_secrets_are_160_random_bits_in_base32`. |
| V6.5 | V6.5.4 | L2 | Mindestens 20 Bit | erfüllt | Wiederherstellungscodes 120 Bit; TOTP sechs Ziffern (RFC 6238). |
| V6.5 | V6.5.5 | L2 | Lebensdauer von Codes | erfüllt | TOTP-Schritt 30 s, angenommen höchstens ein Schritt davor und danach; eine wartende Anmeldung gilt 5 Minuten (`totp/codes.py`, `totp/challenges.py`). `tests/test_totp_codes.py::test_the_current_step_and_one_on_either_side_match`, `tests/test_totp_sign_in.py::test_codes_outside_the_window_are_refused`, `::test_a_challenge_expires`. |
| V6.6 | V6.6.1 | L2 | SMS/Telefon | nicht anwendbar | Kein Out-of-Band-Verfahren. |
| V6.6 | V6.6.2 | L2 | Out-of-Band gebunden | nicht anwendbar | Kein Out-of-Band-Verfahren. |
| V6.6 | V6.6.3 | L2 | Out-of-Band gegen Raten | nicht anwendbar | Kein Out-of-Band-Verfahren. |
| V6.8 | V6.8.1 | L2 | Keine Identität über einen anderen IdP | erfüllt | Verknüpfung über `(provider_id, subject)` (`oidc/models.py` `user_identity`, `oidc/accounts.py`); E-Mail nur, wenn der Anbieter für sie maßgeblich ist. `tests/test_oidc_admission.py`, `tests/test_oidc_flow.py`. |
| V6.8 | V6.8.2 | L2 | Signaturen immer prüfen | erfüllt | PyJWT mit dem JWKS des Anbieters, nie unsigniert (`oidc/id_token.py`). `tests/test_oidc_id_token.py::test_verify_id_token_refuses`. |
| V6.8 | V6.8.3 | L2 | SAML-Assertions einmalig | nicht anwendbar | Kein SAML. |
| V6.8 | V6.8.4 | L2 | Stärke der IdP-Anmeldung | erfüllt | Keine Funktion verlangt eine bestimmte Stärke; dokumentierte Annahme: eine OIDC-Anmeldung zählt wie ein Faktor (`acr`/`amr` werden nicht ausgewertet). Abschnitt „Anmeldung“. |

### V7 Session Management

| Kapitel | Nummer | Stufe | Thema | Status | Beleg |
|---|---|---|---|---|---|
| V7.1 | V7.1.1 | L2 | Zeitgrenzen dokumentiert | erfüllt | Abschnitt „Sitzungen“: 7 Tage absolut, 24 Stunden ohne Nutzung, Abweichung von NIST SP 800-63B begründet. |
| V7.1 | V7.1.2 | L2 | Gleichzeitige Sitzungen dokumentiert | erfüllt | Abschnitt „Sitzungen“: keine Höchstzahl, jedes Gerät eine Sitzung. |
| V7.1 | V7.1.3 | L2 | Föderierte Sitzungen dokumentiert | erfüllt | Abschnitt „Sitzungen“: die Sitzung der App ist von der des IdP unabhängig; kein Single Logout. |
| V7.2 | V7.2.1 | L1 | Prüfung im Backend | erfüllt | Jede Anfrage löst das Cookie in Postgres auf (`auth/service.resolve`). |
| V7.2 | V7.2.2 | L1 | Dynamische Token | erfüllt | Zufällige Referenztoken je Anmeldung (`core/security.new_session_token`). |
| V7.2 | V7.2.3 | L1 | 128 Bit aus CSPRNG | erfüllt | 256 Bit aus `secrets.token_urlsafe(32)`, nur SHA-256 gespeichert. `tests/test_auth.py::test_session_token_is_stored_hashed`. |
| V7.2 | V7.2.4 | L1 | Neues Token bei Anmeldung, altes endet | erfüllt | Jede Anmeldung (Passwort, OIDC) erzeugt ein neues Token und beendet das mitgebrachte (`auth/service.end_replaced`). `tests/test_cookie_security.py::test_signing_in_again_ends_the_session_it_replaces`, `test_an_oidc_sign_in_ends_the_session_it_replaces`. |
| V7.3 | V7.3.1 | L2 | Inaktivitätsgrenze | erfüllt | `HERD_SESSION_IDLE_HOURS` (Standard 24, 0 = aus): ohne Anfrage endet die Sitzung; `user_session.last_used_at`, höchstens einmal je Minute geschrieben; weder die Live-Verbindung noch die Anfragen, die die App nach über 60 s ohne Eingabe im Tab von sich aus stellt (`X-Herd-Unattended`), zählen, ein Tab mit Eingabe meldet sich höchstens alle 5 Minuten (`POST /api/auth/me/touch`); das Ende wird an der Sitzung vermerkt (`auth/repository.running`, `touch`, `end_idle`; M9b Task 18, J7). `tests/test_session_idle.py::test_an_idle_session_ends_after_the_idle_hours`, `test_last_used_is_written_at_most_once_a_minute`, `test_a_request_marked_unattended_is_no_use`, `test_the_touch_is_a_use_and_no_write`; `tests/test_review_t18_idle.py`; `tests/test_session_idle_end.py`; `frontend/src/lib/attention.test.ts`. |
| V7.3 | V7.3.2 | L2 | Absolute Höchstdauer | erfüllt | `HERD_SESSION_TTL_HOURS` (Standard 168), nie verlängert (`auth/service.open_session`). `tests/test_auth.py::test_expired_session_is_rejected`. |
| V7.4 | V7.4.1 | L1 | Abmelden beendet die Sitzung im Backend | erfüllt | `end_by_hash` setzt den Ablauf auf jetzt (`auth/repository.py`). `tests/test_auth.py::test_logout_invalidates_session`. Bewusste Ausnahme (Review M2 R2): eine bereits offene Live-Bearbeitung speichert ihre letzten Änderungen noch bis zu einer Stunde, lässt aber niemanden neu zu. |
| V7.4 | V7.4.2 | L1 | Deaktivieren beendet alle Sitzungen | erfüllt | `users/service.deactivate` löscht sie. `tests/test_users.py::test_deactivate_deletes_sessions_and_blocks_login`. |
| V7.4 | V7.4.3 | L2 | Andere Sitzungen enden nach Änderung eines Faktors | erfüllt | Passwortwechsel (eigener oder durch Admins) und das Lösen einer OIDC-Verknüpfung beenden alle anderen Sitzungen; das Löschen eines Anbieters beendet die Sitzungen aller mit ihm verknüpften Personen. `tests/test_profile.py`, `tests/test_oidc_admin.py::test_unlinking_an_identity_ends_the_persons_other_sessions`, `tests/test_oidc_provider_sessions.py`. |
| V7.4 | V7.4.4 | L2 | Abmelden überall erreichbar | erfüllt | Personenmenü in der Kopfleiste jeder angemeldeten Seite (`frontend/src/app/shell/UserMenu.tsx`). |
| V7.4 | V7.4.5 | L2 | Admins beenden Sitzungen | erfüllt | `POST /api/admin/users/{id}/sign-out` und Knopf „Überall abmelden“ in der Personenverwaltung (`users/service.sign_out`, `UsersPage.tsx`). `tests/test_users.py::test_an_administrator_signs_a_person_out_everywhere`, `AdminPages.test.tsx`. |
| V7.5 | V7.5.1 | L2 | Erneute Anmeldung vor sensiblen Änderungen | erfüllt | E-Mail kann niemand selbst ändern, das Passwort und TOTP nur mit dem alten Passwort. Eine neue OIDC-Verknüpfung verlangt das Passwort oder eine frische Anmeldung über einen Anbieter in dieser Sitzung (`prompt=login`, `max_age=600`, `auth_time` geprüft), höchstens 10 Minuten alt; sonst 403 `auth.reauth_required`. Grenze: Ein ID-Token ohne `auth_time` gilt als frisch (`oidc/fresh.recent`); ob die Anmeldung dann wirklich frisch war, entscheidet der Anbieter. Google, die Vorlage, dokumentiert weder `prompt=login` noch `max_age` und schickt `auth_time` vermutlich nie, dort hängt der Schutz also an Googles eigener Abfrage (`auth/reauth.py`, `oidc/fresh.py`, Dialog `ReauthDialog.tsx`; M9b Task 18, J9). `tests/test_link_reauth.py::test_linking_needs_a_password_or_a_fresh_sign_in`, `test_an_ordinary_provider_sign_in_is_no_proof`, `test_the_proof_asks_for_a_fresh_login_and_checks_auth_time`, `LinkReauth.test.tsx`. |
| V7.5 | V7.5.2 | L2 | Eigene Sitzungen sehen und beenden | erfüllt | Profil „Angemeldete Geräte“: laufende Sitzungen mit Gerätehinweis (ohne Version), Anmeldezeit und letzter Nutzung, je Sitzung „Abmelden“ und „Alle anderen abmelden“; eine fremde Sitzung antwortet wie eine unbekannte, Audit `user.session_ended` (`auth/own_sessions.py`, `features/profile/sessions/`; M9b Task 18, J8). `tests/test_own_sessions.py`, `Sessions.test.tsx`. |
| V7.6 | V7.6.1 | L2 | Föderierte Lebensdauer wie dokumentiert | erfüllt | Abschnitt „Sitzungen“: höchstens `HERD_SESSION_TTL_HOURS` nach der IdP-Anmeldung, dann neu über den IdP. |
| V7.6 | V7.6.2 | L2 | Sitzung nur mit Zutun | erfüllt | Eine OIDC-Sitzung entsteht nur nach dem Klick auf den Anbieter und mit gebundenem Ablauf (`oidc/flow.py`, Bindungs-Cookie gegen Login-CSRF). `tests/test_oidc_flow.py`. |

### V8 Authorization

| Kapitel | Nummer | Stufe | Thema | Status | Beleg |
|---|---|---|---|---|---|
| V8.1 | V8.1.1 | L1 | Berechtigungsregeln dokumentiert | erfüllt | Spezifikation Abschnitt 5 (Rollen, Rechte, Bereiche), Rollentabellen in `docs/WIKI.md`, `docs/TICKETS.md`, `docs/AGENTEN.md`; im Code `core/permissions.py`, `core/access.py`. |
| V8.1 | V8.1.2 | L2 | Feldregeln dokumentiert | erfüllt | `CLAUDE.md` und Spezifikation: was je Rolle sichtbar ist (z. B. geschwärzte Laufergebnisse, persönliche Marke, `message.personal`, nie `password_hash`/Geheimnisse); Antwortschemas legen die Felder fest. |
| V8.2 | V8.2.1 | L1 | Funktionen nur mit Recht | erfüllt | `require`/`can` im Service; jede Admin-Route 403 ohne Recht. `tests/test_route_guards.py`, `tests/test_route_table.py`. |
| V8.2 | V8.2.2 | L1 | Daten nur mit Recht (IDOR) | erfüllt | Sichtbarkeit in SQL gefiltert (`core/access.py`, `ai/policy_filters.py`); Unsichtbares antwortet wie eine unbekannte ID. `tests/test_route_hiding.py`, `tests/test_hostile_cursors.py`. |
| V8.2 | V8.2.3 | L2 | Felder nur mit Recht | erfüllt | Antwortschemas ohne geheime Felder (`users/schemas.py`: nie `password_hash`; Geheimnisse nur als Art/Zustand), geschwärzte Läufe (`agents/run_view.py`). z. B. `tests/test_oauth_secrecy.py`, `tests/test_token_secrecy.py`. |
| V8.3 | V8.3.1 | L1 | Durchsetzung im Backend | erfüllt | Alle Entscheidungen in Services/SQL; das Frontend zeigt nur nach `permissions`/`my_role` (Regel 12). |
| V8.4 | V8.4.1 | L2 | Mandantentrennung | erfüllt | `org_id` an jeder Tabelle, jede Abfrage nach der Organisation des Akteurs. `tests/test_users.py::test_other_organisations_are_invisible`, `tests/test_mcp_other_org.py`. |

### V9 Self-contained Tokens

| Kapitel | Nummer | Stufe | Thema | Status | Beleg |
|---|---|---|---|---|---|
| V9.1 | V9.1.1 | L1 | Signatur vor dem Inhalt | erfüllt | Die einzigen selbsttragenden Token sind ID-Token; PyJWT prüft die Signatur, bevor ein Claim gelesen wird (`oidc/id_token.py`). `tests/test_oidc_id_token.py`. |
| V9.1 | V9.1.2 | L1 | Algorithmen-Allowlist | erfüllt | Nur RS256 und ES256, nie `none` oder HMAC. `tests/test_oidc_id_token.py::test_verify_id_token_refuses`. |
| V9.1 | V9.1.3 | L1 | Schlüssel nur aus vertrauter Quelle | erfüllt | Schlüssel nur aus dem JWKS des eingetragenen Anbieters (gespeichert, über `core/egress.py`); `jku`/`x5u`/`jwk` im Kopf werden nie benutzt (`oidc/keys.py`). `tests/test_oidc_google_and_keys.py`. |
| V9.2 | V9.2.1 | L1 | Gültigkeitszeitraum | erfüllt | `exp`, `iat`, `nbf` mit 60 s Spielraum. `tests/test_oidc_id_token.py::test_a_token_within_the_leeway_is_accepted`, `test_verify_id_token_refuses`. |
| V9.2 | V9.2.2 | L2 | Richtiger Tokentyp | erfüllt | Nur ID-Token beweisen eine Anmeldung; Zugangstoken von Konnektoren werden nur an ihren Ursprung weitergereicht, nie zur Anmeldung genutzt; eigene Token sind Referenztoken mit Präfix (`herd_pat_`, `herd_agt_`, `herd_cal_`, `herd_obs_`, `herd_cg_`). |
| V9.2 | V9.2.3 | L2 | Zielgruppe | erfüllt | `aud` muss die Client-ID enthalten, bei mehreren `azp` gleich ihr. `tests/test_oidc_id_token.py`. |
| V9.2 | V9.2.4 | L2 | Zielgruppe beim Ausstellen | nicht anwendbar | Die App stellt keine selbsttragenden Token aus. |

### V10 OAuth and OIDC

| Kapitel | Nummer | Stufe | Thema | Status | Beleg |
|---|---|---|---|---|---|
| V10.1 | V10.1.1 | L2 | Token nur dorthin, wo nötig | erfüllt | OAuth-Token der Konnektoren bleiben im Backend (`enc:`), Klartext nur in `connectors/credentials.headers_for` für ihren Ursprung (`connectors/moving.py`); der Browser sieht sie nie. `tests/test_oauth_secrecy.py`. |
| V10.1 | V10.1.2 | L2 | Werte nur aus eigenem Ablauf | erfüllt | OIDC: `state`, `nonce`, PKCE je 256 Bit, an den Browser gebunden (Bindungs-Cookie) und einmalig; OAuth der Konnektoren: `state` an die Sitzung gebunden (`oauth/flow.py`). `tests/test_oidc_flow.py`, `tests/test_oauth_flow.py`. |
| V10.2 | V10.2.1 | L2 | CSRF beim Code-Flow | erfüllt | PKCE S256 und `state` in beiden Clients. `tests/test_oidc_flow.py::test_the_authorization_request_carries_pkce_nonce_and_the_public_callback`. |
| V10.2 | V10.2.2 | L2 | Mix-up-Schutz | erfüllt | OIDC: eigene Rückruf-URL je Anbieter, `iss` im ID-Token exakt. Konnektoren: eigene Rückruf-URL je OAuth-App, eine Antwort nur an der Adresse ihres Ablaufs, `iss` (RFC 9207) gegen den Aussteller der App (`oauth/callbacks.py`; M9b Task 18, J13). `tests/test_oauth_mixup.py::test_callback_per_client_and_iss_checked`. |
| V10.3 | V10.3.1 | L2 | Resource Server: Zielgruppe | erfüllt | `/mcp` nimmt nur eigene Referenztoken (`herd_pat_`/`herd_agt_`), gültig nur dort (`modules/tokens`). `tests/test_token_resolve.py`. |
| V10.3 | V10.3.2 | L2 | Resource Server: Entscheidung nach Claims | erfüllt | Bei jedem Aufruf: Rechte der Person, Bereiche des Tokens, KI-Richtlinie (`mcp_tools`, `tokens`). `tests/test_token_reach.py`, `tests/test_token_no_ai.py`. |
| V10.3 | V10.3.3 | L2 | Resource Server: Person eindeutig | erfüllt | Das Token verweist auf genau eine Person oder einen Agenten (`tokens/models.py`). |
| V10.3 | V10.3.4 | L2 | Resource Server: Stärke | nicht anwendbar | Keine Funktion verlangt eine bestimmte Anmeldestärke. |
| V10.4 | V10.4.1 | L1 | AS: Redirect-URIs | nicht anwendbar | Die App ist kein Autorisierungsserver (Zugangstoken entstehen in der Oberfläche, nicht über OAuth). |
| V10.4 | V10.4.2 | L1 | AS: Code einmalig | nicht anwendbar | Kein Autorisierungsserver. |
| V10.4 | V10.4.3 | L1 | AS: Code kurzlebig | nicht anwendbar | Kein Autorisierungsserver. |
| V10.4 | V10.4.4 | L1 | AS: nur nötige Grants | nicht anwendbar | Kein Autorisierungsserver. |
| V10.4 | V10.4.5 | L1 | AS: Refresh-Token-Replay | nicht anwendbar | Kein Autorisierungsserver. |
| V10.4 | V10.4.6 | L2 | AS: PKCE verlangen | nicht anwendbar | Kein Autorisierungsserver. |
| V10.4 | V10.4.7 | L2 | AS: dynamische Registrierung | nicht anwendbar | Kein Autorisierungsserver. |
| V10.4 | V10.4.8 | L2 | AS: Refresh-Token-Ablauf | nicht anwendbar | Kein Autorisierungsserver. |
| V10.4 | V10.4.9 | L2 | AS: Widerruf durch Nutzer | nicht anwendbar | Kein Autorisierungsserver. (Eigene Zugangstoken widerrufen Personen und Admins in der Oberfläche: `tests/test_token_api.py`, `tests/test_token_admin.py`.) |
| V10.4 | V10.4.10 | L2 | AS: Client-Authentifizierung | nicht anwendbar | Kein Autorisierungsserver. |
| V10.4 | V10.4.11 | L2 | AS: nur nötige Scopes | nicht anwendbar | Kein Autorisierungsserver. |
| V10.5 | V10.5.1 | L2 | OIDC: Replay des ID-Tokens | erfüllt | `nonce` aus dem eigenen Ablauf muss passen; der Ablauf ist einmalig (`oidc/flow.py`, `oidc/id_token.py`). `tests/test_oidc_id_token.py`, `tests/test_oidc_flow.py`. |
| V10.5 | V10.5.2 | L2 | OIDC: Person über `sub` | erfüllt | `user_identity (provider_id, subject)`. `tests/test_oidc_flow.py::test_a_trusted_email_links_and_the_next_sign_in_finds_the_subject`. |
| V10.5 | V10.5.3 | L2 | OIDC: Issuer der Metadaten exakt | erfüllt | Discovery wird abgelehnt, wenn `issuer` nicht exakt dem eingetragenen entspricht (`oidc.issuer_mismatch`, `oidc/keys.py`). `tests/test_oidc_google_and_keys.py`. |
| V10.5 | V10.5.4 | L2 | OIDC: `aud` = Client-ID | erfüllt | Wie V9.2.3. |
| V10.5 | V10.5.5 | L2 | OIDC: Back-Channel-Logout | nicht anwendbar | Nicht angeboten. |
| V10.6 | V10.6.1 | L2 | OP: Response-Modes | nicht anwendbar | Die App ist kein OpenID Provider. |
| V10.6 | V10.6.2 | L2 | OP: erzwungenes Abmelden | nicht anwendbar | Kein OpenID Provider. |
| V10.7 | V10.7.1 | L2 | AS: Zustimmung | nicht anwendbar | Kein Autorisierungsserver. |
| V10.7 | V10.7.2 | L2 | AS: Inhalt der Zustimmung | nicht anwendbar | Kein Autorisierungsserver. |
| V10.7 | V10.7.3 | L2 | AS: Zustimmungen verwalten | nicht anwendbar | Kein Autorisierungsserver. |

### V11 Cryptography

| Kapitel | Nummer | Stufe | Thema | Status | Beleg |
|---|---|---|---|---|---|
| V11.1 | V11.1.1 | L2 | Schlüsselverwaltung dokumentiert | erfüllt | Abschnitt „Kryptografie“ (Lebenszyklus von `HERD_SECRET_KEY`, Rotation mit `scripts/rotate_secrets.py`, Schlüsselkennung im Sicherungsmanifest); `docs/KI.md`, `docs/SICHERUNG.md`. |
| V11.1 | V11.1.2 | L2 | Krypto-Inventar | erfüllt | Abschnitt „Kryptografie“. |
| V11.2 | V11.2.1 | L2 | Erprobte Implementierungen | erfüllt | `cryptography` (Fernet, HKDF), `argon2-cffi`, `hashlib`, `secrets`, PyJWT mit `cryptography`; kein eigener Algorithmus. |
| V11.2 | V11.2.2 | L2 | Krypto-Agilität | erfüllt | `enc:`-Werte lassen sich unter neuem Schlüssel neu verschlüsseln (`scripts/rotate_secrets.py`, `tests/test_secrets.py::test_rotation_reencrypts_under_the_new_key`); argon2-Hashes tragen ihre Parameter und werden bei neuen Parametern beim Login ersetzt (`tests/test_auth.py::test_a_login_rehashes_a_password_stored_with_old_parameters`). |
| V11.2 | V11.2.3 | L2 | Mindestens 128 Bit Sicherheit | erfüllt | Eigene Primitive: AES-128 + HMAC-SHA256, SHA-256, 256-Bit-Token, argon2id. Die Signaturschlüssel der IdP wählt der Anbieter (Google: RSA-2048, rund 112 Bit); die App nimmt nur RS256/ES256 an. |
| V11.3 | V11.3.1 | L1 | Keine unsicheren Modi | erfüllt | Fernet (AES-CBC mit zufälligem IV, Encrypt-then-MAC); kein ECB, kein RSA-Padding. |
| V11.3 | V11.3.2 | L1 | Nur zugelassene Verfahren | erfüllt | AES (Fernet) für gespeicherte Geheimnisse; TLS über die Standardbibliotheken. |
| V11.3 | V11.3.3 | L2 | Schutz gegen Veränderung | erfüllt | Fernet authentifiziert (HMAC-SHA256); ein veränderter Wert entschlüsselt nicht. `tests/test_secrets.py::test_a_wrong_key_does_not_decrypt`. |
| V11.4 | V11.4.1 | L1 | Nur zugelassene Hashfunktionen | erfüllt | SHA-256 (Token, Prüfsummen, Fingerabdrücke), HMAC-SHA256, HKDF-SHA256; kein MD5/SHA-1. |
| V11.4 | V11.4.2 | L2 | Passwort-Hashing | erfüllt | argon2id mit den Standardparametern der Bibliothek (RFC 9106: 64 MiB, t=3, p=4) (`core/security.py`). |
| V11.4 | V11.4.3 | L2 | Kollisionsresistente Hashes | erfüllt | SHA-256 (256 Bit) für Integrität (Archive, Anhänge, Fingerabdrücke). |
| V11.4 | V11.4.4 | L2 | Schlüssel aus Passwörtern | nicht anwendbar | Kein Schlüssel wird aus einem Passwort abgeleitet: `HERD_SECRET_KEY` ist ein zufälliger Wert (mindestens 32 Zeichen, `openssl rand -hex 32`), daraus HKDF. |
| V11.5 | V11.5.1 | L2 | Zufall mit 128 Bit | erfüllt | Token, `state`, `nonce`, Verifier, Bindungen: `secrets.token_urlsafe(32)`; UUIDs sind nur Kennungen, nie Geheimnisse. |
| V11.6 | V11.6.1 | L2 | Public-Key-Verfahren | erfüllt | Nur Prüfen von RS256/ES256-Signaturen (PyJWT/`cryptography`); die App erzeugt keine Schlüsselpaare. |

### V12 Secure Communication

| Kapitel | Nummer | Stufe | Thema | Status | Beleg |
|---|---|---|---|---|---|
| V12.1 | V12.1.1 | L1 | TLS 1.2/1.3 | nicht anwendbar | TLS endet am Ingress bzw. Reverse Proxy, liegt beim Betrieb (Betriebsvoraussetzung B1). |
| V12.1 | V12.1.2 | L2 | Empfohlene Cipher Suites | nicht anwendbar | Wie V12.1.1, liegt beim Betrieb (B1). |
| V12.1 | V12.1.3 | L2 | mTLS-Clientzertifikate | nicht anwendbar | Keine Anmeldung mit Clientzertifikaten. |
| V12.2 | V12.2.1 | L1 | TLS zu allen externen Diensten | nicht anwendbar | Wie V12.1.1, liegt beim Betrieb (B1). Die App setzt HSTS und verlangt für OIDC eine https-Adresse. |
| V12.2 | V12.2.2 | L1 | Öffentlich vertraute Zertifikate | nicht anwendbar | Wie V12.1.1, liegt beim Betrieb (B1). |
| V12.3 | V12.3.1 | L2 | Verschlüsselt zu Datenbank und Diensten | erfüllt | Ausgehende Aufrufe der App (KI, MCP, OIDC, OAuth, restic, Kalender-Abos, Google mit Kalender, Drive und Gmail) nur über https; IMAP und SMTP nur mit TLS von Anfang an oder STARTTLS, Namen und Zertifikat immer geprüft (`core/egress_tcp.tls`, ein loser Kontext ist ein Fehler; `tests/test_egress_tcp.py::test_tls_refuses_a_context_that_does_not_check_names`), angemeldet nur mit `PLAIN` im verschlüsselten Kanal; CalDAV ebenso, außer zu einem Host, den der Betrieb selbst in `HERD_CALENDAR_ALLOWED_HOSTS` einträgt (ein Kalenderserver im eigenen Netz ohne TLS): dorthin darf `http://` gehen, mit dem Passwort der Person als `Basic` (`caldav/hrefs.py`, `origin_not_https` für jeden anderen Host). Das ist eine bewusste Entscheidung des Betriebs, ohne Eintrag gibt es sie nicht; empfohlen bleibt https auch intern (`docs/KALENDER.md`, „Betrieb“; `tests/test_caldav_hrefs.py`); zur Datenbank TLS nach `HERD_DATABASE_SSLMODE` und `HERD_DATABASE_SSLROOTCERT` für asyncpg und `pg_dump`/`pg_restore` (`core/db_tls.py`, `ops/pgtools.py`; Chart `database.sslMode`, `database.caSecret`, empfohlen `verify-full`; M9b Task 18, J12 a). `tests/test_database_tls.py::test_sslmode_reaches_asyncpg_and_pg_dump`. |
| V12.3 | V12.3.2 | L2 | TLS-Clients prüfen Zertifikate | erfüllt | httpx mit Zertifikatsprüfung, auch bei gepinnter Adresse (`core/egress.py`). `tests/test_egress.py::test_tls_to_a_pinned_address_still_verifies_the_name`. |
| V12.3 | V12.3.3 | L2 | TLS zwischen internen HTTP-Diensten | Lücke | API ↔ Collab-Prozess (WebSocket und interne API, Port 9090) laufen im Cluster unverschlüsselt; geschützt nur durch NetworkPolicy und das interne Token. J12 (b): Abweichung, Betriebsvoraussetzung Mesh mit mTLS oder NetworkPolicy. |
| V12.3 | V12.3.4 | L2 | Vertraute Zertifikate intern | Lücke | Folgt aus V12.3.3. J12 (b): Abweichung. |

### V13 Configuration

| Kapitel | Nummer | Stufe | Thema | Status | Beleg |
|---|---|---|---|---|---|
| V13.1 | V13.1.1 | L2 | Kommunikation dokumentiert | erfüllt | Abschnitt „Verbindungen“. |
| V13.2 | V13.2.1 | L2 | Dienste untereinander authentifiziert | erfüllt | Collab → API trägt je Aufruf eine kurzlebige Berechtigung und das interne Token, das sich ohne Ausfall wechseln lässt (`HERD_INTERNAL_TOKEN_PREVIOUS`, `web/internal.py`; M9b Task 18, J12 c). Datenbank: eigenes Dienstkonto mit Passwort, auf Wunsch über TLS. `tests/test_internal_token_rotation.py::test_both_internal_tokens_are_accepted`. |
| V13.2 | V13.2.2 | L2 | Geringste Rechte der Dienstkonten | erfüllt | Container laufen ohne root (uid 10001). Datenbank: getrennte Rollen als Option, die Laufzeitrolle nur mit Datenrechten (`alembic_version` nur lesend), Migration, Sicherung und Wiederherstellung mit der Rolle, die das Schema besitzt (`core/db_roles.py`, `HERD_MIGRATE_DATABASE_URL`, `HERD_DATABASE_RUNTIME_ROLE`; Compose `compose.roles.yml`, Chart `database.migrate.*`; M9b Task 18, J14). Standard eine Rolle (dokumentiert); in `compose.roles.yml` kennt der Dienst `app` (Rolle `all`) das Passwort der Migrationsrolle, die Trennung schützt dort vor SQL-Injection, nicht vor Code im Container (`SICHERUNG.md`). Kein Superuser (review M9b F2-1): Die mitgelieferten Stacks (Compose mit allen Überlagerungen, Docker-Server-Stack, Chart mit `postgresql.enabled`) verbinden App, Migration und Sicherung als `herd_owner` (nur `LOGIN`, Besitzerin der Datenbank), angelegt bei jedem Start von `python -m app.stack db-owner` (`app/stack/db_owner.py`) als Superuser; so kann der Dump eines Archivs kein `COPY … TO PROGRAM` ausführen. Die Verwaltung lehnt das Einspielen als Superuser ab (409 `restore.superuser_refused`), die Kommandozeile ebenso ohne `--allow-superuser` (Risiko in `SICHERUNG.md`, „Was ein Archiv ausführen darf“). `tests/test_database_roles.py::test_the_runtime_role_cannot_alter_the_schema`, `test_the_runtime_role_only_reads_the_recorded_revision`, `tests/test_review2_m9b_dump_allowed_entry.py`, `tests/test_stack_db_owner.py`, `tests/test_docker_server_compose.py::test_the_app_never_connects_as_the_superuser`. |
| V13.2 | V13.2.3 | L2 | Keine Standard-Zugangsdaten | erfüllt | Compose verlangt `POSTGRES_PASSWORD` und das Bootstrap-Passwort ohne Standardwert (`deploy/compose/compose.yml`); `HERD_INTERNAL_TOKEN` mindestens 32 Zeichen (`tests/test_config.py`). |
| V13.2 | V13.2.4 | L2 | Allowlist für Ziele nach außen | erfüllt | Nach außen nur zu Zielen, die Admins eintragen (KI-Verbindungen, MCP-Server, OIDC-Anbieter, OAuth-Clients) oder Moderatoren als Kalender-Abo, oder die jede Person mit `calendar.sync` (jede aktive Nicht-Gast-Person, solange der Abgleich eingeschaltet ist) für ihr CalDAV-Konto nennt (Suche ohne Zugangsdaten, Verbinden und die Runden mit PROPFIND, REPORT, GET, PUT und DELETE; höchstens 30 solche Anfragen in 10 Minuten, `sync/remote_limit.py`), und nur an öffentliche Adressen (private nur per Allowlist; ein Eintrag in `HERD_CALENDAR_ALLOWED_HOSTS` gilt für Abos und CalDAV zugleich): `core/egress.py`, `core/egress_allowance.py`; im Chart zusätzlich NetworkPolicy-Egress. |
| V13.2 | V13.2.5 | L2 | Server mit Allowlist | erfüllt | Wie V13.2.4; Dateien nur unter `HERD_DATA_DIR`, SPA nur aus `HERD_STATIC_DIR`. |
| V13.3 | V13.3.1 | L2 | Geheimnisverwaltung | erfüllt | Geheimnisse aus der Umgebung bzw. Kubernetes-Secrets (`existingSecret`, `HERD_DATABASE_PASSWORD_FILE`), gespeicherte als `enc:` unter `HERD_SECRET_KEY` (seit M11 auch IMAP/SMTP-Passwörter und die Google-Token von Drive und Gmail; Seiten-Zeiger von Drive und Mail mit einem davon abgeleiteten Schlüssel versiegelt); nichts im Code oder Image (`.dockerignore`). `tests/test_secrets.py`, `tests/test_config.py`. |
| V13.3 | V13.3.2 | L2 | Geringste Rechte für Geheimnisse | erfüllt | `env:`-Verweise nur auf `HERD_AI_*`/`HERD_OIDC_*`, ohne die eigenen Einstellungen (`core/secrets.py`); der Collab-Prozess bekommt nur das interne Token, restic nur seine eigene Umgebung (`app/ops`). `tests/test_secrets.py::test_env_references_are_limited_to_the_ai_prefix`. |
| V13.4 | V13.4.1 | L1 | Keine Versionsverwaltungsdaten | erfüllt | Das Image enthält nur freigegebene Pfade (`.dockerignore` mit `*` und Ausnahmen), kein `.git`. |
| V13.4 | V13.4.2 | L2 | Kein Debug-Modus | erfüllt | FastAPI ohne `debug`, keine Swagger UI in Produktion (`web/public.py`, `tests/test_errors.py::test_swagger_ui_is_not_served_in_production`), Fehler ohne Stacktrace (V16.5.1). |
| V13.4 | V13.4.3 | L2 | Keine Verzeichnislisten | erfüllt | Die SPA liefert nur Dateien aus, sonst `index.html` (`web/spa.py`, `tests/test_spa.py`). |
| V13.4 | V13.4.4 | L2 | Kein TRACE | erfüllt | TRACE antwortet 404/405 und spiegelt nichts. `tests/test_spa.py::test_trace_is_not_supported`. |
| V13.4 | V13.4.5 | L2 | Doku und Überwachung nicht offen | erfüllt | `/metrics` und Proben nur auf dem internen Port 9090 (`web/internal.py`); Swagger UI nicht in Produktion. `/api/openapi.json` bleibt bewusst öffentlich (beschreibt nur die Schnittstelle, keine Daten). |

### V14 Data Protection

| Kapitel | Nummer | Stufe | Thema | Status | Beleg |
|---|---|---|---|---|---|
| V14.1 | V14.1.1 | L2 | Daten klassifiziert | erfüllt | Abschnitt „Datenklassen“. |
| V14.1 | V14.1.2 | L2 | Schutzanforderungen je Klasse | erfüllt | Abschnitt „Datenklassen“. |
| V14.2 | V14.2.1 | L1 | Keine sensiblen Daten in URLs | erfüllt | Token nur in Cookies bzw. `Authorization`; Geheimnisse nie in URLs (Regel 10). Ausnahme nach Protokoll: `code`/`state` der OAuth/OIDC-Rückrufe, einmalig und kurzlebig; deren Pfade sind vom Tracing ausgenommen. |
| V14.2 | V14.2.2 | L2 | Kein Zwischenspeichern in Servern | erfüllt | `Cache-Control: no-store` auf allen Antworten unter `/api` und `/mcp`; Downloads `private, no-cache`. `tests/test_security_headers.py::test_api_answers_are_not_stored_by_browsers`. |
| V14.2 | V14.2.3 | L2 | Keine Daten an Dritte | erfüllt | Keine Tracker, keine Anfragen an Dritte aus dem Browser (`default-src 'self'`); Daten an KI-Anbieter nur nach Richtlinie und Zuordnung (`ai/policy.py`); eine frühere Antwort eines Agenten trägt die Bereiche ihres Laufs und wird weggelassen, wo deren Richtlinie die Verbindung nicht zulässt (`agents/carried.py`, `tests/test_history_policy_recheck2.py`); bekannte Grenze: der Zustand einer Seite (`no_ai`, Papierkorb, Verschiebung) wird nicht mitgetragen (`docs/AGENTEN.md`). |
| V14.2 | V14.2.4 | L2 | Schutz nach Klasse umgesetzt | erfüllt | Aufbewahrungskatalog (`core/retention.py`, `tests/test_retention.py`), Protokollregeln (V16.2.5), Verschlüsselung der Geheimnisse (V11). |
| V14.3 | V14.3.1 | L1 | Clientdaten beim Abmelden löschen | erfüllt | Beim Abmelden leert das Frontend den Query-Cache, auch ohne Server (`features/auth/queries.ts` `useLogout`, `onSettled`). |
| V14.3 | V14.3.2 | L2 | Anti-Caching-Kopfzeilen | erfüllt | Wie V14.2.2. |
| V14.3 | V14.3.3 | L2 | Nichts Sensibles im Browserspeicher | erfüllt | `localStorage` hält nur die Sprache (`frontend/src/lib/i18n.ts`); keine Inhalte, keine Token. |

### V15 Secure Coding and Architecture

| Kapitel | Nummer | Stufe | Thema | Status | Beleg |
|---|---|---|---|---|---|
| V15.1 | V15.1.1 | L1 | Fristen für verwundbare Komponenten | erfüllt | Abschnitt „Abhängigkeiten“. |
| V15.1 | V15.1.2 | L2 | Inventar der Komponenten (SBOM) | erfüllt | Gesperrte Abhängigkeiten mit Hashes (`backend/uv.lock`, `package-lock.json` der drei Pakete) aus PyPI/npm, Lizenzprüfung `backend/scripts/check_licenses.py`; Trivy prüft das Image. |
| V15.1 | V15.1.3 | L2 | Teure Funktionen dokumentiert | erfüllt | `docs/STECKBRIEF.md` „Funktionen mit Laufzeit und Kosten“, Abschnitt „Eingaben und Grenzen“. |
| V15.2 | V15.2.1 | L1 | Komponenten innerhalb der Fristen | erfüllt | Stand 2026-11-15: `pip-audit` (Laufzeitabhängigkeiten) und `npm audit --audit-level=high` (frontend, collab, e2e) ohne Befund; in der CI bei jedem Lauf (die CI startet derzeit kontoseitig keine Jobs). |
| V15.2 | V15.2.2 | L2 | Schutz der Verfügbarkeit | erfüllt | Zeit- und Größengrenzen, Hash-Warteschlange (429 `server.busy`), Budgets, Worker-Zeitgrenzen, Leases (`core/security.py`, `core/uploads.py`, `app/worker/`). `tests/test_hashing_pool.py`, `tests/test_body_limit.py`. |
| V15.2 | V15.2.3 | L2 | Keine Test- oder Entwicklungsfunktionen | erfüllt | Testrouten nur mit `HERD_ENVIRONMENT=test` (`web/public.py`), Tests und e2e-Uhr nicht im Image (`.dockerignore`). |
| V15.3 | V15.3.1 | L1 | Nur nötige Felder | erfüllt | `response_model`-Schemas je Route (V8.2.3). |
| V15.3 | V15.3.2 | L2 | Weiterleitungen nicht folgen | erfüllt | Ausgehende Clients folgen keinen Weiterleitungen (`core/egress.py`). Nur der Abruf eines Kalender-Abos und CalDAV (Erkennung und Anfragen verknüpfter Kalender) folgen selbst höchstens drei, jede neu geprüft wie die erste (nur https, keine private Adresse; `calendars/subscription_fetch.py`, `calendars/sync/caldav/client.py`, `caldav/discovery.py`); CalDAV-Zugangsdaten gehen nur an Ziele innerhalb der bestätigten Ursprünge (`caldav/hrefs.within`). `tests/test_egress.py::test_redirects_are_not_followed`, `tests/test_calendar_subscription_fetch.py::test_a_redirect_to_a_private_address_is_refused`, `tests/test_caldav_discovery.py::test_discovery_follows_at_most_three_redirects`, `tests/test_caldav_discovery.py::test_discovery_refuses_a_redirect_to_a_private_address`, `tests/test_caldav_provider.py::test_every_request_carries_exactly_basic_and_the_stored_secret_to_confirmed_origins`. |
| V15.3 | V15.3.3 | L2 | Mass Assignment | erfüllt | Eigene Eingabeschemas je Aktion, Änderungen mit `extra="forbid"` (`users/schemas.py` u. a.); Services setzen Felder einzeln. |
| V15.3 | V15.3.4 | L2 | Echte Client-Adresse | erfüllt | Wie V4.1.3; Ratenbegrenzung zählt IPv6 je /64 (`core/ratelimit.limit_key`). `tests/test_login_limits.py`. |
| V15.3 | V15.3.5 | L2 | Typen streng | erfüllt | Pydantic, `mypy --strict`, TypeScript strict; keine losen Vergleiche. |
| V15.3 | V15.3.6 | L2 | Prototype Pollution | erfüllt | Kein Zusammenführen fremder Objekte (kein Deep-Merge, `Object.assign` nur mit eigenen Objekten); Eingaben werden mit zod/TypeScript-Typen gelesen. |
| V15.3 | V15.3.7 | L2 | Parameter Pollution | erfüllt | FastAPI trennt Quellen (Pfad, Query, Body, Kopf, Cookie) je Parameter ausdrücklich. |

### V16 Security Logging and Error Handling

| Kapitel | Nummer | Stufe | Thema | Status | Beleg |
|---|---|---|---|---|---|
| V16.1 | V16.1.1 | L2 | Protokoll-Inventar | erfüllt | Abschnitt „Protokolle“. |
| V16.2 | V16.2.1 | L2 | Wann, wo, wer, was | erfüllt | JSON-Zeilen mit Zeit, `service`, `logger`, `trace_id`, Route, Status, Akteur (`core/logging.py`, `core/request_log.py`). `tests/test_logging.py::test_request_line_is_json_with_required_fields`. |
| V16.2 | V16.2.2 | L2 | UTC | erfüllt | Zeitstempel in UTC mit Offset (`core/logging.py`). |
| V16.2 | V16.2.3 | L2 | Nur dokumentierte Ziele | erfüllt | Nur stdout (und optional OTLP-Traces); Abschnitt „Protokolle“. |
| V16.2 | V16.2.4 | L2 | Gemeinsames Format | erfüllt | Eine JSON-Zeile je Ereignis (`HERD_LOG_FORMAT=json`, Standard). |
| V16.2 | V16.2.5 | L2 | Sensibles nach Klasse protokollieren | erfüllt | Nie Kopfzeilenwerte, Cookies, Passwörter, Körper, Inhalte, Token (Regeln 9, 10). `tests/test_logging.py::test_secrets_never_reach_logs`, `tests/test_auth.py::test_password_is_never_logged`, `tests/test_auth_log.py`. |
| V16.3 | V16.3.1 | L2 | Anmeldungen protokolliert | erfüllt | `auth.sign_in` (Weg, Ergebnis, Adresse, Person bei Erfolg) und `auth.sign_out` (`auth/sign_in_log.py`). `tests/test_auth_log.py`. |
| V16.3 | V16.3.2 | L2 | Fehlgeschlagene Berechtigungen protokolliert | erfüllt | Jede Anfrage hat eine Zeile `http.request` mit Status (401/403/404) und Akteur (`core/request_log.py`). `tests/test_auth.py::test_resolved_user_is_bound_to_log_lines`. |
| V16.3 | V16.3.3 | L2 | Sicherheitsereignisse und Umgehungsversuche | erfüllt | CSRF (403), Prüffehler (422), Ratenbegrenzung (429), Anmeldeversuche (`auth.sign_in`), OIDC-Ausgänge (Metrik und Zeile), Admin-Einsichten im Audit. |
| V16.3 | V16.3.4 | L2 | Unerwartete Fehler | erfüllt | `UnhandledErrorMiddleware` protokolliert jede Ausnahme einmal (ohne Daten, `core/errors.py`); Fehler nach außen als Codes (z. B. `oidc.provider_unreachable`, `HerdOidcFailing`). `tests/test_logging.py::test_unhandled_error_is_logged_and_agrees_with_error_body`. |
| V16.4 | V16.4.1 | L2 | Log-Injektion | erfüllt | JSON-Kodierung jeder Zeile (Zeilenumbrüche und Steuerzeichen maskiert). |
| V16.4 | V16.4.2 | L2 | Protokolle geschützt | nicht anwendbar | Die App schreibt nur nach stdout und kann Protokolle weder lesen noch ändern; Schutz und Unveränderlichkeit liegt beim Betrieb (B3). |
| V16.4 | V16.4.3 | L2 | Protokolle in getrenntem System | nicht anwendbar | Wie V16.4.2, liegt beim Betrieb (B3). |
| V16.5 | V16.5.1 | L2 | Allgemeine Fehlermeldung | erfüllt | Einheitliche Fehlerform ohne Stacktrace; 422 nennt nur die Felder der API, nie gesendete Werte oder Schlüssel (`core/validation_message.py`). `tests/test_errors.py::test_error_bodies_never_echo_input`, `test_unhandled_exception_is_500_with_generic_message`. |
| V16.5 | V16.5.2 | L2 | Sicher weiter bei Ausfällen | erfüllt | Zeitgrenzen und Codes für Anbieter (KI, MCP, OIDC); ein ausgefallener Anbieter beendet einen Lauf mit Code, nicht die App; Live-Hub verwirft bei Rückstau. |
| V16.5 | V16.5.3 | L2 | Fail closed | erfüllt | Ausnahme → Rollback der Transaktion und 500; Prüfungen vor der Wirkung (Rechte, Richtlinie, Budget vor jedem Modellaufruf). |

### V17 WebRTC

| Kapitel | Nummer | Stufe | Thema | Status | Beleg |
|---|---|---|---|---|---|
| V17.1 | V17.1.1 | L2 | TURN | nicht anwendbar | Kein WebRTC. |
| V17.2 | V17.2.1 | L2 | DTLS-Schlüssel | nicht anwendbar | Kein WebRTC. |
| V17.2 | V17.2.2 | L2 | DTLS-Suites | nicht anwendbar | Kein WebRTC. |
| V17.2 | V17.2.3 | L2 | SRTP | nicht anwendbar | Kein WebRTC. |
| V17.2 | V17.2.4 | L2 | Fehlerhafte SRTP-Pakete | nicht anwendbar | Kein WebRTC. |
| V17.3 | V17.3.1 | L2 | Signalisierung unter Last | nicht anwendbar | Kein WebRTC. |
| V17.3 | V17.3.2 | L2 | Fehlerhafte Signalisierung | nicht anwendbar | Kein WebRTC. |
