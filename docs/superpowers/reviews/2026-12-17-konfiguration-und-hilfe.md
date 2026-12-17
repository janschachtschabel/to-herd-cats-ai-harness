# Konfiguration und Hilfetexte — die Liste (Schlusspaket, Task 7, A2)

Stand: 17.12.2026, Zweig des Schlusspakets nach Welle 1 (`f5ead82`). Diese Liste ist die
Arbeitsgrundlage für Task 8 (Hilfetexte, Wegweiser, `/admin/system`) und Task 9
(`docs/KONFIGURATION.md`). Sie ändert keinen Code. Task 8 hakt jede erledigte Zeile in der
Spalte „Erledigt“ mit dem Commit ab.

## Wie geprüft

1. **Inventar aus dem Code.** Routen aus `frontend/src/app/router/{adminRoutes,adminAiRoutes,
   aiRoutes,routes,spaceRoutes,tokenRoutes,driveRoutes,mailRoutes}.tsx` und
   `app/shell/nav.ts`; jedes Formularelement (`Field` mit oder ohne `hint`, `NativeSelect`,
   `Input`, `Textarea`, `input` als Checkbox/Radio/Datei) per Skript aus `features/`
   (421 Stellen, 226 davon in `Field`; 86 `Field` tragen einen Hinweis); jede Aktion mit
   Folgen über `ConfirmDialog` (43 Dateien). Die deutschen Texte aus
   `frontend/src/locales/de/*.json` daneben gelesen.
2. **Ansehen in der laufenden App** (Rolle `all`, gebautes SPA, eigene Datenbank, Demo-Daten
   per `scripts/demo_seed`; dazu eine Administratorin „Ada Admin“): als **Eigentümerin**
   (`owner@example.com`), **Administratorin**, **Moderatorin** (Anna, Moderator in
   „Team Nord“, Systemrolle Mitglied) und **Mitglied** (Ben, Autor in „Team Nord“). Ein
   Playwright-Durchlauf folgt von der Startseite jedem sichtbaren Link (Breitensuche,
   Tiefe 3) und zählt so die Klicks; von jeder Seite im Umfang wurden Text und ein
   Bildschirmfoto genommen. Was hinter einem Knopf, Menü oder Dialog liegt, ist von Hand aus
   dem Code nachgezählt (+1 je Knopf/Menü).
3. **Zustand der Installation beim Ansehen:** Drive, E-Mail, Kalender-Abgleich und Feeds
   aus (Standard); keine KI-Verbindung; MCP-Zugang an (Demo). Was nur mit KI sichtbar ist
   (Agenten, Läufe, Freigaben, „Meine Aufgaben“), ist aus dem Code beurteilt.

**Schwere:** *fehlt* = kein Hilfetext, wo die Folge nicht offensichtlich ist; *unklar* = ein
Text ist da, sagt aber nicht, was passiert, ist falsch oder voller Fachwörter, oder ist
nicht per `aria-describedby` mit dem Element verknüpft (markiert **[aria]**: sichtbar, aber
für Screenreader nicht dem Element zugeordnet; Task 8, Schritt 3 verlangt die Verknüpfung);
*versteckt* = die Einstellung oder ihr Zustand ist für die Person nicht auffindbar; *ok* =
nichts zu tun (nur bei Elementen mit Folgen aufgeführt, damit die Liste zeigt, dass sie
geprüft wurden).

**Klicks von der Startseite** (gemessen, Eigentümerin/Admin): jede Verwaltungsseite der
Seitenleiste 1 Klick; die KI-Unterseiten 2 (Seitenleiste „KI“ → Reiter); Einstellungen
eines Bereichs 2 (Bereich → „Mitglieder und Einstellungen“), der Einstellungsdialog 3;
Profil 2 (Benutzermenü oben rechts → „Profil“, kein Link in der Seitenleiste);
Zugangstoken 3; Kalender-Feeds und Abos 3 (Kalender → „Kalender verwalten“ → Eintrag);
„Verbundene Kalender“ 3 (nur mit `calendar.sync` oder einem Konto, sonst nirgends
verlinkt). Moderatorin und Mitglied erreichen nur Bereiche, Tickets, Kalender und das
Profil.

## Tabelle 1: Seiten und Elemente

Spalten wie im Plan; davor eine Nummer zum Abhaken, dahinter „Erledigt“ (Task 8).

### Übergreifend

| Nr. | Seite | Element | Art | Erreichbar über | Hilfetext da? | Befund | Schwere | Vorschlag (de-Text) | Erledigt |
|---|---|---|---|---|---|---|---|---|---|
| X1 | `/admin` | Einstieg in die Verwaltung | Zustand | Seitenleiste „Verwaltung“ ist nur eine Überschrift; `/admin` leitet auf die erste erlaubte Seite (meist „Personen“) | nein | Keine Übersicht: Wer die Verwaltung zum ersten Mal öffnet, erfährt nicht, welche der bis zu 12 Seiten wofür da ist; die Seitenleiste zeigt nur Wörter („Anmeldung“, „Integrationen“). | versteckt | Übersichtsseite `/admin` mit je einer Karte: „Personen — Wer sich anmelden kann und mit welcher Rolle.“ … (Texte aus den `description`s unten), nur was `/auth/me` erlaubt (Task 8, `AdminHome`). | 9c6122e |
| X2 | alle Verwaltungsseiten | Einstellungen der Umgebung (`HERD_*`) | Zustand | nirgends | nein | Was nur der Betrieb setzt (Sicherungsplan und -aufbewahrung, ob ein Geheimschlüssel, eine Virenprüfung, ein Ausgangs-Proxy gesetzt sind, erlaubte Hosts, Grenzen, Intervalle), sieht in der App niemand. Fehlermeldungen verweisen teils auf Variablen (`HERD_SECRET_KEY` in `calendar.feeds.keyMissing`, `backup.check.key`), ohne dass man nachsehen kann. | versteckt | Seite `/admin/system` „System“: „Was der Betrieb für diese Installation eingestellt hat. Geändert wird es nur in der Umgebung des Servers (siehe docs/KONFIGURATION.md).“ (Task 8; Inhalt: Tabelle 2). | 9c6122e |
| X3 | Profil | Weg zum Profil | Aktion | Benutzermenü oben rechts (2 Klicks) | – | Hilfetexte sagen „im Profil“ (`mail.page`, Drive-Anhängen, Zeitzonenhinweis), die Seitenleiste hat keinen Eintrag; wer das Menü nicht kennt, sucht. | unklar | Wo ein Text auf das Profil verweist, den Weg nennen: „im Profil (oben rechts unter deinem Namen)“; die Verweise sind schon Links, nur der Text fehlt. | 47e2e83 |
| X4 | Profil, Personen | Eigener Name | Feld | nur Verwaltung → Personen → Bearbeiten | – | Die erste Eigentümerin heißt nach der Installation wie der lokale Teil ihrer Adresse („owner“) und erscheint so in jeder Liste; im Profil lässt sich der Name nicht ändern, und nichts sagt, wo es geht. | versteckt | Im Profil unter „Sprache“: „Deinen Namen ändert die Verwaltung unter Personen.“ (für Admins mit Link „Namen ändern“ auf die eigene Zeile). | 6e24c08 |
| X5 | Sicherung / Personen | Wort für die Rolle „owner“ | Zustand | – | – | „Nur Inhaber sehen diese Seite“ (Sicherung) gegen „Eigentümer“ (Rollenname in Personen). | unklar | `backup.description`: „… Nur Eigentümerinnen und Eigentümer sehen diese Seite.“ | 9c6122e |
| X6 | alle Seiten unter `/admin/ai/*` | Seitentitel | Zustand | Reiter | – | Alle acht Reiter tragen dieselbe Überschrift „KI“; welcher Reiter offen ist, zeigt nur seine Hervorhebung. | unklar | Überschrift „KI: Verbindungen“, „KI: Zuordnung“ … (oder der Reitername als `h1`, „KI“ als Abschnitt darüber). | 462c6e1 |
| X7 | Bereich → Seite | „Für KI sperren“ | Aktion | Seite → Menü „…“ (2 Klicks ab der Seite) | nein | Der Menüeintrag sagt nicht, was die Sperre bewirkt und wer sie wieder aufhebt. | unklar | Beim Sperren bestätigen: „Agenten, Zugangstoken und KI-Suche lesen diese Seite und ihre Anhänge ab sofort nicht mehr. Aufheben kann die Sperre, wer die Seite bearbeiten darf.“ (Recht beim Bau prüfen). | 514387d |

### `/admin/users` — Personen

| Nr. | Seite | Element | Art | Erreichbar über | Hilfetext da? | Befund | Schwere | Vorschlag (de-Text) | Erledigt |
|---|---|---|---|---|---|---|---|---|---|
| U1 | Personen | Seitenbeschreibung | Zustand | Seitenleiste (1) | ja | „Wer sich anmelden kann, mit welcher Rolle.“ | ok | – | |
| U2 | Person anlegen / bearbeiten | Rolle (Eigentümer, Administrator, Mitglied, Gast) | Feld | „Person anlegen“ bzw. „Bearbeiten“ (2) | nein | Was eine Rolle darf, steht nirgends; „Gast“ und „Eigentümer“ sind ohne Erklärung, ebenso, dass Admins fremde Bereiche nur ausdrücklich und protokolliert öffnen. | fehlt | Hinweis unter dem Feld, je nach Wahl: „Mitglied: arbeitet in den Bereichen, in die es aufgenommen wird, und sieht offene Bereiche. Gast: sieht nur Bereiche, in die es eingeladen ist, und kann niemanden suchen. Administrator: verwaltet Personen, Gruppen, KI und Einstellungen. Eigentümer: wie Administrator, dazu Sicherungen; es muss immer mindestens einen geben.“ | 6e24c08 |
| U3 | Person bearbeiten | Rolle wechseln zu „Gast“ | Feld | Bearbeiten (2) | nein | Folgen fehlen: Feeds der Person enden für immer, ihr Kalender-Abgleich und ihre Zugangstoken ruhen. | unklar | Beim Wechsel zu Gast: „Als Gast enden ihre Kalender-Feeds sofort (sie kommen nicht zurück), ihr Kalender-Abgleich ruht, und sie kann keine Zugangstoken mehr anlegen.“ | 6e24c08 |
| U4 | Personen | Sprache | Feld | Anlegen/Bearbeiten (2) | nein | Selbsterklärend. | ok | – | |
| U5 | Personen | Passwort / Neues Passwort | Feld | Anlegen/Bearbeiten (2) | ja | Sagt Länge und dass ein neues Passwort überall abmeldet. | ok | – | |
| U6 | Personen | „Deaktivieren“ | Aktion | Zeile (1) + Bestätigung | ja | Sagt nur „abgemeldet, Mitgliedschaften bleiben“. Es fehlen: Feeds enden, Kalender-, Drive- und Mail-Verbindungen ruhen, Agenten, für die sie verantwortlich ist, antworten nicht mehr, und wie man es rückgängig macht. | unklar | `users.deactivate.text`: „{{name}} wird sofort abgemeldet und kann sich nicht mehr anmelden. Ihre Kalender-Feeds enden für immer; ihre Kalender-, Drive- und E-Mail-Verbindungen ruhen, und Agenten, für die sie verantwortlich ist, antworten nicht mehr. Mitgliedschaften und Inhalte bleiben. Mit „Reaktivieren“ geht es weiter.“ | 6e24c08 |
| U7 | Personen | „Abmelden“ | Aktion | Zeile (1) + Bestätigung | ja | Klar. | ok | – | |
| U8 | Personen | „Wartet auf Freigabe“, Freigeben/Ablehnen | Aktion | Reiter (2) + Bestätigung | ja | Klar, nennt „ohne KI“. | ok | – | |
| U9 | Personen | Zweiten Faktor zurücksetzen | Aktion | Zeile + Bestätigung | ja | Bestätigung vorhanden. | ok | – | |

