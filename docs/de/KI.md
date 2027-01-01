# KI-Grundlage: Verbindungen, Zuordnung, Verbrauch, Budgets, Richtlinie

[English](../AI.md) · **Deutsch**

Betrieb und Verwaltung der KI-Anbindung. Stand: M5 ganz, mit dem [semantischen
Index](#der-semantische-index) und der [Suche nach
Bedeutung](#suchen-nach-wörtern-und-nach-bedeutung), M6 und M7 (Budgets). OpenAI, Ollama oder LM
Studio Schritt für Schritt einrichten: [Ein Sprachmodell anbinden](#ein-sprachmodell-anbinden).

Agenten, Läufe, Werkzeuge, Freigaben, Skills, Gedächtnis und ihr Betrieb (Worker,
Metriken, Alarme) stehen in [`AGENTEN.md`](AGENTEN.md). Seit M8: Zugangstoken und der
Endpunkt `/mcp` für externe KI-Clients, externe MCP-Server als Werkzeugquelle,
Konnektoren (auch OAuth) und der Katalog in [`MCP.md`](MCP.md).

![KI-Einstellungen: eine Verbindung zu einem Modellanbieter mit ihrem Modell und den Reitern Modelle, Verbrauch und Limits und Externe Werkzeuge (MCP)](../images/tour/de/36-ai-connections.webp)

## Ein Sprachmodell anbinden

All das geschieht unter **Verwaltung → KI-Einstellungen → Verbindungen** („Verbindung einrichten“),
mit dem Recht `ai.manage` (Eigentümer und Administratoren). Eine Verbindung ist ein
Anbieter, der das OpenAI-Protokoll spricht (Chat Completions mit Werkzeugen); Agenten
brauchen ein Modell, das Werkzeuge aufrufen kann. Ist eine Verbindung eingerichtet:

1. **Modelle abrufen** liest die Liste des Anbieters; das erste Modell ist das
   Standardmodell der Verbindung.
2. **Testen** lässt das Modell ein kleines Werkzeug aufrufen, wie Agenten es brauchen,
   und sagt in Worten, was dabei herauskam: dass die Verbindung funktioniert, auch mit
   Werkzeugen für Agenten, oder was im Weg steht (Schlüssel, Guthaben, Modellname, ein
   Modell ohne Werkzeuge, der Denkaufwand). Eine Verbindung, deren Modelle laut Einstellung
   keine Werkzeuge kennen, bekommt nur eine kurze Frage.
3. Unter **Zuordnung** Verbindung und Modell als **„Standard der Organisation“** wählen
   (oder nur für einzelne Personen oder Gruppen). Erst dann hat jemand KI.

Agenten legen Sie danach unter **Verwaltung → Agenten** an ([`AGENTEN.md`](AGENTEN.md)).

### OpenAI

| Feld | Wert |
|---|---|
| Art | **OpenAI** |
| Adresse (Basis-URL) | leer (`https://api.openai.com/v1`) |
| Schlüssel | „Schlüssel eingeben“: Ihr API-Schlüssel von platform.openai.com; verschlüsselt gespeichert (braucht `HERD_SECRET_KEY`, [Schlüssel](#schlüssel)) |
| Modelle | leer ergibt `gpt-6-luna`, das aktuelle kleine Modell von OpenAI; oder eines je Zeile |
| Token-Parameter | Automatisch (`max_completion_tokens`) |
| Denkaufwand | Standard des Anbieters |
| Datenort | Extern |

Über Chat Completions rufen `gpt-6-luna`, `gpt-6-sol`, `gpt-5.6` und `gpt-5.5` Werkzeuge
nur mit dem Denkaufwand `none` auf, obwohl ihr eigener Standard ein anderer ist. Bei
„Standard des Anbieters“ schickt die App ihnen deshalb in jedem Aufruf mit Werkzeugen
`none`; Sie müssen nichts einstellen, auch nicht bei früher angelegten Verbindungen. Ein
selbst gewählter Denkaufwand geht immer so an den Anbieter, wie er gewählt ist: Mit `low`
bis `high` lehnen diese Modelle die Werkzeuge eines Agenten ab, und der Test wie auch der
Hinweis des Agenten sagen das. `gpt-6-astra`, `gpt-6.1-sol` und andere Modelle, deren
Werkzeuge OpenAI nur über die Responses API anbietet, können hier keine Agenten antreiben,
gleich mit welchem Denkaufwand: Wählen Sie eines der oben genannten. Innerhalb der EU nimmt die Art **OpenAI-kompatibel** jeden
Anbieter mit derselben Schnittstelle unter seiner https-Adresse, mit dem Datenort **EU**,
wenn er Daten nur in der EU verarbeitet.

### Ein Sprachmodell auf dem eigenen Rechner

Mit **Ollama** oder **LM Studio** läuft das Modell auf dem eigenen Rechner oder Server,
und kein Inhalt verlässt das Haus: Der Datenort ist **Lokal**, also dürfen es auch
Bereiche nutzen, deren KI-Richtlinie nur lokale Modelle erlaubt. Die Art **Lokal** darf
`http` und private Adressen verwenden; ein Schlüssel ist nicht nötig.

Die Adresse hängt davon ab, wo die App läuft:

- **Die App in Docker auf demselben Rechner** (jede Compose-Datei dieses Repositorys):
  Der Modellserver ist `host.docker.internal`, das die Compose-Dateien auf den Rechner
  selbst abbilden (`extra_hosts: host.docker.internal:host-gateway`). Der Modellserver
  muss auf allen Adressen lauschen, nicht nur auf `127.0.0.1`, und eine Firewall auf dem
  Rechner muss das Docker-Netz durchlassen (etwa
  `ufw allow from 172.16.0.0/12 to any port 11434`).
- **Die App ohne Docker** (aus einem Checkout): `127.0.0.1`.
- **Das Modell auf einem anderen Rechner im Netz:** dessen private Adresse, z. B.
  `http://192.168.1.20:11434/v1`.

Der Modellserver hat keine eigene Anmeldung (Ollama) oder nur eine zuschaltbare (LM
Studio): Wer seinen Port erreicht, kann ihn nutzen. Öffnen Sie ihn nur für das Netz, in
dem die App ist.

**Ollama** ([ollama.com](https://ollama.com)):

```bash
ollama pull qwen4:35b-a3b          # Qwen 4, 35 Milliarden Parameter (3 Milliarden aktiv), etwa 37 GB
OLLAMA_HOST=0.0.0.0 OLLAMA_CONTEXT_LENGTH=65536 ollama serve
```

Unter Linux mit dem Systemdienst setzen Sie beide Variablen mit `systemctl edit ollama`
(`Environment="OLLAMA_HOST=0.0.0.0"` und `Environment="OLLAMA_CONTEXT_LENGTH=65536"`),
danach `systemctl restart ollama`; in der Desktop-App ist die Kontextlänge ein Regler in
den Einstellungen. Ollama gibt einem Modell auf einem Rechner mit weniger als 24 GiB
Grafikspeicher nur 4.000 Token Kontext, zu wenig für die Anweisungen und Werkzeuge eines
Agenten; für Agenten empfiehlt es mindestens 64.000. `ollama ps` zeigt den Kontext eines
geladenen Modells.

| Feld | Wert |
|---|---|
| Art | **Lokal** |
| Adresse (Basis-URL) | `http://host.docker.internal:11434/v1` (ohne Docker `http://127.0.0.1:11434/v1`) |
| Schlüssel | Ohne Schlüssel |
| Modelle | leer, dann **Modelle abrufen** (`qwen4:35b-a3b`) |
| Token-Parameter | Automatisch (`max_tokens`) |
| Denkaufwand | Standard des Anbieters |
| Datenort | Lokal |

**LM Studio** ([lmstudio.ai](https://lmstudio.ai)): Laden Sie das Modell in der App
herunter (etwa Qwen 4 35B A3B), laden Sie es mit einer Kontextlänge von mindestens 64.000
Token und starten Sie den Server unter **Developer** mit eingeschaltetem **„Serve on Local
Network“** oder auf der Kommandozeile mit `lms server start --bind 0.0.0.0`. Dann wie bei
Ollama, mit Port `1234`: `http://host.docker.internal:1234/v1`. Schalten Sie seine
Anmeldung ein, tragen Sie seinen Schlüssel unter „Schlüssel eingeben“ ein.

![Der Dialog „Verbindung einrichten“, ausgefüllt für Ollama auf diesem Rechner: Art Lokal, Adresse http://host.docker.internal:11434/v1, ohne Schlüssel, Modell qwen4:35b-a3b, Datenort Lokal](../images/tour/de/50-ai-connection-local.webp)

Qwen 4 35B ist eine Mischung von Experten: Von seinen 35 Milliarden Parametern arbeiten je
Token nur 3 Milliarden, daher läuft es, langsamer, auch nur auf Prozessor und
Arbeitsspeicher. Die 4-Bit-Variante `qwen4:35b-a3b-q4_K_M` braucht etwa halb so viel
Speicher wie die übliche und passt in 24 GB Grafikspeicher. Ein kleineres Modell
antwortet auf einem bescheidenen Rechner schneller, nutzt Werkzeuge aber weniger
zuverlässig.

## Verbindungen (`/api/ai/connections`, Recht `ai.manage`)

Eine Verbindung beschreibt einen Anbieter, der das OpenAI-Protokoll spricht:

| Feld | Bedeutung |
|---|---|
| `kind` | `openai`, `openai_compatible`, `b_api` (Modellname ist ein Routenname, nie Streaming), `local` (darf http und private Adressen); nicht änderbar |
| `base_url` | z. B. `https://api.openai.com/v1`; ohne Benutzerdaten, Query oder Fragment |
| `secret` | `{"value": "sk-…"}` (verschlüsselt gespeichert) oder `{"env": "HERD_AI_…"}`; `null` entfernt ihn. Antworten zeigen nur `{"set": true, "kind": "enc"}`. Er geht nur an den Server, für den er angegeben wurde: Eine neue `base_url` mit anderem Schema, Host oder Port braucht `secret` in derselben Änderung (422 `ai.connection_secret_required`), auch ein `env:`-Name; ein anderer Pfad auf demselben Server behält ihn |
| `models` | angebotene Modelle; das erste ist das Standardmodell der Verbindung |
| `param_family` | `max_completion_tokens` (GPT-5/6) oder `max_tokens` (ältere und offene Modelle) |
| `extra_body` | zusätzliche Felder je Aufruf (z. B. `reasoning_effort`); keine reservierten oder geheimnisähnlichen Schlüssel |
| `data_location` | `local`, `eu`, `external`; entscheidet mit der KI-Richtlinie des Bereichs |
| `purpose` | `chat`, `embedding`, `both` |
| `prices` | je Modell `{"input": "2.50", "output": "10"}` in Währung je Million Token; ohne Preis bleibt `cost` leer |
| `max_concurrency`, `requests_per_minute` | Grenzen für Läufe über alle Worker ([`AGENTEN.md`](AGENTEN.md#wie-ein-lauf-arbeitet)) |

- **`b_api`: Anmeldeart ungeprüft** (Frage J4 an Jan, M9). Der Schlüssel geht wie bei
  allen Arten als `Authorization: Bearer <Schlüssel>`. Ob die b-api ihn so annimmt oder
  einen eigenen Kopf erwartet, ist ohne Zugang nicht geprüft; bis zur Antwort gilt
  Bearer. Die Verbindungsart ist optional; `openai_compatible` mit derselben Adresse
  ist der Ausweg, falls die b-api das OpenAI-Protokoll mit Bearer spricht.
- `POST /api/ai/connections/{id}/test` prüft mit einem kleinen Aufruf und antwortet mit
  einem Zustand und `tools` (ob das Modell ein Werkzeug aufgerufen hat): ein Chat mit
  einem Werkzeug und höchstens 512 Token; ohne Werkzeug und mit 16 Token, wo
  `supports_tools` aus ist; oder ein Embedding. Zustände: `ok`, `unauthorized`,
  `payment_required`, `forbidden`, `not_found`, `rate_limited`, `provider_error`,
  `redirect`, `timeout`, `unreachable`, `blocked`, `invalid_response`,
  `secret_unavailable`, `no_model`, `tools_refused`, `effort_refused`,
  `context_too_long`, `request_refused`, `no_tool_call`. Nur nach `request_refused` fragt
  er ein zweites Mal, ohne Werkzeug: Klappt das, lag es am Werkzeug (`tools_refused`).
  Kein Text des Anbieters. Ein langsames lokales Modell braucht womöglich länger als
  `HERD_AI_CHECK_TIMEOUT_SECONDS`.
- `POST /api/ai/connections/{id}/models` liest die Modellliste des Anbieters
  (`version` nötig); das Standardmodell bleibt vorn.
- Löschen (`DELETE …?version=`) scheitert mit 409 `ai.connection_in_use`, solange eine
  Zuordnung oder ein Agent die Verbindung nutzt.
- Abschalten (`enabled: false`), eine Änderung von `models` oder `purpose`, der
  Standardzuordnung oder der Gruppen-Zuordnungen meldet den Betroffenen
  `access.changed`: ihre Oberfläche lädt `ai.use` neu.
- Während des Anbieteraufrufs hält der Server keine Datenbankverbindung.

## Schlüssel

- `HERD_SECRET_KEY` (mindestens 32 Zeichen, `openssl rand -hex 32`): aus ihm wird per
  HKDF der Schlüssel für `enc:`-Werte abgeleitet. Ohne ihn sind nur `env:`-Verweise
  möglich (422 `secrets.key_missing`).
- `HERD_SECRET_KEY_PREVIOUS`: nur während eines Schlüsselwechsels. Ablauf: neuen Wert
  in `HERD_SECRET_KEY`, alten in `HERD_SECRET_KEY_PREVIOUS`, ausrollen,
  `cd backend && uv run python -m scripts.rotate_secrets`, danach
  `HERD_SECRET_KEY_PREVIOUS` entfernen. Das Skript schlüsselt alle `enc:`-Werte (der
  KI-Verbindungen und der Konnektoren, geteilter wie persönlicher, samt OAuth-Token,
  OAuth-Client-Geheimnissen und den Prüfwerten offener OAuth-Abläufe, siehe
  [`MCP.md`](MCP.md#konnektoren), der OIDC-Anbieter, der TOTP-Geheimnisse,
  siehe [`ANMELDUNG.md`](ANMELDUNG.md#zweiter-faktor-totp), und der Adressen der
  Kalender-Abos, siehe [`KALENDER.md`](KALENDER.md#abos-icalendar-adressen)) in einer Transaktion neu um (alles oder nichts) und
  nennt nur ihre Zahl. Das Image enthält
  `backend/scripts/` nicht: den Wechsel aus einem Quellstand desselben Release starten,
  mit derselben Datenbank und beiden Schlüsseln in der Umgebung.
- `env:`-Verweise dürfen nur Variablen mit dem Präfix `HERD_AI_` nennen, damit kein
  Datenbank-Passwort und nicht der Server-Schlüssel an einen Anbieter gehen; die
  eigenen Einstellungen mit diesem Präfix (`HERD_AI_EGRESS_PROXY`,
  `HERD_AI_CHECK_TIMEOUT_SECONDS`, `HERD_AI_APPROVAL_HOURS`,
  `HERD_AI_PERSONAL_AGENTS_MAX`, künftig jede weitere) sind ausgenommen.
- Wo die Schlüssel herkommen: Compose aus der optionalen Datei `deploy/compose/ai.env`,
  Helm aus dem Secret `ai.existingSecret` (an API und Worker); Einzelheiten in
  [`AGENTEN.md`](AGENTEN.md#umgebungsvariablen).
- Schlüssel erscheinen nie in Antworten, Protokollen, Audit-Einträgen oder
  Fehlermeldungen; Fehlerkörper der Anbieter werden nur gelesen, um eines
  unserer festen Wörter für die Ursache zu wählen (etwa `tools_refused`), dann verworfen.
- `HERD_AI_CHECK_TIMEOUT_SECONDS` (Standard 20): Zeitlimit für Test und Modellliste.

## Ausgehende Aufrufe (SSRF-Sperre)

`backend/app/core/egress.py` löst den Namen beim Verbindungsaufbau auf, prüft jede
Adresse und wählt nur geprüfte Adressen an (TLS weiterhin auf den Namen):

- nur `https`; die Art `local` darf auch `http` und private Adressen (RFC 1918,
  Loopback, ULA);
- nie: Link-Local, Metadaten-Adressen (169.254.169.254, 100.100.100.200,
  168.63.129.16, fd00:ec2::254), Multicast, `0.0.0.0/8`; eingebettete IPv4-Adressen
  (IPv4-mapped, 6to4, NAT64) zählen wie die eingebettete Adresse;
- keine Weiterleitungen (Zustand `redirect`), Antworten höchstens 2 MiB;
- Proxy-Variablen der Umgebung (`HTTPS_PROXY`) werden nicht beachtet. Wer Anbieter nur
  über einen Proxy erreicht, setzt `HERD_AI_EGRESS_PROXY` (`http://[user:pass@]host:port`
  oder `https://…`, vom Betrieb gesetzt und vertraut): Aufrufe an Verbindungen außer
  `local` gehen dann per `CONNECT` durch ihn. Namen löst dann der Proxy auf, nicht der
  Server: hier geprüft werden nur noch das Schema und Ziele, die als Adresse geschrieben
  sind (Adressliterale); was ein Name dahinter erreicht, verantwortet der Proxy. TLS
  bleibt Ende zu Ende auf den Namen des Anbieters. `local`-Verbindungen gehen nie über
  den Proxy und werden immer hier geprüft.

## Wer nutzt welches Modell (`/api/ai/assignments`, `ai.manage`)

Reihenfolge: Zuordnung der Person, sonst die der ersten ihrer Gruppen (nach Position),
sonst die Standardzuordnung der Organisation. Eine Person kann ausdrücklich `no_ai`
bekommen. Gäste und deaktivierte Personen haben nie KI.

Daraus folgt das Recht **`ai.use`**: Es wird nie gespeichert, sondern bei jeder Prüfung
abgeleitet. Eine abgeschaltete Verbindung, eine reine Embedding-Verbindung oder ein
Modell, das die Verbindung nicht mehr anbietet, gibt kein `ai.use` (und es wird nicht
auf die nächste Zuordnung ausgewichen). `/api/auth/me` nennt dann `ai.use` in
`permissions` und den Modellnamen in `ai_model`; mehr über Verbindungen erfahren
Personen ohne `ai.manage` nicht. Alle KI-Endpunkte antworten Personen ohne das nötige
Recht mit 404 `ai.not_found`.

## Verbrauch (`/api/ai/usage`)

Jeder Modellaufruf wird als `usage_record` gespeichert (Person, Agent, Lauf, Bereich,
Verbindung, Modell, Token ein/aus/gecacht, Dauer, Kosten, wenn ein Preis hinterlegt ist;
gecachte Token zählen als Eingabe).

- `GET /api/ai/usage?from=&to=&by=user|agent|space|connection&run_id=` (`ai.manage`):
  Summen je UTC-Tag, ohne `by` nur je Tag, mit `by` zusätzlich je Person, Agent,
  Bereich oder Verbindung (mit Namen, soweit bekannt); seitenweise. Standard: die
  letzten 30 Tage; höchstens 365 Tage (422 `ai.usage_period_invalid`). `cost` ist leer,
  wenn kein Aufruf einen Preis hatte; `unpriced_calls` zählt die Aufrufe ohne Preis.
  Gebucht wird auf das Modell, an das der Aufruf ging (das des Agenten beim Start des
  Laufs).
- `GET /api/ai/usage/me` (`ai.use`): die eigenen Summen, ohne Verbindungsnamen.

Ein Lauf bucht seinen Verbrauch auf die auslösende Person, den Agenten und den Bereich
seines Ortes (Kanal, Seiten- oder Ticket-Thread; eine Direktnachricht hat keinen
Bereich), sodass `by=space` seit M7 auch die Läufe zeigt.

Ein Aufruf, der läuft, während sein Lauf abgebrochen wird oder seine Rechte verliert,
wird ebenfalls gebucht, auch wenn seine Antwort nicht mehr verwendet wird.

Bekannte Untererfassung (beides selten, beides nur zu wenig gezählt, nie doppelt):

- Stirbt ein Worker während eines Anbieteraufrufs oder verliert er seine Sperrfrist,
  ist dieser Aufruf bezahlt, aber nicht gebucht; der nächste Versuch bucht nur seine
  eigenen Aufrufe.
- Kann ein Schritt nicht gespeichert werden (etwa ein Datenbankfehler beim Schreiben von
  `run_event`), endet der Lauf sofort mit `error`; der Verbrauch des Aufrufs wird in
  einer eigenen Transaktion nachgebucht. Scheitert auch das, fehlt dieser eine Aufruf.
  Zeichen, die die Datenbank nicht speichern kann (NUL, einzelne Surrogate), entfernt
  der Server vorher aus Text und Argumenten des Modells, damit es dazu nicht kommt.

## Budgets (`/api/ai/budgets`, `ai.manage`)

Ein Budget begrenzt den Verbrauch je **UTC-Tag** (wie die Tagesansicht des Boards):
für die ganze Organisation, für eine Person oder für einen Agenten, je Geltung höchstens
eins. Das Limit steht in Token (ein + aus; gecachte Token sind Teil der Eingabe) oder in
Euro oder in beidem; mindestens eins muss gesetzt sein.

- `GET /api/ai/budgets` (seitenweise): alle Budgets mit `scope` (`organisation`,
  `user`, `agent`), `subject_id` und `name` der Person bzw. des Agenten und dem
  Verbrauch des Tages in `today` (`tokens`, `cost` der Aufrufe mit Preis,
  `unpriced_calls`; `tokens_reached`: das Token-Limit ist erreicht, jeder Aufruf
  stoppt; `cost_reached`: das Euro-Limit ist erreicht, Aufrufe mit Preis stoppen;
  `exhausted`: eins von beiden).
- `GET /api/ai/budgets/agents` (seitenweise, nach Name): alle Agenten der Organisation
  (auch persönliche) nur mit `id` und `name`, damit `ai.manage` ein Agenten-Budget
  setzen kann, ohne die Agentenverwaltung (`agent.manage`) zu brauchen.
- `PUT /api/ai/budgets/organisation`, `PUT /api/ai/budgets/users/{user_id}`,
  `PUT /api/ai/budgets/agents/{agent_id}` mit `{"tokens_per_day", "cost_per_day",
  "version"}`: `version` `null` legt an, sonst die gelesene Version (409
  `ai.budget_version_conflict` mit `details.current_version`, auch wenn zwei zugleich
  anlegen). Ohne Limit 422 `ai.budget_limit_missing`; Token 1 bis 10¹², Euro größer 0
  mit höchstens zwei Nachkommastellen. Eine unbekannte Person oder ein unbekannter
  Agent: 404 `users.not_found` bzw. `agent.not_found`.
- `DELETE /api/ai/budgets/{id}?version=n` (404 `ai.budget_not_found`, 409 wie oben).
- Setzen und Entfernen stehen im Audit (`ai_budget.set`, `ai_budget.removed`, mit den
  Limits). Wer `ai.manage` nicht hat, bekommt auf allen Wegen 404 `ai.not_found`.
  Wird eine Person oder ein Agent gelöscht, verschwindet ihr Budget mit.

**Wirkung.** Vor **jedem** Modellaufruf eines Laufs prüft der Schritt-Host die Budgets
der Organisation, der auslösenden Person und des Agenten gegen die Summen des Tages aus
`usage_record` (alle Aufrufe dieser Geltung, egal welcher Lauf; Indizes nach
Organisation, Person bzw. Agent und Zeit; eine Abfrage summiert in einem Durchgang jede
geltende Ebene mit `FILTER`, vor der Sperre der Zeile des Laufs, damit eine lange Summe
weder einen Abbruch noch die Verlängerung des Leases aufhält). Jedes erreichte Limit
zählt, also gewinnt das engste. Den Tag (UTC) nimmt die Prüfung aus der Uhr
(`core/clock.py`), wie die Prüfung eines fälligen Termins und die Buchung des
Verbrauchs: alle drei rechnen mit demselben Tag, auch unter der Uhr der Browsertests. Ist eins erreicht (Verbrauch ≥ Limit), endet der Lauf mit dem Stopgrund
`budget`; im Journal steht als Detail die Geltung (`user`, `agent` oder
`organisation`, bei mehreren die speziellste), im Gespräch bzw. Thread der übliche
Hinweis „Lauf beendet“ mit `budget`; der Systemeintrag nennt die Geltung als
`budget_scope` (`user`, `agent`, `organisation`; bei jedem anderen Eintrag `null`).
Eine Änderung des Budgets gilt ab dem nächsten
Aufruf, auch mitten im Lauf.

- **Euro nur mit Preis:** Ein Euro-Limit summiert nur Aufrufe mit hinterlegtem Preis und
  greift nur für Aufrufe, deren Modell an der Verbindung einen Preis hat. Ohne Preis
  zählt allein das Token-Limit (ein Budget nur in Euro hält einen Agenten ohne Preis
  also nicht auf).
- **Ein Aufruf darüber:** Ein schon gesendeter Aufruf wird nicht abgebrochen. Ein Lauf
  kann ein Limit daher um einen Aufruf überschreiten, mehrere Läufe zugleich um je
  einen; danach macht keiner mehr einen Aufruf.
- **Aufgaben** (M7, [`AGENTEN.md`](AGENTEN.md#aufgaben-agenten-arbeiten-ohne-anstoß-seit-m7)):
  Ein fälliger Termin fragt dieselbe Funktion
  (`app/modules/ai/budgets.budget_exhausted`, für die Eigentümerin und den Agenten der
  Aufgabe) und wird mit `skipped_budget` übersprungen, statt einen Lauf zu starten, der
  sofort stoppte. Aufgaben haben kein eigenes Budget.
- **Kosten der Prüfung** (Steckbrief, lokale Messung mit 100.000 Verbrauchszeilen des
  Tages): ohne Budget eine Abfrage, rund 1 ms je Aufruf; sonst zwei (die Budgets, dann
  ein Durchgang über den Tag): mit Budgets für Person und Agent rund 5 ms (vorher, mit
  einer Abfrage je Ebene, 7 ms); mit einem Budget der Organisation rund 20 ms (vorher
  26 ms), denn ihre Summe liest jede Zeile des Tages (Review M7, Befund 9; Messung nach
  Nachbesserung 1, 14.11.2026, mit 200 Personen und 20 Agenten). Die Grenzen des Tages
  stehen als Werte in der Abfrage, damit der Plan die Spanne kennt. Eine Tagessumme als eigene Tabelle gibt es nicht; sie lohnt sich
  erst bei deutlich mehr Aufrufen am Tag mit einem Budget der Organisation.
- **Metrik:** `herd_budget_stops_total{scope}` zählt die Läufe, die ein Budget beendet
  hat ([`AGENTEN.md`](AGENTEN.md#metriken-und-alarme)).
- **Nicht in M7:** Budgets je Bereich oder je Monat.

## KI-Richtlinie je Bereich und KI-Sperre

Beides ist Verwaltung, nicht Nutzung: wer den Bereich verwaltet oder moderiert, setzt
Richtlinie und Sperre auch ohne eigenes `ai.use` (die Oberfläche bietet sie dann
ebenso an). Dass ein Bereich für KI gesperrt ist, sehen alle, die ihn lesen. Die kurze
Anleitung für Personen: [Wissen vor KI schützen](CHAT.md#wissen-vor-ki-schützen).

- `POST /api/spaces` nimmt dieselben zwei Felder an; so ist ein Bereich von Anfang an
  gesperrt.
- `PATCH /api/spaces/{id}` (`space.manage`, mit `version`): `ai_policy` ist `any`
  (Standard), `restricted` (nur Verbindungen mit `data_location` in
  `allowed_locations`, mindestens ein Ort) oder `none` (KI sieht den Bereich nicht, keine
  Embeddings). `allowed_locations` nur zusammen mit `ai_policy`, und nur bei
  `restricted`.
- `PUT /api/pages/{id}/ai-lock` und `PUT /api/attachments/{id}/ai-lock`
  (`page.moderate`, Körper `{"no_ai": true, "version": n}`): sperrt eine Seite oder
  Datei für KI. Eine Datei auf einer gesperrten Seite gilt ebenfalls als gesperrt. Für eine
  Seite setzt oder löst `"with_children": true` die Sperre auch auf allen Seiten darunter.
  Eine unter einer gesperrten Seite angelegte oder dorthin verschobene ist gleich gesperrt.
- Für einen Lauf, der Inhalte aus mehreren Bereichen liest, gilt die strengste ihrer
  Richtlinien (`app/modules/ai/policy.py`); was KI lesen darf, filtern
  `ai_space_ids` und `ai_readable` (`app/modules/ai/policy_filters.py`) in SQL, in
  derselben Abfrage wie die Rechte.
- Seit M8 gilt dieselbe Richtlinie für zwei weitere Ziele mit eigenem `data_location`
  ([`MCP.md`](MCP.md)): einen **externen Client über `/mcp`** (wie eine Verbindung mit
  dem Datenort der Organisation für `/mcp`, Standard `external`; Bereiche, die das
  ausschließen, und alles mit KI-Sperre sind für das Token nicht vorhanden) und einen
  **externen MCP-Server**, den ein Lauf aufrufen will (die strengste Richtlinie alles
  Gelesenen entscheidet wie vor einem Modellaufruf; sonst wird nicht gesendet).

## Agenten

Der [KI-Chat](CHAT.md) und Agenten nutzen diese Verbindungen: Ein Agent hat eine Chat-Verbindung und ein Modell,
handelt im Auftrag einer Person mit `ai.use`, und sein Verbrauch wird ihr gebucht. Vor
jedem Modellaufruf gilt die strengste KI-Richtlinie der Bereiche, die der Lauf gelesen
hat (`policy_blocked`); Seiten mit `no_ai` liest und schreibt er nie. Alles Weitere
(Agenten anlegen, Stufen und Werkzeuge, die Publikumsregel, Läufe, Freigaben, Skills,
Gedächtnis, persönliche Agenten, Worker-Betrieb, Metriken und Alarme) steht in
[`AGENTEN.md`](AGENTEN.md).

## Der semantische Index

Neben dem Volltext kann die Suche finden, was gemeint ist: Seiten, Tickets und
umgewandelte Anhänge werden in Stücke geschnitten und mit einem lokalen Modell
eingebettet. Dafür verlässt nichts den Server, keine Verbindung und kein Anbieter ist
beteiligt. Ohne das Modell arbeitet alles wie bisher, nur mit Volltext.

- **Modell:** ein festes Modell, `Snowflake/snowflake-arctic-embed-m-v2.0` in der
  Fassung `95c2741480856aa9666782eb4afe11959938017f` (Apache-2.0; 768 Dimensionen,
  CLS-Pooling, Anfragen mit dem Vorsatz `query: `), gewählt nach der Messung aus Task 10
  des Plans M5-Rest. Seine Gewichte sind die 8-Bit-Datei des Herausgebers (`onnx/model_int8.onnx`
  dieser Fassung, mit dem Tokenizer 313 MiB) und laufen auf dem Prozessor mit ONNX
  Runtime. Version 1.2.0 nutzte die vollen Gewichte (1,2 GiB). Bei den 166 Fragen des Vergleichs
  stand die Antwort mit 8 Bit in 89,8 % der Fälle unter den ersten zehn, mit den vollen
  Gewichten in 91,6 % (MRR 0,687 und 0,702).
- **Laufzeit im Abbild:** onnxruntime, tokenizers und numpy sind das optionale Extra
  `embedding` des Backends, das das veröffentlichte Abbild enthält. Das Modell selbst
  liegt nie im Abbild.

![Verwaltung → KI-Einstellungen → Semantischer Index: das Modell mit seiner Größe und der Knopf „Modell installieren“](../images/tour/de/55-search-model.webp)

- **Das Modell in der App installieren:** Wo ein Container alles tut (Rolle `all`:
  `docker-compose.yml` in der Wurzel und `deploy/compose/compose.yml`), hat Verwaltung →
  KI-Einstellungen → Semantischer Index den Knopf „Modell installieren“ (`ai.manage`). Bevor etwas
  geladen wird, sagt die Seite, was kommt, woher, und wie viel Platte und Speicher es
  braucht und auf diesem Server frei ist; reicht eines davon nicht, bleibt der Knopf aus. Dann
  holt die App die Dateien dieser Fassung von huggingface.co (über
  `HERD_AI_EGRESS_PROXY`, wo einer gesetzt ist), prüft jede gegen die Prüfsummen des
  Commits und die mitgelieferten und zeigt den Fortschritt; abbrechen geht jederzeit.
  Keine Einstellung, kein Neustart: Der Worker findet das Modell nach Sekunden und baut
  den Index auf. Es liegt in `HERD_DATA_DIR/embedding-model` und bleibt so bei einem
  Update des Containers erhalten. „Modell entfernen“ löscht es; dann sucht die App nur
  mit Volltext, und der Index wartet. Ohne den Knopfdruck wird nichts geladen. Ein
  abgebrochenes Laden hinterlässt nichts, was als Modell gilt. Protokolliert als
  `embedding_model.install_started`, `.install_cancelled`, `.load_retried` und `.removed`.
- **Zu wenig Speicher:** Das installierte Modell wird nur geladen, solange 1.024 MiB
  frei sind (der Speicher des Servers und das Limit des Containers zählen beide, mit
  cgroup v1 und v2). Sonst sagt es die Seite, die Suche geht nach Wörtern, und die App
  sieht alle 5 Minuten wieder nach; der Server läuft nicht an seine Grenze.
- **Wird die App beim Laden des Modells doch einmal beendet**, lädt sie das installierte
  Modell beim nächsten Start nicht von selbst, damit sie nicht immer wieder ausfällt:
  Eine Marke, die Datei `loading` neben dem Modell, bleibt zurück (ein gewöhnliches
  Beenden hinterlässt keine). Die Seite sagt es und bietet „Modell noch einmal laden“ und
  „Modell entfernen“ an; bis dahin geht die Suche nach Wörtern. Von Hand, falls die Seite
  nicht erreichbar ist: Löschen Sie das Verzeichnis `embedding-model` im Datenverzeichnis
  (`/data` im Container), beim Stack in der Wurzel mit `docker compose run --rm --no-deps
  --entrypoint rm app -r /data/embedding-model`, und starten Sie die App. Ihre Inhalte
  bleiben unberührt.
- **Das Modell mit einem Kommando laden**, für mehrere Prozesse (`compose.nodes.yml`,
  das Chart) oder einen Server ohne Weg zu huggingface.co: `python -m app.stack
  fetch-embedding-model --into /models` holt und prüft dieselben Dateien, schreibt jede
  unter einem vorläufigen Namen, benennt sie erst nach der Prüfung um und schreibt das
  Manifest `herd-model.json` zuletzt; ein Verzeichnis, das diese Dateien schon enthält,
  bleibt, wie es ist. Ein Fehler ist eine Zeile und der Rückgabewert 1; mit
  `--optional`, wie der Init-Container des Charts es aufruft, ist er diese Zeile und der
  Rückgabewert 0: Der Worker startet, und der Index wartet auf das Modell. Compose:
  `docker compose --profile embedding run --rm fetch-embedding-model` (Volume
  `models`), dann `HERD_MODEL_DIR=/models`. Chart: `embedding.existingClaim` und zum
  Laden `embedding.fetch` ([KONFIGURATION.md](KONFIGURATION.md#ki-und-agenten)). Ist
  `HERD_MODEL_DIR` gesetzt, bietet die App keinen Knopf an und liest das Verzeichnis nur.
- **Nach einem Update von 1.2.0** mit `HERD_MODEL_DIR`: Führen Sie das Laden noch einmal
  aus (der Init-Container des Charts tut es mit `embedding.fetch` von selbst). Die
  vollen Gewichte werden gelöscht, der Worker baut mit den 8-Bit-Gewichten von selbst
  einen neuen Index, und bis er vollständig ist, geht die Suche nach Wörtern. Vektoren
  zweier Formen des Modells stehen nie in einem Index.
- **Datenbank:** Der Index liegt in PostgreSQL mit der Erweiterung `vector` (pgvector),
  in einem eigenen Schema `herd_vector`. `python -m app.stack db-owner`, das jeder
  mitgelieferte Stack als Superuser ausführt, legt sie an; bei einer eigenen Datenbank
  führen Sie einmal als Superuser in der Datenbank der App aus:
  `CREATE SCHEMA IF NOT EXISTS herd_vector; CREATE EXTENSION IF NOT EXISTS vector SCHEMA
  herd_vector; GRANT USAGE ON SCHEMA herd_vector TO PUBLIC;`. Ohne sie bricht die
  Migration mit `migrate.vector_missing` ab und nennt diese Anweisungen.
- **Was indexiert wird:** Seiten (auch Entwürfe; wer einen Treffer sehen darf,
  entscheidet die Suche), Tickets und umgewandelte Anhänge, Seite und Ticket mit dem
  Titel als Überschrift, eine Datei ohne ihren Namen, in Stücke von 2.000 Zeichen
  geschnitten, die sich um 200 überlappen. Nie, was KI nicht lesen darf: eine Seite im
  Papierkorb, eine für KI gesperrte Seite oder Datei (auch eine Datei an einer
  gesperrten Seite), ein Bereich mit der Richtlinie `none` oder `restricted` ohne den
  Datenort `local`. Eine Sperre und der Papierkorb nehmen die Stücke in derselben
  Transaktion heraus; eine geänderte Richtlinie wirkt über die Aufträge des Index.
- **Wie er Schritt hält:** Ändert sich Titel oder Text einer Quelle, stellt das einen
  Auftrag ein (Datenbank-Trigger, in derselben Transaktion wie die Änderung). Er wartet,
  bis der Text eine Minute geruht hat, höchstens 10 Minuten nach der ersten Änderung;
  so bettet das Schreiben einer Seite sie nicht immer wieder ein. Eine Sperre, ein
  Verschieben oder eine geänderte Richtlinie ist sofort fällig. Ein Status, eine
  Zuweisung oder das Veröffentlichen bettet nichts ein: Jede Seite und jedes Ticket
  zählt die Fassungen ihres Textes für sich (`text_version`). Der Worker nimmt fällige
  Aufträge nacheinander, zuerst die der Generation in Gebrauch, bettet
  ihre Stücke einzeln ein, prüft nach je `HERD_INDEX_BATCH`, ob er noch soll, und schreibt sie nur, wenn der Text noch der
  gelesene ist. Ändert er sich währenddessen, wird er nicht weiter eingebettet und ruht
  noch eine Minute; eine Quelle, die gerade gespeichert wird, kommt nach 5 Sekunden
  wieder. Scheitert das Einbetten oder Schreiben, wird der Auftrag nach 1 und nach 2
  Minuten erneut versucht, dann jede Stunde; nach 24 Versuchen fällt er weg (Ergebnis
  `failed`, Protokoll `index.source_dropped` mit Art und ID der Quelle), bis sich der Text
  ändert. Eine Generation im Aufbau gibt eine Quelle stattdessen beim dritten Fehler auf,
  siehe unten. Ändert sich eine aufgegebene Quelle, wird sie sofort wieder versucht. Ein
  Versuch zählt, sobald der Worker den Auftrag nimmt; so wird auch eine Quelle aufgegeben,
  die den ganzen Worker mitreißt (aus Speichermangel beendet); er nimmt sie jeweils nach
  10 Minuten wieder. Ein ordentlich beendeter Worker zählt nichts.
- **Eine Richtlinie ändern** stellt in derselben Anfrage alle Seiten, Tickets und Dateien
  des Bereichs ein: etwa 1,4 s bei 50.000 Seiten. Stücke, die stehen und erlaubt
  bleiben, werden nicht neu eingebettet.
- **Generationen und „Neu indexieren“:** Verwaltung → KI-Einstellungen → Semantischer Index
  (`GET /api/ai/embedding-index`, `ai.manage`) zeigt, ob dieser Server das Modell hat,
  die Generation in Gebrauch und eine im Aufbau mit ihrem Fortschritt. Die erste
  Generation beginnt von selbst, sobald ein Worker das Modell hat. „Neu indexieren“
  (`POST`, protokolliert als `embedding_index.started`) baut eine neue Generation neben
  der in Gebrauch; die Suche behält die alte, bis die neue vollständig ist, dann
  wechseln beide in einer Transaktion, und der Worker löscht die Stücke der alten danach
  in Stapeln. Vollständig heißt: Jede beim Start eingestellte Quelle ist bearbeitet; ein
  inzwischen geänderter Text, der noch ruht, hält den Wechsel nicht auf und folgt in der
  neuen Generation. Auch eine Quelle, die sich nicht indexieren lässt, oder eine von
  hundert, die KI lesen darf, hält ihn nicht auf: Die neue Generation versucht sie wieder, sobald sie in
  Gebrauch ist, und die Seite zählt sie. Scheitern mehr oder kommt gar nichts hinein (kein
  Speicher für das Modell, eine volle Platte), steht die Generation mit ihrer Zahl als
  **fehlgeschlagen** da, die Suche behält, was sie hatte (die alte Generation oder nur den
  Volltext), und „Neu indexieren“ beginnt von vorn, sobald die Ursache behoben ist; sie
  steht im Protokoll des Workers. Während eine aufgebaut wird, antwortet ein weiterer Start 409
  `embedding_index.building` (eine mit einem anderen Modell begonnene wird stattdessen
  ersetzt), solange jemandes Speichern länger als eine halbe Sekunde offen bleibt, 409
  `embedding_index.busy` (noch einmal versuchen), ohne Modell 409 `embedding_index.model_missing`.
- **Ein Index, den niemand mehr nutzt:** Ohne das Modell bleibt der Index, wie er ist;
  einen Schalter, der ihn löscht, gibt es nicht. Seine Stücke behalten ihren Platz in der
  Datenbank (allein ein Vektor etwa 3 KiB, und die Archive wachsen mit), und jede
  Änderung eines Textes stellt weiter einen Auftrag ein, höchstens einen je Quelle. Ist
  das Modell wieder da, arbeitet der Worker sie ab.
- **Speicher und Prozessor:** Der Worker lädt das Modell, sobald es da ist. Gemessen auf
  einem Runner mit 4 vCPU (24. und 25.12.2026): Ein Prozess nur mit dem Modell hält 780 MiB,
  in der Spitze 860 MiB bei zwei langen Fragen zugleich und 997 MiB beim Indexieren
  (1.2.0: 1.662, 1.743 und 2.941 MiB).
  Er bettet je einen Text ein, etwa 4,6 Stücke je Sekunde (1.2.0: 1,6): 10.000 Stücke
  dauern danach gerechnet etwa 36 Minuten.
  Das Indexieren nutzt höchstens die Hälfte der Kerne. In der Rolle `all` dient eine
  Kopie dem Indexieren und dem Suchen; wo API und Worker eigene Prozesse sind, lädt auch
  jeder API-Prozess eine, für die Suchanfragen der Personen. Limits: **2 GiB** für
  einen Worker, **2 GiB** für einen API-Pod, 2 GiB für einen Container der Rolle
  `all`; das Chart lehnt `embedding.existingClaim` ab, wenn API oder Worker weniger als 1,5 GiB haben. Der
  eigene Anteil des Prozesses ist gerechnet: Ein ganzer mit dem Modell wurde nicht
  gemessen. Ein Modell, das sich nicht laden lässt, wird alle 5 Minuten erneut versucht.
- **Metriken und Alarm:** `herd_index_jobs_total{outcome}` (`indexed`, `unchanged` (die
  Stücke standen schon), `removed`, `changed`, `lost`, `retried`, `failed`
  (aufgegeben)), die Messwerte `herd_index_backlog` (auch, was eine fehlgeschlagene
  Generation aufgab) und `herd_index_lag_seconds`. Der Rückstand zählt nur
  die Generation in Gebrauch, nie eine im Aufbau, und ist 0, wo kein Modell
  eingerichtet ist;
  `HerdIndexLagging` meldet sich, wenn er 15 Minuten lang über 30 Minuten liegt. Es wird
  kein Verbrauch gebucht: Das lokale Modell hat keine Verbindung und kostet je Aufruf
  nichts.
- **Einen Reranker gibt es nicht.**

### Suchen nach Wörtern und nach Bedeutung

Sobald eine Generation fertig ist, findet die Suche (Strg+K, `GET /api/search`, das
Werkzeug `search` der Agenten, auch über `/mcp`) Seiten, Tickets und umgewandelte Dateien
nach ihren Wörtern **und** nach dem, was gemeint ist; Nachrichten nur nach ihren Wörtern.
Einzuschalten ist nichts.

- **Wie:** Die Anfrage wird im selben Prozess zu einem Vektor, nie bei einem Anbieter. Die
  besten 200 je Art nach Volltext und die 200 nächsten Stücke je Art kommen nach ihren
  Rängen in eine Reihenfolge (Reciprocal Rank Fusion, `Σ 1/(60 + Rang)`), eine Quelle mit
  ihrem besten Stück. Höchstens drei Stücke einer Seite, eines Tickets oder einer Datei
  belegen einen Platz unter den 200, damit wenige lange Dokumente die anderen nicht
  verdrängen. Ein Treffer nach Wörtern zitiert sie wie bisher; einer nur nach
  Bedeutung zitiert das Stück, das nahe lag. Ein Stück mit einem Kosinus unter 0,24 zur
  Anfrage (für Agenten 0,3) ist kein Treffer. Das hält die meisten Texte ohne Bezug
  draußen, nicht alle: Ein Treffer nach Bedeutung liegt der Anfrage nahe, passt aber nicht
  sicher, und in einem großen Bestand wird eine Suche ohne Treffer selten. Gemessen an 166
  Fragen mit dem echten Modell: 0,24 verliert 4,8 % der Antworten und lässt 19,1 % der
  Texte einer anderen Frage durch, 0,3 verliert 11,4 % und lässt 4,9 % durch; ein Agent
  liest, was er bekommt, darum für ihn die strengere. Nach diesen Kandidaten endet die
  Liste, spätestens nach 800 Treffern.
- **Die Rechte sind die des Volltextes**, in der Anweisung, die die Stücke ordnet:
  Bereiche, Entwürfe, Papierkorb, Tags, der Leseumfang eines Agenten, die KI-Richtlinie
  und KI-Sperren. Was für KI gesperrt ist, steht nicht im Index; Personen finden es nur
  nach seinen Wörtern. Ein Stück eines inzwischen geänderten Textes zählt erst wieder,
  wenn es neu eingebettet ist.
- **Nur nach Wörtern** gesucht wird: ein Ticket-Schlüssel, eine Anfrage mit einer
  "Wortgruppe in Anführungszeichen" oder einem ausgeschlossenen `-wort`, alles ohne fertige
  Generation und jede Suche, deren Vektor nicht binnen 0,2 Sekunden da ist. Die API
  beginnt beim Start, das Modell im Hintergrund zu laden, wo eine Generation fertig ist
  (gemessen: 2,4 Sekunden); bis dahin wird nach Wörtern gesucht. Je Prozess werden
  höchstens zwei Anfragen gleichzeitig eingebettet, acht weitere warten der Reihe nach,
  und eine Person belegt höchstens drei dieser Plätze, auch über `/mcp` (das Token eines
  Agenten zählt für den Agenten) und im Worker mit allen Läufen, die sie angestoßen hat.
- **Weitere Seiten** einer Liste gehen so weiter, wie sie begann: mit dem Besten, was noch nicht
  gezeigt wurde. So kommt nichts doppelt und fehlt nichts, wenn sich zwischendurch ein Text
  ändert. Eine Seite wartet bis zu 5 Sekunden auf ihren Vektor, auch auf ein Modell, das
  noch lädt. Geht die Liste nicht weiter (das Modell ist weg oder zu langsam, eine neue
  Generation in Gebrauch), antwortet die Seite 409 `search.list_expired`; das Gezeigte
  bleibt stehen, und das Suchfenster bietet an, erneut zu suchen.
- **Agenten** suchen im Worker, der das Modell für den Index ohnehin hält; die Anfrage wird
  eingebettet, bevor die Transaktion des Werkzeugs beginnt.
- **PostgreSQL:** Bis 10.000 Stücke, die jemand sehen darf, werden die nächsten exakt
  berechnet, die Rechte zuerst; darüber führt der HNSW-Index, gegen die Rechte geprüft, und
  der exakte Weg springt ein, wenn weniger als 200 übrig bleiben (höchstens drei je Quelle), solange die Person
  höchstens 50.000 Stücke sieht; darüber nimmt die Suche, was der Index gab, also
  vielleicht weniger Treffer nach Bedeutung (`hnsw_short`). Für große Bestände ist
  **pgvector 0.8 oder neuer empfohlen**: Dort geht die Indexsuche weiter, bis genug
  sichtbare Treffer da sind. 0.6 und 0.7 genügen, sehen aber nur 1.000 Nachbarn an: Wer
  mehr als 10.000 Stücke und doch nur einen kleinen Teil des Ganzen sieht, geht immer
  beide Wege, und der exakte berechnet bis zu 50.000 Abstände (rund fünfmal die unten
  gemessene Arbeit).
- **Während des Indexierens** im selben Prozess (Rolle `all`, und Suchen der Agenten im
  Worker) teilt sich eine Anfrage das Modell und seine Kerne mit den Stapeln. Gemessen
  neben einem Stapel von 8 Stücken: p50 53 ms, p95 74 ms, höchstens 88 ms; die Suche nach
  Bedeutung geht also weiter. Braucht der Vektor auf einer langsameren Maschine länger als
  0,2 Sekunden, suchen diese Anfragen nach Wörtern, bis der Index steht. (Gemessen mit
  den vollen Gewichten.) Eine zweite Kopie des Modells kostete weitere 770 MiB. Ein eigener Worker hält die Suchen der API davon
  getrennt.
- **Gemessen** (`scripts/measure_search.py`, erfundene Vektoren, ohne Modell): bei 20.000
  Stücken, 4 vCPU, pgvector 0.6.0 brauchte die Suche p95 89 ms für eine Person, die 9.967
  davon sieht (Volltext allein 22 ms), 98 ms bei 17.001, 58 ms bei 1.679, und fand alle
  der 20 nächsten. Nur Seiten: Gibt es ebenso viele Tickets und Dateien, kommt je Art ihr
  Teil dazu (geschätzt 40 bis 50 ms bei 10.000 Stücken, nicht gemessen). Die Zeit für das
  Einbetten der Anfrage ist nicht enthalten: mit dem echten Modell p50 28 ms, p95 37 ms
  auf einem sonst freien Runner (166 Fragen). Zwei Anfragen mit je 1.000 Zeichen zugleich
  brauchten p50 521 ms und p95 607 ms: So lange Texte werden nach ihren Wörtern gesucht.
- **Metriken:** `herd_search_total{outcome}` (`hybrid`; Volltext wegen der Eingabe:
  `words`; oder weil Modell oder Index fehlen, `no_model`, `no_index`, das Modell noch
  lädt, `loading`, oder der Vektor nicht rechtzeitig da war: `timeout`, `busy`, `failed`),
  `herd_search_nearest_total{path}` (`exact`, `hnsw`, `hnsw_exact`, `hnsw_short`) und das Histogramm
  `herd_search_embedding_seconds`. Kein Alarm: Eine Suche ohne Vektor antwortet trotzdem,
  nach Wörtern. Sind `timeout` oder `busy` ein großer Anteil, geben Sie der API mehr
  Prozessor. Die Anfrage selbst steht in keinem Log, keiner Metrik und keinem Fehler.

## Testen ohne Anbieter

`backend/tests/support/openai_stub.py` ist ein lokaler Anbieter für Tests und e2e:
`cd backend && uv run python -m tests.support.openai_stub --port 8099`, gesteuert über
`/_stub/script`, `/_stub/log`, `/_stub/reset`.

- Er bietet die Modelle `gpt-6-luna`, `gpt-6-luna-mini` und `text-embedding-3-small`
  an und antwortet ohne Skript mit „stub reply“. In der KI-Verwaltung eine Verbindung
  der Art `local` mit `base_url` `http://127.0.0.1:8099/v1` (ohne Schlüssel) anlegen,
  testen und als Standardzuordnung wählen; danach einen Agenten anlegen und ihm eine
  Direktnachricht schreiben (ein Worker muss laufen, z. B. `HERD_ROLE=all`).
- `POST /_stub/script` mit `{"replies": [{"content": "…"}, {"tool_calls": [{"name":
  "search", "arguments": {"query": "…"}}]}]}` legt die nächsten Antworten fest (eine je
  Modellaufruf, über alle Läufe hinweg), `{"delay": 1}` verzögert jede Antwort,
  `{"failures": [429]}` lässt den nächsten Aufruf scheitern. `GET /_stub/log` zeigt, was
  ein Anbieter bekommen hätte (mit Kopfzeilen: nur zum Testen).
- Der Stub ist Testcode, nicht Teil des Images.
