# To Herd Cats: nächste Freigabe (noch nicht veröffentlicht)

Diese Notiz sammelt, Aufgabe für Aufgabe, was nach [`RELEASE-1.3.0.md`](RELEASE-1.3.0.md)
(Alembic-Revision `a4c6e8b0d2f7`, `backend/alembic/RELEASED`) dazukommt, bis zum nächsten
Tag; dann wird daraus die Notiz der nächsten Freigabe.

Jede Revision nach `a4c6e8b0d2f7` ist nur erweiternd (`scripts/check_migrations.py`); ein
Zurückbau braucht `contract_of` einer freigegebenen Revision
([`BETRIEB.md`](de/BETRIEB.md#freigaben-und-updates)).

## Obsidian

- Der Import nimmt einen ganzen Vault, der Export gibt einen Bereich als Vault heraus, und
  ein mitgeliefertes Plugin hält einen Ordner und einen Bereich in beide Richtungen gleich
  ([`OBSIDIAN.md`](de/OBSIDIAN.md)).
- Der Abgleich ist nach dem Update **aus**: Verwaltung → Integrationen → „Obsidian“.
- Seiten zeigen Callouts, Hervorhebungen, Einbettungen und Eigenschaften.
- Neue Anhangstypen, nur zum Herunterladen: SVG, Canvas, Base, Ton- und Filmdateien, AVIF,
  BMP.
- Revision `c6e8a0b2d4f1` (nur erweiternd). Keine neue Einstellung.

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
- Revision `d3b7f1a5c9e2` (nur erweiternd: `agent.reads_open_spaces`,
  `automation.watch_space_id`, weitere Ereignisarten). Keine neue Einstellung. Aufgaben mit
  den neuen Auslösern und den ausgeschalteten Schalter erst verwenden, wenn alle Prozesse
  die neue Version ausführen: Ein Prozess der vorigen Version kennt beides nicht.

## Teams

- „Team anlegen“ unter Verwaltung → Teams und Gruppen macht in einem Schritt ein Team mit
  seinen Personen und seinem Bereich, neu oder vorhanden
  ([`VERWALTUNG.md`](de/VERWALTUNG.md#2-personen-und-gruppen)).
- Bereiche stehen in der Übersicht und in der Seitenleiste unter ihrem Team; die Seite
  „Team“ zeigt die Teams jeder Person und lässt sich nach einem filtern.
- Ein Team ist eine Gruppe mit einem Haken, Rechte ändern sich nicht: Vorhandene Gruppen
  bleiben einfache Gruppen, bis jemand „Als Team führen“ ankreuzt.
- Revision `f3a5c7e9b1d4` (nur erweiternd: `user_group.is_team`, `space.team_id`). Keine
  neue Einstellung.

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
- Ein Rückbau auf 1.3.0 braucht nichts weiter: 1.3.0 übergeht die Verbindung, das Kopieren
  ruht, und die Kopien bleiben in Google Drive.
- Gegen nachgebildete Google-Dienste geprüft; die Probe mit einem echten Google-Konto steht
  aus.

## Übersichtlichere Seitenleiste

- Die Gruppen der Seitenleiste lassen sich auf- und zuklappen. Offen sind die zuletzt
  benutzten; was man selbst auf- oder zuklappt, bleibt so. Eine zugeklappte Gruppe zeigt
  weiter die aktuelle Seite und alles, was wartet; lange Listen zeigen zuerst das zuletzt
  Benutzte.
- Die Verwaltung hat eine eigene Seitenleiste, geordnet nach Themen, mit „Zurück zur App“.
- „Meine Aufgaben“ heißt jetzt „Automatische Aufgaben“, damit es nicht mit den Tickets
  verwechselt wird. Keine Migration, keine neue Einstellung.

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
- Revision `e5a9c3f7b1d4` (nur erweiternd). Keine neue Einstellung. Den Chat erst einschalten,
  wenn alle Prozesse die neue Version ausführen.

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
- Eine unbekannte Adresse zeigt weiter die Seitenleiste. Keine Migration, keine neue
  Einstellung.