### `/admin/sign-in` — Anmeldung

| Nr. | Seite | Element | Art | Erreichbar über | Hilfetext da? | Befund | Schwere | Vorschlag (de-Text) | Erledigt |
|---|---|---|---|---|---|---|---|---|---|
| S1 | Anmeldung | Seitenbeschreibung, leerer Zustand | Zustand | Seitenleiste (1) | ja | „Noch kein Anbieter eingerichtet. Personen melden sich mit Passwort an.“ sagt, was gilt. | ok | – | |
| S2 | Anbieter | Issuer | Feld | „Anderen Anbieter hinzufügen“ (2) | nein (nur Platzhalter) | Fachwort ohne Erklärung. | fehlt | „Die Adresse des Anbieters, unter der er sich beschreibt (OpenID Connect Discovery), etwa https://login.example.com/realms/firma. Steht in der Anleitung des Anbieters.“ | 6e24c08 |
| S3 | Anbieter | Client-ID | Feld | (2) | nein | Woher sie kommt, steht nur beim Google-Dialog. | fehlt | „Vergibt der Anbieter, wenn du dort diese App registrierst.“ | 6e24c08 |
| S4 | Anbieter | Scopes | Feld | (2) | nein | Fachwort; was leer bedeutet, unklar. | fehlt | „Welche Angaben die App anfordert; Standard: openid email profile. Nur ändern, wenn der Anbieter es verlangt.“ | 6e24c08 |
| S5 | Anbieter | Secret: Umgebungsvariable | Feld | (2) | teils (Platzhalter `HERD_OIDC_GOOGLE_SECRET`) | Für Nicht-Fachleute unverständlich, warum und wie. | unklar | „Nur, wenn der Betrieb das Secret auf dem Server hinterlegt hat: der Name der Variablen, beginnend mit HERD_OIDC_.“ | 6e24c08 |
| S6 | Anbieter | Selbstregistrierung, E-Mail vertrauen, Domains | Feld | (2) | ja | Gute Hinweise mit Folge; Domain-Hinweis knapp. | ok | – | |
| S7 | Anbieter | Eingeschaltet | Feld | (2) | ja (im Label) | Folge beim Ausschalten (wer nur so angemeldet ist, kommt nicht mehr hinein) fehlt. | unklar | „Aus: Der Knopf verschwindet von der Anmeldeseite; wer kein Passwort hat, kann sich bis zum Einschalten nicht anmelden.“ | 6e24c08 |
| S8 | Anbieter | Löschen | Aktion | Karte + Bestätigung | ja | Bestätigung vorhanden (Sitzungen enden). | ok | – | |

### `/admin/groups`, `/admin/groups/:id` — Gruppen

| Nr. | Seite | Element | Art | Erreichbar über | Hilfetext da? | Befund | Schwere | Vorschlag (de-Text) | Erledigt |
|---|---|---|---|---|---|---|---|---|---|
| G1 | Gruppen | Beschreibung, leerer Zustand | Zustand | Seitenleiste (1) | ja | Sagt, wozu Gruppen dienen. | ok | – | |
| G2 | Gruppe | Mitglied hinzufügen | Feld | Gruppe (2) | nein | Selbsterklärend; dass eine Gruppe erst über eine Bereichsmitgliedschaft wirkt, sagt nur die Listenseite. | ok | – | |
| G3 | Gruppe | Löschen | Aktion | Gruppe + Bestätigung | ja | Sagt, dass Mitgliedschaften in Bereichen mitgehen. | ok | – | |
| G4 | Gruppe | Seitenbeschreibung | Zustand | (2) | nur wenn die Gruppe eine Beschreibung hat | Ohne Beschreibung steht nichts unter dem Titel. | unklar | Ersatztext: „Personen dieser Gruppe; die Gruppe wirkt in den Bereichen, deren Mitglied sie ist.“ | 9c6122e |

### `/admin/tags` — Tags

| Nr. | Seite | Element | Art | Erreichbar über | Hilfetext da? | Befund | Schwere | Vorschlag (de-Text) | Erledigt |
|---|---|---|---|---|---|---|---|---|---|
| T1 | Tags | Beschreibung, Löschen | Zustand/Aktion | Seitenleiste (1) | ja | Klar, Bestätigung mit Folge. | ok | – | |
| T2 | Tags | Farbe | Feld | „Neuer Tag“ (2) | nein | Selbsterklärend. | ok | – | |

### `/admin/audit` — Protokoll

| Nr. | Seite | Element | Art | Erreichbar über | Hilfetext da? | Befund | Schwere | Vorschlag (de-Text) | Erledigt |
|---|---|---|---|---|---|---|---|---|---|
| A1 | Protokoll | Spalte „Aktion“ | Zustand | Seitenleiste (1) | – | Nur 20 Aktionen haben einen Namen; nach dem Laden der Demo stehen 14 von 19 vorkommenden Aktionen als Code da (`access_token.created`, `mcp.settings_set`, `sprint.started` …). | unklar | Jede Aktion, die der Code schreibt, mit de/en-Namen („Zugangstoken angelegt“, „MCP-Zugang geändert“, „Sprint gestartet“); ein Test vergleicht die Aktionen des Backends mit den Schlüsseln `audit.actions.*`. | 9c6122e |
| A2 | Protokoll | Filter „Aktion“ | Feld | (1) | nein | Bietet nur die 20 benannten Aktionen an; nach allen anderen lässt sich nicht filtern. | unklar | Mit A1 die ganze Liste anbieten, nach Gebieten gruppiert (Personen, Bereiche, KI, Kalender, Drive, E-Mail, Sicherung). | 9c6122e |
| A3 | Protokoll | Spalte „Einzelheiten“ | Zustand | (1) | – | Rohe Schlüssel und Werte (`time_zone: – → UTC`, `space_id: 01a2…`, `enabled: {"to":true,"from":false}`). | unklar | Bekannte Felder benennen („Zeitzone“, „Bereich“ als Name), JSON-Werte als „aus → an“. | 9c6122e |
| A4 | Protokoll | Filter „Person“ | Feld | (1) | nein | Selbsterklärend. | ok | – | |

### `/admin/dm-inspect` — Einsicht in Direktnachrichten

| Nr. | Seite | Element | Art | Erreichbar über | Hilfetext da? | Befund | Schwere | Vorschlag (de-Text) | Erledigt |
|---|---|---|---|---|---|---|---|---|---|
| D1 | Einsicht | Person, Begründung, „Einsicht beginnen“ | Feld/Aktion | Seitenleiste (1) | ja | Regeln und Folge (protokolliert, Teilnehmende sehen es, 60 min) stehen da. | ok | – | |

### `/admin/ai` — KI: Verbindungen

| Nr. | Seite | Element | Art | Erreichbar über | Hilfetext da? | Befund | Schwere | Vorschlag (de-Text) | Erledigt |
|---|---|---|---|---|---|---|---|---|---|
| K1 | Verbindungen | Seitenbeschreibung | Zustand | Seitenleiste (1) | ja | „Anbieter, die das OpenAI-Protokoll sprechen“ setzt Fachwissen voraus. | unklar | „Hier verbindest du die App mit einem KI-Anbieter (etwa OpenAI, einem Dienst in der EU oder einem Modell im eigenen Haus). Ohne Verbindung hat niemand KI. Schlüssel werden nur geschrieben, nie angezeigt.“ | 462c6e1 |
| K2 | Verbindung | Art | Feld | „Verbindung einrichten“ (2) | ja | Die Wahl „b-api“ ist ein unerklärter Name; „OpenAI-kompatibel“ ebenso. | unklar | Hinweis je Art: „OpenAI: der Dienst von OpenAI. OpenAI-kompatibel: jeder Dienst mit derselben Schnittstelle (etwa Mistral, ein EU-Anbieter). b-api: die KI-Schnittstelle der Bildungsplattform (…). Lokal: ein Modell im eigenen Netz, auch über http.“ (b-api beim Bau aus `docs/KI.md` übernehmen). | 462c6e1 |
| K3 | Verbindung | Datenort (Extern, EU, Lokal) | Feld | (2) | ja | Hinweis sagt, wozu, aber nicht, was die drei Werte heißen. | unklar | „Extern: Anbieter außerhalb der EU. EU: Anbieter, der Daten nur in der EU verarbeitet. Lokal: im eigenen Haus. Bereiche erlauben in ihrer KI-Richtlinie bestimmte Datenorte.“ | 462c6e1 |
| K4 | Verbindung | Zweck (Chat, Embedding, beides) | Feld | (2) | nein | Ohne Hinweis; Embeddings nutzt die App noch nicht (M5 Tasks 8–11 offen). | fehlt | „Chat: Agenten antworten damit. Embedding: für die Suche nach Bedeutung (kommt in einer späteren Version; heute ohne Wirkung).“ | 462c6e1 |
| K5 | Verbindung | Token-Parameter | Feld | (2) | nein | Reines Fachwort, Wert „Automatisch“. | fehlt | „Wie die Höchstlänge einer Antwort an den Anbieter geht. Lass „Automatisch“ stehen, außer der Test meldet einen Fehler zu max_tokens.“ | 462c6e1 |
| K6 | Verbindung | Gleichzeitige Läufe | Feld | (2) | nein | Was leer bedeutet und was beim Erreichen passiert, fehlt. | fehlt | „Wie viele Agentenläufe diese Verbindung zugleich nutzen dürfen; weitere warten. Leer: keine Grenze.“ | 462c6e1 |
| K7 | Verbindung | Anfragen je Minute | Feld | (2) | nein | Wie K6. | fehlt | „Höchstens so viele Modellaufrufe je Minute; darüber wartet ein Lauf. Leer: keine Grenze. Setze sie unter das Limit deines Anbieters.“ | 462c6e1 |
| K8 | Verbindung | Eingeschaltet | Feld | (2) | nein | Folge des Ausschaltens fehlt. | fehlt | „Aus: Niemand nutzt diese Verbindung; Personen und Agenten, denen sie zugeordnet ist, haben keine KI, bis du sie einschaltest.“ | 462c6e1 |
| K9 | Verbindung | Preise je Modell | Feld | **nicht in der Oberfläche** | – | Verbrauch und Euro-Budgets zählen nur Aufrufe „mit hinterlegtem Preis“; der Preis lässt sich nur über die API setzen (`prices` an der Verbindung), kein Formular zeigt ihn. | versteckt | Feld je Modell „Preis je Million Tokens (Eingabe / Ausgabe, Euro)“ mit Hinweis: „Nur damit zeigen Verbrauch und Budgets Kosten.“ — oder, bis es gebaut ist, im Hinweis der Budgets: „Preise setzt derzeit nur der Betrieb über die API (docs/KI.md).“ | 462c6e1 |
| K10 | Verbindung | Schlüssel aus Umgebungsvariable | Feld | (2) | ja | Hinweis nennt `HERD_AI_`; für Nicht-Fachleute: „Lass das, wenn du es nicht brauchst“ fehlt. | unklar | „Nur, wenn der Betrieb den Schlüssel auf dem Server hinterlegt hat. Sonst: Schlüssel eingeben.“ | 462c6e1 |
| K11 | Verbindung | Löschen, Testen | Aktion | Karte | ja | Bestätigung sagt, wann es nicht geht. | ok | – | |

