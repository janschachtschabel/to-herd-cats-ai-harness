# Der KI-Chat

[English](../CHAT.md) · **Deutsch**

Der KI-Chat ist der direkte Weg zur KI: öffnen, fragen, Antwort bekommen. Niemand muss dafür
einen Agenten anlegen oder auswählen. Er liest Dokumente, kennt das Wissen in der App und
kann mit Tickets, Kalendern, E-Mail und dem Rest arbeiten, soweit die Verwaltung es erlaubt
und die fragende Person es selbst darf.

Nach der Installation ist er **ausgeschaltet**: Sobald er an ist, geht an euren KI-Anbieter,
was Menschen fragen und was der Chat dafür liest. Das soll jemand entscheiden.

## Für Personen

„KI-Chat“ steht in der Seitenleiste bei allen, denen ein KI-Modell zugeordnet ist. Jeder Chat
ist eine eigene Unterhaltung; der Titel kommt aus der ersten Nachricht. Du kannst einen Chat
umbenennen und löschen; gelöscht sind seine Nachrichten endgültig.

Was der Chat bei euch kann, steht auf seiner Startseite, mit ein paar Fragen zum Einstieg.
Gut zu wissen:

- **Er sieht nie mehr als du.** Er liest mit deinen Mitgliedschaften. Für KI gesperrte
  Bereiche, Seiten und Dateien bleiben ihm verborgen, bei dir wie bei allen.
- **Er fragt, bevor er etwas ändert**, wenn die Verwaltung nichts anderes eingestellt hat:
  Eine Karte im Chat zeigt, was er vorhat, und du gibst es frei oder lehnst ab. E-Mails
  verschicken und Leute von außen einladen wartet immer auf deine Freigabe.
- **Deine Chats gehören dir.** Niemand sonst sieht sie in einer Liste. Administratoren können
  einen nur über die Einsicht öffnen; die wird protokolliert und dir angezeigt, wie bei
  Direktnachrichten.

### Dokumente

Dateien fügst du mit der Büroklammer an, ziehst sie hinein oder fügst sie aus der
Zwischenablage ein. Sie werden in deinen eigenen Bereich hochgeladen (Seite „Ablage“), den nur
du siehst, und in der Nachricht verlinkt. Vor dem Senden steht an jeder Datei, ob die KI sie
lesen kann:

