# To Herd Cats: nächste Freigabe (noch nicht veröffentlicht)

Diese Notiz sammelt, Aufgabe für Aufgabe, was nach [`RELEASE-1.2.0.md`](RELEASE-1.2.0.md)
(Alembic-Revision `a4c6e8b0d2f7`, `backend/alembic/RELEASED`) dazukommt, bis zum nächsten
Tag; dann wird daraus die Notiz der nächsten Freigabe.

Jede Revision nach `a4c6e8b0d2f7` ist nur erweiternd (`scripts/check_migrations.py`); ein
Zurückbau braucht `contract_of` einer freigegebenen Revision
([`BETRIEB.md`](de/BETRIEB.md#freigaben-und-updates)).

## Was neu ist

- **Die Oberfläche nutzt breite Bildschirme.** Der Inhalt war bisher auf 1024 Pixel
  begrenzt; jetzt nimmt jede Ansicht die Breite des Fensters (bis 2560 Pixel). „Mein
  Board“, das Board eines Bereichs und die Ansicht nach Person verteilen ihre Spalten auf
  den Platz und passen bei Full HD, auch mit 125 % Skalierung, ganz ins Fenster. Karten
  stehen in so vielen Spalten, wie Platz haben, Profil und Einstellungen in Abschnitten
  nebeneinander, der Kalender nutzt auch die Höhe. Fließtext im Wiki und in Nachrichten
  behält eine lesbare Zeilenlänge. Auf Handys bleibt alles wie bisher.
- **Das Wiki ohne Markdown.** „Bearbeiten“ und neue Seiten öffnen jetzt den visuellen
  Editor, in dem mehrere gleichzeitig schreiben; bisher lag er hinter „Gemeinsam
  bearbeiten“. Seine Werkzeugleiste fügt Tabellen (mit Zeilen und Spalten), Links (auch
  auf Seiten des Wikis), Bilder und Dateien ein und hat Rückgängig und Wiederholen;
  Bilder lassen sich einfügen, Dateien hineinziehen. Der Markdown-Editor bleibt unter
  „Weitere Aktionen“ → „Als Markdown bearbeiten“, und der visuelle Editor bietet ihn an,
  wo er eine Seite nicht öffnen kann oder nicht erreichbar ist
  ([`WIKI.md`](de/WIKI.md#zwei-editoren)).
- **Formeln im Wiki.** Der visuelle Editor fügt mathematische Formeln ein, im Text oder in
  einer eigenen Zeile, mit Bausteinen und Vorschau; die Seite, die Markdown-Vorschau und
  der Editor zeigen sie gesetzt. Gespeichert werden sie wie bei GitHub und GitLab
  (`` $`x^2`$ `` und ```` ```math ````), Dollarbeträge bleiben Text. Mit KaTeX (MIT), das
  der Browser erst lädt, wenn eine Formel zu sehen ist
  ([`WIKI.md`](de/WIKI.md#zwei-editoren)).
- Die App zeigt überall ihren vollen Namen „To Herd Cats“ statt des Arbeitsnamens „Herd“:
  Anmeldung, Einrichtung, Seitenleiste und Fenstertitel, dazu die Dokumente. Technische
  Namen (`HERD_…`, Datenbank, Volumes, Abbild, Chart, Dienst-ID) bleiben, wie sie sind.

## Einstellungen

Keine neuen.

## Hinweise zum Update

Keine.

## Bekannte Grenzen

Wie in [`RELEASE-1.2.0.md`](RELEASE-1.2.0.md#bekannte-grenzen).
