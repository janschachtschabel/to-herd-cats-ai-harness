# Rundgang: die ganze App mit den Demo-Daten

Schlusspaket Task 12 (Plan `2026-12-17-schlusspaket.md`): ein Rundgang durch jede Ansicht
der App mit den Demo-Daten, so wie eine neue Installation sie aus der Verwaltung lädt.
Jedes Bild wurde angesehen; was falsch war oder störte, ist behoben, und der Rundgang
wurde wiederholt, bis nur noch Kosmetisches blieb, das bewusst so bleibt.

## Kommando

Der Rundgang ist ein Playwright-Lauf mit eigener Konfiguration (`e2e/walk/`), der den
Start der Browsertests nutzt (`e2e/global-setup.mjs`: die gebaute SPA, die App in Rolle
`all` mit Worker auf einer Wegwerf-Datenbank, der OpenAI-Stub). Das Passwort der
Demo-Personen kommt nur aus der Umgebung und steht in keinem Bild:

```bash
cd frontend && npm run build
cd ../e2e && npm ci
export HERD_WALK_PASSWORD="$(python3 -c 'import secrets;print("Walk-"+secrets.token_urlsafe(12))')"
HERD_E2E_PORT=18600 \
PLAYWRIGHT_CHROMIUM_EXECUTABLE=/path/to/chromium \
HERD_WALK_SCREENS=/pfad/zu/den/bildern/ \
  npm run walk
```

`HERD_WALK_SCREENS` ist der Ordner für die Bilder (Standard `e2e/walk-screens/`), Namen
`NN-<bereich>-<ansicht>.png`. Der Lauf schreibt `walk-findings.json` daneben: Fehler der
Konsole, gescheiterte Anfragen (≥ 400, außer erwarteten 404 der Leseprobe) und Seiten,
die „nicht gefunden“ zeigen, wo eine Ansicht stehen sollte. Er endet rot, wenn es dort
etwas gibt. Ansicht 1440 × 900, `de-DE`, `Europe/Berlin` (Chromium bekommt `LANG`
dazu, sonst schreiben die Datumsfelder US-Format); die schmalen Bilder 390 × 844.

## Ausführung

17.12.2026, elf Läufe (`run1` … `run11`); Lauf 10 nach allen Korrekturen, Lauf 11 nur mit dem Standardordner der Bilder:
**81 Bilder, 0 Befunde der Prüfung, grün (1,1 min).** Alle 81 Bilder wurden mit dem
Read-Werkzeug angesehen (in Lauf 9 alle, in Lauf 10 die nach den letzten Korrekturen
geänderten noch einmal).

## Stationen und Ergebnis

| Nr. | Station | Wer | Ergebnis |
| --- | --- | --- | --- |
| 01–05 | Anmeldung, Demo-Daten aus der Verwaltung laden (frisch, Dialog, läuft, fertig) | Eigentümerin | gut (nach F1, F7, F8) |
| 06–13 | Bereiche, „Team Nord“: Seitenbaum, Seite, Bearbeiten, Live-Bearbeiten, Versionen, Seitendiskussion, Mitglieder | Anna | gut (nach F3, F12) |
| 14–16 | Kanal mit Thread, Direktnachricht, Aktivität | Anna | gut (nach F5, F13) |
| 17–24 | Tickets: Liste, Board, Tagesansicht, Sprints, Vorrat, Epics, Ticket mit Thread, Mein Board | Anna | gut (nach F4) |
| 25–29 | Kalender: Monat, Woche, Agenda, Termin, Serie bearbeiten | Anna | gut (nach F6) |
| 30–32 | Suche, Profil, Zugangstoken | Anna | gut |
| 33–36 | Mein Board, Tickets, Seite bearbeiten, Aktivität | Ben | gut |
| 37–42 | Bereiche, Seite lesen, Tickets, Leseprobe (Suche, fremdes Ticket, Verwaltung) | Clara | gut, Leseprobe bestanden |
| 43–49 | Agenten, Agent mit Skills, Skills, Skill-Bibliothek, Automationen, Freigaben, Läufe | Anna | gut |
| 50–68 | Verwaltung: Übersicht, Personen, Anmeldung, Gruppen, Tags, Protokoll, DM-Einsicht, Integrationen, Kalender, KI (Verbindungen, Zuweisung, Nutzung, Budgets), MCP, Server, Konnektoren, Katalog, System, Sicherung | Eigentümerin | gut (nach F9, F11, F14) |
| 69–73 | Englisch: Bereiche, Board, Woche, Aktivität, Profil | Anna | gut |
| 74–78 | Dunkel: Seite, Kanal, Board, Monat, Sicherung | Anna, Eigentümerin | gut |
| 79–81 | Schmal (390 px): Bereich, Ticket, Agenda | Anna | gut (nach F10, F15) |

**Leseprobe als Clara** (Betrachterin in „Team Nord“, kein KI-Recht, keine Verwaltung):
die Suche nach einem Ticket eines Bereichs, in dem sie nicht ist, findet nichts (API und
Befehlspalette: „Keine Treffer.“); ein fremdes Ticket über seine Adresse antwortet wie
eine freie Nummer; `/admin` zeigt „nicht gefunden“, die Navigation bietet weder
Verwaltung noch Agenten. Bestanden in den Läufen 6, 8, 9 und 10.

## Befunde

