# Word- und Excel-Dateien durch die KI

Jan, 1. Januar 2027: Die KI soll Word- und Excel-Dateien erstellen können, und es gebe Skills,
die das unterstützen. Gelesen als: im KI-Chat und durch Agenten. PowerPoint und PDF hat er nicht
verlangt. Nach seiner Dauerregel ohne Zwischenfreigabe gebaut; was hier festgelegt ist, sind
meine Entscheidungen und lässt sich zurücknehmen.

## Ziel

- „Fass das als Word-Datei zusammen“, „mach mir daraus eine Excel-Tabelle mit Summen“: Im Chat
  kommt eine fertige Datei mit Link zum Herunterladen.
- Agenten legen Dateien dort ab, wo sie arbeiten.
- Dateien sehen ordentlich aus (echte Überschriften, Listen, Tabellen; Formate, Formeln,
  fixierte Kopfzeile), ohne dass das Modell sich um Gestaltung kümmert.
- Nichts gelangt dadurch an Personen oder Modelle, die es nicht sehen dürfen.

Nicht Ziel: vorhandene Dateien ändern, Vorlagen, Diagramme, Bilder, Makros, PowerPoint, PDF.

## Geprüfte Skills

| Quelle | Lizenz | Passt? |
| --- | --- | --- |
| anthropics/skills `docx`, `xlsx` (Commit 719bc4d) | Apache-2.0 je Ordner | Lizenz ja. Es sind Anleitungen für eine KI, die selbst Programme ausführt (Node mit `docx`, Python mit openpyxl und pandas, LibreOffice, pandoc). |
| claude-office-skills/skills | MIT (laut Koordinator) | ebenso Anleitungen zum Ausführen von Programmen |
| cristoslc/office-skills | keine Lizenzdatei gefunden | nein |

Agenten führen in dieser App keinen Code aus, und das soll so bleiben: Ein Skill allein macht
hier keine Datei. pandoc (GPL) und LibreOffice kämen außerdem ins Abbild.

## Wege

1. **Skills samt Programmen und einer Sandbox einbauen.** Kann am meisten, öffnet aber die
   Ausführung fremden Codes auf dem Server, vergrößert das Abbild stark und bringt GPL.
2. **Eigene Werkzeuge, die aus Markdown und Tabellendaten fertige Dateien machen.** Gewählt.
   Kein fremder Code läuft, jede Regel zu Rechten greift, kleine Modelle kommen damit zurecht.
3. **Umwandlung im Browser.** Agenten ohne Browser gingen leer aus.

Aus den Anleitungen übernommen sind Handwerksregeln, kein Text: echte Formatvorlagen und
Nummerierungen, feste Spaltenbreiten in Summe der Tabellenbreite, A4, Formeln statt fester
Summen, keine Formelfehler, Zahlenformate je Spalte.

## Bausteine

- `modules/office` (rein, ohne Datenbank und Netz): `document.py` (Markdown → .docx, eigener
  Schreiber auf `zipfile`), `spreadsheet.py` (.xlsx), `formulas.py` (liest und berechnet
  Formeln). Neue Abhängigkeiten: `markdown-it-py` (MIT, mit `mdurl` MIT) und `XlsxWriter`
  (BSD-2-Clause). Nicht `python-docx`: braucht `lxml`, dessen Paket LGPL-Teile enthält.
- Formeln stehen auf einer Erlaubnisliste (Rechnen, Vergleichen, SUM, IF …). Alles andere wird
  mit Grund abgelehnt, also auch WEBSERVICE, HYPERLINK, DDE und Verweise auf andere Dateien.
  Das Ergebnis steht mit in der Datei, damit Vorschau und Suche es kennen. Ein Formelfehler
  oder Zirkelbezug ist eine Ablehnung mit Zelle und Grund.
- Werkzeuge `create_document` und `create_spreadsheet`: Stufe 2, Wirkung `write`. Erzeugt und
  abgelegt wird vor der Transaktion (`ToolSpec.ahead`, Grabstein zuerst wie bei jedem Upload),
  die Zeile entsteht in der Transaktion des Schritts.

## Wohin und wer darf

- Ohne Angabe: im Gespräch allein mit der Person auf die Seite „Ablage“ ihres eigenen Bereichs,
  sonst auf die „Ablage“ des Bereichs, in dem der Agent antwortet. Mit `space_id` dorthin, mit
  `page_id` an eine Seite.
- Gebraucht wird, was ein Upload braucht. An eine bestimmte Seite nur, wo Agenten direkt
  schreiben dürfen; die „Ablage“ steht ihnen auch sonst offen, denn kein Seitentext ändert sich.
- Gelesenes darf nur dorthin, wo es alle lesen dürfen (`leaks_into`). Ausnahme: der eigene
  Bereich der Person, wenn sie allein mit der KI spricht und niemand sonst dort liest. Was sie
  im Chat lesen darf, darf auch in ihre Datei, Entwürfe eingeschlossen.
- Dürfte ein Modell das Gelesene nicht bekommen, das im Zielbereich lesen darf, entsteht die
  Datei mit KI-Sperre.
- Der KI-Chat legt in den eigenen Bereich ohne Rückfrage ab, in jeden anderen nur nach Freigabe.
  Persönliche Marke, Außenmarke und Prüfliste des Agenten gelten wie überall.
- Nach dem Update: Wer Seiten nicht oder nur mit Freigabe schreiben durfte, darf auch hier nicht
  mehr (Migration). Agenten, die ein Wiki pflegen, bekommen die Werkzeuge nicht.
- Nicht über `/mcp`.

## Grenzen

100.000 Zeichen je Dokument; 20 Blätter, 50 Spalten, 5.000 Zeilen und 50.000 Zellen je Mappe,
deren Texte zusammen höchstens 2.000.000 Zeichen (Durchsicht vom 1. Januar 2027: aus wenigen
Formeln wurden sonst Hunderte MB); Listen und Zitate höchstens 20 Ebenen tief.
Bilder in Markdown werden zu ihrem Text; nichts wird aus dem Netz geladen.
