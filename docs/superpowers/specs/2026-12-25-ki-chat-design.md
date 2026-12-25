# KI-Chat für alle und auffindbare KI-Sperren – Design

Stand: 25.12.2026. Auftrag von Jan (25.12.2026): ein allgemeiner agentischer Chat, den
Mitarbeitende nutzen können, ohne den Weg über die KI-Agenten zu gehen; er verarbeitet
Dokumente, greift auf Wissen und Werkzeuge zu und „sollte quasi optional alles nutzen
können von email bis kalender, tickets, aufgaben, und eventuell auch die ki agenten
fragen zu dingen“. Was er darf, ist einstellbar. Sensibles Wissen und bestimmte
Datenablagen lassen sich für KI sperren. Die Entscheidungen hier hat Claude getroffen;
sie sind umkehrbar.

## Ziele

- Wer KI zugewiesen hat (`ai.use`), öffnet „KI-Chat“ und schreibt los, in beliebig vielen
  eigenen Unterhaltungen mit Titel, die sie umbenennen und löschen kann.
- Verwalter schalten den Chat ein und stellen je Bereich ein, was er darf.
- Er sieht nie mehr als die Person selbst und nichts, was für KI gesperrt ist.
- Die Sperren sind dort zu finden, wo jemand sie sucht.

## Nicht-Ziele

- Kein Chat mit mehreren Personen, keine Freigabe eines Chats an andere (dafür gibt es
  Kanäle und die KI-Agenten).
- Keine Websuche, keine Bilderzeugung, keine Auswahl des Modells durch die Person.
- Keine neue Textgewinnung aus PDF und Office: die macht weiter die Rolle `convert`.

## Wege, die geprüft wurden

1. **Die Laufzeit der Agenten, mit einem eingebauten Assistenten je Organisation**
   (gewählt). Rechte, Sperren, Budgets, Freigaben, Protokoll, Fortsetzen nach einem
   Absturz und die Merkmale für persönliche und fremde Inhalte gelten unverändert. Neu ist
   wenig: ein Merkmal am Agenten, das Modell und die Rollen der fragenden Person.
2. **Über `/mcp`** (Jans Idee). `/mcp` ist für Programme von außen: ohne Entwürfe, private
   Termine, Drive und Post, ohne Freigaben und ohne Schleife mit dem Modell. Der Chat müsste
   alles davon neu bauen. Die Werkzeuge selbst sind dieselben.
3. **Ein persönlicher Agent je Person, automatisch angelegt.** Die Einstellungen lägen
   hundertfach vor und müssten abgeglichen werden.

## Entscheidungen

### Der Assistent

1. `agent.assistant` (höchstens einer je Organisation). Er ist ein interner Agent ohne
   eigene Verbindung: ein Lauf nutzt die Zuweisung der **fragenden Person**
   (`effective_assignment`), er zählt auf ihr Budget. `run.connection_id` hält beim
   Einreihen fest, welche Verbindung das ist, damit die Grenze gleichzeitiger Läufe stimmt.
2. Er liest mit den **Rollen der Person** (ihre Mitgliedschaften, direkt und über Gruppen,
   und die offenen Bereiche), nie mit der Macht eines Admins über fremde Bereiche. Er wird
   nirgends Mitglied.
3. Er steht nicht im Verzeichnis, nicht unter den KI-Agenten, nicht in `/mcp`, lässt sich
   nicht erwähnen, keinem Ticket zuweisen und in keine Aufgabe setzen. Ein Lauf entsteht nur
   durch eine Nachricht im eigenen Chat.
4. Sein Gedächtnis schreibt er nur in den eigenen Bereich der Person.
5. Ausgeschaltet ist er, bis ein Verwalter ihn einschaltet: ab dann gehen Inhalte an den
   KI-Anbieter, das soll jemand entscheiden. Wer ihn einschalten darf, sieht den Eintrag
   schon vorher, mit dem Weg zur Einstellung.

### Unterhaltungen

6. Ein Chat ist eine Direktnachricht der Person mit dem Assistenten (`conversation.chat`,
   `conversation.title`), mit eigenem Schlüssel, so dass es viele geben kann. Damit gelten
   „allein mit dem Agenten“, Leben über SSE, Einsicht und Suche wie dort. In der Liste der
   Direktnachrichten steht er nicht.
7. Der Titel ist zuerst der Anfang der ersten Nachricht. Löschen löscht wirklich
   (Nachrichten, Läufe, Protokoll); solange ein Lauf offen ist, 409 `assistant.chat_busy`.

### Was der Chat darf