| Bild | Befund | Schwere | behoben in |
| --- | --- | --- | --- |
| 03 | Der Dialog „Demo-Daten laden“ sagt bei einer frischen Installation nicht, dass vorher gesichert wird | stört | `backup: say the backup first …` (F1) |
| 02–05 | Die Demo-Texte nennen Tickets „Aufgaben“ (in der App sind das die Automationen) | stört | `backup: say the backup first …` (F2, auch `docs/SICHERUNG.md`) |
| 11 | Eine wiederhergestellte Version zeigt den rohen Text `restore:1` | falsch | `wiki: word a restored version …` (F3) |
| 23 | Drive-Anhänge werden angeboten, obwohl Drive aus ist | stört | `drive: offer attaching only …` (F4) |
| 16 | Aktivität: „… in Diskussion“ statt einer Seitendiskussion | stört | `wiki: word a restored version and a page discussion's activity` (F5) |
| 27 | Agenda wiederholt den Sprint an jedem Tag | stört | `calendars: name a sprint once …` (F6) |
| 32 | Im Profil stehen die Sitzungen, mit denen die Demo gebaut wurde, noch offen | falsch | `demo: end the build's sessions …` (F7) |
| 05 | Nach dem Laden zeigt die Seitenleiste der Eigentümerin die neuen Bereiche erst nach dem Neuladen | stört | `backup: … reload the app after a demo load` (F8) |
| 67 | Systemwerte brechen mitten im Wort um | stört | `admin: … wrap values` (F9) |
| 81 | Agenda auf dem Telefon kürzt Titel auf fünf Buchstaben | stört | `calendars: … wrap titles on a phone` (F10) |
| 59 | Zwei gleiche Plaketten „Lokal“ an einer Verbindung (Art und Datenort) | stört | `admin: … a connection's data location …` (F11) |
| 58, 61 | „steht im Audit“, „Verbindungen → Ändern“ (der Knopf heißt „Bearbeiten“) | stört | `calendars: …`, `admin: …` |
| 08 | Demo-Seiten wiederholen ihren Titel als erste Überschrift | stört | `demo: … keep page titles out of the text` (F12) |
| 15 | Eingabefeld der Direktnachricht: „Nachricht an Direktnachricht“ | stört | `messaging: name a direct message's people …` (F13) |
| 55 | Protokoll zeigt als Handelnden den rohen Schlüssel `principals.system` | falsch | `admin: name the system in the log …` (F14) |
| 81 | „Betriebsausflu g“ bricht ohne Trennstrich um | stört | `calendars: … wrap titles on a phone` (F15) |
| 69–73, 78, 32, 23 | Englische Bilder deutsch (das Profil gewinnt), Sicherung dunkel 404 (falsche Person), Zugangstoken 404 (MCP aus), Datumsfelder im US-Format | Rundgang selbst | `e2e/walk/` |
| 13 | Die Bereichseinstellungen fragen die Drive-Verbindung ab (404, wenn keine da ist) | kosmetisch, bewusst gelassen | – |
| 18 | Spalten des Boards rechts abgeschnitten (waagerecht scrollbar) | kosmetisch, bewusst gelassen | – |
| 26 | Ein 30-Minuten-Termin in der Woche zeigt nur den Anfang des Titels | kosmetisch, bewusst gelassen | – |
| 28 | Der Termin bietet die `.ics` zweimal an (Termin und Teilnehmende) | kosmetisch, bewusst gelassen | – |
| 16 | „Für „Wochenrunde“ hat jemand abgesagt …“ nennt die Person nicht | kosmetisch, bewusst gelassen | – |
| 44–46 | Skill-Namen und -Beschreibungen englisch (die Quelle), Titel der Bibliothek deutsch | kosmetisch, bewusst gelassen | – |
| 47 | Automationen leer (die Demo legt keine aktiven an, solange kein Modell da ist) | kosmetisch, bewusst gelassen | – |
| 06, 50 | Eigentümerin „anna“ und Bereich „Vorstand“ aus dem Start der Browsertests | Rundgang selbst | – |
| 55 | Das Protokoll nennt Ziele mit ihrer Id | kosmetisch, bewusst gelassen | – |
| 66 | Katalog zeigt `broken.yaml` als fehlerhaft (Datei der Browsertests) | Rundgang selbst | – |
| 25 | Der Sprint steht im Monat an jedem Tag als Zeile | kosmetisch, bewusst gelassen | – |
| 18, 76 | „Blockiert“ mit blauem Punkt (Kategorie „in Arbeit“) | kosmetisch, bewusst gelassen | – |
| 21 | Das Epic HC-1 steht im Vorrat | kosmetisch, bewusst gelassen | – |
| 32 | Gerät „Chrome · Windows“ (Kennung des Browsers im Test) | Rundgang selbst | – |
| 70 | Statusnamen im Englischen deutsch (es sind Daten des Bereichs) | kosmetisch, bewusst gelassen | – |
| 42 | Die Seite „nicht gefunden“ steht ohne die Hülle der App | kosmetisch, bewusst gelassen | – |

## Prüfungen

Backend `ruff check`, `ruff format --check`, `mypy app scripts`, die Tests der Demo
(`test_demo_load.py`, `test_demo_seed.py`, `test_demo_pages_text.py`) und
`test_doc_links.py`; Frontend `lint`, `typecheck`, `check-i18n`, `check:api`, alle
Vitest-Tests (262 Dateien, 1.399 Tests), `build`; die Browsertests der berührten Bereiche
(`demo-data`, `drive`, `ai-agents`, `mcp-agent-tools`, `agents-work`, `calendar-agent`,
`mail-agent`, `calendar`, `messaging`: 32 bestanden).

## Bilder in den Dokumenten

Neun Bilder aus Lauf 10 lagen in `docs/bilder/` und standen in `README.md` (das Board,
die geladenen Demo-Daten) und `docs/BENUTZUNG.md` (Seite, Kanal, Aktivität, Ticket,
Kalender, Termin, Agenten). Seit dem Rundgang in Bildern (Plan zweisprachige Doku,
Task 8) zeigen beide Dokumente dessen Bilder aus `docs/images/tour/`; `docs/bilder/` ist
entfernt.