### `/admin/ai/assignments` — KI: Zuordnung

| Nr. | Seite | Element | Art | Erreichbar über | Hilfetext da? | Befund | Schwere | Vorschlag (de-Text) | Erledigt |
|---|---|---|---|---|---|---|---|---|---|
| Z1 | Zuordnung | Leerer Zustand ohne Verbindung | Zustand | Reiter (2) | ja | Sagt nicht, wo man eine Verbindung anlegt. | unklar | „Noch keine Verbindung eingerichtet. Lege zuerst unter „Verbindungen“ eine an; ohne Verbindung hat niemand KI.“ mit Link. | 462c6e1 |
| Z2 | Zuordnung | Standard, Gruppen, Personen | Feld | (2) | ja | Reihenfolge und „Keine KI“ erklärt. | ok | – | |
| Z3 | Zuordnung | Persönliche Agenten erlauben | Schalter | (2) | ja **[aria]** | Text mit Folge vorhanden, nicht verknüpft. | unklar | Verknüpfen (`aria-describedby`). | 9c6122e |

### `/admin/ai/usage`, `/admin/ai/budgets` — Verbrauch, Budgets

| Nr. | Seite | Element | Art | Erreichbar über | Hilfetext da? | Befund | Schwere | Vorschlag (de-Text) | Erledigt |
|---|---|---|---|---|---|---|---|---|---|
| B1 | Verbrauch | Aufteilen nach, Von, Bis | Feld | Reiter (2) | nein | Selbsterklärend; „Kosten nur, wo ein Preis hinterlegt ist“ verweist auf K9. | unklar | Mit K9 erledigen. | 462c6e1 |
| B2 | Budgets | Gilt für, Tokens je Tag, Euro je Tag | Feld | Reiter (2) | ja | Gute Hinweise mit Folge (UTC-Tag, ein Aufruf Überschreitung). | ok | – | |
| B3 | Budgets | Budget löschen | Aktion | Zeile + Bestätigung | ja | Bestätigung vorhanden. | ok | – | |

### `/admin/ai/mcp`, `/admin/ai/mcp-servers`, `/admin/ai/connectors`, `/admin/ai/catalog`

| Nr. | Seite | Element | Art | Erreichbar über | Hilfetext da? | Befund | Schwere | Vorschlag (de-Text) | Erledigt |
|---|---|---|---|---|---|---|---|---|---|
| M1 | MCP-Zugang | Zugangstoken erlauben | Schalter | Reiter (2) | ja **[aria]** | Folge beim Ausschalten steht da; Text nicht verknüpft. Fachwort „MCP“ unerklärt. | unklar | Verknüpfen; Seitenbeschreibung: „MCP ist die Schnittstelle, über die KI-Programme wie Claude Code oder Codex mit dieser App arbeiten …“ | 9c6122e |
| M2 | MCP-Zugang | Datenort der Clients | Feld | (2) | ja | Gut erklärt. | ok | – | |
| M3 | MCP-Zugang | Token widerrufen | Aktion | Liste + Bestätigung | ja | – | ok | – | |
| M4 | MCP-Server | Seitenbeschreibung, Fachwörter | Zustand | Reiter (2) | ja | „MCP-Server“, „Werkzeugquelle“, „Fingerabdruck“ (in Hinweisen) ohne Erklärung. | unklar | „Ein MCP-Server ist ein Dienst außerhalb dieser App (etwa GitHub), der Agenten Werkzeuge anbietet. Jedes Werkzeug gibst du einzeln frei; ändert der Server ein Werkzeug, ist es gesperrt, bis du es neu freigibst.“ | 462c6e1 |
| M5 | Server | Eingeschaltet | Feld | „Server hinzufügen“ (3) | nein | Folge fehlt. | fehlt | „Aus: Kein Agent ruft Werkzeuge dieses Servers auf; Freigaben bleiben.“ | 462c6e1 |
| M6 | Server | Adresse, Datenort, Zugang, Konnektor, OAuth-App | Feld | (3) | ja | Hinweise da; „Konnektor“ als Wort erklärt sich erst auf der Seite „Konnektoren“. | unklar | Beim Feld „Geteilter Konnektor“: „Ein gespeicherter Zugang (Token oder Anmeldung), angelegt unter „Konnektoren“.“ | 462c6e1 |
| M7 | Server | Werkzeug: Einstufung lesend/schreibend, Freigeben | Feld/Aktion | Server (3) | ja | Klar, warnt vor unverbindlicher Angabe des Servers. | ok | – | |
| M8 | Server | Neue Adresse trennt Konnektoren | Feld | Bearbeiten (3) | ja | Checkbox „geteilten Konnektor behalten“ mit Text. | ok | – | |
| M9 | Konnektoren | Seitenbeschreibung | Zustand | Reiter (2) | ja | Fachwörter (OAuth, Kopfzeile) für Nicht-Fachleute; „OAuth-App“ unerklärt. | unklar | „Ein Konnektor ist ein gespeicherter Zugang zu einem fremden Dienst, den Agenten über MCP-Server nutzen. Eine OAuth-App brauchst du, wenn sich Personen beim Dienst selbst anmelden sollen (etwa eine GitHub-App).“ | 462c6e1 |
| M10 | Konnektor, OAuth-App | Felder | Feld | (3) | ja | Durchweg mit Hinweisen (Art, Kopfzeile, Endpunkte, Scopes). | ok | – | |
| M11 | Katalog | Vorlagen | Aktion | Reiter (2) | ja | Klar; Links auf die Anbieter. | ok | – | |

### `/admin/agents`, `/admin/agents/:id` — Agenten

| Nr. | Seite | Element | Art | Erreichbar über | Hilfetext da? | Befund | Schwere | Vorschlag (de-Text) | Erledigt |
|---|---|---|---|---|---|---|---|---|---|
| AG1 | Agenten | Leerer Zustand ohne Verbindung | Zustand | Seitenleiste (1) | ja | „Erst eine KI-Verbindung einrichten“ ohne Link. | unklar | Link „Zu den KI-Verbindungen“ dazu. | 462c6e1 |
| AG2 | Agent | Modell (Verbindung + Modell) | Feld | „Agent anlegen“ (2) | nein | Dass der Agent das Modell nutzt, gleich wem es antwortet, und die Kosten auf das Budget der Organisation/des Agenten gehen, steht nicht da. | fehlt | „Mit diesem Modell arbeitet der Agent für jede Person, die ihn fragt. Sein Verbrauch zählt für ihn und für die Organisation.“ | 166413a |
| AG3 | Agent | Höchstens Schritte | Feld | (2) | nein | Was ein Schritt ist und was am Limit passiert, fehlt. | fehlt | „Ein Schritt ist ein Modellaufruf mit seinen Werkzeugen. Am Limit endet der Lauf und sagt es.“ | 166413a |
| AG4 | Agent | Höchstens Sekunden | Feld | (2) | nein | Wie AG3. | fehlt | „So lange darf ein Lauf höchstens dauern; danach endet er und sagt es. Wartezeiten auf Freigaben zählen nicht.“ (beim Bau prüfen) | 166413a |
| AG5 | Agent | Name, Kurzvorstellung, Anweisungen, Verantwortliche, Status | Feld | (2) | ja (bis auf Name) | Gut. | ok | – | |
| AG6 | Agent | Autonomiestufe (1–4) | Feld (Radio) | Agent → „Stufe, Werkzeuge, Skills“ (3) | ja **[aria]** | Sehr gute Erklärungen je Stufe, aber nicht mit den Radios verknüpft. | unklar | Verknüpfen. | 9c6122e |
| AG7 | Agent | Werkzeuge: Wie die Stufe / Nur nach Freigabe / Gesperrt | Feld | (3) | ja (Abschnitt) | Klar. | ok | – | |
| AG8 | Agent | Bereiche des Agenten | Zustand | (3) | ja | Sagt, dass man Mitgliedschaften in den Einstellungen eines Bereichs setzt; kein Link. | unklar | „… in den Einstellungen eines Bereichs (Bereich → Mitglieder und Einstellungen).“ | 166413a |
| AG9 | Agent | Löschen | Aktion | Karte + Bestätigung | ja | – | ok | – | |
| AG10 | Externe Agenten | Stufe, Felder | Feld (Radio) | „Externen Agenten anlegen“ (2) | ja **[aria]** | Was ein „externer Agent“ ist, sagt die Seite nicht (nur die Dokumentation). | unklar | Im Dialog: „Ein externer Agent ist ein KI-Programm außerhalb dieser App (etwa Claude Code), das mit einem Agenten-Token Tickets abholt. Er läuft nicht hier und kostet hier nichts.“ | 166413a |

### `/admin/skills` und Bereich → Skills

| Nr. | Seite | Element | Art | Erreichbar über | Hilfetext da? | Befund | Schwere | Vorschlag (de-Text) | Erledigt |
|---|---|---|---|---|---|---|---|---|---|
| SK1 | Skills | Filter „Wo“ | Feld | Seitenleiste (1) | nein | Listet persönliche Bereiche nur mit dem Namen der Person („owner“, „Anna Nord“), ohne zu sagen, dass es ihr persönlicher Bereich ist. | unklar | Einträge „Persönlich: Anna Nord“; Gruppen „Organisationsweit“, „Team- und offene Bereiche“, „Persönliche Bereiche“. | 166413a |
| SK2 | Skills | Importieren: Datei | Feld | „Importieren“ (2) | ja | „Höchstens 10 MB.“ sagt nicht, welche Datei. | unklar | „Eine SKILL.md oder eine ZIP-Datei mit Ordnern, die je eine SKILL.md enthalten; höchstens 10 MB. Vorhandene Namen werden nicht überschrieben.“ | 166413a |
| SK3 | Skill | Name, Beschreibung, Wohin | Feld | „Skill anlegen“ (2) | ja (Name, Beschreibung) / nein (Wohin) | „Wohin“ ohne Folge. | fehlt | „Organisationsweit: jeder Agent kann ihn bekommen. Bereich: nur Agenten, die in diesem Bereich arbeiten.“ | 166413a |
| SK4 | Skills | Zuweisen an Agenten | Aktion | Agent → Skills (3) | ja | Weg geht nur vom Agenten aus; die Skill-Seite sagt nicht, wo man zuweist. | versteckt | Auf der Skill-Seite: „Zugewiesen wird beim Agenten: Verwaltung → Agenten → Stufe, Werkzeuge, Skills.“ | 166413a |

