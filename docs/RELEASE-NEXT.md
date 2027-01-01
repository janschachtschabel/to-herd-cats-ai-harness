# To Herd Cats: nächste Freigabe (noch nicht veröffentlicht)

Diese Notiz sammelt, Aufgabe für Aufgabe, was nach [`RELEASE-1.6.0.md`](RELEASE-1.6.0.md)
(Alembic-Revision `b7d2f4a8c6e1`, `backend/alembic/RELEASED`) dazukommt, bis zum nächsten
Tag; dann wird daraus die Notiz der nächsten Freigabe.

Jede Revision nach `b7d2f4a8c6e1` ist nur erweiternd (`scripts/check_migrations.py`); ein
Zurückbau braucht `contract_of` einer freigegebenen Revision
([`BETRIEB.md`](de/BETRIEB.md#freigaben-und-updates)).

## Tickets und Wiki leichter zu bedienen

Ohne Migration und ohne neue Einstellung (Prüfung:
[`2027-01-01-bedienbarkeit-tickets-und-wiki.md`](superpowers/reviews/2027-01-01-bedienbarkeit-tickets-und-wiki.md)).

- **Board:** Textsuche, Filter nach einer Person und „Filter zurücksetzen“; „+“ in jeder
  Spalte; Karten zeigen das übergeordnete Ticket und die Tags.
- **Neues Ticket:** zuständige Person, Sprint und übergeordnetes Ticket gleich beim Anlegen,
  mit den Filtern des Boards vorbelegt; es beginnt im zuletzt benutzten Bereich.
- **Seitenbaum:** nach Titel filtern, „+“ je Seite, Zugeklapptes bleibt zugeklappt.
- **Links kopieren** an Tickets und Seiten; der Weg oben im Ticket führt zum Board.
- **Suche:** Treffer ohne Reste der Markdown-Schreibweise; Tickets lassen sich auch in Liste
  und Board mit ihrem Schlüssel und mit angefangenen Wörtern finden.
- **API:** `q` an `GET /api/spaces/{id}/board` und der Spalte, `sprint_id` beim Anlegen
  eines Tickets. Beides ist zusätzlich; bestehende Aufrufe bleiben gültig.

## Schnellzugriff oben

Migration `c2f6a9d4e8b1` (Tabelle `favorite`, nur Zuwachs), keine Einstellung (Entwurf:
[`2027-01-01-schnellzugriff-design.md`](superpowers/specs/2027-01-01-schnellzugriff-design.md)).

- **Kopfzeile auf jeder Seite:** Suche, „Neu“ (Ticket, Seite, Termin, Direktnachricht,
  Whiteboard, je nach Recht) und ein Stern mit Gemerktem und zuletzt Geöffnetem. Der Eintrag
  „Suche“ in der Seitenleiste entfällt.
- **Merken:** ein Stern an Seiten und Tickets, höchstens 100 je Person, auf jedem Gerät. Nur
  die Person selbst sieht ihre Merkliste; was sie nicht mehr lesen darf, fehlt darin.
- **Zuletzt geöffnet** bleibt im Browser; das Suchfenster zeigt es, solange nichts getippt ist.
- **API:** `GET /api/favorites`, `PUT|DELETE /api/favorites/{kind}/{target_id}`,
  `GET /api/quick-access`.

## Ticket neben dem Board, Karten von Hand ordnen

Migration `d9b3e7f1a5c4` (Tabelle `ticket_place`, nur Zuwachs), keine Einstellung (Entwurf:
[`2027-01-01-ticket-neben-dem-board-design.md`](superpowers/specs/2027-01-01-ticket-neben-dem-board-design.md)).

- **Ein Klick auf eine Karte öffnet das Ticket neben dem Board**, mit allem, was die Seite des
  Tickets kann. Auf schmalen Bildschirmen öffnet sich wie bisher die ganze Seite.
- **Karten lassen sich in einer Spalte von Hand ordnen**, mit Maus, Tastatur oder Menü. Die
  Ordnung gilt für alle; das Menü der Spalte stellt die nach Dringlichkeit wieder her.
- **API:** `POST /api/tickets/{number}/place`,
  `DELETE /api/spaces/{space_id}/board/{status_id}/order`, `ordered` an den Spalten des Boards,
  Fehler 409 `ticket.place_gone`.

## Seitenbaum: verschieben, Vorlagen, beobachten

Migration `e4a8c2f6b1d7` (Spalte `page.is_template`, Tabelle `page_watch`, Ziel `page_id` der
Meldungen, nur Zuwachs), keine Einstellung (Entwurf:
[`2027-01-01-seitenbaum-design.md`](superpowers/specs/2027-01-01-seitenbaum-design.md)).

- **Seiten mit der Maus verschieben:** auf eine andere Seite oder zwischen zwei, mit „Rückgängig“.
- **Vorlagen:** „Neue Seite“ bietet vier mitgelieferte und die des Bereichs; jede Seite lässt sich
  als Vorlage verwenden.
- **Seiten beobachten**, allein oder mit allen darunter: Änderungen anderer stehen in der
  „Aktivität“.
- **API:** `GET|PUT|DELETE /api/pages/{id}/watch`, `PUT /api/pages/{id}/template`, `template_id`
  beim Anlegen einer Seite, `is_template` an Seiten und Baum, Fehler 422
  `page.template_not_found` und 409 `page_watch.limit`.

## Aus der unabhängigen Prüfung

Migration `f6c1b8d3e9a2` (zwei Spalten für die Urheberin einer Meldung, nur Zuwachs). Befunde im
[Prüfbericht](superpowers/reviews/2027-01-01-bedienbarkeit-tickets-und-wiki.md#unabhängige-prüfung).

- Ein Hinweis auf eine beobachtete Seite nennt, wer sie geändert hat, auch wenn danach noch
  jemand daran schreibt.
- Zieht man eine Seite unter eine für KI gesperrte, sagt es der Hinweis; „Rückgängig“ nimmt nur
  den eigenen Umzug zurück, und die Sperre bleibt.
- Eine Seite aus einer Vorlage, die im selben Moment für KI gesperrt wird, ist ebenfalls gesperrt.
- Merkliste und Beobachten zählen nur, was man jetzt lesen darf.

## Dokumente

README, Anleitungen und Rundgang beschreiben den Schnellzugriff, das Ticket neben dem Board,
den Seitenbaum, den KI-Chat, die KI-Pflege und Obsidian mit Bildern; alle 65 Bilder je Sprache
sind neu aufgenommen.
