# Rundgang in Bildern

[English](../TOUR.md) · **Deutsch**

Dieser Rundgang zeigt die App so, wie sie nach einer frischen Installation aussieht:
Die Eigentümerin richtet sie im Browser ein, lädt die Demo-Daten und verbindet ein
Team-Postfach und Google Drive. Danach gehen Anna, Moderatorin im Bereich „Team Nord“,
und die Eigentümerin Olga durch die Ansichten. Jedes Bild hat ein Skript in der echten App
aufgenommen; es zeigt also, was du bekommst. Was jeder Teil im Einzelnen tut, steht in
[der Anleitung für Personen](BENUTZUNG.md) und den Dokumenten, auf die sie verweist.

Die Bilder auf Englisch stehen im [englischen Rundgang](../TOUR.md).

- [Einrichten](#einrichten)
- [Sich zurechtfinden](#sich-zurechtfinden)
- [Das Wiki](#das-wiki)
- [Nachrichten](#nachrichten)
- [Tickets, Boards und Sprints](#tickets-boards-und-sprints)
- [Whiteboards](#whiteboards)
- [Der Kalender](#der-kalender)
- [Suche und E-Mail](#suche-und-e-mail)
- [Automatische Aufgaben, Profil und Zugangstoken](#automatische-aufgaben-profil-und-zugangstoken)
- [Der KI-Chat](#der-ki-chat)
- [Agenten und Verwaltung](#agenten-und-verwaltung)
- [Dunkles Design und das Telefon](#dunkles-design-und-das-telefon)
- [Wie die Bilder entstehen](#wie-die-bilder-entstehen)

## Einrichten

Eine frische Installation öffnet den Einrichtungsassistenten unter `/setup`. Du wählst
die Sprache und gibst den Einrichtungscode ein, den die App beim Start in ihr Protokoll
schreibt ([Anmeldung](ANMELDUNG.md#die-erste-person)).

![Der erste Schritt des Einrichtungsassistenten: die Sprache (Deutsch oder English) und der Einrichtungscode](../images/tour/de/01-setup-code.webp)

Danach kommen die Organisation und das erste Konto. Das Passwort folgt den Regeln der
App; die Zeitzone ist die des Browsers, wenn du nichts anderes wählst.

![Der zweite Schritt: Name der Organisation, dein Name, E-Mail-Adresse, Passwort und Zeitzone](../images/tour/de/02-setup-account.webp)

Nach der Einrichtung zeigt „Erste Schritte“, was die Installation für ein Team
bereit macht: Personen einladen, Anmeldung über einen Anbieter, ein zweiter Faktor,
eine KI-Verbindung, eine Sicherung und die Demo-Daten. Jede Karte verweist auf ihre
Seite und ihr Dokument.

![Die Seite „Erste Schritte“ mit einer Karte je Schritt, jede als offen oder erledigt markiert](../images/tour/de/03-first-steps.webp)

Die Demo-Daten lädst du unter Verwaltung → Sicherung. Der Dialog sagt, was angelegt
wird und dass vorher gesichert wird, sodass du zurück kannst.

![Der Dialog „Demo-Daten laden“: was angelegt wird, was als frische Installation gilt, und das Passwort der Demo-Personen](../images/tour/de/04-demo-dialog.webp)

Danach nennt der Abschnitt die Sicherung von vorher und die sechs Demo-Personen.

![Die Sicherungsseite nach dem Laden: die Sicherung davor, die Archive und der Abschnitt „Demo-Daten“](../images/tour/de/05-demo-loaded.webp)

## Sich zurechtfinden

Oben steht auf jeder Seite dasselbe: die Suche, „Neu“ und der Stern. Der Stern hält fest, was
du dir gemerkt und was du zuletzt geöffnet hast ([Die App benutzen](BENUTZUNG.md)).

![Der geöffnete Stern oben: eine gemerkte Seite und ein Ticket, darunter das zuletzt Geöffnete](../images/tour/de/58-quick-access.webp)

## Das Wiki

Bereiche enthalten Seiten, Tickets, Kanäle und Kalender. Offene Bereiche kann jede
Person lesen, Team-Bereiche nur ihre Mitglieder, und jede Person hat einen eigenen
Bereich ([Wiki](WIKI.md)).

![Die Liste der Bereiche nach Teams: Kundenservice, Team Nord, Allgemein als offener Bereich und der eigene Bereich](../images/tour/de/06-spaces.webp)

![Das Wiki von Team Nord mit dem Seitenbaum: das Handbuch und das Projekt, jeweils mit ihren Unterseiten](../images/tour/de/07-space-wiki.webp)

Eine Seite zeigt ihren Text, die mit ihr verknüpften Tickets, Drive-Dateien und
Anhänge.

![Die Seite „Urlaub“ mit einem verknüpften Fehler-Ticket und den Abschnitten für Drive-Dateien und Anhänge](../images/tour/de/08-page.webp)

Angehängte CSV-, Text- und HTML-Dateien wandelt der Worker in Markdown um. Die Vorschau
zeigt diesen Text so, wie eine Seite ihn zeigt, und „Als Seite anlegen“ macht daraus
einen Entwurf ([Wiki](WIKI.md#anhänge-als-markdown-seit-m5-rest)).

![Die Vorschau der angehängten Datei urlaubsplan.csv: ihre Zeilen als Tabelle](../images/tour/de/40-attachment-preview.webp)

Auch PDF-, Word-, Excel- und PowerPoint-Dateien werden zu Text, und die Suche findet sie
nach ihren Wörtern; Scans brauchen die optionale Umwandlung mit Texterkennung
([Wiki](WIKI.md#pdf--und-office-dateien-die-rolle-convert)).

„Bearbeiten“ öffnet den visuellen Editor, ganz ohne Markdown. Alle, die die Seite bearbeiten, sehen
die Änderungen sofort und wer gerade wo schreibt; gespeichert wird von selbst.

![Der visuelle Editor mit zwei Personen: eine Tabelle, in der Bens Cursor seinen Namen trägt, seine Initialen oben rechts und eine Formel](../images/tour/de/09-page-live-editing.webp)

Neben jeder Seite steht ihre Diskussion, mit der Geschichte der Seite als
Systemeinträgen.

![Die Seite mit geöffneter Diskussion: Systemeinträge und Bens Frage an Anna](../images/tour/de/10-page-discussion.webp)

Eine neue Seite kann mit einer Vorlage beginnen, einer mitgelieferten oder einer Seite des
Bereichs. Im Baum ziehst du Seiten an ihren Platz.

![Der Dialog „Neue Seite“ mit der gewählten Vorlage „Besprechung“](../images/tour/de/60-page-template.webp)

Mit dem Auge neben dem Titel beobachtest du eine Seite, allein oder mit allen Seiten
darunter; was andere ändern, steht dann in deiner Aktivität.

![Das geöffnete Auge neben dem Titel der Seite: sie wird mit allen Seiten darunter beobachtet](../images/tour/de/61-page-watch.webp)

Jedes Speichern ist eine Version; zwei Versionen lassen sich vergleichen und eine ältere
wiederherstellen.

![Die Versionen der Seite „Urlaub“: Version 3 stellt Version 1 wieder her, der Unterschied zu Version 2 rot](../images/tour/de/43-page-versions.webp)

Alle Dateien an den Seiten eines Bereichs stehen im Reiter „Dateien“, die neuesten zuerst;
neue lassen sich gleich dort ablegen.

![Die Dateien von Team Nord mit Seite, Größe und Datum](../images/tour/de/53-space-files.webp)

Jede Person hat einen eigenen Bereich für Notizen und Dateien. Andere im Team sehen ihn
nicht; Administratoren können finden und öffnen, was dort liegt, und das Öffnen wird
protokolliert.

![Annas eigener Bereich mit dem Hinweis, wofür er da ist und wer ihn sieht](../images/tour/de/54-own-space.webp)

Ein Agent kann das Wiki eines Bereichs aus den Quellen pflegen, die du dort ablegst
([Ein Wiki, das KI pflegt](WIKI-PFLEGE.md)).

![Der Dialog „Wiki von KI pflegen lassen“: der Agent schreibt selbst oder macht Vorschläge](../images/tour/de/63-wiki-care.webp)

Ein Ordner eines Obsidian-Vaults und ein Bereich bleiben über das mitgelieferte Plugin
gleich ([Obsidian](OBSIDIAN.md)).

![Der Dialog „Mit Obsidian verbinden“ mit dem Plugin und den Schritten](../images/tour/de/64-obsidian.webp)

## Nachrichten

Kanäle gehören zu einem Bereich; Antworten gehen in einen Thread, damit der Kanal
lesbar bleibt. Ein in einer Nachricht genanntes Ticket erscheint als Karte
([Nachrichten](NACHRICHTEN.md)).

![Der Kanal #projekt-kranich mit geöffnetem Thread und einer Ticketkarte in einer Nachricht](../images/tour/de/11-channel-thread.webp)

![Eine Direktnachricht zwischen Anna und Ben, mit der Linie, die Neues markiert](../images/tour/de/12-direct-message.webp)

Die Aktivität sammelt, was dich betrifft: Erwähnungen, Antworten, Kommentare zu deinen
Tickets und Antworten auf Einladungen.

![Die Aktivität mit Erwähnungen, Antworten, einem Kommentar und einer Antwort auf eine Einladung](../images/tour/de/13-activity.webp)

## Tickets, Boards und Sprints

Tickets sind je Organisation nummeriert (`HC-1`, `HC-2`, …) und sind Epics, Storys,
Aufgaben oder Fehler ([Tickets](TICKETS.md)).

![Die Liste aller Tickets mit Filtern für Status, Bereich, Art, Priorität und Tags](../images/tour/de/14-tickets.webp)

![Das Board des Bereichs „Team Nord“ aus den Demo-Daten: Tickets in den Spalten von Neu bis Erledigt und Verworfen](../images/tour/de/15-board.webp)

Ein Klick auf eine Karte öffnet das Ticket neben dem Board. Karten ziehst du in eine andere
Spalte oder ordnest sie innerhalb einer von Hand.

![Ein Ticket neben dem Board geöffnet, mit seinen Feldern und seinem Thread; das Board bleibt sichtbar](../images/tour/de/59-ticket-beside-board.webp)

Die Tagesansicht gruppiert das Board nach Person und markiert, was seit dem letzten
Arbeitstag den Status gewechselt hat.

![Das Board nach Personen gruppiert, die seit dem letzten Arbeitstag geänderten Tickets hervorgehoben](../images/tour/de/16-daily-view.webp)

![Die Sprints von Team Nord: einer aktiv, einer geplant, einer abgeschlossen mit seiner Bilanz](../images/tour/de/17-sprints.webp)

![Die Epics von Team Nord, jedes mit seinem Fortschrittsbalken](../images/tour/de/18-epics.webp)

Ein Ticket hat rechts seine Felder und darunter seinen Thread. Hier hängt ein
Drive-Ordner daran.

![Das Ticket „Zahlen für das erste Quartal sammeln“ mit Status, Zuweisung, Fälligkeit, Sprint, Tags und einem Drive-Ordner](../images/tour/de/19-ticket.webp)

„Mein Board“ zeigt, was dir zugewiesen ist, aus allen Bereichen.

![Mein Board: die Anna zugewiesenen Tickets nach Statuskategorie](../images/tour/de/20-my-board.webp)

## Whiteboards

Ein Whiteboard sammelt Ideen: Notizen, Bilder, Rahmen und Pfeile, von mehreren zugleich
bearbeitet, mit Abstimmen ([Whiteboards](WHITEBOARDS.md)).

![Ein Whiteboard mit Ideen für den Kick-off: zwei Rahmen mit Notizen, verbunden durch einen Pfeil](../images/tour/de/56-whiteboard.webp)

Die Rahmen laufen nacheinander, wie eine Präsentation.

![Ein Rahmen des Whiteboards auf dem ganzen Bildschirm, mit den Knöpfen zum Blättern](../images/tour/de/57-whiteboard-playing.webp)

## Der Kalender

Jeder Bereich hat Kalender. Die Kalenderseite zeigt außerdem Sprints, Fälligkeiten von
Tickets und Termine automatischer Aufgaben ([Kalender](KALENDER.md)).

![Der Kalender als Monat mit Terminen, Sprints und einer Fälligkeit](../images/tour/de/21-calendar-month.webp)

![Derselbe Kalender als Woche mit Uhrzeiten](../images/tour/de/22-calendar-week.webp)

![Ein Termin einer wöchentlichen Serie mit den Eingeladenen, ihren Antworten und einer Erinnerung](../images/tour/de/23-calendar-event.webp)

Kalender von Google oder einem CalDAV-Server (Nextcloud, iCloud, Fastmail) lassen sich
verknüpfen und abgleichen.

![Die Seite „Verbundene Kalender“, noch ohne Konto](../images/tour/de/24-connected-calendars.webp)

## Suche und E-Mail

Strg+K öffnet die Suche von überall. Sie findet Seiten, Tickets, Nachrichten und Dateien,
die du sehen darfst, und bietet die Suche in Drive an.

![Die Suche nach „Kranich“: Seiten, Tickets und eine Nachricht, am Ende das Angebot, in Drive zu suchen](../images/tour/de/25-search.webp)

Wo das lokale Suchmodell installiert ist (Verwaltung → KI-Einstellungen → Semantischer Index), findet die Suche auch nach der
Bedeutung: eine Frage in anderen Worten als die Seite findet sie trotzdem
([KI](KI.md#der-semantische-index)).

![Verwaltung → KI-Einstellungen → Semantischer Index: das Modell mit seiner Größe und der Knopf „Modell installieren“](../images/tour/de/55-search-model.webp)

Die Drive-Suche sucht in den Drive-Ordnern, die an Bereichen hängen, die du lesen darfst.
Eine gefundene Datei lässt sich als Seite übernehmen oder als Anhang an eine Seite
kopieren ([Drive](DRIVE.md)).

![Die Drive-Suche mit einem Treffer für „Kranich“ im Ordner „Projekt Kranich“, mit „Bei Google öffnen“ und „Als Seite übernehmen“](../images/tour/de/44-drive-search.webp)

Postfächer werden jedes Mal beim Server gelesen; von einer Mail wird nichts gespeichert
([E-Mail](MAIL.md)).

![Das Team-Postfach mit der geöffneten Mail einer Kundin und den Knöpfen zum Antworten und zum Übernehmen in ein Ticket](../images/tour/de/26-mail.webp)

Ein Team-Postfach mit eingeschaltetem Eingang macht aus neuer Mail Tickets.

![Das Ticket aus der Mail der Kundin, mit der Mail als zitierter Beschreibung und dem Abschnitt „Aus E-Mail“](../images/tour/de/27-ticket-from-mail.webp)

Eine Antwort ist ein Entwurf, bis du sie sendest; sie geht vom Team-Postfach aus.

![Eine Antwort auf die Mail der Kundin als Entwurf, mit Empfängerin, Betreff und der zitierten Mail](../images/tour/de/45-mail-draft.webp)

## Automatische Aufgaben, Profil und Zugangstoken

Automatische Aufgaben geben einem Agenten etwas nach Zeitplan oder auf ein Ereignis hin zu tun: hier
eine tägliche Zusammenfassung und eine wöchentliche Erinnerung, von Hand pausiert
([Agenten](AGENTEN.md)).

![Die automatischen Aufgaben von Team Nord: eine von Hand pausiert, eine aktiv mit ihrem nächsten Termin](../images/tour/de/28-automations.webp)

Im Profil stellst du dich dem Team vor und richtest dein Konto ein
([Dein Profil](BENUTZUNG.md#dein-profil)).

![Das Profil mit Vorstellung, Sprache, Zeitzone, Passwort und Anmeldung mit zweitem Faktor](../images/tour/de/29-profile.webp)

![Die Seite „Personen“: Namen, Positionen und Teams](../images/tour/de/51-team.webp)

![Bens Profil, wie das Team es sieht: Name, Position und Vorstellung](../images/tour/de/52-team-profile.webp)

Mit einem Zugangstoken arbeitet ein KI-Programm wie Claude Code oder Codex über MCP in
deinem Namen, nie mit mehr Rechten als du ([MCP](MCP.md)).

![Die Seite „Zugangstoken“ mit dem Knopf, eines anzulegen](../images/tour/de/30-access-tokens.webp)

## Der KI-Chat

Der KI-Chat antwortet aus dem, was du lesen darfst, und nennt die Seite. Auf Wunsch macht er
eine Word- oder Excel-Datei ([KI-Chat](CHAT.md)).

![Der KI-Chat: eine Antwort, die ihre Seite nennt, und eine auf Wunsch erstellte Excel-Datei](../images/tour/de/62-ai-chat.webp)

Die Verwaltung stellt ein, was er je Gebiet darf.

![Verwaltung: der KI-Chat mit seinem Schalter und dem, was er je Gebiet darf](../images/tour/de/65-ai-chat-settings.webp)

## Agenten und Verwaltung

Agenten sind Mitglieder im Team: Sie antworten in Direktnachrichten und handeln im
Rahmen ihrer Stufe und ihrer Werkzeuge.

![Die Agenten Hilda, Otto und Selma mit Stufe, Modell und Zustand](../images/tour/de/31-agents.webp)

![Die Agentin Hilda: Anweisungen, Wissensbereiche, Skills, Autonomiestufe und wie viele Werkzeuge sie nutzen darf](../images/tour/de/32-agent.webp)

Was ein Werkzeug nur nach Freigabe tun darf, wartet auf der Seite „Freigaben“ auf die
Person, die gefragt hat: hier will Otto ein Ticket anlegen.

![Eine Freigabe-Karte: der Agent Otto will ein Ticket anlegen, mit seinen Angaben und den Knöpfen Freigeben und Ablehnen](../images/tour/de/46-agent-release.webp)

Die Skill-Bibliothek liefert Anleitungen für Agenten mit, die eine Verwaltung übernehmen
kann.

![Die Skill-Bibliothek nach Kategorien, mit einem Knopf zur Vorschau je Skill](../images/tour/de/33-skill-library.webp)

![Die Übersicht der Verwaltung mit einer Karte je Bereich](../images/tour/de/34-administration.webp)

![Integrationen: die Schalter für Google Drive und E-Mail, die Google-Apps und die Verbindungen](../images/tour/de/35-integrations.webp)

![KI-Einstellungen: eine Verbindung zu einem Modellanbieter mit ihrem Modell und den Reitern Modelle, Verbrauch und Limits und Externe Werkzeuge (MCP)](../images/tour/de/36-ai-connections.webp)

Eine neue Verbindung zu einem Modell auf demselben Rechner, hier Ollama mit Qwen 4: die
Art „Lokal“, die Adresse über `host.docker.internal`, ohne Schlüssel und mit dem Datenort
„Lokal“ ([Ein Sprachmodell anbinden](KI.md#ein-sprachmodell-anbinden)).

![Der Dialog „Verbindung einrichten“, ausgefüllt für Ollama auf diesem Rechner: Art Lokal, Adresse http://host.docker.internal:11434/v1, ohne Schlüssel, Modell qwen4:35b-a3b, Datenort Lokal](../images/tour/de/50-ai-connection-local.webp)

Die Systemseite zeigt die Einstellungen des Servers, nur zum Lesen; bei Geheimnissen
nur, ob sie gesetzt sind ([Konfiguration](KONFIGURATION.md)).

![Die Systemseite mit der Version und den Einstellungen nach Bereich](../images/tour/de/37-system.webp)

Die Verwaltung hat eine Seite je Bereich. Wie man die App Schritt für Schritt für ein
Team einrichtet, steht in [Die App für ein Team einrichten](VERWALTUNG.md).

![Personen: die Eigentümerin und die Demo-Personen mit Rolle, Zustand und letzter Anmeldung](../images/tour/de/41-people.webp)

![Mitglieder und Einstellungen von Team Nord: Rollen, Tags, Ticket-Status, das Drive des Bereichs und sein Team-Postfach mit dem Eingang](../images/tour/de/42-space-settings.webp)

![Anmeldung: noch kein Anbieter, mit den Knöpfen für Google und einen anderen Anbieter](../images/tour/de/49-sign-in-providers.webp)

![Die Sicherungsseite: der Zeitplan, die Sicherungen, die Archive und die Demo-Daten](../images/tour/de/47-backup.webp)

![Das Protokoll: wer wann was geändert hat, filterbar nach Person und Aktion](../images/tour/de/48-audit.webp)

## Dunkles Design und das Telefon

![Das Board im dunklen Design](../images/tour/de/38-dark-board.webp)

![Der Kanal #projekt-kranich auf einem Telefon, 390 Pixel breit](../images/tour/de/39-phone-channel.webp)

## Wie die Bilder entstehen

Das Skript `e2e/walk/tour.mjs` richtet eine frische Installation mit dem Assistenten
ein, lädt die Demo-Daten in einer Sprache, verbindet die Stubs für Mail und Drive und
nimmt je Station ein Bild auf. `e2e/scripts/tour-images.mjs` macht daraus die
WebP-Dateien dieser Seite.

```bash
cd frontend && npm run build
cd ../e2e && npm ci
HERD_WALK_LANG=en HERD_WALK_PASSWORD='<mindestens 10 Zeichen>' npm run tour
HERD_WALK_LANG=de HERD_WALK_PASSWORD='<mindestens 10 Zeichen>' npm run tour
node scripts/tour-images.mjs
```

Das Passwort ist das der Demo-Personen und wird nirgends gespeichert. Mit einem schon
installierten Chromium setzt du `PLAYWRIGHT_CHROMIUM_EXECUTABLE`. Der Lauf scheitert,
wenn eine Ansicht einen Fehler meldet, eine Anfrage scheitert oder eine Seite „nicht
gefunden“ zeigt.