### `/admin/calendar` — Kalender-Einstellungen

| Nr. | Seite | Element | Art | Erreichbar über | Hilfetext da? | Befund | Schwere | Vorschlag (de-Text) | Erledigt |
|---|---|---|---|---|---|---|---|---|---|
| C1 | Kalender-Einstellungen | Seitenbeschreibung | Zustand | Seitenleiste (1) | **nein** | `PageHeader` ohne `description`. | fehlt | „Ob Personen ihre Google- oder CalDAV-Kalender verbinden und Feeds für andere Kalender-Apps anlegen dürfen, dazu die Google-Apps und der Zustand aller verbundenen Konten.“ | 9c6122e |
| C2 | Kalender-Einstellungen | Eigene Kalender verbinden | Schalter | (1) | ja **[aria]** | Folge da („hält jede Verbindung an“); Text nicht verknüpft. Wo Personen es dann finden, fehlt. | unklar | Verknüpfen; ergänzen: „Personen finden es im Kalender unter „Kalender verwalten“ → „Verbundene Kalender“.“ | 9c6122e |
| C3 | Kalender-Einstellungen | Feeds für andere Kalender-Apps | Schalter | (1) | ja **[aria]** | Folge da und Bestätigung beim Ausschalten. Nicht verknüpft. | unklar | Verknüpfen. | 9c6122e |
| C4 | Kalender-Einstellungen | Google-Apps, Verbundene Konten | Aktion/Zustand | (1) | ja | Gut erklärt (Weiterleitungs-URI, „Ändern …“, warum Entfernen scheitert). | ok | – | |
| C5 | Google-App | Client-ID, Clientschlüssel | Feld | „Google-App anlegen …“ (2) | ja (Dialog) | Wort „Clientschlüssel“, bei Drive „Client-Geheimnis“, bei Gmail „Client-Secret“: drei Wörter für dasselbe. | unklar | Einheitlich „Client-Secret“ (so heißt es in der Google Cloud Console). | 13adf6a |

### `/admin/integrations` — Integrationen (Drive, E-Mail)

| Nr. | Seite | Element | Art | Erreichbar über | Hilfetext da? | Befund | Schwere | Vorschlag (de-Text) | Erledigt |
|---|---|---|---|---|---|---|---|---|---|
| I1 | Integrationen | Seitenbeschreibung | Zustand | Seitenleiste (1) | **nein** | `PageHeader` ohne `description`; „Integrationen“ sagt Nicht-Fachleuten nichts. | fehlt | „Google Drive und E-Mail-Postfächer: ob Personen und Bereiche sie verbinden dürfen, die Google-Apps dafür und alle bestehenden Verbindungen.“ | 9c6122e |
| I2 | Integrationen | Schalter „Google Drive“ | Schalter | (1) | ja **[aria]** | Sagt nur „dürfen verbinden“; dass zuerst eine Google-App nötig ist, was Personen dann tun (Profil, Bereichseinstellungen) und dass nur gelesen wird, fehlt. Text nicht verknüpft. | unklar | „Personen und Bereiche dürfen Google Drive verbinden (nur lesen) und Dateien an Seiten, Tickets und Bereiche hängen. Dafür braucht es unten eine Google-App. Personen verbinden im Profil, Moderierende in den Einstellungen ihres Bereichs. Aus: niemand verbindet Neues, bestehende Verbindungen ruhen.“ | 9c6122e |
| I3 | Integrationen | Schalter „E-Mail“ | Schalter | (1) | ja **[aria]** | Wie I2; dass IMAP-Server auf ungewöhnlichen Ports nur gehen, wenn der Betrieb sie freigibt (`HERD_MAIL_ALLOWED_HOSTS`), fehlt. | unklar | „Personen und Bereiche dürfen Postfächer verbinden (IMAP oder Gmail), Mails lesen, beantworten und in Tickets übernehmen. Für Gmail braucht es unten eine Google-App. Personen verbinden im Profil, Moderierende in den Einstellungen ihres Bereichs. Aus: niemand verbindet Neues, bestehende Postfächer ruhen, kein Eingang wird abgeholt.“ | 9c6122e |
| I4 | Google-App für Drive / Gmail | Name, Client-ID, Secret | Feld | „Google-App anlegen“ / „App anlegen …“ (2) | nein (nur Dialogtext) | Kein Feld hat einen Hinweis; Knöpfe heißen verschieden; die Rückruf-Adresse erscheint erst nach dem Anlegen, ohne dass der Dialog das sagt. | fehlt | Name: „So sehen Personen die App, wenn es mehrere gibt.“ Dialog: „Die Rückruf-Adresse für die Google Cloud Console erscheint nach dem Anlegen in der Liste.“ Beide Knöpfe „Google-App anlegen …“. | 13adf6a |
| I5 | Drive-Verbindungen, Postfächer | Trennen | Aktion | Liste + Bestätigung | ja | Folge genannt. | ok | – | |

### `/admin/backup` — Sicherung

| Nr. | Seite | Element | Art | Erreichbar über | Hilfetext da? | Befund | Schwere | Vorschlag (de-Text) | Erledigt |
|---|---|---|---|---|---|---|---|---|---|
| BK1 | Sicherung | Zeitplan, Aufbewahrung, Offsite | Zustand | – | **nein** | Wann automatisch gesichert wird (`HERD_BACKUP_SCHEDULE`, Standard 02:30), wie viele Archive bleiben und ob eine Offsite-Kopie eingerichtet ist, steht nirgends; „Offsite“ ist nur eine Tabellenspalte. | versteckt | Absatz unter der Beschreibung: „Automatisch gesichert wird {{schedule}}; behalten werden {{daily}} tägliche, {{weekly}} wöchentliche und {{monthly}} monatliche Archive. Offsite-Kopie: eingerichtet / nicht eingerichtet. Ändern lässt sich das nur in der Umgebung des Servers (Verwaltung → System).“ | 9c6122e |
| BK2 | Sicherung | „Jetzt sichern“ | Aktion | (1) | teils | Dass ohne laufenden Worker nichts geschieht, sagt erst der Zustand „wartet auf den Worker“. | unklar | Hinweis neben dem Knopf: „Die Sicherung macht der Hintergrunddienst (Worker); läuft er nicht, bleibt sie auf „wartet“.“ | 9c6122e |
| BK3 | Sicherung | Archiv hochladen | Feld | (1) | teils | Größte erlaubte Größe (`HERD_BACKUP_UPLOAD_MAX_BYTES`) wird nicht genannt. | unklar | „Ein .tar-Archiv dieser Software, höchstens {{max}}.“ | 9c6122e |
| BK4 | Sicherung | Prüfen, Einspielen, Bestätigung durch Organisationsnamen | Aktion/Feld | Archiv → „Prüfen“ → „Einspielen …“ (3) | ja | Sehr deutlich (ersetzt alles, vorher Sicherung, Wartung, alle abgemeldet). | ok | – | |
| BK5 | Sicherung | Schlüssel (`HERD_SECRET_KEY`) in der Prüfung | Zustand | (3) | ja | Variable statt Erklärung. | unklar | „Geheimschlüssel der Installation (HERD_SECRET_KEY): ohne den passenden Schlüssel wären gespeicherte Zugänge unlesbar.“ | 9c6122e |

### Bereich → „Mitglieder und Einstellungen“ und Einstellungsdialog

| Nr. | Seite | Element | Art | Erreichbar über | Hilfetext da? | Befund | Schwere | Vorschlag (de-Text) | Erledigt |
|---|---|---|---|---|---|---|---|---|---|
| R1 | Bereich | Rollen Leser, Autor, Moderator, Verwalter | Feld | Reiter (2) | **nein** | Was eine Rolle darf, steht nirgends; „Verwalter“ ist mit dem Systemrecht „Administrator“ leicht zu verwechseln. | fehlt | Unter „Rolle“: „Leser: liest. Autor: schreibt Seiten und Tickets. Moderator: dazu Tags, Status, Drive, Postfächer, Vorschläge annehmen. Verwalter: dazu Mitglieder und die Einstellungen des Bereichs.“ (beim Bau mit `core/permissions.py` abgleichen) | 2ba5db6 |
| R2 | Bereich | Rolle ändern (Auswahl in der Zeile) | Feld | (2) | nein | Wirkt sofort ohne Rückfrage, auch „Verwalter“ geben oder sich selbst herabstufen. | unklar | Rückfrage nur beim Herabstufen der eigenen Rolle und beim Geben von „Verwalter“: „{{name}} darf dann Mitglieder und Einstellungen dieses Bereichs ändern.“ | 2ba5db6 |
| R3 | Bereich | Mitglied „Entfernen“ | Aktion | (2) | nein | Entfernt sofort, ohne Bestätigung. | fehlt | Bestätigung: „{{name}} aus dem Bereich entfernen? Sie sieht den Bereich danach nicht mehr (außer er ist offen); ihre Inhalte bleiben.“ | 2ba5db6 |
| R4 | Bereich | „Einstellungen“ (Dialog) | Aktion | Reiter + Knopf (3), nur für Verwalter/Admins | – | Moderierende und Mitglieder sehen nicht, welche KI-Richtlinie, Schreibrichtlinie für Agenten und Prüffrist gelten, obwohl das bestimmt, was Agenten hier lesen. | versteckt | Auf dem Reiter für alle Mitglieder eine Zeile: „KI: {{policy}} · Agenten: {{write}} · Prüffrist: {{days}}“; ändern nur mit Recht. | 2ba5db6 |
| R5 | Einstellungsdialog | KI-Richtlinie (Jede Verbindung, Nur bestimmte Datenorte, Keine KI) | Feld (Radio) | (3) | ja **[aria]** | Folge je Wert erklärt, „Datenort“ aber nicht (siehe K3); nicht verknüpft. | unklar | Verknüpfen; bei „Erlaubte Datenorte“: „Extern: Anbieter außerhalb der EU · EU · Lokal: im eigenen Haus.“ | 166413a |
| R6 | Einstellungsdialog | Wie Agenten Seiten ändern | Feld (Radio) | (3) | ja **[aria]** | Gut erklärt, nicht verknüpft. | unklar | Verknüpfen. | 166413a |
| R7 | Einstellungsdialog | Prüffrist für Seiten | Feld | (3) | ja | Checkbox-Text nicht verknüpft, Zahlenfeld verknüpft. | unklar | Checkbox verknüpfen. | 166413a |
| R8 | Einstellungsdialog | Name, Symbol, Beschreibung | Feld | (3) | nein | „Symbol“ ohne Hinweis (Emoji? Buchstabe?). | unklar | „Ein Emoji oder ein Zeichen, das vor dem Namen steht.“ | 2ba5db6 |
| R9 | Bereich | Tags des Bereichs, Ticket-Status | Feld/Aktion | (2) | ja | Klar; Status-Kategorie erklärt. | ok | – | |
| R10 | Bereich | Google Drive des Bereichs | Zustand | (2) | ja | Ist Drive in der Verwaltung aus, steht nur „Dieser Bereich hat keine Drive-Verbindung.“ ohne Knopf und ohne Grund. | versteckt | Bei ausgeschaltetem Schalter: „Google Drive ist in dieser Installation ausgeschaltet. Einschalten kann die Verwaltung unter Integrationen.“ | 2ba5db6 |
| R11 | Bereich | Team-Postfächer | Zustand | (2) | ja | Wie R10 für E-Mail. | versteckt | „E-Mail ist in dieser Installation ausgeschaltet. Einschalten kann die Verwaltung unter Integrationen.“ | 2ba5db6 |
| R12 | Bereich | Eingang als Tickets | Schalter | Postfach im Bereich (2) | ja | Deutliche Warnung (wer dann liest, nichts nachgeholt). | ok | – | |
| R13 | Neuer Bereich | Art (Offen, Team, Persönlich) | Feld (Radio) | Bereiche → „Neuer Bereich“ (2) | ja **[aria]** | Hinweise je Art; nicht verknüpft; dass die Art später nicht änderbar ist, fehlt (prüfen). | unklar | Verknüpfen; „Die Art lässt sich später nicht ändern.“ falls zutreffend. | 166413a |

