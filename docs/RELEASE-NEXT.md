# To Herd Cats: nächste Freigabe (noch nicht veröffentlicht)

Diese Notiz sammelt, Aufgabe für Aufgabe, was nach [`RELEASE-1.7.0.md`](RELEASE-1.7.0.md)
(Alembic-Revision `f6c1b8d3e9a2`, `backend/alembic/RELEASED`) dazukommt, bis zum nächsten
Tag; dann wird daraus die Notiz der nächsten Freigabe.

Jede Revision nach `f6c1b8d3e9a2` ist nur erweiternd (`scripts/check_migrations.py`); ein
Zurückbau braucht `contract_of` einer freigegebenen Revision
([`BETRIEB.md`](de/BETRIEB.md#freigaben-und-updates)).

## Whiteboards

- Ein sehr klein gezogener Zettel lässt sich wieder größer ziehen: Die Ecken verschwinden nicht
  mehr, sie stehen dann außerhalb.
- Ein Pfeil lässt sich umhängen: anklicken und eines seiner Enden auf ein anderes Element
  ziehen, oder „Enden ändern …“ in der Leiste.
- Rahmen tragen eine kleine Zahl, die sagt, wann sie beim Abspielen kommen. Ohne weiteres Zutun
  geht es wie bisher nach der Lage; in der Leiste lässt sich der Platz wählen und wieder
  zurücksetzen. Migration `a8d4f2c6b9e1` (`board_item.slide`, nur erweiternd).

## Kalender

- Der Kalender eines Bereichs steht unter seinen Reitern wie Wiki, Dateien und Tickets
  (`/spaces/<id>/calendar`). Alte Adressen `/calendar?space=<id>` führen dorthin.
