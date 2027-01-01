# To Herd Cats: nächste Freigabe (noch nicht veröffentlicht)

Diese Notiz sammelt, Aufgabe für Aufgabe, was nach [`RELEASE-1.5.0.md`](RELEASE-1.5.0.md)
(Alembic-Revision `d4b8f2a6c1e3`, `backend/alembic/RELEASED`) dazukommt, bis zum nächsten
Tag; dann wird daraus die Notiz der nächsten Freigabe.

Jede Revision nach `d4b8f2a6c1e3` ist nur erweiternd (`scripts/check_migrations.py`); ein
Zurückbau braucht `contract_of` einer freigegebenen Revision
([`BETRIEB.md`](de/BETRIEB.md#freigaben-und-updates)).

## Whiteboards: abstimmen, Bilder, abspielen

([Entwurf](superpowers/specs/2027-01-01-whiteboard-ausbau-design.md), Anleitung
[Whiteboards](de/WHITEBOARDS.md); Revision `a3e7c1f9b5d2`; keine neue Einstellung, keine neue
Abhängigkeit.)

- „Whiteboards“ steht jetzt links in der Seitenleiste unter „Arbeit“ und zeigt die
  Whiteboards aller eigenen Bereiche, das zuletzt geänderte zuerst.
- Die Ecken und Seiten zum Größerziehen sind größer und lassen sich auch knapp daneben greifen.
- Abstimmen mit Daumen hoch, Daumen runter, Stern, Herz und vier Smileys, auch für Personen,
  die nur lesen dürfen. Eine Rangliste zeigt das Ergebnis; Autoren setzen die Stimmen für eine
  neue Runde zurück. Zu sehen ist die Zahl, nicht wer abgestimmt hat.
- Aufkleber: zwanzig große Zeichen und Smileys.
- Bilder aus einer Datei, durch Ziehen oder aus der Zwischenablage, höchstens 100 je
  Whiteboard. Der Browser verkleinert sie vor dem Senden; Angaben zu Ort und Kamera werden
  entfernt.
- „Rahmen abspielen“ zeigt die Rahmen nacheinander auf dem ganzen Bildschirm, mit Tasten,
  Knöpfen und Abstimmen.
- KI liest Stimmen, Aufkleber und die Beschreibung eines Bildes, nie das Bild selbst, und stimmt
  nie ab.
- Beim Aktualisieren mit mehreren API-Knoten: Ein Prozess der Version 1.5.0 kann ein Whiteboard
  mit Aufkleber oder Bild nicht lesen. Das gibt sich, sobald alle Knoten neu sind.
- Noch nicht dabei: eigene Reihenfolge der Rahmen, gemeinsames Abspielen auf allen Bildschirmen,
  verdeckte Abstimmung, durchsichtige und bewegte Bilder.
