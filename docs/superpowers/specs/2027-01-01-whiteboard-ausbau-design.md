# Whiteboards ausbauen: Entwurf

Jan, 1. Januar 2027: Whiteboards sollen links im Menü stehen; die Ecken zum Größerziehen sind
zu klein; mehrere Rahmen sollen sich wie eine Präsentation abspielen lassen; Symbole (Daumen
hoch, Daumen runter, Sterne) für Abstimmungen; ein paar Smileys; Bilder auf dem Whiteboard.
Grundlage: `2026-12-30-whiteboard-design.md`. Entscheidungen hier sind Claudes und
rücknehmbar.

## A. „Whiteboards“ links im Menü

- `/whiteboards`, Eintrag unter „Arbeit“, nur mit `board.use`. Karten aller Whiteboards der
  Bereiche, in denen man Mitglied ist (`access.member_space_ids`, nie Verwalterrecht),
  zuletzt Geändertes zuerst; jede nennt ihren Bereich.
- „Neues Whiteboard“ fragt nach dem Bereich (nur solche, in denen man schreiben darf).
  Whiteboards bleiben Teil ihres Bereichs, Rechte unverändert.
- `GET /api/boards`, geblättert über (`updated_at`, `id`). `board.changed` frischt die Liste auf.

Verworfen: Whiteboards ohne Bereich. Dann bräuchten sie eigene Rechte.

## B. Ecken

Sichtbare Ecken 14 px, unsichtbare Trefferfläche rund 36 px, Seitenlinien rund 14 px;
die Ecken auf dem Schirm gleich groß bei jeder Vergrößerung, die Linien wachsen mit. Ist
etwas auf dem Schirm kleiner als 44 px, hat es keine Ecken, damit es sich noch verschieben
lässt. Bilder und Aufkleber behalten ihr
Seitenverhältnis, mit der Maus und der Tastatur.

## C. Abstimmen

Ansätze: (1) Symbole als lose Elemente, (2) Stimmen am Element, (3) eigene Abstimmung mit
Punktebudget und Ende. Gewählt: (2) zum Zählen, dazu (1) als Aufkleber (D). (3) wäre mehr, als
gebraucht wird.

- Tabelle `board_vote` (Element, Person, Symbol). Symbole `up`, `down`, `star`, `heart`,
  `smile`, `party`, `think`, `surprised`. Daumen hoch und runter schließen sich je Person aus,
  alles andere darf nebeneinander stehen. Nicht an Verbindungen.
- Abstimmen darf, wer das Whiteboard lesen darf; nur Personen, nie Agenten.
- Eine Stimme hebt die `revision` von Whiteboard und Element (damit alle sie sehen), nicht die
  `version` des Elements: wer gerade schreibt, bekommt keinen Konflikt.
- Gezeigt werden Zahlen und die eigene Stimme. Wer gestimmt hat, sagt die App nicht.
- „Ergebnis“ ordnet die Elemente nach einem Symbol; „Stimmen zurücksetzen“ (wer schreiben
  darf, mit Nachfrage) macht Platz für die nächste Runde.
- KI liest die Zahlen mit (`read_board`), stimmt aber nie ab.

Routen: `PUT|DELETE /api/boards/{id}/items/{item}/votes/{symbol}`, `DELETE /api/boards/{id}/votes`.

## D. Aufkleber

Elementart `sticker`: ein Zeichen aus einer festen Liste von 20. Die Liste steht einmal in der
Oberfläche als JSON, ein Backend-Test hält die des Servers dagegen.

## E. Bilder

Ansätze: (1) als Anhang einer Wiki-Seite, (2) im Dateispeicher, (3) in der Datenbank wie das
Profilbild. Gewählt: (3). Löschen, Rückgängig, Sicherung und Wiederherstellung stimmen dann
ohne eigenen Code, und verwaiste Dateien gibt es nicht. Preis: die Datenbank wächst, darum
enge Grenzen.

- Elementart `image`, Bytes in `board_image` (Schlüssel: Element). Nur JPEG, ≤ 1 MiB, ≤ 2.000 px
  je Seite, ≤ 100 je Whiteboard. Der Browser verkleinert auf 1.600 px und zeichnet neu; der
  Server wirft Metadaten weg und prüft auf Viren.
- `POST /api/boards/{id}/images` legt Element und Bild zusammen an; `/changes` legt keine
  Bilder an. `GET …/images/{item}` mit `nosniff`, CSP `sandbox`, privatem Zwischenspeicher.
- Einfügen über Knopf, Zwischenablage und Ziehen. Die Beschreibung ist Bildunterschrift und
  Alternativtext. KI sieht nur die Beschreibung, nie das Bild.

## F. Abspielen

- Knopf bei der Ansicht, sobald es einen Rahmen gibt. Vollbild, wo der Browser es kann, sonst
  das ganze Fenster. Gezeigt wird der Rahmen mit dem, was in ihm liegt.
- Reihenfolge: zeilenweise von links oben. Sind mehrere Rahmen ausgewählt, nur diese; ist
  einer ausgewählt, beginnt es dort.
- Zurück, „2 von 5“ mit Namen, Weiter, Beenden; Pfeile, Leertaste, Bild auf/ab, Pos1, Ende,
  Escape. Nichts ist dabei zu bearbeiten, abstimmen geht. Auch für Leser.

## Nicht dabei

Eigene Nummer je Rahmen, anderen beim Vorführen folgen, Punktebudget und verdeckte Stimmen,
PNG mit Durchsicht, bewegte Bilder.

## Verträglichkeit

Eine Migration, die nur erweitert (`board_vote`, `board_image`, Prüfung der Arten). Ein
Prozess der 1.5.0 kennt die neuen Arten nicht und kann ein Whiteboard mit ihnen während der
Umstellung nicht lesen; danach ist es wieder da.

## Reihenfolge

1. Server: Migration, Übersicht, Stimmen, Aufkleber, Bilder, Text für KI.
2. Oberfläche: Übersicht und Menü, Ecken, Aufkleber, Stimmen, Bilder, Abspielen.
3. Browsertests, Anleitungen, Demo, Bilder; Prüfung; Korrekturen; Pull Request.

## Nachtrag vom 2. Januar 2027 (Jans Rückmeldung zu 1.7.0)

- Ecken: Auch was auf dem Schirm kleiner als 44 px ist, behält sie; sie stehen dann ganz
  außerhalb, damit innen Platz zum Verschieben bleibt. Ein klein gezogener Zettel ließ sich
  sonst nicht mehr vergrößern.
- Pfeile: Die beiden Enden eines ausgewählten Pfeils sind Griffe und lassen sich auf ein
  anderes Element ziehen, auch wenn ein Ende am Rand des umgebenden Rahmens liegt. Ohne Maus:
  „Enden ändern …“.
- Eigene Nummer je Rahmen: `board_item.slide` (0: nach der Lage; Migration `a8d4f2c6b9e1`).
  Rahmen mit Nummer kommen zuerst, die übrigen danach Reihe für Reihe. Wer einen Platz wählt,
  gibt allen Rahmen ihre Nummer; zurücksetzen macht alle wieder 0.
