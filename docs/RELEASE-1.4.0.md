# To Herd Cats 1.4.0

**Vorbereitet bis vor den Tag.** Den Tag `v1.4.0` setzt nur Jan (die Schritte stehen am
Ende, [„Übergabe an Jan“](#übergabe-an-jan)). Versionen und Chart stehen darauf;
`backend/alembic/RELEASED` nennt `a7c1e5d9f3b8`.

Die Notiz beschreibt, was nach [`RELEASE-1.3.0.md`](RELEASE-1.3.0.md) (Tag `v1.3.0`)
dazugekommen ist.

**Das Wichtigste:**

- Ein KI-Chat für alle, der Wissen, Dokumente, Tickets, Kalender und mehr nutzt und die
  KI-Agenten fragen kann. Die Verwaltung legt fest, was er darf.
- Teams in einem Schritt: Personen, Gruppe und Bereich.
- Eine übersichtliche Seitenleiste zum Auf- und Zuklappen, weniger Reiter, einfachere Worte.
- Die Seite eines Agenten fasst alles zusammen, was er weiß, darf und wann er tätig wird.
- Obsidian: Vaults importieren, exportieren und laufend abgleichen.
- Sicherungen zusätzlich verschlüsselt nach Google Drive.
- KI-Sperren gelten überall: im Chat, für Agenten, über MCP, in Obsidian und in Drive.
- **Vor dem Update sichern:** Zurück auf 1.3.0 geht es nur mit dieser Sicherung.

Nach dem Update ist aus, was erst jemand einschalten soll: der KI-Chat, der Abgleich mit
Obsidian und das Beauftragen von KI-Mitarbeitern über MCP.

## KI-Chat für alle und auffindbare KI-Sperren

- Neuer **KI-Chat** in der Seitenleiste für alle mit zugeordnetem Modell, ohne einen Agenten
  anzulegen: Wissen, angefügte Dokumente, Tickets, Kalender, E-Mail, Google Drive, und er kann
  die KI-Agenten fragen. Beliebig viele eigene Chats, umbenennen und löschen
  ([`CHAT.md`](de/CHAT.md)).
- Er ist nach dem Update **aus**: Verwaltung → KI-Chat. Dort steht je Gebiet, ob er liest,
  nach Rückfrage ändert oder ohne; anfangs mit Rückfrage. Verbrauch und Budgets zählen für
  die fragende Person.
- KI-Sperren: beim Anlegen eines Bereichs wählbar, eine Seite auf Wunsch mit allem darunter;
  neue, verschobene, importierte und wiederhergestellte Seiten unter einer gesperrten sind
  gesperrt; gesperrte Bereiche tragen
  ein Zeichen in der Liste und an ihren Seiten.
- Die Suche eines Agenten zeigt nur noch Treffer, die er mit seinen Werkzeugen auch lesen darf.
- Fragt der KI-Chat einen Agenten, gelten die KI-Sperren und Richtlinien von allem, was der
  Chat vorher gelesen hat, auch für diese Frage und für spätere Läufe, die sie im Verlauf
  sehen.
- Wer sich im selben Browser nach einer anderen Person anmeldet, sieht deren nicht
  abgeschickte Texte nicht mehr, weder im KI-Chat noch in Kanälen.
- Revisionen `e5a9c3f7b1d4` und `a7c1e5d9f3b8` (nur erweiternd). Keine neue Einstellung. Den Chat erst einschalten,
  wenn alle Prozesse die neue Version ausführen.

## Teams

- „Team anlegen“ unter Verwaltung → Teams und Gruppen macht in einem Schritt ein Team mit
  seinen Personen und seinem Bereich, neu oder vorhanden
  ([`VERWALTUNG.md`](de/VERWALTUNG.md#2-personen-und-gruppen)).
- Bereiche stehen in der Übersicht und in der Seitenleiste unter ihrem Team; die Seite
  „Personen“ (bisher „Team“) zeigt die Teams jeder Person und lässt sich nach einem filtern.
- Ein Team ist eine Gruppe mit einem Haken, Rechte ändern sich nicht: Vorhandene Gruppen
  bleiben einfache Gruppen, bis jemand „Als Team führen“ ankreuzt. Geschlossene Bereiche
  heißen jetzt „Nur für Mitglieder“.
- Revision `f3a5c7e9b1d4` (nur erweiternd: `user_group.is_team`, `space.team_id`). Keine
  neue Einstellung.

## Übersichtlichere Seitenleiste

- Die Gruppen der Seitenleiste lassen sich auf- und zuklappen. Offen sind die zuletzt
  benutzten; was man selbst auf- oder zuklappt, bleibt so. Eine zugeklappte Gruppe zeigt
  weiter die aktuelle Seite und alles, was wartet; lange Listen zeigen zuerst das zuletzt
  Benutzte.
- Die Verwaltung hat eine eigene Seitenleiste, geordnet nach Themen, mit „Zurück zur App“.
- „Meine Aufgaben“ heißt jetzt „Automatische Aufgaben“, damit es nicht mit den Tickets
  verwechselt wird. Keine Migration, keine neue Einstellung.

## Einfacher zu bedienen

Die ganze App wurde aus Sicht von Laien durchgesehen
([Befunde](superpowers/reviews/2026-12-25-bedienbarkeit.md)):

- Ein Bereich hat statt zehn nur noch wenige Reiter: Board, Epics, Sprints und Vorrat
  stehen unter „Tickets“, Skills und Automatische Aufgaben unter „KI“. Die KI-Einstellungen sind in drei
  Gruppen geordnet.
- Agenten haben auf ihrer Karte einen Weg, „Einrichten“, statt zwei.
- Im Kalender stehen Sprints nicht mehr an jedem Tag, kurze Termine sind lesbar, und auf
  dem Handy kommen die Termine vor den Einstellungen.
- Das Protokoll nennt Dinge beim Namen statt mit Kennungen; Texte sagen
  „Hintergrunddienst“ statt „Worker“.
- In der Suche sitzt der Rahmen des Feldes sauber im Suchfeld und liegt nicht mehr unter
  dem Schließen-Knopf; in langen Fenstern wird er am Rand nicht mehr abgeschnitten.
- **Demo-Daten auf Deutsch oder Englisch:** Die Sprache wählt man beim Laden (Verwaltung →
  Sicherung → „Demo-Daten“). „Erste Schritte“ ist bei einer leeren Installation auch über
  die Seite „Bereiche“ erreichbar, also auch dann, wenn die erste Person über die Variablen
  `ADMIN_*` angelegt wurde.
- Das Protokoll beschreibt alle Einzelheiten in Worten. Automationen heißen überall
  „automatische Aufgaben“, der eigene Bereich in allen Auswahllisten für neue Seiten, Tickets,
  Token und Aufgaben „Mein Bereich“.
- Das Profil ist einheitlich aufgebaut und nutzt breite Bildschirme ohne Lücken; Menüs sind
  so breit wie ihre Einträge.
- Beim Öffnen eines Tickets oder einer Seite mit ungelesenen Beiträgen springt die Seite
  nicht mehr nach unten.
- Eine wiederhergestellte Wiki-Seite zeigt ihre Bilder wieder, auch wenn inzwischen eine
  andere Seite dasselbe Bild benutzt.
- Eine unbekannte Adresse zeigt weiter die Seitenleiste. Keine Migration, keine neue
  Einstellung.

## Agenten einrichten und auf Änderungen reagieren lassen

- „Agent anlegen“ fragt nur noch Name, Beschreibung und Status. Anweisungen,
  Wissensbereiche, Werkzeuge, Skills, Aufgaben und Modell stehen auf der Seite des Agenten,
  auch bei eigenen Agenten ([`AGENTEN.md`](de/AGENTEN.md#einen-agenten-einrichten)).
- **Wissensbereiche je Agent**: Der neue Schalter „Alle offenen Bereiche lesen“ lässt sich
  ausschalten; dann sieht der Agent nur die ihm zugeordneten Bereiche. Für vorhandene
  Agenten ändert sich nichts (an).
- Aus der Skill-Bibliothek auf der Agentenseite Übernommenes ist dem Agenten sofort
  zugewiesen.
- **Neue Auslöser** für Aufgaben: geänderte Seiten, Termine in Bereichskalendern und neue
  E-Mails im Teampostfach, auch als Bericht in die eigene Direktnachricht mit dem Agenten.
  Änderungen an Seiten und Terminen werden gesammelt; Tagesbudgets und die Grenze der
  Kettentiefe gelten unverändert. Persönliche Postfächer lösen nie etwas aus.
- Kann gerade kein Lauf starten (der vorige läuft noch, das Tagesbudget ist erreicht), wartet
  das Geschehene auf den nächsten Lauf, höchstens 7 Tage und 1.000 Ereignisse. Wird eine
  Aufgabe angehalten, erfährt es immer auch, wem sie gehört.
- Revision `d3b7f1a5c9e2` (nur erweiternd: `agent.reads_open_spaces`,
  `automation.watch_space_id`, weitere Ereignisarten). Keine neue Einstellung. Aufgaben mit
  den neuen Auslösern und den ausgeschalteten Schalter erst verwenden, wenn alle Prozesse
  die neue Version ausführen: Ein Prozess der vorigen Version kennt beides nicht.

## Obsidian

- Der Import nimmt einen ganzen Vault, der Export gibt einen Bereich als Vault heraus, und
  ein mitgeliefertes Plugin hält einen Ordner und einen Bereich in beide Richtungen gleich
  ([`OBSIDIAN.md`](de/OBSIDIAN.md)).
- Der Abgleich ist nach dem Update **aus**: Verwaltung → Integrationen → „Obsidian“.
- Seiten zeigen Callouts, Hervorhebungen, Einbettungen und Eigenschaften.
- Neue Anhangstypen, nur zum Herunterladen: SVG, Canvas, Base, Ton- und Filmdateien, AVIF,
  BMP.
- Dateien behalten ihre KI-Sperre, wenn sie zu einer anderen Seite wandern oder als ZIP
  hinaus- und wieder hereinkommen.
- Revision `c6e8a0b2d4f1` (nur erweiternd). Keine neue Einstellung.

## Sicherungen zusätzlich nach Google Drive

Unter Verwaltung → Sicherung verbindet die Inhaberin oder
der Inhaber ein Google-Konto; jede neue Sicherung wird dann von selbst
dorthin kopiert, vorher hier verschlüsselt. Ein Wiederherstellungsschlüssel, der außerhalb
des Servers gehört, öffnet die Kopien wieder: in der App („Zurückholen“) oder mit
`python -m app.ops backup decrypt`. Alte Kopien räumt die App ab (14 bleiben, einstellbar).
Die App sieht in Google Drive nur ihre eigenen Dateien (`drive.file`). Sicherungen im
Volume und restic bleiben, wie sie sind; keine neue Einstellung, auch nicht in der
`docker-compose.yml` ([`SICHERUNG.md`](de/SICHERUNG.md#kopien-in-google-drive)).

Für den Betrieb:

- Migration `c8d2f4a6b9e1` (nur erweiternd). Metriken
  `herd_backup_drive_last_success_timestamp_seconds` und `herd_backup_drive_failing`, Alarm
  `HerdBackupDriveFailing`.
- Gegen nachgebildete Google-Dienste geprüft; die Probe mit einem echten Google-Konto steht
  aus.

## KI-Mitarbeiter über MCP beauftragen

Aus dem eigenen KI-Client (Claude Code, Codex, …) lassen sich jetzt die KI-Mitarbeiter
des Systems beauftragen: Agenten auflisten und fragen, ihnen Tickets zuweisen, den Stand
und die Antwort abholen (`list_agents`, `ask_agent`, `assign_ticket`, `get_agent_run`).
Ein eigener Schalter unter Verwaltung → KI-Einstellungen → Externe Werkzeuge (MCP) → MCP-Zugang erlaubt es; er ist **ab Werk
aus**, denn jeder Auftrag verbraucht KI-Budget. Nur persönliche Token mit „Lesen und
schreiben“ sehen die Werkzeuge; eine Antwort, die auf etwas beruht, das das Token nicht
lesen dürfte, bleibt in der App. Beschreibung:
[`MCP.md`](de/MCP.md#ki-mitarbeiter-beauftragen). Migration `c8d2f6a1e4b9`
(`mcp_setting.agents_enabled`, `run.token_id`), nur erweiternd.

## Einstellungen

Keine neuen, auch nicht in der `docker-compose.yml`.

## Aktualisieren von 1.3.0

**Zuerst sichern**, solange 1.3.0 noch läuft: im Ordner des Projekts
`docker compose exec backup python -m app.ops backup run`. Dann bereitstellen:

- **Docker-Server-Stack:** Mit leerem `HERD_IMAGE_TAG` holt die nächste Bereitstellung
  1.4.0; wer `1.3` oder `1.3.0` eingetragen hat, ändert den Wert. An Datei, Variablen und
  Volumes ändert sich nichts.
- **Compose-Referenz:** `git checkout v1.4.0`, dann im Ordner `deploy/compose`
  `docker compose up -d --build --wait`.
- **Helm:** `helm upgrade` mit dem Chart 1.4.0.

Die App migriert beim Start selbst (sieben Revisionen, nur erweiternd; mit einer Million
Benachrichtigungen und 500.000 Nachrichten zusammen rund eine halbe Sekunde).

**Zurück auf 1.3.0** geht es nur mit der Sicherung von vor dem Update, eingespielt von
1.3.0 in eine leere Datenbank: 1.3.0 startet mit der neuen Datenbank nicht. Die Schritte:
[`BETRIEB.md`](de/BETRIEB.md#zurück-auf-die-vorige-version). Was seit dem Update entstand,
ist dann nicht dabei. Kopien in Google Drive bleiben dort liegen.

Geprobt am 26.12.2026 mit den Demo-Daten, aus den Quellen beider Fassungen gestartet (nicht
mit den veröffentlichten Abbildern): das Update, das Einspielen einer Sicherung von 1.3.0,
Sicherung und Einspielen mit der neuen Fassung und der Weg zurück.

## Prüfung vor der Freigabe

Alles seit 1.3.0 wurde noch einmal gemeinsam geprüft, vor allem das Zusammenspiel von
Rechten und KI-Sperren; die Korrekturen wurden ein zweites Mal geprüft
([Bericht](superpowers/reviews/2026-12-26-seit-1.3.0.md)).

## Bekannte Grenzen

Wie in [`RELEASE-1.3.0.md`](RELEASE-1.3.0.md#bekannte-grenzen); ASVS 5.0: 198 erfüllt, 51
nicht anwendbar, 4 Lücken als dokumentierte Abweichungen
([`SICHERHEIT.md`](de/SICHERHEIT.md)). Dazu:

- Der KI-Chat liest PDF- und Office-Dateien nur, wo die Umwandlung läuft (die Rolle
  `convert`); im Docker-Server-Stack gibt es sie nicht.
- KI-Chat und Agenten sind mit einem nachgebauten Modell geprüft, Google Drive mit
  nachgebauten Google-Diensten, das Obsidian-Plugin mit einem Nachbau von Obsidian. Die
  Probe mit dem echten Dienst steht jeweils aus.
- Benennt man in Obsidian eine gesperrte Datei um und ändert sie, während das Plugin aus
  ist, verliert sie ihre eigene KI-Sperre; die Sperre ihrer Seite gilt weiter.

## Übergabe an Jan

Getaggt und veröffentlicht wird nur von Jan. Die Schritte:

1. Der Tag nennt den Commit von `main`, der diese Versionen trägt, wenn die CI dort in allen
   Jobs grün ist.
2. Den Tag `v1.4.0` setzen und unter GitHub → Releases veröffentlichen. `release.yml`
   veröffentlicht `ghcr.io/<owner>/to-herd-cats-ai:1.4.0`, `:1.4` und `:latest`, das Chart
   und das Abbild `to-herd-cats-ai-convert`; es bricht ab, bevor etwas erscheint, wenn
   Versionen, Chart oder `RELEASED` nicht zusammenpassen.
3. Die Abnahmen gegen echtes Google und echte Postfächer (J6, J1) stehen weiter aus
   ([`RELEASE-1.1.0.md`](RELEASE-1.1.0.md#gegen-stubs-belegt-gegen-google-offen)).
