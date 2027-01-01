# Der KI-Chat

[English](../CHAT.md) · **Deutsch**

Der KI-Chat ist der direkte Weg zur KI: öffnen, fragen, Antwort bekommen. Niemand muss dafür
einen Agenten anlegen oder auswählen. Er liest Dokumente, kennt das Wissen in der App und
kann mit Tickets, Kalendern, E-Mail und dem Rest arbeiten, soweit die Verwaltung es erlaubt
und die fragende Person es selbst darf.

Er ist **von Anfang an eingeschaltet**, für alle, denen ein KI-Modell zugeordnet ist. Was
Menschen fragen und was der Chat dafür liest, geht an den KI-Anbieter, den die Verwaltung
angebunden hat; vorher gibt es kein Modell und keine Antwort. Die Verwaltung kann den Chat
jederzeit [abschalten](#für-die-verwaltung).

![Der KI-Chat: eine Antwort, die ihre Seite nennt, und eine auf Wunsch erstellte Excel-Datei](../images/tour/de/62-ai-chat.webp)

## Für Personen

„KI-Chat“ steht in der Seitenleiste bei allen, denen ein KI-Modell zugeordnet ist. Er öffnet
sich mit einer Startseite und einem Eingabefeld: Frage schreiben, wenn du magst Dateien
anfügen, senden. Mit dieser ersten Nachricht entsteht der Chat, und aus ihr kommt sein Titel.
„Neuer Chat“ führt wieder auf diese Seite. Du kannst einen Chat umbenennen und löschen;
gelöscht sind seine Nachrichten endgültig.

Was der Chat für dich kann, steht auf der Startseite, mit ein paar Fragen zum Einstieg. Dort
steht nur, was es für dich gerade gibt: E-Mail zum Beispiel erst, wenn du ein eigenes Postfach
für KI geöffnet hast, Google Drive nur, wo Dateien verknüpft sind. Ein Klick schreibt eine der
Fragen in das Feld, dort kannst du sie vor dem Senden ergänzen. Gut zu wissen:

- **Er sieht nie mehr als du.** Er liest mit deinen Mitgliedschaften. Für KI gesperrte
  Bereiche, Seiten und Dateien bleiben ihm verborgen, bei dir wie bei allen.
- **Er fragt, bevor er etwas ändert**, wenn die Verwaltung nichts anderes eingestellt hat:
  Eine Karte im Chat zeigt, was er vorhat, und du gibst es frei oder lehnst ab. E-Mails
  verschicken und Leute von außen einladen wartet immer auf deine Freigabe.
- **Deine Chats gehören dir.** Niemand sonst sieht sie in einer Liste. Administratoren können
  einen nur über die Einsicht öffnen; die wird protokolliert und dir angezeigt, wie bei
  Direktnachrichten.
- **Nicht jedes Modell kann nachschlagen.** Kann deines keine Werkzeuge nutzen, sagt das die
  Startseite: Der Chat antwortet dann nur aus dem, was das Modell selbst weiß und was du
  schreibst.
- **Ist der Chat ausgeschaltet**, bleibt der Eintrag in der Seitenleiste, solange du Chats hast:
  Lesen und löschen kannst du sie weiterhin. Dasselbe gilt, wenn dir kein KI-Modell mehr
  zugeordnet ist; weiterschreiben kannst du dann nicht.

### Dokumente

Dateien fügst du mit der Büroklammer an, ziehst sie hinein oder fügst sie aus der
Zwischenablage ein. Sie werden in deinen eigenen Bereich hochgeladen (Seite „Ablage“), den nur
du siehst, und in der Nachricht verlinkt. Vor dem Senden steht an jeder Datei, ob die KI, mit
der du chattest, sie lesen kann:

- Text-, Markdown-, CSV- und HTML-Dateien gehen überall.
- **PDF, Word, Excel und PowerPoint** (`.pdf`, `.docx`, `.xlsx`, `.pptx`, bis 25 MiB) gehen
  ebenfalls überall: Der Chat liest ihren Text und ihre Tabellen. Bilder und Diagramme sieht er
  nicht, und eine Tabelle in einem PDF kommt als Textzeilen an.
- **Scans**, also PDFs, die nur aus Bildern der Seiten bestehen, brauchen den optionalen
  Umwandlungsdienst mit Texterkennung:
  [PDF und Office](WIKI.md#pdf--und-office-dateien-die-rolle-convert). Eine Datei mit Kennwort
  kann er nicht lesen; speichere sie vorher ohne.

Nimmst du eine Datei aus der Nachricht, bleibt sie in deinem Bereich. Löschen kannst du sie
dort unter „Dateien“. [Pflegt ein Agent ein Wiki](WIKI-PFLEGE.md) in deinem Bereich,
nimmt er diese Dateien nicht auf; lege eine Datei dafür auf die Seite „Quellen“.

### Word- und Excel-Dateien

Sag, was du brauchst, und du bekommst eine Datei: „Fass das als Word-Datei zusammen“, „Mach mir
aus diesen Kosten eine Excel-Tabelle mit Summe“. In der Antwort steht der Link zum Öffnen.

- **Word-Dateien** haben echte Überschriften, Listen und Tabellen. Du kannst damit
  weiterarbeiten und ihnen dein eigenes Aussehen geben.
- **Excel-Dateien** rechnen mit Formeln, nicht mit festen Zahlen: Änderst du einen Wert, ändert
  sich die Summe mit. Beträge, Prozente und Daten sind als solche formatiert.
- Die Datei liegt in deinem eigenen Bereich auf der Seite „Ablage“, die nur du siehst. Nennst du
  einen anderen Bereich oder eine Seite, fragt der Chat, bevor er sie dort ablegt.
- Soll etwas anders sein, sag es: Der Chat macht eine neue Datei. Vorhandene Dateien ändert er
  nicht, und Diagramme, Bilder, PDF- oder PowerPoint-Dateien erstellt er nicht.

Prüf Zahlen und Aussagen, bevor du eine Datei weitergibst, wie bei jeder Antwort einer KI.

### KI-Agenten fragen

Ist es erlaubt, kann der Chat eure [KI-Agenten](AGENTEN.md) fragen: „Frag Hilda, wie wir
Rücksendungen behandeln.“ Deine Frage und die Antwort des Agenten stehen dann in deiner
Direktnachricht mit ihm; der Chat wartet darauf und macht mit der Antwort weiter. Er fragt nur
Agenten, die du auch selbst ansprechen darfst. Hat er vorher etwas gelesen, das nicht alle
sehen dürfen, gibst du die Frage erst frei. Das gilt auch, wenn der Agent
[selbstständig arbeitet](AGENTEN.md#agenten-die-selbstständig-arbeiten): Er ändert womöglich
etwas, ohne dich noch einmal zu fragen, und die Karte sagt es dir. Braucht der Agent erst eine Freigabe von dir
oder länger als 15 Minuten, sagt der Chat, wo die Antwort erscheinen wird. Solange er wartet,
steht im Chat und an seinem Lauf, auf welchen Agenten.

Schreibst du weiter, während der Chat wartet, geht es mit dieser Nachricht weiter, sobald er
fertig ist.

## Für die Verwaltung

![Verwaltung: der KI-Chat mit seinem Schalter und dem, was er je Gebiet darf](../images/tour/de/65-ai-chat-settings.webp)

Der Chat ist an, ohne dass ihn jemand einrichtet; unter „Verwaltung → KI-Chat“ (Recht
`agent.manage`) stellst du ein, was er darf, und schaltest ihn aus oder wieder ein. Deine Wahl
bleibt bei jedem Update. Ein Gebiet, das mit einem Update neu dazukommt, steht wie die anderen am
Anfang; hattest du ein Gebiet ausgeschaltet, ist auch das neue zuerst aus. Du brauchst eine KI-Verbindung und ein Modell
für die Personen, die chatten sollen:
[Ein Sprachmodell verbinden](KI.md#ein-sprachmodell-anbinden). Jede Person chattet mit dem
Modell, das **ihr** zugeordnet ist; Verbrauch und
[Budgets](KI.md#budgets-apiaibudgets-aimanage) zählen wie immer für sie.

Was du unten erlaubst, braucht ein Modell, das Werkzeuge nutzen kann; ob es das kann, steht an
der [KI-Verbindung](KI.md#ein-sprachmodell-anbinden). Mit jedem anderen Modell führt der Chat nur
Gespräche, und seine Startseite sagt das.

Einstellbar sind der Name, Hinweise, die in jedem Chat gelten (Tonfall, Abkürzungen), und je
Gebiet, was der Chat darf:

| Gebiet | Lesen | Ändern |
|---|---|---|
| Wissen und Dateien | suchen, Seiten, Dateien | Änderungen vorschlagen, Seiten ändern, Word- und Excel-Dateien erstellen |
| Tickets und Aufgaben | suchen, lesen | anlegen, kommentieren, Status setzen, zuweisen |
| Kalender | Termine, freie Zeiten | vorschlagen, anlegen, ändern, einladen |
| E-Mail | eigene Postfächer, die die Person für KI geöffnet hat | Entwurf, senden (immer mit Freigabe) |
| Google Drive | verknüpfte Dateien | – |
| Kanäle | Kanäle, die die Person liest | Nachrichten schreiben |
| Whiteboards | was darauf steht | Notizen vorschlagen, die Menschen übernehmen |
| Agenten fragen | – | fragen |
| Gedächtnis | – | Notizen im eigenen Bereich der Person |

Die Einstellungen bedeuten:

- **Aus**: Der Chat hat dafür kein Werkzeug, und die Suche zeigt ihm keine Treffer dieser Art.
- **Nur lesen**: Er findet und liest, ändert aber nichts.
- **Mit Rückfrage vor jeder Änderung**: Vorschläge und Entwürfe macht er gleich, jede Änderung
  wartet auf die Freigabe der Person. Eine Word- oder Excel-Datei für ihren eigenen Bereich
  entsteht gleich, eine für einen anderen wartet. So steht am Anfang alles.
- **Ohne Rückfrage**: Er ändert sofort, was man ihm aufträgt, im Rahmen der Rechte der Person
  und der Regeln des Bereichs.

Darunter stehen die Skills und, zugeklappt, die einzelnen Werkzeuge für feinere Einstellungen:
[Skills](AGENTEN.md#skills) zuweisen oder Werkzeuge angebundener [MCP-Server](MCP.md)
freigeben. Setzt du ein einzelnes Werkzeug, zeigt sein Gebiet „Einzeln eingestellt“, bis du
für das Gebiet wieder eine Einstellung wählst.

Ausschalten löscht nichts: Die Chats bleiben lesbar und löschbar, Antworten kommen keine mehr.
Dasselbe gilt für eine Person, der kein KI-Modell (mehr) zugeordnet ist: Sie liest und löscht
ihre Chats, schreibt aber nicht weiter, und der Chat sagt, warum. Änderungen stehen im Protokoll („KI-Chat eingestellt“).

Wer von 1.3.0 aktualisiert und mehrere App-Prozesse nebeneinander betreibt, lässt den Chat
erst nutzen, wenn alle die neue Version haben: Ein Prozess mit 1.3.0 zeigt die KI-Chats unter den
Direktnachrichten.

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
lässt sich nicht erwähnen, bekommt weder Tickets noch automatische Aufgaben und ist über `/mcp`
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

Was der Chat gelesen hatte, wird mit der Frage gespeichert (`question_reads`: nur Kennungen,
gelöscht mit der Nachricht) und bei jedem Schritt des gefragten Agenten geprüft, ebenso in
jedem späteren Lauf, der die Frage aus dem Verlauf dieser Direktnachricht bekommt. Deshalb gilt
auch dann noch, wenn der Chat gelöscht ist:

- Steht ein Bereich, den der Chat gelesen hatte, dem Modell des gefragten Agenten nicht offen,
  wurde er seitdem gesperrt oder ist eine Seite oder Datei daraus für KI gesperrt oder im
  Papierkorb, bekommt der Agent die Frage nicht. Daran ändert auch eine Freigabe nichts: Sie
  entscheidet, wer den Text lesen darf, nie, was ein Modell bekommen darf.
- Ohne Freigabe schreibt der Agent daraus nichts dorthin, wo andere mitlesen, die nicht sehen
  dürfen, was der Chat gelesen hatte.
- Eine Antwort, die auf einer solchen Frage beruht, wird nicht über `/mcp` ausgegeben; sie steht
  in der App.
