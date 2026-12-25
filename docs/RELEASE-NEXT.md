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
- **Die Suche nach Bedeutung per Knopf:** Verwaltung → KI → Semantischer Index hat den
  Knopf „Modell installieren“, wo ein Container alles tut (`docker-compose.yml` in der
  Wurzel, `deploy/compose/compose.yml`). Die Seite sagt vorher, was von huggingface.co
  geladen wird (rund 330 MB) und ob Platte und Speicher reichen, zeigt den Fortschritt,
  lässt abbrechen und entfernen. Keine Einstellung, kein Volume, kein Neustart; der Index
  baut sich danach von selbst auf ([`KI.md`](de/KI.md#der-semantische-index)).
- **Weniger Speicher:** Das Modell läuft mit seinen 8-Bit-Gewichten. In der Spitze sind es
  rund 1,0 statt 2,9 GB, die Datei hat 311 statt 1.226 MB, und der Index baut sich etwa
  dreimal so schnell auf. Dafür findet die Suche nach Bedeutung geringfügig weniger (die
  Antwort unter den ersten zehn: 89,8 statt 91,6 %).

## Behoben

<<<<<<< HEAD
- **Semantischer Index, zu wenig Speicher:** Das Speicherlimit eines Containers zählt jetzt
  auch auf älteren Servern (cgroup v1, etwa RHEL 8 oder Ubuntu 20.04). Wird die App beim
  Laden des installierten Modells trotzdem beendet, lädt sie es beim nächsten Start nicht
  wieder von selbst, sondern läuft ohne es weiter; die Seite sagt es und bietet „Modell noch
  einmal laden“ und „Modell entfernen“ an ([`KI.md`](de/KI.md#der-semantische-index)).
- Die Seite „Semantischer Index“ zeigt vor der Installation immer, wie viel Speicherplatz
  und Arbeitsspeicher nötig und wie viel frei ist, sagt, während das Modell geladen wird,
  dass es noch lädt, und erfährt ohne Neuladen, wenn das nicht gelingt. Sie duzt jetzt wie
  der Rest der App.
- **„Mein Bereich“ sagt jetzt genau, wer hineinsehen kann:** Andere im Team sehen ihn
  nicht; die Verwaltung kann finden und öffnen, was dort liegt, und das Öffnen wird
  protokolliert. Bisher klang es, als stehe es auch nicht in der Suche der Verwaltung.
- **Viele Dateien auf einmal ablegen:** Mehr als 30 in einer Minute wurden abgelehnt; jetzt
  wartet die App und macht von selbst weiter, zeigt „31 von 40 Dateien“ und lässt sich
  anhalten. Was abgelegt und was abgelehnt wurde, steht auch dann noch im Reiter
  „Dateien“, wenn man inzwischen woanders war. Dasselbe Warten gilt für Anhänge und für
  Dateien, die man in den visuellen Editor zieht.
- Gibt es im Bereich schon eine Seite „Ablage“ (oder „Files“) ganz oben, kommen lose
  Dateien dorthin; es entsteht keine zweite.
- Lässt sich der Seitenbaum nicht laden, sagt der Bereich nicht mehr „Hier ist noch nichts“.
- Ein langer Titel eines Epics oder Sprints macht Board und Vorrat nicht mehr breiter als
  das Fenster, und auf dem Handy stehen Name und Position einer Person wieder lesbar unter
  oder neben dem Bild.
- Nach dem Schließen eines Dialogs steht der Tastaturfokus wieder dort, wo er vorher war,
  nicht mehr am Seitenanfang.
- **Text aus einer Unterbrechung geht nicht mehr still verloren.** Hat jemand die Seite
  geändert, während die eigene Verbindung weg war, bietet der visuelle Editor den nicht
  gespeicherten Text jetzt immer zum Kopieren an und fragt beim Verlassen, solange er nicht
  kopiert ist ([`WIKI.md`](de/WIKI.md#zwei-editoren)).
- **Werkzeugleiste, Status und „Fertig“ bleiben sichtbar**, auch in langen Seiten und auf
  dem Handy.
- Das Inhaltsverzeichnis einer Wiki-Seite zeigt Überschriften so, wie sie auf der Seite
  stehen, Formeln gesetzt; seine Links führen auch bei gleichnamigen Überschriften an die
  richtige Stelle.
- Tabellen im Wiki trennen Wörter nicht mehr mitten im Wort; breite Tabellen lassen sich
  seitlich schieben.
- Der Markdown-Editor passt auf ein Handy.
- Eine Wiki-Seite wird vollständig gedruckt, ohne Seitenleiste, Seitenbaum und Knöpfe.
  Tickets, Drive-Links und Anhänge der Seite werden nicht mitgedruckt.
=======
- **Formeln halten keine Seite mehr auf.** Eine Formel mit eigenen Definitionen oder sehr
  tiefer Verschachtelung konnte den Tab einfrieren oder abstürzen lassen; sie steht jetzt
  als Quelltext da, ebenso alles, was auf einer Seite mit sehr vielen Formeln zu viel wird.
  Eine Formel malt auch nicht mehr über andere Teile der Seite
  ([`WIKI.md`](de/WIKI.md#zwei-editoren)).
- **Aus einer Seite kopiert, bleibt es dasselbe:** In den visuellen Editor eingefügt,
  werden Formeln wieder Formeln (bisher Zeichensalat), Links und Bilder der eigenen
  Installation behalten ihre kurze Adresse, und um Bilder im Text bleiben die Leerzeichen.
- Zweimal schnell Enter im Formeldialog fügt die Formel nur noch einmal ein.
>>>>>>> fix2

## Einstellungen

Keine neuen. Im Chart genügen mit `embedding.existingClaim` jetzt 2 GiB für den Worker
und 2 GiB für die API (je mindestens 1,5 GiB).

## Hinweise zum Update

- Der Stack in der Wurzel braucht nichts: Nach dem Update steht der Knopf in der Verwaltung.
- Wer die Suche nach Bedeutung schon mit `HERD_MODEL_DIR` nutzt, holt das Modell nach dem
  Update einmal neu: `docker compose --profile embedding run --rm fetch-embedding-model`
  (im Chart tut es `embedding.fetch` von selbst; einen selbst gefüllten Claim füllen Sie
  neu). Bis dahin und bis der neue Index steht, sucht die App nach Wörtern; der Alarm
  `HerdIndexLagging` erinnert daran. Die alten Vektoren werden nie mit neuen gemischt.
- Wer mit `HERD_MODEL_DIR` von dieser Fassung auf 1.2.0 zurückgeht, holt das Modell mit dem
  Abbild von 1.2.0 noch einmal und drückt dort einmal „Neu indexieren“: 1.2.0 ersetzt den
  neueren Index nicht von selbst und sucht bis dahin ohne Hinweis nur nach Wörtern.

## Bekannte Grenzen

Wie in [`RELEASE-1.2.0.md`](RELEASE-1.2.0.md#bekannte-grenzen).