- Text-, Markdown-, CSV- und HTML-Dateien gehen überall.
- **PDF, Word, Excel und PowerPoint** brauchen den optionalen Umwandlungsdienst; ohne ihn wird
  die Datei gespeichert, der Chat kann sie aber nicht lesen. So läuft er:
  [PDF und Office](WIKI.md#pdf--und-office-dateien-die-rolle-convert).

Nimmst du eine Datei aus der Nachricht, bleibt sie in deinem Bereich. Löschen kannst du sie
dort unter „Dateien“.

### KI-Agenten fragen

Ist es erlaubt, kann der Chat eure [KI-Agenten](AGENTEN.md) fragen: „Frag Hilda, wie wir
Rücksendungen behandeln.“ Deine Frage und die Antwort des Agenten stehen dann in deiner
Direktnachricht mit ihm; der Chat wartet darauf und macht mit der Antwort weiter. Er fragt nur
Agenten, die du auch selbst ansprechen darfst. Hat er vorher etwas gelesen, das nicht alle
sehen dürfen, gibst du die Frage erst frei. Braucht der Agent erst eine Freigabe von dir
oder länger als 15 Minuten, sagt der Chat, wo die Antwort erscheinen wird.

Schreibst du weiter, während der Chat wartet, geht es mit dieser Nachricht weiter, sobald er
fertig ist.

## Für die Verwaltung

„Verwaltung → KI-Chat“ (Recht `agent.manage`). Du brauchst eine KI-Verbindung und ein Modell
für die Personen, die chatten sollen:
[Ein Sprachmodell verbinden](KI.md#ein-sprachmodell-anbinden). Jede Person chattet mit dem
Modell, das **ihr** zugeordnet ist; Verbrauch und
[Budgets](KI.md#budgets-apiaibudgets-aimanage) zählen wie immer für sie.

Einstellbar sind der Name, Hinweise, die in jedem Chat gelten (Tonfall, Abkürzungen), und je
Gebiet, was der Chat darf:

| Gebiet | Lesen | Ändern |
|---|---|---|
| Wissen und Dateien | suchen, Seiten, Dateien | Änderungen vorschlagen, Seiten ändern |
| Tickets und Aufgaben | suchen, lesen | anlegen, kommentieren, Status setzen, zuweisen |
| Kalender | Termine, freie Zeiten | vorschlagen, anlegen, ändern, einladen |
| E-Mail | eigene Postfächer, die die Person für KI geöffnet hat | Entwurf, senden (immer mit Freigabe) |
| Google Drive | verknüpfte Dateien | – |
| Nachrichten in Kanäle | – | schreiben |
| KI-Agenten fragen | – | fragen |
| Gedächtnis | – | Notizen im eigenen Bereich der Person |

Die Einstellungen bedeuten:

- **Aus**: Der Chat hat dafür kein Werkzeug, und die Suche zeigt ihm keine Treffer dieser Art.
- **Nur lesen**: Er findet und liest, ändert aber nichts.
- **Mit Rückfrage vor jeder Änderung**: Vorschläge und Entwürfe macht er gleich, jede Änderung
  wartet auf die Freigabe der Person. So steht am Anfang alles.
- **Ohne Rückfrage**: Er ändert sofort, was man ihm aufträgt, im Rahmen der Rechte der Person
  und der Regeln des Bereichs.

Darunter stehen die Skills und, zugeklappt, die einzelnen Werkzeuge für feinere Einstellungen:
[Skills](AGENTEN.md#skills) zuweisen oder Werkzeuge angebundener [MCP-Server](MCP.md)
freigeben. Setzt du ein einzelnes Werkzeug, zeigt sein Gebiet „Einzeln eingestellt“, bis du
für das Gebiet wieder eine Einstellung wählst.

Ausschalten löscht nichts: Die Chats bleiben lesbar und löschbar, Antworten kommen keine mehr.
Änderungen stehen im Protokoll („KI-Chat eingestellt“).

## Wissen vor KI schützen

Diese Sperren gelten für den KI-Chat, die Agenten, die Suche nach Bedeutung und angebundene
Programme gleichermaßen. Was Menschen sehen, ändern sie nicht.

| Was | Wo |
|---|---|
| Ein ganzer Bereich mit Seiten, Dateien, Tickets, Kalendern und Nachrichten | beim Anlegen „Für KI sperren“, später in den Einstellungen des Bereichs unter „KI-Richtlinie“ |
| Eine Seite, auf Wunsch mit allem darunter | an der Seite „Weitere Aktionen → Für KI sperren“ (Moderation) |
| Eine einzelne Datei | die Sperre am Anhang |
| Eine Verknüpfung zu Google Drive | die Sperre an der Verknüpfung; sie gilt für diese Datei in allen Bereichen |
| Dein Postfach | ist für KI zu, bis du es im Profil öffnest |

Eine neue Seite unter einer gesperrten ist von Anfang an gesperrt, ebenso eine dorthin
verschobene, importierte oder aus dem Papierkorb zurückgeholte. Ein gesperrter Bereich trägt in der Liste der Bereiche und an seinen Seiten ein
Zeichen mit Text.

Ein Bereich kann auch nur für KI offen sein, die auf eurem eigenen Rechner läuft („nur
bestimmte Standorte“): siehe [KI-Richtlinie](KI.md#ki-richtlinie-je-bereich-und-ki-sperre).

Was eine Sperre nicht kann: zurückholen, was die KI vorher gelesen hat. Frühere Antworten
bleiben in den Chats und Unterhaltungen stehen; ein Agent bekommt sie nicht mehr zu lesen,
wenn sie aus einem inzwischen gesperrten Bereich stammen.

## Wie er arbeitet

Der Chat ist ein eingebauter Agent (`agent.assistant`, einer je Organisation) auf derselben
Laufzeit wie alle [Agenten](AGENTEN.md): Rechte, Sperren, Budgets, Freigaben, das Laufprotokoll
und das Weitermachen nach einem ausgefallenen Worker sind dieselben. Drei Dinge sind anders:
Er läuft auf dem Modell der fragenden Person, er liest mit ihren Rollen (nie mit der Macht von
Administratoren über fremde Bereiche), und er ist kein Kollege: Er steht in keinem Verzeichnis,
lässt sich nicht erwähnen, bekommt weder Tickets noch Automatisierungen und ist über `/mcp`
nicht erreichbar.

Ein Chat ist eine Unterhaltung der Person mit ihm (`conversation.chat`). Routen:
`GET /api/assistant`, `GET|POST /api/assistant/chats`, `PATCH|DELETE
/api/assistant/chats/{id}` und `GET|PUT /api/admin/assistant`; Nachrichten, Live-Zustellung und
Laufansicht sind die jeder Unterhaltung. Die Gebiete sind als Einträge je Werkzeug gespeichert
(`agent_tool`) und werden daraus gelesen.

Eine Frage an einen Agenten trägt weiter, was der Chat gelesen hat. Darum wird sie nur
gestellt, wenn das an die Verbindung des Agenten gehen darf; hat der Chat etwas Eigenes der
Person gelesen (Kalender, Postfach), etwas von außen, einen Entwurf oder einen Bereich, der
nicht allen offen steht, gibt sie die Frage vorher frei.
