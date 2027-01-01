# Schnellzugriff oben: Entwurf

Auftrag (Jan, 1. Januar 2027): „Neu“ und die Suche von überall, dazu Favoriten und zuletzt
geöffnete Seiten und Tickets.

## Was man sieht

Die Kopfzeile trägt auf jeder Seite, von links nach rechts:

- den Knopf der Seitenleiste wie bisher,
- die **Suche** als breites Feld („Suchen …“, Strg+K). Es öffnet das Suchfenster, das es
  schon gibt. Der Eintrag „Suche“ in der Seitenleiste entfällt, er wäre doppelt.
- **„Neu“**: Ticket, Seite, Termin, Direktnachricht, Whiteboard; nur was man darf. Ticket und
  Seite öffnen ihren Dialog an Ort und Stelle, eine Seite mit der Wahl des Bereichs. Termin
  und Whiteboard führen zur Seite, auf der man sie anlegt, mit offenem Dialog.
- **„Merkliste“** (Stern): Favoriten und zuletzt Geöffnetes, je Eintrag Titel und Bereich.
- den Hinweis auf die Verbindung und das Menü der Person wie bisher.

Auf dem Telefon bleiben Suche, „Neu“ und der Stern als Symbole.

Seiten und Tickets haben oben einen Stern zum Merken (`aria-pressed`). Das Suchfenster zeigt,
solange nichts getippt ist, das zuletzt Geöffnete; Pfeiltasten und Enter gehen wie bei Treffern.

## Entscheidungen

1. **Favoriten liegen auf dem Server** (`favorite`: Person, genau eines von Seite und Ticket),
   damit sie auf jedem Gerät da sind. Höchstens 100 je Person (409 `favorites.limit`).
   Niemand sonst sieht sie, auch kein Administrator; sie stehen in keinem Protokoll und lösen
   keine Ereignisse aus.
2. **Zuletzt Geöffnetes bleibt im Browser**, nur Kennungen, je Person, höchstens 12. Wer was
   liest, soll der Server nicht sammeln. Die Titel fragt der Browser beim Öffnen ab.
3. **Sicht:** Beide Listen zeigen nur, was die Person jetzt lesen darf, aus Bereichen, in denen
   sie Mitglied ist, nie über Administratorrechte; anderes fehlt still. Ein Favorit, den man nicht mehr
   lesen darf, bleibt gespeichert und kommt mit dem Recht zurück, wie eine Seite aus dem
   Papierkorb.
4. Nur Personen haben Favoriten (Agenten 403).
5. Keine Einstellung, kein Schalter.

## Aufbau

- Backend `modules/favorites`: `models`, `repository`, `service`, `schemas`, `router`.
  `GET /api/favorites` (seitenweise, neueste zuerst), `PUT|DELETE /api/favorites/{kind}/{target_id}`,
  `GET /api/quick-access?page=…&ticket=…`
  (je höchstens 20 Kennungen). Merken verlangt, dass man das Ziel lesen darf; Lösen geht
  immer. Gezählt wie jedes Schreiben (`COUNTED`).
- Migration `favorite`, nur Zuwachs. Aufbewahrung: bleibt, bis die Person löst oder das Ziel
  gelöscht wird.
- Frontend `features/quick`: `recent.ts`, `queries.ts`, `FavoriteButton`, `QuickMenu`,
  `NewMenu`; die Suche in `features/search/SearchButton`.

## Verworfen

- Zuletzt Geöffnetes auf dem Server: wäre auf allen Geräten gleich, sammelt aber
  Leseverhalten.
- Favoriten nur im Browser: gingen mit dem Gerät verloren.
- Favoriten als Gruppe der Seitenleiste: Sie hat schon fünf Gruppen; die Merkliste oben ist
  von überall ein Klick.