8. Bereiche mit je einer Stufe: **Aus**, **Nur lesen**, **Ändern nach Rückfrage**,
   **Ändern**. Gespeichert wird in den vorhandenen Einträgen `agent_tool`; die Stufe wird
   daraus gelesen, es gibt keine zweite Wahrheit.

   | Bereich | Lesen | Ändern |
   |---|---|---|
   | Wissen (Wiki, Dateien) | suchen, Seiten, Dateien, Versionen | vorschlagen, Seiten ändern |
   | Tickets und Aufgaben | suchen, lesen | anlegen, kommentieren, Status, zuweisen |
   | Kalender | Termine, freie Zeiten | vorschlagen, anlegen, ändern, einladen |
   | E-Mail | eigenes, für KI geöffnetes Postfach | Entwurf, senden (immer mit Freigabe) |
   | Google Drive | verknüpfte Dateien | – |
   | Kanäle | – | Nachrichten schreiben |
   | KI-Agenten | andere Agenten fragen | – |
   | Gedächtnis | – | Notizen im eigenen Bereich |

   Zu Beginn steht alles auf „Ändern nach Rückfrage“, KI-Agenten fragen ist an. Externe
   Werkzeuge (MCP-Server) gibt der Verwalter einzeln frei, wie bei jedem Agenten.
9. Ist ein Bereich aus, findet auch die gemeinsame Suche dort nichts: ein Treffer einer Art
   erscheint nur, wenn das Werkzeug erlaubt ist, das ihn liest (gilt für jeden Agenten).

### KI-Agenten fragen

10. `list_agents` und `ask_agent` gibt es nur für den Assistenten. Die Frage steht als
    Nachricht der Person in ihrer Direktnachricht mit dem Agenten, dort läuft er mit seinen
    Rechten. Der Chat wartet (belegt dabei keinen Platz der Verbindung) und bekommt die
    Antwort als nicht vertrauenswürdigen Text. Wartet der Agent selbst auf eine Freigabe
    oder dauert es länger als 15 Minuten, sagt der Chat, wo die Antwort erscheinen wird.
11. Die Frage trägt Gelesenes weiter. Darum: was der Chat gelesen hat, muss an die Verbindung
    des Agenten gehen dürfen, sonst wird nicht gefragt; unter dem persönlichen oder dem
    fremden Merkmal gibt die Person die Frage vorher frei. Was hinter der Antwort steht,
    zählt danach für den Chat mit (`carried.judge`).

### Dokumente

12. Eine Datei am Chat wird in den eigenen Bereich der Person gelegt (Seite „Ablage“) und in
    der Nachricht verlinkt (`/api/attachments/<id>`); der Chat liest sie mit
    `read_attachment`. So gelten Rechte, Virenprüfung, Umwandlung und Sperren, die Person
    findet und löscht ihre Dateien unter „Dateien“. Vor dem Senden zeigt das Eingabefeld, ob
    die Datei gelesen werden kann. Ist der eigene Bereich für KI gesperrt, sagt es das.

### KI-Sperren

13. Geprüft: Bereich, Seite, Datei und Drive-Verknüpfung lassen sich sperren; Suche,
    semantischer Index, Werkzeuge, `/mcp`, Kalender, Post und Drive filtern im selben SQL
    wie die Rechte. Lücken, die geschlossen werden:
    - Ein neuer Bereich ist immer offen für KI; gesperrt wird erst danach. Künftig wählt
      man es beim Anlegen (`SpaceCreate.ai_policy`, `allowed_locations`).
    - Eine gesperrte Seite sperrt ihre Unterseiten nicht. Künftig sperrt man auf Wunsch den
      ganzen Zweig, und eine neue Seite unter einer gesperrten ist gesperrt.
    - Zu sehen ist die Sperre eines Bereichs nur in einer grauen Zeile. Künftig steht ein
      Zeichen mit Text am Bereich und in der Liste der Bereiche.

## Fehler und Grenzen

- Ohne `ai.use` antwortet alles unter `/api/assistant` 404 `assistant.not_found`, wie ein
  Chat, den es nicht gibt.
- Ist der Assistent aus, bleiben die Chats lesbar und löschbar; eine Nachricht sagt, warum
  niemand antwortet (`agent.paused`).
- PDF und Office liest der Chat nur, wenn die Rolle `convert` läuft.

## Prüfung

Failing test zuerst; Private-Path-Test für Chat, Titel und Frage an Agenten; Migration nur
erweiternd; e2e: einschalten, fragen, Datei, Agent fragen, ausgeschalteter Bereich,
gesperrter Bereich; schmale und breite Ansicht; Dokumente in beiden Sprachen.