### Profil (`/profile`), Zugangstoken (`/profile/tokens`)

| Nr. | Seite | Element | Art | Erreichbar über | Hilfetext da? | Befund | Schwere | Vorschlag (de-Text) | Erledigt |
|---|---|---|---|---|---|---|---|---|---|
| P1 | Profil | Zeitzone | Feld | Benutzermenü (2) | ja | Rund 400 IANA-Namen in einer Liste, ohne Suche, alte Schreibweisen (`Asia/Calcutta`); die eigene Zone ist schwer zu finden. | unklar | Oben „Zeitzone dieses Browsers ({{zone}}) übernehmen“, dann die gängigen (Europe/Berlin …), dann alle, nach Erdteil gruppiert; Hinweis bleibt. | 47e2e83 |
| P2 | Profil | Sprache | Feld | (2) | nein | Selbsterklärend. | ok | – | |
| P3 | Profil | Passwort, Zwei-Faktor, Geräte, verknüpfte Konten | Feld/Aktion | (2) | ja | Gut erklärt (Folgen, Fristen). | ok | – | |
| P4 | Profil | Google Drive, E-Mail (eigene Verbindungen) | Zustand | (2) | – | Bei ausgeschaltetem Schalter fehlen die Abschnitte ganz; Texte an anderen Stellen („Eigene Postfächer verbindest du im Profil“, `mail.page`, Drive-Anhängen) schicken trotzdem hierher. | versteckt | Abschnitt bei ausgeschaltetem Schalter mit einem Satz zeigen: „E-Mail ist in dieser Installation ausgeschaltet.“ — oder die verweisenden Texte nur zeigen, wenn `mail.connect`/`drive.connect` gilt. | 47e2e83 |
| P5 | Profil → E-Mail | Hinweis „Agenten lesen es nicht.“ | Zustand | (2) | ja, aber **falsch** | `mail.mailboxes.hint` sagt „Agenten lesen es nicht“, während der Schalter „Für meine Agenten“ (M11 Task 18) genau das erlaubt. | unklar | „Verbinde dein Postfach (IMAP oder Gmail), um Mails hier zu lesen, zu beantworten und in Tickets zu übernehmen. Deine Agenten lesen es nur, wenn du es unten für sie öffnest.“ | 47e2e83 |
| P6 | Profil → E-Mail | Für meine Agenten öffnen | Schalter | (2) + Bestätigung | ja | Warnung mit Folgen. | ok | – | |
| P7 | IMAP verbinden | Server, Ports, „Gesendete Mails ablegen“ | Feld | Profil → „IMAP-Postfach verbinden …“ (3) | teils | Ports und die Checkbox ohne Hinweis; dass andere Ports nur mit Freigabe des Betriebs gehen, fehlt. | unklar | Ports: „Meist 993 (IMAP) und 465 oder 587 (SMTP). Andere Ports nur, wenn der Betrieb den Server freigegeben hat.“ Checkbox: „Legt jede gesendete Mail zusätzlich im Ordner „Gesendet“ deines Postfachs ab (bei Gmail immer).“ | 47e2e83 |
| P8 | Profil → Drive | Bezeichnung einer Verbindung | Feld | (2) | nein | Wozu, fehlt. | unklar | „So heißt die Verbindung in Listen, etwa „Arbeit“, wenn du mehrere hast.“ | 47e2e83 |
| P9 | Zugangstoken | Anlegen: Art, Bereiche, Laufzeit, Code | Feld | Profil → „Zugangstoken verwalten“ (3) | ja **[aria]** (Art, Bereiche) | Erklärungen je Art sichtbar, nicht verknüpft. | unklar | Verknüpfen. | 166413a |
| P10 | Zugangstoken | Abschnitt im Profil ohne KI | Zustand | (2) | ja | Wird auch gezeigt, wo der MCP-Zugang aus ist oder die Person „keine KI“ hat; die Folgeseite sagt dann erst, dass es nicht geht. | unklar | Abschnitt nur zeigen, wenn `mcp.use` gilt, sonst ein Satz: „Zugangstoken sind in dieser Installation nicht freigegeben.“ | schon so (Abschnitt nur mit `mcp.use`, `TokensLink`) |

### Kalender (`/calendar` mit „Kalender verwalten“, `/calendar/accounts`, `/calendar/conflicts`)

| Nr. | Seite | Element | Art | Erreichbar über | Hilfetext da? | Befund | Schwere | Vorschlag (de-Text) | Erledigt |
|---|---|---|---|---|---|---|---|---|---|
| CA1 | Verbundene Kalender | Seite bei ausgeschaltetem Abgleich | Zustand | nur über die Adresse (kein Link, wenn aus) | ja | „Das Verbinden externer Kalender ist für dich nicht eingeschaltet.“ sagt nicht, wer es einschaltet. | unklar | „… Einschalten kann die Verwaltung unter Kalender-Einstellungen.“ (für Admins als Link) | f4fe5fe |
| CA2 | Verbundene Kalender | Verbinden (Google/CalDAV), Modus je Verknüpfung, Ziel für Einladungen, Trennen | Feld/Aktion | Kalender → „Kalender verwalten“ → „Verbundene Kalender …“ (3) | ja | Durchweg erklärt (Datenschutzhinweis, Rückfragen bei leerenden Moduswechseln, Behalten/Entfernen). Die Modus-Auswahl ist nicht verknüpft. | unklar | Modus-Auswahl per `aria-describedby` mit `modes.*`-Erklärung verknüpfen. | f4fe5fe |
| CA3 | Kalender | Feeds: Kalender, Nur belegte Zeiten, Code | Feld | „Kalender verwalten“ → „Feeds …“ (3) | ja | Gut, verknüpft. | ok | – | |
| CA4 | Kalender | Abo: Adresse | Feld | „Kalender verwalten“ → „Abonnieren …“ (3) | ja | Gut. Dass private Adressen nur mit Freigabe des Betriebs gehen, sagt erst der Fehler. | ok | – | |
| CA5 | Kalender | Neuer Kalender: Bereich, Name, Zeitzone, Farbe | Feld | „Kalender verwalten“ → „Neuer Kalender …“ (3) | ja (Name, Zeitzone) | Farbe ohne Text; ok. | ok | – | |
| CA6 | Kalender | Archivieren, Importieren | Aktion | Menü am Kalender (2) + Bestätigung | ja | Folgen genannt. | ok | – | |
| CA7 | Konflikte | Seite | Zustand | Verbundene Kalender → „Konflikte“ (4) | ja | Erklärt, was ein Konflikt ist. | ok | – | |

### Automationen (`/automations`, Bereich → Aufgaben), Freigaben, eigene Agenten

| Nr. | Seite | Element | Art | Erreichbar über | Hilfetext da? | Befund | Schwere | Vorschlag (de-Text) | Erledigt |
|---|---|---|---|---|---|---|---|---|---|
| AU1 | Meine Aufgaben | Erreichbarkeit | Zustand | Seitenleiste „Mit Agenten“ → „Meine Aufgaben“ (nur mit `ai.use`) | ja | Das Wort „Aufgaben“ steht neben „Tickets“ (die im Bereich „Aufgabe“ heißen können); „Automatisierung“ heißt es in Hinweisen (Mail). | unklar | Einheitlich „Automatisierungen“ in Navigation, Titel und Hinweisen (oder überall „Aufgaben für Agenten“). | c0b1ea8 |
| AU2 | Aufgabe | Art (einmal, regelmäßig, Herzschlag, Ereignis) | Feld (Radio) | „Aufgabe anlegen“ (2) | ja **[aria]** | Erklärung je Art sichtbar, nicht verknüpft. | unklar | Verknüpfen. | 166413a |
| AU3 | Aufgabe | Zeitzone | Feld | (2) | nein | Ohne Hinweis, Liste wie P1. | unklar | „In dieser Zeitzone gilt die Uhrzeit, auch bei Sommer- und Winterzeit.“ | 47e2e83 |
| AU4 | Aufgabe | Cron, Intervall, Ruhezeit, Ort, Agent | Feld | (2) | ja | Gut. | ok | – | |
| AU5 | Aufgabe | Pausieren, Übernehmen, Löschen | Aktion | Aufgabe + Bestätigung | ja | – | ok | – | |
| AU6 | Freigaben | Seite | Zustand | Seitenleiste (1) | ja | Klar. | ok | – | |
| AU7 | Meine Agenten, Meine Verbindungen | Seiten | Zustand | Seitenleiste „Mit Agenten“ (nur mit `ai.use`) | ja | Ohne KI: „Seite nicht gefunden“ statt eines Grundes (gewollt: verborgen wie unbekannt). | ok | – | |

## Tabelle 2: Einstellungen der Umgebung

Jedes Feld der Klasse `Settings` (`backend/app/core/config.py` und ihre Mixins
`config_*.py`), aus dem Code gelesen (98 Felder), dazu die `HERD_*`-Namen außerhalb von
`Settings` (Collab, Start, Compose, Kommandos; 19). „Dokumentiert in“ zählt `README.md`,
`docs/*.md` und `deploy/compose/README.md`, ohne Freigabenotizen und Steckbrief.
„Verständlich“: *ja* = in der Tabelle von `docs/HOSTINGER.md` mit einem Satz für
Nicht-Fachleute; *teils* = in einem Fachdokument (Kalender, Mail, Drive, Sicherung,
Anmeldung); *fachlich* = nur in der Betriebsprosa (`README.md` „Betriebshinweise“,
`docs/SICHERHEIT.md`, `docs/NACHRICHTEN.md` …), für Nicht-Fachleute nicht verständlich;
*nein* = nirgends. „Auf `/admin/system`“: *Wert*, *nur „gesetzt“* (Geheimnisse, Dateien,
Adressen mit möglichem Nutzerteil, interne Adressen) oder *nein* mit Grund. Hinzu kommt
`HERD_DEMO_ENABLED` (Task 3, noch nicht gemischt): *Wert*.

