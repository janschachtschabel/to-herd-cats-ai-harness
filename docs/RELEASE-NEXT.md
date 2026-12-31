# To Herd Cats: nächste Freigabe (noch nicht veröffentlicht)

Diese Notiz sammelt, Aufgabe für Aufgabe, was nach [`RELEASE-1.4.0.md`](RELEASE-1.4.0.md)
(Alembic-Revision `a7c1e5d9f3b8`, `backend/alembic/RELEASED`) dazukommt, bis zum nächsten
Tag; dann wird daraus die Notiz der nächsten Freigabe.

Jede Revision nach `a7c1e5d9f3b8` ist nur erweiternd (`scripts/check_migrations.py`); ein
Zurückbau braucht `contract_of` einer freigegebenen Revision
([`BETRIEB.md`](de/BETRIEB.md#freigaben-und-updates)).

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
- KI-Mitarbeiter, der KI-Chat und Programme über `/mcp` lesen Whiteboards, die nicht für KI
  gesperrt sind. KI-Mitarbeiter und Chat schlagen Notizen vor (`suggest_board_notes`);
  übernommen werden sie von Menschen, und Bestehendes ändert die KI nie.
- Noch nicht dabei: Suche über Whiteboards, Export, Bilder, Zeichnen von Hand.

## KI-Chat von Anfang an, Dokumente im Chat

- Der KI-Chat ist nach der Installation an, für alle, denen ein Modell zugeordnet ist.
  Verwaltung → KI-Chat schaltet ihn ab und wieder ein ([KI-Chat](de/CHAT.md)).
- **Beim Update von 1.4.0:** Hat dort niemand den KI-Chat eingestellt, ist er danach an, und
  was Menschen fragen und was der Chat dafür liest, geht an den angebundenen KI-Anbieter. Wer
  das nicht will, schaltet ihn nach dem Update ab. Eine früher gespeicherte Wahl bleibt.
- PDF-, Word-, Excel- und PowerPoint-Dateien bis 25 MiB liest die App jetzt selbst, ohne den
  Zusatzdienst: im Chat, in der Suche, für Agenten und als Vorschau. Was gelesen wird und was
  nicht, steht im [Wiki](de/WIKI.md#anhänge-als-markdown-seit-m5-rest). Scans und Tabellen in
  PDFs bleiben Sache der Rolle `convert`; wo sie läuft, liest sie diese Dateien weiterhin.
- Schon vorhandene PDF- und Office-Anhänge liest der Worker nach dem Update nach und nach
  (200 Dateien alle zehn Minuten).
- Eine Datei mit Kennwort und ein Scan sagen jetzt, warum kein Text da ist.
- Bei mehreren App-Prozessen nebeneinander: Ein Worker mit 1.4.0 kennt die neuen Leser nicht.
  Trifft er während des Updates auf eine PDF- oder Office-Datei, kann sie als fehlgeschlagen
  enden; „Neu umwandeln“ holt sie nach, sobald alle Prozesse die neue Version haben.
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

Beim Einspielen: Läuft noch ein Prozess von 1.4.0, kennt er den neuen Auslöser nicht. Lege
Kanal-Regeln erst an, wenn alle Prozesse die neue Fassung haben.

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
KI-Mitarbeiter ein, der aus Quellen verknüpfte Seiten schreibt oder vorschlägt und das Wiki
wöchentlich prüft: im eigenen Bereich für jede Person mit KI, in gemeinsamen Bereichen durch die
Verwaltung ([`WIKI-PFLEGE.md`](de/WIKI-PFLEGE.md)). Revision `f1b5d9a3c7e6` (eine neue Tabelle),
keine neue Einstellung. Baut auf dem selbstständigen Arbeiten der KI-Mitarbeiter auf.
