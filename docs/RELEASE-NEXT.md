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
