# Agenten einrichten: Wissensbereiche, Skills, Aufgaben und neue Auslöser

Anlass: Jans Rückmeldung vom 25.12.2026. Beim Anlegen eines Agenten sah er nur Name,
Anweisung und Werkzeuge; Skills, Zeitpläne und Wissensbereiche fand er nicht, und Agenten
sollen auf Änderungen in Wissensbereichen, Post und Kalender reagieren. Seine Vorgabe zum
Aufbau: ein kleines Fenster nur für Name, Beschreibung und Aktivität; alles andere
(Anweisung, Wissensbereiche, Werkzeuge, Skills, wann der Agent aktiv wird) in der
Detailansicht. „Nicht jeder Agent soll alles sehen können.“

## Abgleich mit dem Konzept (Spec 5.6, 8.1 bis 8.4)

| Punkt | Stand vorher |
|---|---|
| Skills, Skill-Bibliothek | gebaut, nur auf der Agentenseite unten, nicht für eigene Agenten |
| Wiederkehrende Aufgaben, Ereignisregeln | gebaut, unter „Meine Aufgaben“ und im Bereich; auf der Agentenseite nur eine Liste ohne „Neu“, bei eigenen Agenten nichts |
| Wissensbereiche | gebaut als Mitgliedschaft, nur in den Einstellungen jedes Bereichs setzbar; alle offenen Bereiche las jeder Agent immer |
| Auslöser | Seite veröffentlicht, Ticket angelegt, Datei hochgeladen, Seite veraltet |
| Auslöser geänderte Seite, Termin, E-Mail | im Konzept nicht vorgesehen, neu |
| Rollentitel, Bild, Ersatzmodell | im Konzept genannt, bewusst nicht gebaut |

## Entscheidungen

1. **Anlegen** fragt Name, Beschreibung und Status. Modell und verantwortliche Person
   werden vorbelegt (erste Chat-Verbindung, man selbst). Danach öffnet sich die
   Detailansicht.
2. **Detailansicht** (Organisation und eigene Agenten, dieselben Bausteine), in dieser
   Reihenfolge: Überblick mit dem, was noch fehlt; Anweisung; Wissensbereiche; Werkzeuge
   mit Stufe; Skills; wann der Agent aktiv wird; Modell und Grenzen. Jeder Abschnitt
   speichert für sich (Version, 409).
3. **Wissensbereiche**: `agent.reads_open_spaces` (Standard an, wie bisher). Aus: der Agent
   liest nur Bereiche, in denen er Mitglied ist, offene eingeschlossen. Die eine Stelle
   ist `AgentRepository.roles`; alles (Läufe, Skills, MCP-Token, Tickets) fragt sie. Die
   Mitgliedschaft wird auf der Agentenseite gesetzt („liest“ = `viewer`, „liest und
   schreibt“ = `editor`), über die vorhandene Bereichs-API mit deren Rechten und Audit.
   Ein eigener Agent bleibt im eigenen Bereich (M6, Entscheidung 13), kann aber offene
   Bereiche abgewählt bekommen.
4. Der Agent sieht nie mehr als die fragende Person (Spec 5.6); die Oberfläche sagt das.
5. **Skills**: Zuordnen und „Aus der Bibliothek“ auf der Agentenseite; Übernommenes wird
   gleich zugeordnet. Bei eigenen Agenten kommt es in den eigenen Bereich.
6. **Aufgaben** entstehen auf der Agentenseite mit dem Agenten vorbelegt. Ein Entwurf kann
   keine haben; die Seite sagt es und bietet „Aktivieren“.
7. **Neue Auslöser** (Ereignisregeln):
   - `page.changed`: eine veröffentlichte Seite bekam eine neue Fassung, wurde
     wiederhergestellt oder veröffentlicht. Gedächtnisseiten, Entwürfe und Importe lösen
     nichts aus.
   - `calendar.changed`: ein Termin eines Bereichskalenders ist neu oder geändert
     (Zeit, Text, Ort, Teilnehmer, Absage). Private Termine nie, Löschungen nicht.
   - `mail.received`: der Eingang eines **Teampostfachs** machte aus einer Mail ein Ticket
     oder eine Antwort dazu. Der Lauf bekommt das Ticket; er trägt die Marke „von außen“,
     alles Schreibende wartet auf Freigabe.
   - Persönliche Postfächer lösen nichts aus (J3, R18-4): Ihr Inhalt verlässt sie nicht
     durch ein Ereignis. Dafür gibt es die wiederkehrende Aufgabe im eigenen Gespräch mit
     dem Agenten, der dort das freigegebene Postfach liest.
8. **Kosten und Schleifen**: `page.changed` und `calendar.changed` sammeln erst: Der Lauf
   beginnt, wenn die Ruhezeit seit dem ersten Ereignis um ist, und nennt alle Ereignisse.
   Unverändert gelten: Eigene Wirkungen lösen die eigene Regel nicht aus, Kettentiefe 3,
   Budgets, Pause nach drei Fehlläufen.
9. **Beobachteter Bereich**: `automation.watch_space_id` lässt eine Ereignisregel ins
   Gespräch der Besitzerin mit dem Agenten berichten. Sie braucht dafür kein
   `space.manage`: Es läuft auf ihr Budget mit ihren Rechten wie jede wiederkehrende
   Aufgabe; sie und der Agent müssen den Bereich als Mitglied (oder offen) lesen. Jedes
   Ereignis wird vor dem Lauf mit den Rechten des Laufs geprüft.
10. Eine Migration, nur erweiternd.

## Verworfen

- Ein mehrstufiger Assistent zum Anlegen: Jan will ein kleines Fenster und eine Seite.
- Eigene Tabelle „Agent darf Bereich lesen“: zweite Wahrheit neben der Mitgliedschaft.
- Persönliche Postfächer im Hintergrund abfragen: gegen J3 und mit unbemerkten Kosten.
