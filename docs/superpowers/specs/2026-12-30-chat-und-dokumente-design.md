# KI-Chat von Anfang an, PDF und Office ohne Zusatzdienst: Entwurf

Jan, 30.12.2026: „er sollte standardmäßig aktiv sein aber abschaltbar […] es sollte
möglich sein auch dokumente im chat zu verarbeiten.“ und „ok integriere dies“.

## Ziel

1. Der KI-Chat ist nach der Installation an. Die Verwaltung kann ihn abschalten und
   wieder einschalten; eine einmal getroffene Wahl bleibt bei jedem Update.
2. PDF, Word, Excel und PowerPoint werden überall gelesen, auch im einfachen
   Docker-Aufbau: im Chat, in der Suche, von Agenten und über `/mcp`.
3. Die Rolle `convert` (Docling, Tesseract) bleibt der gründliche Weg für Scans und
   Tabellen in PDFs. Wo sie eingeschaltet ist, liest sie diese Dateien, nicht der Worker.

Nicht Ziel: Texterkennung im Worker, alte Office-Formate (`.doc`, `.xls`, `.ppt`),
Übernahme einer PDF aus Drive direkt als Seite.

## Wege, die geprüft wurden

| Weg | Vorteil | Nachteil |
|---|---|---|
| **Eigener Leser im Worker (gewählt)**: PDF mit `pypdf` (BSD-3), Office mit der Standardbibliothek | eine kleine Abhängigkeit, kein weiterer Container, volle Kontrolle über Grenzen | Tabellen in PDFs werden Zeilen, keine Tabelle; keine Scans |
| Rolle `convert` in den einfachen Aufbau | bestes Ergebnis | 2 GB Image, 5 GiB Speicher |
| MarkItDown oder python-docx/openpyxl/python-pptx | wenig eigener Code | viele Abhängigkeiten mit `lxml`; laden ganze Dokumente in den Speicher |

## Aufbau

- `modules/conversion`: `documents.DOCUMENTS` (Typ → Leser), `pdf_text`, `docx_text`,
  `xlsx_text`, `pptx_text`; `office_package` (ZIP, Grenzen), `office_xml` (ein Leser über
  Expat, Ereignis für Ereignis, nie das ganze Dokument), `number_formats`,
  `document_text` (sammelt bis 200.000 Zeichen, hört bei 70 % der Rechenzeit auf).
- Alles läuft in dem Kindprozess, der schon Text und HTML umwandelt
  (`conversion/bounded.py`): leere Umgebung, begrenzte Rechenzeit, für Dokumente 256 MiB
  Adressraum. Höchstens 25 MiB je Datei, 200 MiB entpackt und 5.000 Einträge je
  Office-Datei; DTD und externe Entitäten werden abgelehnt.
- Neue Fehlercodes: `conversion.protected` (Kennwort). Ein Scan endet als
  `conversion.empty`, die Oberfläche nennt den möglichen Grund.
- `HERD_CONVERT_DOCLING` wählt nur noch die Spur (`lanes.lane_of`). Beim Umschalten ziehen
  wartende Dateien mit (`follow_the_switch`); beim Einschalten auch die, die der Worker nicht
  oder nur unvollständig lesen konnte. Die Zustände `switched_off` und
  `attachment.conversion_off` entfallen.
- Vorhandene PDF- und Office-Anhänge ohne Zeile nimmt der vorhandene Nachholgang auf.
- Kein neuer Schalter, keine Migration, keine neue Umgebungsvariable.

## Was beim Lesen gilt

- Word: Überschriften nach Gliederungsebene, Listen mit ihren Nummern, Tabellen; gelöschter Text aus der
  Änderungsverfolgung nicht. Excel: jedes sichtbare Blatt unter seinem Namen als Tabelle,
  Werte wie gespeichert, Datumswerte lesbar. PowerPoint: jede sichtbare Folie unter ihrem
  Titel, dazu Tabellen, Wörter aus SmartArt und Notizen. PDF: Text Seite für Seite und
  ausgefüllte Formularfelder.
- Was nicht ganz hineinpasst oder nicht gelesen wird (gescannte Seite, Diagramm, nicht
  berechnete Formel), ist als gekürzt markiert, nie stillschweigend.

## Gemessen (30.12.2026)

24 bösartige Formen, je 190 MiB entpackt oder 25 MiB PDF, im Kindprozess: jede endet als
Text oder Ablehnung, höchstens 14 s Rechenzeit und 230 MiB. Gewöhnliche große Dateien: PDF
mit 2.000 Seiten 0,5 s und 44 MiB, Word mit 25 MiB 0,1 s und 19 MiB, Excel mit 1,2 Mio.
Zellen 0,3 s und 25 MiB (jeweils bis 200.000 Zeichen voll sind).