Zählung: von den 98 Feldern der `Settings` 48 *Wert*, 17 *nur „gesetzt“*, 33 *nein*;
dazu 19 Namen außerhalb der `Settings` (Collab, Compose, Stack, Demo), davon 5 *Wert*
(die Grenzen des Live-Editors) und 14 *nein*. Dokumentation über alle 117 Namen: 3
nirgends (`HERD_INTERNAL_TOKEN_PREVIOUS_FILE`, `HERD_COLLAB_HOST`,
`HERD_DB_SUPERUSER_PASSWORD`), 19 *ja*, 46 *teils*, 49 *fachlich*. Keine einzige Stelle
nennt alle Einstellungen; `docs/KONFIGURATION.md` (Task 9) schließt das.

| # | Einstellung | Klasse | Standard | Dokumentiert in | Für Nicht-Fachleute verständlich? | In Compose/Chart/Hostinger | Auf `/admin/system` |
|---|---|---|---|---|---|---|---|
| 1 | `HERD_DRIVE_READ_MAX_BYTES` | DriveSettings | 5242880 | AGENTEN.md, DRIVE.md, README.md | teils (Fachdokument, Abschnitt „Betrieb“) | Compose, Chart | Wert |
| 2 | `HERD_DRIVE_MAX_READS_PER_RUN` | DriveSettings | 30 | AGENTEN.md, DRIVE.md, README.md | teils (Fachdokument, Abschnitt „Betrieb“) | Compose, Chart | Wert |
| 3 | `HERD_MAIL_MAX_BYTES` | MailSettings | 26214400 | AGENTEN.md, MAIL.md, README.md | teils (Fachdokument, Abschnitt „Betrieb“) | Compose, Chart | Wert |
| 4 | `HERD_MAIL_TEXT_FETCH_BYTES` | MailSettings | 2097152 | AGENTEN.md, MAIL.md, README.md | teils (Fachdokument, Abschnitt „Betrieb“) | Compose, Chart | Wert |
| 5 | `HERD_MAIL_PARSE_CPU_SECONDS` | MailSettings | 10 | AGENTEN.md, MAIL.md, README.md | teils (Fachdokument, Abschnitt „Betrieb“) | Compose, Chart | nein: Feinsteuerung |
| 6 | `HERD_MAIL_SEND_PER_DAY` | MailSettings | 200 | AGENTEN.md, MAIL.md, README.md | teils (Fachdokument, Abschnitt „Betrieb“) | Compose, Chart | Wert |
| 7 | `HERD_MAIL_POLL_MINUTES` | MailSettings | 5 | MAIL.md, README.md | teils (Fachdokument, Abschnitt „Betrieb“) | Compose, Chart | Wert |
| 8 | `HERD_MAIL_MAX_READS_PER_RUN` | MailSettings | 50 | AGENTEN.md, MAIL.md, README.md | teils (Fachdokument, Abschnitt „Betrieb“) | Compose, Chart | Wert |
| 9 | `HERD_MAIL_MAX_SENDS_PER_RUN` | MailSettings | 5 | AGENTEN.md, MAIL.md, README.md | teils (Fachdokument, Abschnitt „Betrieb“) | Compose, Chart | Wert |
| 10 | `HERD_MAIL_ALLOWED_HOSTS` | MailSettings | (leer) | README.md, AGENTEN.md, MAIL.md, SICHERHEIT.md, README.md | teils (Fachdokument, Abschnitt „Betrieb“) | Compose, Chart | Wert |
| 11 | `HERD_CALENDAR_IMPORT_MAX_BYTES` | CalendarSettings | 5242880 | KALENDER.md, SICHERHEIT.md, README.md | teils (Fachdokument, Abschnitt „Betrieb“) | Compose, Chart | Wert |
| 12 | `HERD_CALENDAR_PARSE_CPU_SECONDS` | CalendarSettings | 20 | KALENDER.md, SICHERHEIT.md, README.md | teils (Fachdokument, Abschnitt „Betrieb“) | Compose, Chart | nein: Feinsteuerung |
| 13 | `HERD_CALENDAR_ALLOWED_HOSTS` | CalendarSettings | (leer) | README.md, HOSTINGER.md, KALENDER.md, SICHERHEIT.md, README.md | ja (Tabelle in HOSTINGER.md) | Compose, Chart | Wert |
| 14 | `HERD_CALENDAR_SUBSCRIPTION_MINUTES` | CalendarSettings | 60 | KALENDER.md, SICHERHEIT.md, README.md | teils (Fachdokument, Abschnitt „Betrieb“) | Compose, Chart | Wert |
| 15 | `HERD_CALENDAR_SYNC_MINUTES` | CalendarSettings | 5 | KALENDER.md, README.md | teils (Fachdokument, Abschnitt „Betrieb“) | Compose, Chart | Wert |
| 16 | `HERD_STORAGE` | StorageSettings | local | README.md, HOSTINGER.md, SICHERUNG.md, README.md | ja (Tabelle in HOSTINGER.md) | Compose, Chart | Wert |
| 17 | `HERD_S3_ENDPOINT` | StorageSettings | (leer) | README.md, SICHERUNG.md, README.md | teils (Fachdokument, Abschnitt „Betrieb“) | Compose, Chart | Wert |
| 18 | `HERD_S3_REGION` | StorageSettings | us-east-1 | README.md, SICHERUNG.md, README.md | teils (Fachdokument, Abschnitt „Betrieb“) | Compose, Chart | Wert |
| 19 | `HERD_S3_BUCKET` | StorageSettings | (leer) | README.md, SICHERUNG.md, README.md | teils (Fachdokument, Abschnitt „Betrieb“) | Compose, Chart | Wert |
| 20 | `HERD_S3_ACCESS_KEY_ID` | StorageSettings | (leer) | README.md, SICHERUNG.md, README.md | teils (Fachdokument, Abschnitt „Betrieb“) | Compose, Chart | nur „gesetzt“ |
| 21 | `HERD_S3_SECRET_ACCESS_KEY` | StorageSettings | None | README.md, SICHERUNG.md, README.md | teils (Fachdokument, Abschnitt „Betrieb“) | Compose | nur „gesetzt“ |
| 22 | `HERD_S3_PREFIX` | StorageSettings | (leer) | README.md, SICHERUNG.md, README.md | teils (Fachdokument, Abschnitt „Betrieb“) | Compose, Chart | Wert |
| 23 | `HERD_WRITE_RATE_PER_MINUTE` | SecuritySettings | 120 | README.md, AGENTEN.md, HOSTINGER.md, KALENDER.md, SICHERHEIT.md, README.md | ja (Tabelle in HOSTINGER.md) | Compose, Chart | Wert |
| 24 | `HERD_UPLOAD_RATE_PER_MINUTE` | SecuritySettings | 30 | README.md, HOSTINGER.md, KALENDER.md, SICHERHEIT.md | ja (Tabelle in HOSTINGER.md) | Compose, Chart | Wert |
| 25 | `HERD_CLAMAV_ADDRESS` | SecuritySettings | (leer) | README.md, AGENTEN.md, HOSTINGER.md, KALENDER.md, MAIL.md, SICHERHEIT.md, SICHERUNG.md, WIKI.md | ja (Tabelle in HOSTINGER.md) | Compose, Chart | nur „gesetzt“ |
| 26 | `HERD_OIDC_ALLOWED_HOSTS` | AuthSettings | (leer) | README.md, ANMELDUNG.md, SICHERHEIT.md | teils (Fachdokument, Abschnitt „Betrieb“) | Compose, Chart | Wert |
| 27 | `HERD_OIDC_RATE_PER_MINUTE` | AuthSettings | 30 | ANMELDUNG.md, SICHERHEIT.md | teils (Fachdokument, Abschnitt „Betrieb“) | Compose, Chart | Wert |
| 28 | `HERD_SESSION_IDLE_HOURS` | AuthSettings | 24 | README.md, ANMELDUNG.md, HOSTINGER.md, SICHERHEIT.md | ja (Tabelle in HOSTINGER.md) | Compose, Chart | Wert |
| 29 | `HERD_BACKUP_DIR` | OpsSettings | /backups | README.md, SICHERUNG.md | teils (Fachdokument, Abschnitt „Betrieb“) | Compose, Chart, Hostinger | nur „gesetzt“ |
| 30 | `HERD_BACKUP_SCHEDULE` | OpsSettings | 30 2 * * * | HOSTINGER.md, SICHERUNG.md, README.md | ja (Tabelle in HOSTINGER.md) | Compose, Hostinger | Wert |
| 31 | `HERD_BACKUP_KEEP_DAILY` | OpsSettings | 7 | HOSTINGER.md, SICHERUNG.md, README.md | ja (Tabelle in HOSTINGER.md) | Compose, Chart, Hostinger | Wert |
| 32 | `HERD_BACKUP_KEEP_WEEKLY` | OpsSettings | 4 | SICHERUNG.md, README.md | teils (Fachdokument, Abschnitt „Betrieb“) | Compose, Chart, Hostinger | Wert |
| 33 | `HERD_BACKUP_KEEP_MONTHLY` | OpsSettings | 6 | SICHERUNG.md, README.md | teils (Fachdokument, Abschnitt „Betrieb“) | Compose, Chart, Hostinger | Wert |
| 34 | `HERD_BACKUP_OFFSITE_REPOSITORY` | OpsSettings | (leer) | SICHERUNG.md, README.md | teils (Fachdokument, Abschnitt „Betrieb“) | Compose, Chart | nur „gesetzt“ |
| 35 | `HERD_BACKUP_OFFSITE_PASSWORD` | OpsSettings | None | SICHERHEIT.md, SICHERUNG.md, README.md | teils (Fachdokument, Abschnitt „Betrieb“) | Compose, Chart | nur „gesetzt“ |
| 36 | `HERD_BACKUP_ALERT_AFTER_HOURS` | OpsSettings | 26.0 | HOSTINGER.md, SICHERUNG.md, README.md | ja (Tabelle in HOSTINGER.md) | Compose, Chart, Hostinger | Wert |
| 37 | `HERD_BACKUP_UPLOAD_MAX_BYTES` | OpsSettings | 2147483648 | README.md, HOSTINGER.md, SICHERUNG.md, README.md | ja (Tabelle in HOSTINGER.md) | Compose, Chart, Hostinger | Wert |
| 38 | `HERD_DATABASE_SSLMODE` | DatabaseSettings | (leer) | README.md, HOSTINGER.md, SICHERHEIT.md | ja (Tabelle in HOSTINGER.md) | Compose, Chart | Wert |
| 39 | `HERD_DATABASE_SSLROOTCERT` | DatabaseSettings | None | README.md, SICHERHEIT.md | fachlich (nur Betriebsprosa) | Compose, Chart | nur „gesetzt“ |
| 40 | `HERD_MIGRATE_DATABASE_URL` | DatabaseSettings | (leer) | README.md, HOSTINGER.md, SICHERHEIT.md, SICHERUNG.md | ja (Tabelle in HOSTINGER.md) | Compose, Chart | nur „gesetzt“ |
| 41 | `HERD_MIGRATE_DATABASE_PASSWORD` | DatabaseSettings | None | README.md, SICHERUNG.md | teils (Fachdokument, Abschnitt „Betrieb“) | Compose | nur „gesetzt“ |
| 42 | `HERD_DATABASE_RUNTIME_ROLE` | DatabaseSettings | (leer) | README.md, SICHERHEIT.md, SICHERUNG.md | teils (Fachdokument, Abschnitt „Betrieb“) | Compose, Chart | nur „gesetzt“ |
| 43 | `HERD_SECRET_KEY_FILE` | SecretFileSettings | None | README.md | fachlich (nur Betriebsprosa) | Hostinger | nein: Datei; `HERD_SECRET_KEY` sagt „gesetzt“ |
| 44 | `HERD_INTERNAL_TOKEN_FILE` | SecretFileSettings | None | README.md | fachlich (nur Betriebsprosa) | Hostinger | nein: Datei; `HERD_INTERNAL_TOKEN` sagt „gesetzt“ |
| 45 | `HERD_INTERNAL_TOKEN_PREVIOUS_FILE` | SecretFileSettings | None | – | nein (nirgends beschrieben) | – | nein: Datei; `HERD_INTERNAL_TOKEN_PREVIOUS` sagt „gesetzt“ |
| 46 | `HERD_BOOTSTRAP_ADMIN_PASSWORD_FILE` | SecretFileSettings | None | README.md | fachlich (nur Betriebsprosa) | Hostinger | nein: Datei, wirkt nur beim ersten Start |
| 47 | `HERD_S3_SECRET_ACCESS_KEY_FILE` | SecretFileSettings | None | README.md, SICHERUNG.md, README.md | teils (Fachdokument, Abschnitt „Betrieb“) | Chart | nein: Datei; `HERD_S3_SECRET_ACCESS_KEY` sagt „gesetzt“ |
| 48 | `HERD_MIGRATE_DATABASE_PASSWORD_FILE` | SecretFileSettings | None | SICHERUNG.md | teils (Fachdokument, Abschnitt „Betrieb“) | Chart | nein: Datei; `HERD_MIGRATE_DATABASE_PASSWORD` sagt „gesetzt“ |
| 49 | `HERD_ENVIRONMENT` | Settings | development | SICHERHEIT.md | fachlich (nur Betriebsprosa) | – | Wert |
| 50 | `HERD_DATABASE_URL` | Settings | postgresql+asyncpg://herd:herd@localhost:5433/herd | README.md, SICHERHEIT.md, SICHERUNG.md | teils (Fachdokument, Abschnitt „Betrieb“) | Compose, Chart, Hostinger | nein: enthält oft Nutzer und Passwort; immer gesetzt |
| 51 | `HERD_DATABASE_PASSWORD` | Settings | None | README.md, SICHERUNG.md | teils (Fachdokument, Abschnitt „Betrieb“) | – | nur „gesetzt“ |
| 52 | `HERD_DATABASE_PASSWORD_FILE` | Settings | None | README.md, SICHERHEIT.md, README.md | fachlich (nur Betriebsprosa) | Compose, Chart, Hostinger | nein: Datei mit Geheimnis; `HERD_DATABASE_PASSWORD` sagt „gesetzt“ |
| 53 | `HERD_TEST_DATABASE_URL` | Settings | postgresql+asyncpg://herd:herd@localhost:5433/herd_test | README.md | fachlich (nur Betriebsprosa) | – | nein: nur für Tests |
| 54 | `HERD_PUBLIC_PORT` | Settings | 8080 | README.md | fachlich (nur Betriebsprosa) | – | nein: Port im Container, ohne Bedeutung für die Verwaltung |
| 55 | `HERD_INTERNAL_PORT` | Settings | 9090 | README.md | fachlich (nur Betriebsprosa) | – | nein: Port im Container |
| 56 | `HERD_INTERNAL_TOKEN` | Settings | None | README.md, SICHERHEIT.md, WIKI.md, README.md | fachlich (nur Betriebsprosa) | Compose, Chart | nur „gesetzt“ |
| 57 | `HERD_INTERNAL_TOKEN_PREVIOUS` | Settings | None | README.md, SICHERHEIT.md, WIKI.md | fachlich (nur Betriebsprosa) | Compose, Chart | nur „gesetzt“ |
| 58 | `HERD_PUBLIC_URL` | Settings | None | README.md, ANMELDUNG.md, KALENDER.md, MCP.md, SICHERHEIT.md, WIKI.md, README.md | teils (Fachdokument, Abschnitt „Betrieb“) | Compose, Chart, Hostinger | Wert |
| 59 | `HERD_COLLAB_PORT` | Settings | 1234 | README.md, WIKI.md | fachlich (nur Betriebsprosa) | Chart | nein: Port im Container |
| 60 | `HERD_COLLAB_API_URL` | Settings | None | README.md | fachlich (nur Betriebsprosa) | Compose, Chart | nein: interne Adresse zwischen Prozessen |
| 61 | `HERD_COLLAB_SCRIPT` | Settings | collab/server.mjs im Image | README.md | fachlich (nur Betriebsprosa) | – | nein: Pfad im Image |
| 62 | `HERD_SESSION_COOKIE_NAME` | Settings | herd_session | README.md, ANMELDUNG.md | teils (Fachdokument, Abschnitt „Betrieb“) | – | nein: technischer Name, keine Wirkung für Personen |
| 63 | `HERD_SESSION_TTL_HOURS` | Settings | 168 | README.md, ANMELDUNG.md, SICHERHEIT.md | teils (Fachdokument, Abschnitt „Betrieb“) | – | Wert |
| 64 | `HERD_COOKIE_SECURE` | Settings | False | ANMELDUNG.md, SICHERHEIT.md, WIKI.md, README.md | teils (Fachdokument, Abschnitt „Betrieb“) | Compose, Chart, Hostinger | Wert |
| 65 | `HERD_FORWARDED_ALLOW_IPS` | Settings | 127.0.0.1 | README.md, ANMELDUNG.md, HOSTINGER.md, SICHERHEIT.md, WIKI.md, README.md | ja (Tabelle in HOSTINGER.md) | Compose, Chart, Hostinger | nein: Netzadressen des Proxys; für die Verwaltung ohne Nutzen, verrät Netzaufbau |
| 66 | `HERD_LOGIN_RATE_LIMIT_PER_MINUTE` | Settings | 5 | README.md, ANMELDUNG.md, KALENDER.md, SICHERHEIT.md | teils (Fachdokument, Abschnitt „Betrieb“) | – | Wert |
| 67 | `HERD_LOGIN_IP_RATE_LIMIT_PER_MINUTE` | Settings | 30 | README.md, ANMELDUNG.md, KALENDER.md, SICHERHEIT.md | teils (Fachdokument, Abschnitt „Betrieb“) | – | Wert |
| 68 | `HERD_PASSWORD_HASH_CONCURRENCY` | Settings | 2 | README.md, SICHERHEIT.md | fachlich (nur Betriebsprosa) | – | nein: Feinsteuerung des Prozesses |
| 69 | `HERD_PASSWORD_HASH_QUEUE` | Settings | 16 | README.md, SICHERHEIT.md | fachlich (nur Betriebsprosa) | – | nein: Feinsteuerung des Prozesses |
| 70 | `HERD_MAX_BODY_BYTES` | Settings | 1048576 | README.md, MCP.md, SICHERHEIT.md | fachlich (nur Betriebsprosa) | – | Wert |
| 71 | `HERD_DIFF_MAX_LINES` | Settings | 20000 | README.md, AGENTEN.md, MCP.md, SICHERHEIT.md | fachlich (nur Betriebsprosa) | – | Wert |
| 72 | `HERD_DATA_DIR` | Settings | /data | README.md, MAIL.md, SICHERHEIT.md, SICHERUNG.md | teils (Fachdokument, Abschnitt „Betrieb“) | Chart | nein: Pfad im Container; die Speicherart sagt `HERD_STORAGE` |
| 73 | `HERD_ATTACHMENT_MAX_BYTES` | Settings | 26214400 | README.md, SICHERHEIT.md | fachlich (nur Betriebsprosa) | – | Wert |
| 74 | `HERD_IMPORT_MAX_BYTES` | Settings | 104857600 | README.md, SICHERHEIT.md | fachlich (nur Betriebsprosa) | Compose, Chart | Wert |
| 75 | `HERD_BODY_READ_TIMEOUT_SECONDS` | Settings | 30.0 | README.md | fachlich (nur Betriebsprosa) | – | nein: Feinsteuerung des Prozesses |
| 76 | `HERD_BODY_TOTAL_TIMEOUT_SECONDS` | Settings | 900.0 | README.md | fachlich (nur Betriebsprosa) | – | nein: Feinsteuerung des Prozesses |
| 77 | `HERD_LIVE_MAX_LAG_SECONDS` | Settings | 5.0 | README.md, NACHRICHTEN.md, README.md | fachlich (nur Betriebsprosa) | – | nein: Feinsteuerung des Prozesses |
| 78 | `HERD_WORKER_HANDLER_TIMEOUT_SECONDS` | Settings | 30.0 | README.md, NACHRICHTEN.md, README.md | fachlich (nur Betriebsprosa) | Chart | nein: Feinsteuerung des Prozesses |
| 79 | `HERD_SECRET_KEY` | Settings | None | README.md, AGENTEN.md, ANMELDUNG.md, DRIVE.md, HOSTINGER.md, KALENDER.md, KI.md, MAIL.md, MCP.md, SICHERHEIT.md, SICHERUNG.md, README.md | ja (Tabelle in HOSTINGER.md) | Compose, Chart | nur „gesetzt“ |
| 80 | `HERD_SECRET_KEY_PREVIOUS` | Settings | None | README.md, AGENTEN.md, DRIVE.md, KALENDER.md, KI.md, SICHERHEIT.md, SICHERUNG.md, README.md | teils (Fachdokument, Abschnitt „Betrieb“) | Compose, Chart | nur „gesetzt“ |
| 81 | `HERD_AI_CHECK_TIMEOUT_SECONDS` | Settings | 20.0 | AGENTEN.md, KI.md, README.md | fachlich (nur Betriebsprosa) | Compose, Chart | nein: Feinsteuerung |
| 82 | `HERD_AI_EGRESS_PROXY` | Settings | None | README.md, AGENTEN.md, ANMELDUNG.md, DRIVE.md, KALENDER.md, KI.md, MAIL.md, MCP.md, SICHERHEIT.md, README.md | teils (Fachdokument, Abschnitt „Betrieb“) | Compose, Chart | nur „gesetzt“ |
| 83 | `HERD_RUN_CONCURRENCY` | Settings | 4 | README.md, AGENTEN.md, HOSTINGER.md, README.md | ja (Tabelle in HOSTINGER.md) | Compose, Chart, Hostinger | Wert |
| 84 | `HERD_RUN_LEASE_SECONDS` | Settings | 30.0 | README.md, AGENTEN.md, README.md | fachlich (nur Betriebsprosa) | Compose, Chart | nein: Feinsteuerung des Workers |
| 85 | `HERD_AI_PERSONAL_AGENTS_MAX` | Settings | 5 | AGENTEN.md, KI.md, SICHERHEIT.md, README.md | fachlich (nur Betriebsprosa) | Compose, Chart | Wert |
| 86 | `HERD_AI_AUTOMATIONS_MAX` | Settings | 20 | README.md, AGENTEN.md, SICHERHEIT.md, README.md | fachlich (nur Betriebsprosa) | Compose, Chart | Wert |
| 87 | `HERD_AI_APPROVAL_HOURS` | Settings | 72.0 | README.md, AGENTEN.md, KI.md, README.md | fachlich (nur Betriebsprosa) | Compose, Chart | Wert |
| 88 | `HERD_MCP_RATE_PER_MINUTE` | Settings | 120 | README.md, AGENTEN.md, MCP.md, SICHERHEIT.md, README.md | fachlich (nur Betriebsprosa) | Compose, Chart | Wert |
| 89 | `HERD_MCP_ALLOWED_HOSTS` | Settings | (leer) | README.md, AGENTEN.md, MCP.md, SICHERHEIT.md, README.md | fachlich (nur Betriebsprosa) | Compose, Chart | Wert |
| 90 | `HERD_MCP_CATALOG_DIR` | Settings | None | AGENTEN.md, MCP.md, README.md | fachlich (nur Betriebsprosa) | Compose, Chart | nur „gesetzt“ |
| 91 | `HERD_MCP_MAX_CALLS_PER_RUN` | Settings | 20 | README.md, AGENTEN.md, MCP.md, SICHERHEIT.md, README.md | fachlich (nur Betriebsprosa) | Compose, Chart | Wert |
| 92 | `HERD_BOOTSTRAP_ADMIN_EMAIL` | Settings | (leer) | README.md, ANMELDUNG.md, SICHERHEIT.md, README.md | teils (Fachdokument, Abschnitt „Betrieb“) | Compose, Chart, Hostinger | nein: wirkt nur beim allerersten Start |
| 93 | `HERD_BOOTSTRAP_ADMIN_PASSWORD` | Settings | (leer) | README.md, ANMELDUNG.md, SICHERHEIT.md, README.md | teils (Fachdokument, Abschnitt „Betrieb“) | Compose, Chart | nein: Geheimnis, wirkt nur beim ersten Start |
| 94 | `HERD_BOOTSTRAP_ORG_NAME` | Settings | Meine Organisation | README.md, ANMELDUNG.md, SICHERUNG.md | teils (Fachdokument, Abschnitt „Betrieb“) | – | nein: wirkt nur beim ersten Start |
| 95 | `HERD_LOG_FORMAT` | Settings | json | README.md, SICHERHEIT.md | fachlich (nur Betriebsprosa) | – | nein: betrifft nur die Logs des Betriebs |
| 96 | `HERD_LOG_LEVEL` | Settings | INFO | AGENTEN.md, HOSTINGER.md, README.md | ja (Tabelle in HOSTINGER.md) | Compose, Chart, Hostinger | nein: betrifft nur die Logs des Betriebs |
| 97 | `HERD_ROLE` | Settings | all | README.md, AGENTEN.md, HOSTINGER.md, KALENDER.md, KI.md, NACHRICHTEN.md, SICHERUNG.md, TICKETS.md, README.md | ja (Tabelle in HOSTINGER.md) | Compose, Chart, Hostinger | Wert |
| 98 | `HERD_STATIC_DIR` | Settings | None | SICHERHEIT.md | fachlich (nur Betriebsprosa) | – | nein: Pfad im Image |
| 99 | `HERD_COLLAB_ADVERTISE_URL` | außerhalb `Settings` (Collab) | role all: ws://127.0.0.1:<Port> | README.md, WIKI.md, README.md | fachlich (nur Betriebsprosa) | Compose, Chart | nein: interne Adresse |
| 100 | `HERD_COLLAB_HOST` | außerhalb `Settings` (Collab) | 127.0.0.1 (role all), sonst 0.0.0.0 | – | nein (nirgends beschrieben) | – | nein: interne Bindung |
| 101 | `HERD_COLLAB_POD_IP` | außerhalb `Settings` (Chart → Collab) | – | WIKI.md | fachlich (nur Betriebsprosa) | Chart | nein: interne Adresse |
| 102 | `HERD_COLLAB_IDLE_MINUTES` | außerhalb `Settings` (Collab) | siehe collab/server.mjs | README.md | fachlich (nur Betriebsprosa) | – | Wert (nur wenn die API ihn kennt; heute nicht) |
| 103 | `HERD_COLLAB_MAX_PER_PAGE` | außerhalb `Settings` (Collab) | siehe collab/server.mjs | README.md | fachlich (nur Betriebsprosa) | – | Wert (nur wenn die API ihn kennt; heute nicht) |
| 104 | `HERD_COLLAB_MAX_PER_PERSON` | außerhalb `Settings` (Collab) | siehe collab/server.mjs | README.md | fachlich (nur Betriebsprosa) | – | Wert (nur wenn die API ihn kennt; heute nicht) |
| 105 | `HERD_COLLAB_MAX_PER_SESSION` | außerhalb `Settings` (Collab) | siehe collab/server.mjs | README.md | fachlich (nur Betriebsprosa) | – | Wert (nur wenn die API ihn kennt; heute nicht) |
| 106 | `HERD_COLLAB_MEMORY_BUDGET_MB` | außerhalb `Settings` (Collab) | 400 | README.md, HOSTINGER.md, WIKI.md | ja (Tabelle in HOSTINGER.md) | Compose, Chart, Hostinger | Wert (nur wenn die API ihn kennt; heute nicht) |
| 107 | `HERD_COLLAB_CHECK_TIMEOUT_SECONDS` | außerhalb `Settings` (Collab) | siehe collab/ | README.md, WIKI.md | fachlich (nur Betriebsprosa) | – | nein: Feinsteuerung |
| 108 | `HERD_COLLAB_CHECK_WORKERS` | außerhalb `Settings` (Collab) | siehe collab/ | WIKI.md | fachlich (nur Betriebsprosa) | Chart | nein: Feinsteuerung |
| 109 | `HERD_KEEP_ALIVE_SECONDS` | außerhalb `Settings` (API (Start)) | 150 | README.md, WIKI.md | fachlich (nur Betriebsprosa) | – | nein: Feinsteuerung |
| 110 | `HERD_BIND_ADDRESS` | außerhalb `Settings` (Compose (Port-Freigabe)) | 127.0.0.1 | README.md | fachlich (nur Betriebsprosa) | Compose | nein: liegt außerhalb der App |
| 111 | `HERD_HOST_PORT` | außerhalb `Settings` (Compose) | 8080 | README.md, README.md | fachlich (nur Betriebsprosa) | Compose | nein: liegt außerhalb der App |
| 112 | `HERD_HOST_PORT_B` | außerhalb `Settings` (compose.nodes.yml) | – | README.md, README.md | fachlich (nur Betriebsprosa) | Compose | nein: liegt außerhalb der App |
| 113 | `HERD_IMAGE_TAG` | außerhalb `Settings` (Compose) | – | HOSTINGER.md, README.md | ja (Tabelle in HOSTINGER.md) | Compose, Hostinger | nein: die Version zeigt die Seite ohnehin |
| 114 | `HERD_APP_DB_PASSWORD` | außerhalb `Settings` (compose.roles.yml) | – | SICHERUNG.md | teils (Fachdokument, Abschnitt „Betrieb“) | – | nein: Geheimnis außerhalb der App |
| 115 | `HERD_DB_SUPERUSER_PASSWORD` | außerhalb `Settings` (Compose (db-owner)) | – | – | nein (nirgends beschrieben) | Compose | nein: Geheimnis außerhalb der App |
| 116 | `HERD_DEMO_ADMIN_PASSWORD` | außerhalb `Settings` (scripts/demo_seed) | – | README.md | fachlich (nur Betriebsprosa) | – | nein: Kommando, kein Dienst |
| 117 | `HERD_DEMO_PASSWORD` | außerhalb `Settings` (scripts/demo_seed) | – | README.md | fachlich (nur Betriebsprosa) | – | nein: Kommando, kein Dienst |

