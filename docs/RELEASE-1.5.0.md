# To Herd Cats 1.5.0

**Vorbereitet bis vor den Tag.** Den Tag `v1.5.0` setzt nur Jan (die Schritte stehen am
Ende, [„Übergabe an Jan“](#übergabe-an-jan)). Versionen und Chart stehen darauf;
`backend/alembic/RELEASED` nennt `d4b8f2a6c1e3`.

Die Notiz beschreibt, was nach [`RELEASE-1.4.0.md`](RELEASE-1.4.0.md) (Tag `v1.4.0`)
dazugekommen ist.

**Das Wichtigste:**

- Whiteboards je Bereich, von mehreren zugleich bearbeitet.
- Der KI-Chat ist von Anfang an da und liest PDF, Word, Excel und PowerPoint ohne Zusatzdienst.
- Agenten können selbstständig arbeiten und auf Nachrichten in Kanälen reagieren; E-Mails
  senden sie ohne Nachfrage nur aus einem Postfach, das dafür geöffnet wurde.
- Ein Agent kann das Wiki eines Bereichs aus Quellen pflegen.
- Bereiche gehen im Open Knowledge Format hinaus und kommen so herein.
- Eine ruhigere Oberfläche, eine Beispielfirma als Demo, alle Skill-Vorlagen auf Deutsch.
- **Vor dem Update sichern:** Zurück auf 1.4.0 geht es nur mit dieser Sicherung.

**Nach dem Update an, ohne dass jemand es einschaltet:** Whiteboards und, wo ihn noch niemand
eingestellt hat, der KI-Chat ([Aktualisieren von 1.4.0](#aktualisieren-von-140)). Selbstständiges
Arbeiten, E-Mails ohne Nachfrage und die KI-Pflege sind aus, bis jemand sie einschaltet.

## Whiteboards

Auf einem Whiteboard sammelt ein Team gemeinsam Ideen ([`WHITEBOARDS.md`](de/WHITEBOARDS.md)):
Notizzettel, Text, Rahmen und Pfeile, von mehreren zugleich. Die Bibliothek für die Fläche ist
React Flow (`@xyflow/react`, MIT), nur im Browser und erst geladen, wenn jemand ein Whiteboard
öffnet; Revision `e8c4a2f6d1b3`, keine neue Einstellung.

- **Ab Werk eingeschaltet**; „Verwaltung → Whiteboards“ schaltet sie aus.
- Lesen darf, wer den Bereich liest; schreiben Autoren und höher; Moderatoren sperren ein
  Whiteboard für KI.
- Ändern zwei denselben Text, sieht die spätere Person beide Fassungen. Was bei einer
  Störung nicht gespeichert ist, bleibt und wird nachgeholt.
- Alles geht auch mit der Tastatur; auf dem Telefon lässt sich lesen und schreiben.
- Agenten, der KI-Chat und Programme über `/mcp` lesen Whiteboards, die nicht für KI
  gesperrt sind. Agenten und Chat schlagen Notizen vor (`suggest_board_notes`);
  übernommen werden sie von Menschen, und Bestehendes ändert die KI nie.
- Noch nicht dabei: Suche über Whiteboards, Export, Bilder, Zeichnen von Hand.

## KI-Chat von Anfang an, Dokumente im Chat

- Der KI-Chat ist nach der Installation an, für alle, denen ein Modell zugeordnet ist.
  Verwaltung → KI-Chat schaltet ihn ab und wieder ein ([KI-Chat](de/CHAT.md)).
- PDF-, Word-, Excel- und PowerPoint-Dateien bis 25 MiB liest die App jetzt selbst, ohne den
  Zusatzdienst: im Chat, in der Suche, für Agenten und als Vorschau. Was gelesen wird und was
  nicht, steht im [Wiki](de/WIKI.md#anhänge-als-markdown-seit-m5-rest). Scans und Tabellen in
  PDFs bleiben Sache der Rolle `convert`; wo sie läuft, liest sie diese Dateien weiterhin.
- Eine Datei mit Kennwort und ein Scan sagen jetzt, warum kein Text da ist.
- `HERD_CONVERT_DOCLING` wählt nur noch, wer PDF- und Office-Dateien liest. Der Fehlercode
  `attachment.conversion_off` und das Feld `switched_off` entfallen; neu ist
  `conversion.protected`. Neue Abhängigkeit: `pypdf` (BSD-3-Clause). Keine Revision, keine neue
  Einstellung.

## Agenten arbeiten selbstständig

([Entwurf](superpowers/specs/2026-12-30-agenten-selbststaendig-design.md); Revisionen
`b2e6d4f8a1c7`, `c9e3f7a1d5b2`; keine neue Einstellung.)

- Neuer Schalter „Arbeitet selbstständig“ je Agent, anfangs aus: Er erledigt dann, was seine
  Stufe erlaubt, ohne jedes Mal zu fragen, auch wenn ein Ereignis ihn geweckt hat. Die
  Seite sagt, welches Risiko das hat und wo er weiter fragt.
- Persönliche Agenten kann ihre Person selbst bis Stufe 4 anheben.
- Agenten ab Stufe 3 legen Wiki-Seiten selbst an, wo der Bereich „Direkt schreiben“ erlaubt;
  die Seite des Agenten zeigt das je Bereich.
- Neuer Auslöser: neue Nachrichten in einem Kanal.
- Automatische Aufgaben beginnen mit einer von sechs Vorlagen, oder man sagt dem Agenten in
  Worten, was er tun soll; er schlägt die Aufgabe vor, und eine Freigabe legt sie an.
- Ein Postfach kann Agenten das Senden ohne Nachfrage erlauben, nach einer Warnung. Höchstens
  drei E-Mails in 24 Stunden an dieselbe Adresse; automatische Antworten wecken keinen Agenten.
- Eine Regel reagiert nie mehr auf das, was ihre eigenen Läufe geschrieben haben, gleich an
  welchem Objekt.

## Bedienoberfläche

Durchgesehen anhand der Gestaltungsregeln von Metas offenem Designsystem Astryx
([Befunde](superpowers/reviews/2026-12-26-oberflaeche-mit-astryx.md)). Übernommen sind
Regeln, nicht die Bibliothek: keine neue Abhängigkeit, keine neue Einstellung, keine
Revision.

- Jede Schaltfläche, die nur aus einem Zeichen besteht, sagt beim Darüberfahren und bei
  der Tastatur in Worten, was sie tut.
- Was gelungen ist, ohne dass man es sonst sähe, meldet eine kurze Notiz unten am Rand; wo
  es geht, mit „Rückgängig“.
- Zeiten stehen so, wie man sie sagt („vor 5 Minuten“, „gestern“); die genaue Zeit zeigt
  das Darüberfahren. Fristen, Audit und Sicherungen behalten Datum und Uhrzeit.
- Nachrichten zeigen das Bild ihrer Verfasser. Die Aktivität ist nach Tagen gegliedert, und
  ein Klick auf die ganze Zeile öffnet den Eintrag.
- Suchauszüge zeigen Text statt Markdown-Zeichen.
- E-Mail: „Neue E-Mail“ steht oben auf der Seite, Posteingang und Entwürfe sind Reiter.
- Leere Listen sagen, ob es nichts gibt oder nur der Filter nichts findet, und setzen ihn
  zurück. Lange Seiten haben Sprungmarken, Unterseiten einen Pfad nach oben.
- Seltene Aktionen stehen in einem Menü „Weitere Aktionen“: in der Personenverwaltung und an
  Drive-Verknüpfungen.
- Freigaben nennen Titel, Bereich und Status in Worten statt der Kennungen des Aufrufs.
- Der Fortschritt eines Epics sagt, wofür seine Farben stehen.
- Wer keine KI (mehr) hat und den KI-Chat öffnet, liest warum, statt „nicht gefunden“.

Danach noch einmal durchgesehen, auf den eigenen Bauteilen
([Befunde](superpowers/reviews/2026-12-26-oberflaeche-eigene-bauteile.md)); Astryx wurde
als Bibliothek erprobt und nicht übernommen.

- Der Kopf eines Bereichs zeigt einen Knopf; Export, Import, Obsidian und Papierkorb stehen
  im Menü „Aktionen für diesen Bereich“ (die drei Punkte).
- Ein Ticket zeigt seine Diskussion neben den Feldern statt darunter.
- Die Priorität steht in Listen und auf Boards nur, wenn sie nicht „Normal“ ist.
- Ungelesenes in der Aktivität erkennt man an Punkt und kräftigerer Schrift.
- Je Ansicht ist höchstens eine Aktion farbig betont; bei den ersten Schritten ist es der
  nächste offene.
- Ein Agentenlauf nennt Stopgrund, Versuche und Übergaben nur, wenn sie etwas sagen; ein
  Pfad führt zurück zu „Meine Läufe“.
- Anhänge nennen erst den Namen, darunter Größe, Datum und ob ihr Text lesbar ist.

## Beispieldaten

Die Demo-Daten zeigen jetzt eine kleine Firma statt eines kleinen Teams. Es gibt sie wie
bisher auf Deutsch und auf Englisch; keine neue Einstellung, keine Revision.

- Sechs Personen mit Profil statt drei, und zwei Teams: „Team Nord“ führt Projekte bei
  Kunden durch, der „Kundenservice“ beantwortet Anfragen. Seinen Bereich sehen nur drei der
  sechs, damit man Rollen und Sichtbarkeit ausprobieren kann.
- Ein Handbuch mit Unterseiten, Projektseiten, Protokolle, Entscheidungen und häufige
  Fragen; mehr Tickets, Gespräche in Kanälen und Threads, Kommentare und Termine. Personen
  und Tickets sind darin verlinkt.
- Ist ein KI-Modell allen zugewiesen, entstehen drei Agenten (Hilda, Otto, Selma) mit eigenen
  Anweisungen und den Skills, die zu ihrer Arbeit passen. Gelaufen ist keiner.
- Schon geladene Demo-Daten bleiben, wie sie sind.

## Skill-Vorlagen auf Deutsch

- Alle 40 Skills der mitgelieferten Bibliothek gibt es jetzt auch auf Deutsch. Der Dialog
  „Aus Bibliothek …“ stellt die Sprache der Oberfläche ein und lässt sie umschalten; Vorschau
  und Übernahme folgen ihr.
- Schon übernommene englische Skills bleiben englisch und gelten weiter als unverändert; mit
  „Auf Bibliotheksstand bringen“ lassen sie sich auf Deutsch umstellen.
- Quelle und Lizenz (Apache-2.0) stehen in jeder Datei, die deutsche nennt auch, dass sie
  eine Übersetzung ist.

## Open Knowledge Format

Bereiche gehen als Paket im Open Knowledge Format (OKF 0.3) hinaus und fremde Pakete kommen
als Seiten an ([`OKF.md`](de/OKF.md); [Entwurf](superpowers/specs/2026-12-30-okf-und-ki-wikis-design.md)).
Keine neue Einstellung, keine Revision, keine neue Abhängigkeit.

- Export über „Aktionen für diesen Bereich“; der Import erkennt ein solches Paket selbst.
  Eigenschaften, Tags, Entwürfe, Links, Dateien und KI-Sperren gehen mit.
- Ein Link auf eine Seite über ihre Kennung (`/go/page/…`) öffnet im Wiki die Seite selbst,
  auch an einer Überschrift, statt ihrer Diskussion.

## Ein Wiki, das KI pflegt

„Von KI pflegen lassen …“ im Menü eines Bereichs richtet nach Andrej Karpathys Muster einen
Agenten ein, der aus Quellen verknüpfte Seiten schreibt oder vorschlägt und das Wiki
wöchentlich prüft: im eigenen Bereich für jede Person mit KI, in gemeinsamen Bereichen durch die
Verwaltung ([`WIKI-PFLEGE.md`](de/WIKI-PFLEGE.md)). Revision `f1b5d9a3c7e6` (eine neue Tabelle),
keine neue Einstellung.

- Seiten von Personen, die Quellen und seine Regeln ändert er nie selbst, gleich was in seinen
  Anweisungen oder einer Quelle steht: Dort macht er Vorschläge. Die App setzt das durch.
- Viele Dateien oder Seiten auf einmal nimmt er in Schüben auf, höchstens vier je Lauf.
- Wer den Bereich liest, sieht „Eine KI pflegt dieses Wiki.“.

## Mehrere Tabs im Browser

Meldet sich jemand in einem Tab ab oder eine andere Person an, folgen die übrigen Tabs desselben
Browsers. Nichts, was jemand noch offen hat, landet in der Sitzung der nächsten Person.

## Einstellungen

Keine neuen, auch nicht in der `docker-compose.yml`.

## Aktualisieren von 1.4.0

**Zuerst sichern**, solange 1.4.0 noch läuft: im Ordner des Projekts
`docker compose exec backup python -m app.ops backup run`. Dann bereitstellen:

- **Docker-Server-Stack:** Mit leerem `HERD_IMAGE_TAG` holt die nächste Bereitstellung
  1.5.0; wer `1.4` oder `1.4.0` eingetragen hat, ändert den Wert. An Datei, Variablen und
  Volumes ändert sich nichts.
- **Compose-Referenz:** `git checkout v1.5.0`, dann im Ordner `deploy/compose`
  `docker compose up -d --build --wait`.
- **Helm:** `helm upgrade` mit dem Chart 1.5.0.

Die App migriert beim Start selbst (fünf Revisionen, nur erweiternd, wenige Sekunden).

**Was sich dabei ändert:**

- **KI-Chat:** Hat ihn niemand eingestellt, ist er danach an für alle mit einem Modell. Was
  Menschen fragen und was der Chat dafür liest, geht an den angebundenen KI-Anbieter. Wer das
  nicht will, schaltet ihn unter Verwaltung → KI-Chat ab. Eine gespeicherte Wahl bleibt; wo dort
  ein Gebiet ausgeschaltet war, bleiben auch die Whiteboards für den Chat zu.
- **Vorhandene Agenten** bekommen neue Werkzeuge, soweit ihre Stufe sie erlaubt: Kanäle lesen,
  Whiteboards lesen und Notizen vorschlagen, automatische Aufgaben auflisten und vorschlagen
  (immer erst nach Freigabe) und, ab Stufe 3, Seiten anlegen, wo der Bereich direkte Änderungen
  erlaubt. Wem Seiten ändern oder vorschlagen verboten war, der legt auch keine an. Jedes
  Werkzeug lässt sich auf der Seite des Agenten sperren.
- **Regeln bei Änderungen** nehmen viele Änderungen in Schüben auf statt in einem Lauf.
- **PDF- und Office-Anhänge** von früher liest der Worker nach und nach (200 Dateien alle zehn
  Minuten).

**Laufen mehrere App-Prozesse**, solange noch einer mit 1.4.0 dabei ist: keine Kanal-Regeln
anlegen und die Werkzeuge von Agenten nicht ändern, denn 1.4.0 kennt beides Neue nicht. Eine PDF-
oder Office-Datei, die ein alter Worker als fehlgeschlagen beendet, holt „Neu umwandeln“ nach.

**Zurück auf 1.4.0** geht es nur mit der Sicherung von vor dem Update, eingespielt von
1.4.0 in eine leere Datenbank. Die Schritte:
[`BETRIEB.md`](de/BETRIEB.md#zurück-auf-die-vorige-version). Was seit dem Update entstand,
ist dann nicht dabei.

Geprobt am 31.12.2026 mit Demo-Daten, aus den Quellen beider Fassungen gestartet (nicht mit
den veröffentlichten Abbildern): das Update, gemischte Prozesse beider Fassungen, Sicherungen
von 1.4.0 und 1.5.0 eingespielt und der Weg zurück.

## Sicherheit

Abhängigkeiten mit bekannten Lücken sind erneuert (`ws` 8.23.0, `js-yaml`).

## Prüfung vor der Freigabe

Alles seit 1.4.0 wurde noch einmal gemeinsam geprüft, vor allem das Zusammenspiel der neuen
Teile; die Korrekturen wurden ein zweites Mal geprüft
([Bericht](superpowers/reviews/2026-12-31-seit-1.4.0.md)).

## Bekannte Grenzen

Wie in [`RELEASE-1.4.0.md`](RELEASE-1.4.0.md#bekannte-grenzen), außer dass der KI-Chat PDF und
Office jetzt überall liest; ASVS 5.0: 198 erfüllt, 51
nicht anwendbar, 4 Lücken als dokumentierte Abweichungen
([`SICHERHEIT.md`](de/SICHERHEIT.md)). Dazu:

- Wer etwas schreibt, das ein selbstständiger Agent liest, kann beeinflussen, was er tut
  ([Das Risiko](de/AGENTEN.md#agenten-die-selbstständig-arbeiten)). Selbstständige Agenten und die
  KI-Pflege sind mit einem nachgebauten Modell geprüft, nicht mit einem echten.
- Beauftragt ein Programm über `/mcp` einen selbstständigen Agenten, handelt er ohne Nachfrage;
  ebenso ein Agent ab Stufe 3, dessen Werkzeuge auf „Erlaubt“ stehen, wenn der KI-Chat ihn fragt.
- Neue Dokumente (Word, Excel) erzeugt die KI nicht.
- Scans brauchen weiter den Zusatzdienst (die Rolle `convert`); im Docker-Server-Stack gibt es
  ihn nicht.

## Übergabe an Jan

Getaggt und veröffentlicht wird nur von Jan. Die Schritte:

1. Der Tag nennt den Commit von `main`, der diese Versionen trägt, wenn die CI dort in allen
   Jobs grün ist.
2. Den Tag `v1.5.0` setzen und unter GitHub → Releases veröffentlichen. `release.yml`
   veröffentlicht `ghcr.io/<owner>/to-herd-cats-ai:1.5.0`, `:1.5` und `:latest`, das Chart
   und das Abbild `to-herd-cats-ai-convert`; es bricht ab, bevor etwas erscheint, wenn
   Versionen, Chart oder `RELEASED` nicht zusammenpassen.
3. Die Abnahmen gegen echtes Google und echte Postfächer (J6, J1) stehen weiter aus
   ([`RELEASE-1.1.0.md`](RELEASE-1.1.0.md#gegen-stubs-belegt-gegen-google-offen)).
