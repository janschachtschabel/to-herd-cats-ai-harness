# Ticket neben dem Board, Karten von Hand ordnen: Entwurf

Auftrag (Jan, 1. Januar 2027): Ein Ticket öffnet sich neben dem Board, das Board bleibt
sichtbar, und Karten lassen sich in einer Spalte von Hand ordnen. Auf schmalen
Bildschirmen bleibt die ganze Seite.

## Ticket neben dem Board

- Ein Klick auf eine Karte öffnet das Ticket rechts neben dem Board. Das Board wird schmaler
  und rollt für sich. Die offene Karte ist markiert.
- Es ist dieselbe Ansicht wie die ganze Seite, einspaltig: alles, was dort geht, geht hier.
- Oben stehen „Ganze Seite“ und „Schließen“. Der Fokus geht beim Öffnen in das Ticket und
  beim Schließen zurück auf die Karte.
- Das offene Ticket steht in der Adresse (`ticket=42`), ein Link zeigt beides, und
  „Zurück“ im Browser schließt es.
- Die Karte bleibt ein echter Link auf `/tickets/42`: Strg-Klick und mittlere Maustaste öffnen
  die ganze Seite. Unter 1.280 px Breite öffnet der Klick ebenfalls die ganze Seite.
- Ein angefangener Text wird nicht still verworfen: Wer mit offenem Entwurf ein anderes
  Ticket wählt oder schließt, wird gefragt.

## Von Hand ordnen

1. **Die Ordnung gehört der Spalte eines Bereichs** und gilt für alle, die das Board sehen,
   auch unter Filtern und in der Gruppierung nach Person. „Mein Board“ reicht über
   Bereiche und behält die feste Ordnung.
2. **Solange niemand ordnet, gilt die feste Ordnung** (Priorität, Fälligkeit, Nummer). Wird
   die erste Karte gelegt, merkt sich die Spalte ihre jetzige Reihenfolge und darin den neuen
   Platz.
3. **Was danach in die Spalte kommt, steht oben**, untereinander in der festen Ordnung: Neues
   fällt auf. Das gilt auch für eine Karte, die die Spalte verlässt und wiederkommt.
4. **Man legt eine Karte neben eine andere** („vor“ oder „nach“). Steht die andere nicht mehr in
   der Spalte, antwortet der Server 409 `ticket.place_gone`, und das Board lädt neu.
5. **Zurück zur festen Ordnung** geht es über das Menü der Spalte „Nach Dringlichkeit ordnen“,
   nach einer Rückfrage, denn es gilt für alle.
6. Ordnen darf, wer Tickets bearbeitet. Es ändert das Ticket nicht: keine neue Version, kein
   Eintrag im Verlauf, keine Benachrichtigung, kein Auslöser für Agenten.
7. Mit der Tastatur: Karte anheben, Pfeil auf und ab wählt den Platz, links und rechts
   die Spalte. Im Menü der Karte stehen „Nach oben“ und „Nach unten“.

## Aufbau

- Tabelle `ticket_place` (`ticket_id`, `org_id`, `rank`, `since`): `since` ist der Moment, seit
  dem das Ticket seinen Status hat. Ein Platz zählt nur, solange er mit
  `work_item.status_changed_at` übereinstimmt; so verfällt er von selbst, auf jedem Weg, der
  den Status ändert. Eigene Tabelle, damit Ordnen keine Ticketzeilen ändert oder sperrt.
- `rank` ist eine Gleitzahl, ein neuer Platz liegt in der Mitte zwischen den Nachbarn; wird es zu eng
  oder haben Karten der Spalte noch keinen Platz, wird die Spalte neu durchgezählt.
- `POST /api/tickets/{number}/place` (`status_id`, `next_to`, `side`, `version`) ändert
  Status und Platz in einer Transaktion. `DELETE /api/spaces/{id}/board/{status_id}/order`.
  Beides nacheinander je Bereich (die Sperre der Status).
- Ereignis `ticket.ordered` (nur die Kennung des Bereichs): andere sehen die neue Ordnung sofort.
- Keine Einstellung, kein Schalter. Migration nur erweiternd.

## Nicht dabei

Ordnung von Hand im Backlog und in „Mein Board“.
