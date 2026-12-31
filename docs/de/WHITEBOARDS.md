# Whiteboards

[English](../WHITEBOARDS.md) · **Deutsch**

Auf einem Whiteboard sammelt ein Team gemeinsam Ideen: Notizzettel auf einer Fläche ohne Rand,
wenn ihr mögt in Rahmen geordnet und mit Pfeilen verbunden. Wer es offen hat, sieht die
Änderungen der anderen nach ein, zwei Sekunden. Agenten und der KI-Chat können ein
Whiteboard lesen und Notizen vorschlagen.

![Ein Whiteboard mit Ideen für den Kick-off: zwei Rahmen mit Notizen, verbunden durch einen Pfeil](../images/tour/de/56-whiteboard.webp)

Nach der Installation sind Whiteboards **eingeschaltet**.

## Für Personen

Jeder Bereich hat einen Reiter „Whiteboards“ mit seinen Tafeln. Wer im Bereich schreiben darf
(Autoren und höher), legt mit „Neues Whiteboard“ eines an; wer den Bereich lesen darf, darf es
ansehen.

### Notizen, Text, Rahmen und Verbindungen

- **Eine Notiz**: Doppelklick auf eine leere Stelle und schreiben. Oder unten auf „Notiz“.
- **Text** ist Geschriebenes ohne Zettel, für eine Überschrift oder eine Bemerkung.
- **Ein Rahmen** ist eine Fläche mit Namen. Was in ihm liegt, bewegt sich mit ihm,
  auch kleinere Rahmen.
- **Eine Verbindung** ist ein Pfeil: auf eine Notiz zeigen und von einem der Punkte an ihrem
  Rand zu einer anderen ziehen. „Verbinden“ macht dasselbe mit zwei Listen. Ein Doppelklick
  auf den Pfeil beschriftet ihn.

Ein Klick wählt etwas aus. Die Leiste darüber bietet dann Farbe, Verbinden, nach vorne oder
hinten legen und Löschen. Ein Klick mit Strg (Cmd am Mac) nimmt Weiteres dazu, Ziehen mit der
Umschalttaste wählt alles in einer Fläche aus. Gelöschtes kommt mit
„Rückgängig“ in der Notiz unten am Rand zurück. Die Fläche verschiebt ihr, indem ihr an einer
leeren Stelle zieht; größer und kleiner wird sie mit dem Mausrad oder den Knöpfen links.

### Mit der Tastatur

| Taste | Was sie tut |
|---|---|
| Tabulator | zum nächsten Element, von oben links nach unten rechts |
| Pfeile, mit Umschalt weiter | verschieben |
| Strg und Pfeile | größer oder kleiner machen |
| Eingabe oder F2 | schreiben; Escape beendet das Schreiben |
| Leertaste | aus- oder abwählen |
| Alt+F10 | zur Leiste mit allem Weiteren |
| Entf | löschen |

### Mehrere zugleich

Verschieben, Farbe und Größe kommen sich nie in die Quere: Es gilt, was zuletzt geschah. Ändern
zwei **denselben Text** zur selben Zeit, sieht die spätere Person beide Fassungen und wählt oder
behält beide. Bricht die Verbindung ab, arbeitet weiter und lasst die Seite offen: Eure
Änderungen werden gespeichert, sobald sie wieder da ist. Löscht jemand das Whiteboard, während
du schreibst, wird dir dein Text zum Kopieren gezeigt.

### Gut zu wissen

- Ein Whiteboard fasst bis zu 1.000 Notizen, Texte und Rahmen und 2.000 Verbindungen, ein
  Bereich bis zu 100 Whiteboards, eine Notiz bis zu 2.000 Zeichen.
- Autoren löschen die Whiteboards, die sie selbst angelegt haben, Moderatoren jedes im
  Bereich. „Rückgängig“ gleich danach bringt es zurück; nach 30 Tagen ist es endgültig weg.
- Auf dem Telefon könnt ihr lesen, euch umsehen, Notizen anlegen und schreiben.
- Die Suche findet Text auf Whiteboards noch nicht, und es gibt keinen Export, keine Bilder
  und kein Zeichnen von Hand.

## Agenten

Eure [Agenten](AGENTEN.md) und der [KI-Chat](CHAT.md) lesen Whiteboards wie Menschen mit
denselben Rechten: „Was steht auf dem Whiteboard zum Kick-off? Fass es zusammen.“ Sie lesen es
geordnet, Rahmen für Rahmen, mit den Verbindungen.

Nach Ideen gefragt, **schlagen** sie Notizen **vor**. Ein Vorschlag hat einen gestrichelten Rand
und den Namen dessen, der ihn gemacht hat. „Übernehmen“ macht daraus eine gewöhnliche Notiz,
„Ablehnen“ nimmt ihn weg. Liegen Vorschläge außerhalb der Ansicht, sagt eine Zeile oben auf
dem Whiteboard, wie viele es sind, und bringt dich hin. Was Menschen geschrieben haben, ändert
oder löscht die KI nie.

**Ein Whiteboard vor KI schützen:** Moderatoren setzen im Menü des Whiteboards unter „Titel und
KI-Sperre“ den Haken „Für KI sperren“. Dann sehen es weder Agenten noch der Chat noch
[verbundene Programme](MCP.md). In einem Bereich, der für KI gesperrt ist, ist jedes Whiteboard
gesperrt ([Wissen vor KI schützen](CHAT.md#wissen-vor-ki-schützen)).

Die Werkzeuge heißen `list_boards`, `read_board` und `suggest_board_notes`; was jede
Autonomiestufe darf, steht unter
[Stufen und Werkzeugfreigaben](AGENTEN.md#stufen-und-werkzeugfreigaben).

## Für die Verwaltung

„Verwaltung → Whiteboards“ hat einen Schalter. Ausgeschaltet kann niemand ein Whiteboard öffnen,
auch Agenten nicht; gelöscht wird nichts, und nach dem Einschalten ist alles wieder da.
Die Änderung steht im Audit-Log.

Im KI-Chat legt der Bereich „Whiteboards“ fest, was der Chat darf: nichts, nur lesen oder
auch Notizen vorschlagen. Vorschläge erscheinen sofort, denn übernehmen können sie nur Menschen
([KI-Chat](CHAT.md#für-die-verwaltung)).

Zu installieren oder einzurichten ist nichts: Die Whiteboards liegen in der Datenbank, jede
[Sicherung](SICHERUNG.md) enthält sie, und kein Dienst außerhalb wird gefragt.
