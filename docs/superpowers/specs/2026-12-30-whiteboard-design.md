# Whiteboards: Entwurf

Jan, 25.12.2026: eine Oberfläche wie Miro in der App. Teams sammeln Notizen und Ideen auf
Tafeln und verbinden sie, wenn sie wollen; zumindest der Inhalt muss für KI-Agenten und den
KI-Chat lesbar sein. Jan, 31.12.2026: standardmäßig aktiv.

## Ziele

- Jeder Bereich hat den Reiter „Whiteboards“ mit beliebig vielen Tafeln (höchstens 100).
- Auf einer Tafel: Haftnotizen, freier Text, Rahmen, Verbindungen (mit Beschriftung).
- Mehrere arbeiten gleichzeitig; Änderungen anderer erscheinen ohne Neuladen.
- Agenten und KI-Chat lesen Tafeln und fügen Notizen als Vorschlag hinzu. KI-Regel des
  Bereichs und Sperre der Tafel gelten.
- An ab Werk, auch nach einem Update; die Verwaltung kann es abschalten.

Nicht in dieser Fassung: Mauszeiger anderer, Abstimmungen, Freihandzeichnen, Formen, Bilder,
Vorlagen, Suche über Tafeln, Export. Kein Ziel: ein Ersatz für ein Zeichenprogramm.

## Wege

| Weg | Dafür | Dagegen |
|---|---|---|
| tldraw oder Excalidraw einbetten | viel fertig | tldraw ist nicht frei lizenziert; Excalidraw hält eine Zeichnung als ein Dokument, für KI und Rechte schlecht lesbar |
| Tafel als Yjs-Dokument über Hocuspocus | Zusammenarbeit fertig | Inhalt binär; Lesen, Sperren und Verlauf bräuchten eine zweite Fassung |
| **Zeilen in PostgreSQL, React Flow als Leinwand** | jede Notiz mit Version, Urheber und Rechten; für KI direkt lesbar; vorhandene Live-Leitung | gleichzeitiges Schreiben in derselben Notiz ist ein Konflikt, kein Verschmelzen |

Gewählt: der dritte. React Flow (`@xyflow/react` 13, MIT) ist nur die Leinwand (Schwenken,
Zoomen, Ziehen, Verbinden); Knöpfe, Dialoge und Felder bleiben unsere.

## Daten

`board`: Bereich, Titel (1–200), `no_ai`, `version` (Titel und Sperre), `revision` (steigt mit
jeder Änderung am Inhalt), Urheber, `deleted_at`.

`board_item`, Schlüssel (Tafel, id); die id vergibt der Browser. `kind` `note`, `text`, `frame`
oder `connection`; `text` ≤ 2.000 Zeichen (Rahmen und Verbindung ≤ 200); `color` eine von sechs;
`x`, `y`, `w`, `h`, `z` ganze Zahlen; eine Verbindung hat `source_id` und `target_id` auf
derselben Tafel und keine Lage; Urheber, `run_id`, `suggested`, `version`, `revision`,
`deleted_at`. Höchstens 1.000 Elemente und 2.000 Verbindungen je Tafel. Was in einem Rahmen
liegt, ergibt sich aus der Lage (Mittelpunkt im Rahmen); gespeichert wird es nicht.

Gelöschtes bleibt 30 Tage als Zeile und lässt sich sofort rückgängig machen; eine gelöschte
Tafel ebenso.

## Schnittstelle

- `GET|POST /api/spaces/{id}/boards`, `GET|PATCH|DELETE /api/boards/{id}`,
  `POST /api/boards/{id}/restore`.
- `GET /api/boards/{id}/items?since=&live=&limit=`: ohne `since` alles Bestehende, mit
  `since` alles, was danach kam, Gelöschtes eingeschlossen. Ordnung (revision, id). Die
  Revision steigt unter der Sperre der Tafelzeile, darum fehlt nach einer gesehenen Revision nie
  eine frühere.
- `POST /api/boards/{id}/changes`: anlegen, ändern (mit `version`), löschen (mit `version`),
  zurückholen; zusammen ≤ 200, ganz oder gar nicht. 409 `board.item_conflict` nennt die ids;
  409 `board.item_exists`; 409 `board.full`; 422 `board.connection_invalid`. Mit einer Notiz gehen
  ihre Verbindungen; ein Zurückholen bringt sie mit, wenn sie zusammen gingen.
- `GET|PUT /api/admin/board-settings`: der Schalter, `version`.

Rechte: `board.read` (Leser), `board.edit` (Autoren: Tafeln und Inhalt), `board.moderate`
(Moderatoren: KI-Sperre aufheben und setzen, Tafel löschen, die andere angelegt haben).
`board.manage` (Verwaltung: Schalter). Unsichtbares antwortet 404 `board.not_found` wie eine
unbekannte id; aus heißt für alle dasselbe. `/auth/me` nennt `board.use`, solange der Schalter an
ist.

Live: Outbox `board.changed` und SSE `board.changed` mit `space_id` und `board_id`, nur für
Mitglieder; der Browser holt dann, was seit seiner Revision kam.

## Gleichzeitiges Arbeiten

Verschieben, Größe und Farbe: hat jemand das Element inzwischen geändert, wendet der Browser die
eigene Änderung auf die neue Fassung an. Text: beide Fassungen werden gezeigt, die Person
entscheidet; nichts Getipptes geht verloren. Während man eine Notiz bearbeitet oder zieht,
überschreibt keine Nachricht von außen sie.

## KI

- `list_boards` (Bereich oder alle lesbaren) und `read_board`, Stufe 1, auch über `/mcp`.
  Gelesen wird geordnet: je Rahmen seine Notizen von oben links nach unten rechts, dann der Rest,
  dann die Verbindungen als „A → B (Beschriftung)“. Vorschläge heißen dort auch so.
- `suggest_board_notes`, Stufe 2, schreibend: 1–20 Notizen, wahlweise in einem Rahmen oder mit
  einer Verbindung zu einem Element. Sie erscheinen als Vorschlag mit dem Namen des Agenten; wer
  schreiben darf, übernimmt oder verwirft. Bestehendes ändert die KI nie.
- Es gelten die Regeln der anderen Werkzeuge: Leserechte, KI-Regel des Bereichs, `no_ai`, die
  Leseliste des Laufs (`Reads.boards`; wird eine gelesene Tafel gesperrt oder gelöscht, endet
  der Lauf wie bei einer Seite), die Regel über das Publikum, Freigabe nach E-Mail oder eigenen
  Daten.
- KI-Chat: Bereich „Whiteboards“, ab Werk „fragen“.

## Oberfläche

Liste der Tafeln als Karten. Die Tafel füllt die Breite; oben Titel und Menü, links unten Zoom,
in der Mitte unten die Werkzeuge (Notiz, Text, Rahmen, Verbinden). Doppelklick auf leere Fläche
legt eine Notiz an; ein Griff zieht eine Verbindung. Alles geht mit der Tastatur: Tab von Element
zu Element, Pfeile verschieben, Enter bearbeitet, Entf löscht, „Verbinden mit …“ als Dialog.
Löschen lässt sich rückgängig machen. Text ist reiner Text. Leser sehen alles und ändern nichts;
auf dem Telefon lässt sich lesen, schwenken und zoomen und über die Werkzeuge anlegen.
Übersetzt in Deutsch und Englisch.