## Zählung nach Schwere (Tabelle 1)

| Schwere | Zeilen |
|---|---|
| fehlt | 19 |
| unklar | 54 (davon 13 mit **[aria]**) |
| versteckt | 10 |
| ok | 46 |
| **zusammen** | **129** |

Zu tun für Task 8 sind die 83 Zeilen *fehlt*, *unklar* und *versteckt*.

## Die zehn wichtigsten Befunde

1. **X2 / BK1 — Was der Betrieb eingestellt hat, ist unsichtbar.** Sicherungsplan,
   Aufbewahrung, Offsite, Geheimschlüssel, Virenprüfung, erlaubte Hosts und alle Grenzen
   stehen nur in der Umgebung; die Oberfläche verweist teils auf Variablen, die niemand
   nachsehen kann. → `/admin/system` (Task 8) und der Absatz auf der Sicherungsseite.
2. **K9 — KI-Preise lassen sich nur über die API setzen.** Verbrauch und Euro-Budgets
   hängen an Preisen, die kein Formular zeigt: Ein Euro-Budget wirkt ohne sie nie.
3. **X1 — Die Verwaltung hat keine Übersicht.** `/admin` springt auf „Personen“; zwölf
   Seiten sind nur Wörter in der Seitenleiste. → `AdminHome` (Task 8).
