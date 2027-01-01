# To Herd Cats 1.6.0

**Vorbereitet bis vor den Tag.** Den Tag `v1.6.0` setzt nur Jan (die Schritte stehen am
Ende, [„Übergabe an Jan“](#übergabe-an-jan)). Versionen und Chart stehen darauf;
`backend/alembic/RELEASED` nennt `b7d2f4a8c6e1`.

Die Notiz beschreibt, was nach [`RELEASE-1.5.0.md`](RELEASE-1.5.0.md) (Tag `v1.5.0`)
dazugekommen ist.

**Das Wichtigste:**

- Der KI-Chat und Agenten erstellen Word- und Excel-Dateien.
- Auf Whiteboards lässt sich abstimmen; es gibt Aufkleber und Bilder, und Rahmen lassen sich
  nacheinander auf dem ganzen Bildschirm zeigen.
- „Whiteboards“ steht in der Seitenleiste und zeigt die aller eigenen Bereiche.
- **Vor dem Update sichern:** Zurück auf 1.5.0 geht es nur mit dieser Sicherung.

**Nach dem Update an, ohne dass jemand es einschaltet:** beides. Wo der KI-Chat oder ein Agent
keine Seiten schreiben durfte, erstellt er auch keine Dateien.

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

## Word- und Excel-Dateien durch die KI

([Entwurf](superpowers/specs/2027-01-01-word-und-excel-dateien-design.md), Anleitung
[KI-Chat](de/CHAT.md#word--und-excel-dateien) und
[KI-Agenten](de/AGENTEN.md#word--und-excel-dateien); Revision `b7d2f4a8c6e1`, nur Daten; keine
neue Einstellung; neue Pakete `markdown-it-py`, `mdurl` (MIT) und `XlsxWriter` (BSD-2-Clause).)

- Der KI-Chat erstellt Word- und Excel-Dateien auf Zuruf und verlinkt sie in der Antwort.
  Agenten können es ab Stufe 2 auch.
- Word-Dateien haben echte Überschriften, Listen und Tabellen; Excel-Dateien rechnen mit
  Formeln und haben Zahlenformate, Summenzeile und fixierte Kopfzeile.
- Im Chat liegt die Datei im eigenen Bereich der Person; an jedem anderen Ort fragt er vorher.
- Ist nach dem Update sofort da. Wer dem Chat oder einem Agenten das Schreiben von Seiten
  verboten hatte, hat damit auch diese Werkzeuge verboten. Agenten, die ein Wiki pflegen,
  bekommen sie nicht.
- Es laufen keine Programme auf dem Server. Die Word- und Excel-Skills von Anthropic
  (Apache-2.0) setzen genau das voraus und sind deshalb nicht eingebaut.
- Noch nicht dabei: vorhandene Dateien ändern, eigene Vorlagen, Diagramme, PowerPoint, PDF.

## Einstellungen

Keine neuen, auch nicht in der `docker-compose.yml`.

## Aktualisieren von 1.5.0

**Zuerst sichern**, solange 1.5.0 noch läuft: im Ordner des Projekts
`docker compose exec backup python -m app.ops backup run`. Dann bereitstellen:

- **Docker-Server-Stack:** Mit leerem `HERD_IMAGE_TAG` holt die nächste Bereitstellung
  1.6.0; wer `1.5` oder `1.5.0` eingetragen hat, ändert den Wert. An Datei, Variablen und
  Volumes ändert sich nichts.
- **Compose-Referenz:** `git checkout v1.6.0`, dann im Ordner `deploy/compose`
  `docker compose up -d --build --wait`.
- **Helm:** `helm upgrade` mit dem Chart 1.6.0.

Die App migriert beim Start selbst (zwei Revisionen, nur erweiternd, wenige Sekunden).

**Laufen mehrere App-Prozesse**, solange noch einer mit 1.5.0 dabei ist: noch keine Aufkleber
und Bilder auf Whiteboards legen, denn 1.5.0 kann ein solches Whiteboard nicht öffnen.

**Zurück auf 1.5.0** geht es nur mit der Sicherung von vor dem Update, eingespielt von
1.5.0 in eine leere Datenbank. Die Schritte:
[`BETRIEB.md`](de/BETRIEB.md#zurück-auf-die-vorige-version). Was seit dem Update entstand,
ist dann nicht dabei.

Geprobt am 01.01.2027 mit Demo-Daten, aus den Quellen beider Fassungen gestartet (nicht mit
den veröffentlichten Abbildern): das Update, je ein Prozess beider Fassungen an derselben
Datenbank und eine Sicherung von 1.5.0, eingespielt von 1.6.0. Der Weg zurück wurde diesmal
nicht geprobt.

## Prüfung vor der Freigabe

Beide Neuerungen wurden je zweimal geprüft und korrigiert.
Die Excel-Formeln rechnet die App für die Vorschau selbst; die Ergebnisse wurden mit LibreOffice
verglichen.

## Bekannte Grenzen

Wie in [`RELEASE-1.5.0.md`](RELEASE-1.5.0.md#bekannte-grenzen), außer dass die KI jetzt Word-
und Excel-Dateien erstellt; ASVS 5.0: 198 erfüllt, 51
nicht anwendbar, 4 Lücken als dokumentierte Abweichungen
([`SICHERHEIT.md`](de/SICHERHEIT.md)). Dazu:

- Die Dateien wurden mit LibreOffice geöffnet, nicht mit Microsoft Word und Excel, und mit einem
  nachgebauten Modell erstellt, nicht mit einem echten.
- Was jeder Neuerung noch fehlt, steht oben am Ende ihres Abschnitts.

## Übergabe an Jan

Getaggt und veröffentlicht wird nur von Jan. Die Schritte:

1. Der Tag nennt den Commit von `main`, der diese Versionen trägt, wenn die CI dort in allen
   Jobs grün ist.
2. Den Tag `v1.6.0` setzen und unter GitHub → Releases veröffentlichen. `release.yml`
   veröffentlicht `ghcr.io/<owner>/to-herd-cats-ai:1.6.0`, `:1.6` und `:latest`, das Chart
   und das Abbild `to-herd-cats-ai-convert`; es bricht ab, bevor etwas erscheint, wenn
   Versionen, Chart oder `RELEASED` nicht zusammenpassen.
3. Die Abnahmen gegen echtes Google und echte Postfächer (J6, J1) stehen weiter aus
   ([`RELEASE-1.1.0.md`](RELEASE-1.1.0.md#gegen-stubs-belegt-gegen-google-offen)).
