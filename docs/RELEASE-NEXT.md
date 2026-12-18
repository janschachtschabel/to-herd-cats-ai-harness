# to-herd-cats-ai: nächste Freigabe (noch nicht veröffentlicht)

Diese Notiz sammelt, Aufgabe für Aufgabe, was nach [`RELEASE-1.1.0.md`](RELEASE-1.1.0.md)
(Alembic-Revision `f9d5b3a7c1e4`, `backend/alembic/RELEASED`) dazukommt, bis zum
nächsten Tag; dann wird daraus die Notiz der nächsten Freigabe. Was bis 1.1.0 hier
stand, ist in `RELEASE-1.1.0.md` aufgegangen (die Einzelheiten je Aufgabe stehen in der
Geschichte des Repositorys).

Jede Revision nach `f9d5b3a7c1e4` ist nur erweiternd (`scripts/check_migrations.py`);
ein Zurückbau braucht `contract_of` einer freigegebenen Revision
([`BETRIEB.md`](BETRIEB.md#freigaben-und-updates)).

## Was neu ist

- **Ein Register der Umwandler** (M5 Rest Task 1): Text, Markdown, CSV und HTML werden
  an einer Stelle zu Markdown (`backend/app/modules/conversion/`), für Drive und bald
  für Anhänge; eine Umwandlung kann in einem Kindprozess unter einer CPU- und
  Speichergrenze laufen. Sichtbar: Eine CSV-Datei aus Drive lässt sich jetzt als Seite
  übernehmen (als Tabelle, wie ein Google Sheet; getrennt durch Komma, Semikolon oder
  Tabulator, wie die erste Zeile es zeigt, so dass auch eine CSV-Datei aus einer
  deutschen Tabellenkalkulation mit Dezimalkommas richtig ankommt; eine gekürzte Zelle
  meldet die Seite als gekürzt) und von Agenten mit `read_drive_file` lesen
  ([`DRIVE.md`](DRIVE.md)).

## Einstellungen

Keine neuen.

## Hinweise zum Update

Keine.

## Bekannte Grenzen

Wie in [`RELEASE-1.1.0.md`](RELEASE-1.1.0.md#bekannte-grenzen).
