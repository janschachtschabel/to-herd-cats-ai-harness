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
