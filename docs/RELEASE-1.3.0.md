# to-herd-cats-ai 1.3.0

**Vorbereitet bis vor den Tag.** Den Tag `v1.3.0` setzt nur Jan (die Schritte stehen am
Ende, [„Übergabe an Jan“](#übergabe-an-jan)). Versionen und Chart stehen darauf;
`backend/alembic/RELEASED` bleibt `a4c6e8b0d2f7`, weil keine Migration dazukommt.

Die Notiz beschreibt, was nach [`RELEASE-1.2.0.md`](RELEASE-1.2.0.md) (Tag `v1.2.0`)
dazugekommen ist.

**Das Wichtigste:**

- Wiki-Seiten schreibt man ohne Markdown, gemeinsam und mit Tabellen, Bildern, Dateien und
  Formeln.
- Die Oberfläche nutzt breite Bildschirme.
- Das Modell für die Suche nach Bedeutung installiert man mit einem Knopf in der
  Verwaltung; es braucht rund ein Drittel des bisherigen Speichers.
- Text, der während einer Unterbrechung geschrieben wurde, geht nicht mehr still verloren.
- Agenten antworten wieder mit den Standardmodellen von OpenAI, etwa `gpt-6-luna`.
- Eine Prüfung aller Änderungen seit 1.2.0 mit ihren Korrekturen.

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
  (`` $`x^2`$ `` und ```` ```math ````), Dollarbeträge bleiben Text; aus einer
  Seite in den Editor kopiert, bleiben Formeln Formeln. Eine Formel, die den Browser zu
  lange aufhielte, steht als Quelltext da. Mit KaTeX (MIT), das der Browser erst lädt,
  wenn eine Formel zu sehen ist
  ([`WIKI.md`](de/WIKI.md#zwei-editoren)).
- Die App zeigt überall ihren vollen Namen „To Herd Cats“ statt des Arbeitsnamens „Herd“:
  Anmeldung, Einrichtung, Seitenleiste und Fenstertitel, dazu die Dokumente. Technische
  Namen (`HERD_…`, Datenbank, Volumes, Abbild, Chart, Dienst-ID) bleiben, wie sie sind.
- **Die Suche nach Bedeutung per Knopf:** Verwaltung → KI → Semantischer Index hat den
  Knopf „Modell installieren“, wo ein Container alles tut (`docker-compose.yml` in der
  Wurzel, `deploy/compose/compose.yml`). Die Seite sagt vorher, was von huggingface.co
  geladen wird (rund 330 MB) und ob Platte und Speicher reichen, zeigt den Fortschritt,
  lässt abbrechen und entfernen. Keine Einstellung, kein Volume, kein Neustart; der Index
  baut sich danach von selbst auf. Reicht der Speicher nicht, sagt es die Seite, und die
  Suche geht weiter nach Wörtern; das Speicherlimit des Containers zählt mit, auch auf
  älteren Servern (etwa RHEL 8 oder Ubuntu 20.04). Wird die App beim Laden des Modells doch
  einmal beendet, startet sie ohne es wieder, und die Seite bietet an, es noch einmal zu
  laden oder zu entfernen ([`KI.md`](de/KI.md#der-semantische-index)).
- **Weniger Speicher:** Das Modell läuft mit seinen 8-Bit-Gewichten. In der Spitze sind es
  rund 1,0 statt 2,9 GB, die Datei hat 311 statt 1.226 MB, und der Index baut sich etwa
  dreimal so schnell auf. Dafür findet die Suche nach Bedeutung geringfügig weniger (die
  Antwort unter den ersten zehn: 89,8 statt 91,6 %).

## Behoben

- **Agenten auf der Standardverbindung zu OpenAI antworten wieder.** Mit `gpt-6-luna`,
  ebenso mit `gpt-6-sol`, `gpt-5.6` und `gpt-5.5`, brach jede Antwort eines Agenten mit
  Werkzeugen mit „Ein Fehler ist aufgetreten“ ab, weil diese Modelle Werkzeuge nur mit dem
  Denkaufwand „none“ annehmen. Die App setzt ihn jetzt selbst; bestehende Verbindungen
  müssen nicht geändert werden, ein selbst gewählter Denkaufwand bleibt
  ([`KI.md`](de/KI.md)).
- **Hält ein Agent an, nennt sein Hinweis den Grund** (Schlüssel, Guthaben, Modell,
  Denkaufwand …), und „Testen“ an einer KI-Verbindung prüft auch, ob das Modell Werkzeuge
  aufruft, wie Agenten es brauchen.
- **„Mein Bereich“ sagt jetzt genau, wer hineinsehen kann:** Andere im Team sehen ihn
  nicht; die Verwaltung kann finden und öffnen, was dort liegt, und das Öffnen wird
  protokolliert. Bisher klang es, als stehe es auch nicht in der Suche der Verwaltung.
- **Viele Dateien auf einmal ablegen:** Mehr als 30 in einer Minute wurden abgelehnt; jetzt
  wartet die App und macht von selbst weiter, zeigt „31 von 40 Dateien“ und lässt sich
  anhalten. Was abgelegt und was abgelehnt wurde, steht auch dann noch im Reiter
  „Dateien“, wenn man inzwischen woanders war. Auch der Anhang einer Seite wartet so.
- Gibt es im Bereich schon eine Seite „Ablage“ (oder „Files“) ganz oben, kommen lose
  Dateien dorthin; es entsteht keine zweite.
- Lässt sich der Seitenbaum nicht laden, sagt der Bereich nicht mehr „Hier ist noch nichts“.
- Ein langer Titel eines Epics oder Sprints macht Board und Vorrat nicht mehr breiter als
  das Fenster, und auf dem Handy stehen Name und Position einer Person wieder lesbar unter
  oder neben dem Bild.
- Nach dem Schließen eines Dialogs steht der Tastaturfokus wieder dort, wo er vorher war,
  nicht mehr am Seitenanfang.
- **Text aus einer Unterbrechung geht nicht mehr still verloren.** Hat jemand die Seite
  geändert, verschoben oder ersetzt, während die eigene Verbindung weg war, bietet der
  visuelle Editor den nicht gespeicherten Text jetzt immer zum Kopieren an und fragt beim
  Verlassen, solange er nicht kopiert ist ([`WIKI.md`](de/WIKI.md#zwei-editoren)).
- **Werkzeugleiste, Status und „Fertig“ bleiben sichtbar**, auch in langen Seiten und auf
  dem Handy.
- Das Inhaltsverzeichnis einer Wiki-Seite zeigt Überschriften so, wie sie auf der Seite
  stehen; seine Links führen auch bei gleichnamigen Überschriften an die
  richtige Stelle.
- Tabellen im Wiki trennen Wörter nicht mehr mitten im Wort; breite Tabellen lassen sich
  seitlich schieben.
- Der Markdown-Editor passt auf ein Handy.
- Eine Wiki-Seite wird vollständig gedruckt, ohne Seitenleiste, Seitenbaum und Knöpfe.
  Tickets, Drive-Links und Anhänge der Seite werden nicht mitgedruckt.
- **Aus einer Wiki-Seite kopiert, bleibt es dasselbe:** In den visuellen Editor eingefügt,
  behalten Links und Bilder der eigenen Installation ihre kurze Adresse, und um Bilder im
  Text bleiben die Leerzeichen.
- Beim Verbinden eines CalDAV-Kontos steht der Tastaturfokus sofort im Benutzernamen; ein
  gleich danach eingesetztes Passwort konnte sonst sichtbar in diesem Feld landen.

## Einstellungen

Keine neuen. Im Chart genügen mit `embedding.existingClaim` jetzt 2 GiB für den Worker
und 2 GiB für die API (je mindestens 1,5 GiB).

## Aktualisieren von 1.2.0

Vorher sichern ([`BETRIEB.md`](de/BETRIEB.md#freigaben-und-updates)). Dann bereitstellen:

- **Docker-Server-Stack:** Mit leerem `HERD_IMAGE_TAG` holt die nächste Bereitstellung
  1.3.0; wer `1.2` oder `1.2.0` eingetragen hat, ändert den Wert. An Datei, Variablen und
  Volumes ändert sich nichts. Der Knopf „Modell installieren“ steht danach in der Verwaltung.
- **Compose-Referenz:** `git checkout v1.3.0`, dann im Ordner `deploy/compose`
  `docker compose up -d --build --wait`.
- **Helm:** `helm upgrade` mit dem Chart 1.3.0.

- Wer die Suche nach Bedeutung schon mit `HERD_MODEL_DIR` nutzt, holt das Modell nach dem
  Update einmal neu: `docker compose --profile embedding run --rm fetch-embedding-model`
  (im Chart tut es `embedding.fetch` von selbst; einen selbst gefüllten Claim füllt man
  neu). Bis dahin und bis der neue Index steht, sucht die App nach Wörtern; der Alarm
  `HerdIndexLagging` erinnert daran. Die alten Vektoren werden nie mit neuen gemischt.
- Wer mit `HERD_MODEL_DIR` von dieser Fassung auf 1.2.0 zurückgeht, holt das Modell mit dem
  Abbild von 1.2.0 noch einmal und drückt dort einmal „Neu indexieren“: 1.2.0 ersetzt den
  neueren Index nicht von selbst und sucht bis dahin ohne Hinweis nur nach Wörtern.

Es gibt keine neue Migration; zurück auf 1.2.0 geht es darum ohne Einspielen einer
Sicherung. Geprobt am 25.12.2026 mit den Demo-Daten, aus den Quellen beider Fassungen
gestartet (nicht mit den veröffentlichten Abbildern): Daten, Dateien und die laufende
Anmeldung blieben, auch auf dem Weg zurück. Ein offener Tab von 1.2.0 arbeitet weiter; die
neue Oberfläche zeigt er nach dem Neuladen.

## Bekannte Grenzen

Wie in [`RELEASE-1.2.0.md`](RELEASE-1.2.0.md#bekannte-grenzen), außer dass es das
Suchmodell jetzt auch im Docker-Server-Stack gibt; ASVS 5.0: 198 erfüllt, 51 nicht
anwendbar, 4 Lücken als dokumentierte Abweichungen ([`SICHERHEIT.md`](de/SICHERHEIT.md)).
Dazu:

- Mit den 8-Bit-Gewichten gehen der Suche nach Bedeutung 4,8 % der Antworten verloren, und
  19,1 % der Texte einer anderen Frage kommen durch ([`STECKBRIEF.md`](STECKBRIEF.md)).
- Formeln gibt es im Wiki, nicht in Nachrichten und Tickets.
- Der visuelle Editor ist in Chromium geprüft, nicht in Safari und Firefox.
- Die Korrektur für die Modelle von OpenAI ist mit deren Dokumentation und einem Nachbau
  belegt, der genauso ablehnt, nicht mit einem Aufruf beim echten OpenAI.

## Übergabe an Jan

Getaggt und veröffentlicht wird nur von Jan. Die Schritte:

1. Der Tag nennt den letzten Commit des Zweigs `claude/release-1.3.0-tag`, wenn die CI dort
   in allen Jobs grün ist, nicht `main`: Dort liegen schon Änderungen für die Fassung
   danach.
2. Unter GitHub → Releases → „Draft a new release“ den Tag `v1.3.0` auf diesem Commit
   anlegen und veröffentlichen. `release.yml` veröffentlicht
   `ghcr.io/<owner>/to-herd-cats-ai:1.3.0`, `:1.3` und `:latest`, das Chart und das Abbild
   `to-herd-cats-ai-convert`; es bricht ab, bevor etwas erscheint, wenn Versionen, Chart
   oder `RELEASED` nicht zusammenpassen.
3. Die Abnahmen gegen echtes Google und echte Postfächer (J6, J1) stehen weiter aus
   ([`RELEASE-1.1.0.md`](RELEASE-1.1.0.md#gegen-stubs-belegt-gegen-google-offen)).