4. **R10, R11, P4, CA1 — Ausgeschaltete Funktionen schweigen.** Ist Drive, E-Mail oder der
   Kalender-Abgleich aus, fehlen Abschnitte oder Knöpfe ohne Grund; andere Texte schicken
   Personen genau dorthin („im Profil verbinden“). Jede Stelle soll sagen: „ausgeschaltet;
   einschalten kann die Verwaltung unter …“.
5. **P5 — Ein Hinweis ist falsch.** „Agenten lesen es nicht“ über dem Postfach, das man
   für Agenten öffnen kann.
6. **U2, R1 — Rollen sind nirgends erklärt**, weder die vier Systemrollen noch die vier
   Rollen im Bereich; „Verwalter“ und „Administrator“ verwechselt man leicht.
7. **R3, R2 — Mitglieder eines Bereichs entfernen und Rollen ändern wirkt sofort**, ohne
   Rückfrage, auch beim eigenen Herabstufen.
8. **U6, U3 — Deaktivieren und „zu Gast machen“ verschweigen Folgen**, die nicht
   zurückkommen (Feeds enden für immer) oder andere treffen (Agenten der Person schweigen).
9. **A1–A3 — Das Protokoll spricht Code:** die meisten Aktionen und alle Einzelheiten als
   interne Namen; nach den meisten Aktionen lässt sich nicht filtern.
10. **K2–K8, AG2–AG4, I1–I4, C1 — Fachwörter und Felder ohne Hinweis** in den KI-, Agenten-
    und Integrationsdialogen (Token-Parameter, Zweck, Datenort, b-api, Schritte/Sekunden,
    Google-App-Felder), zwei Verwaltungsseiten ohne Beschreibung, und rund ein Dutzend
    Erklärungen, die sichtbar, aber nicht per `aria-describedby` verknüpft sind (**[aria]**).
