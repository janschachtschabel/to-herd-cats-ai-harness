# To Herd Cats 1.7.0

**Vorbereitet bis vor den Tag.** Den Tag `v1.7.0` setzt nur Jan (die Schritte stehen am
Ende, [„Übergabe an Jan“](#übergabe-an-jan)). Versionen und Chart stehen darauf;
`backend/alembic/RELEASED` nennt `f6c1b8d3e9a2`.

Die Notiz beschreibt, was nach [`RELEASE-1.6.0.md`](RELEASE-1.6.0.md) (Tag `v1.6.0`)
dazugekommen ist.

**Das Wichtigste:**

- Suche, „Neu“, Gemerktes und zuletzt Geöffnetes stehen oben auf jeder Seite.
- Ein Ticket öffnet sich neben dem Board, und Karten lassen sich von Hand ordnen.
- Im Wiki verschiebt man Seiten mit der Maus, legt sie aus Vorlagen an und beobachtet sie.
- **Vor dem Update sichern:** Zurück auf 1.6.0 geht es nur mit dieser Sicherung.

**Nach dem Update an, ohne dass jemand es einschaltet:** alles davon. Der Eintrag „Suche“ in der
Seitenleiste ist nach oben gewandert.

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

## Einstellungen

Keine neuen, auch nicht in der `docker-compose.yml`. Keine neue Abhängigkeit.

## Aktualisieren von 1.6.0

**Zuerst sichern**, solange 1.6.0 noch läuft: im Ordner des Projekts
`docker compose exec backup python -m app.ops backup run`. Dann bereitstellen:

- **Docker-Server-Stack:** Mit leerem `HERD_IMAGE_TAG` holt die nächste Bereitstellung
  1.7.0; wer `1.6` oder `1.6.0` eingetragen hat, ändert den Wert. An Datei, Variablen und
  Volumes ändert sich nichts.
- **Compose-Referenz:** `git checkout v1.7.0`, dann im Ordner `deploy/compose`
  `docker compose up -d --build --wait`.
- **Helm:** `helm upgrade` mit dem Chart 1.7.0.

Die App migriert beim Start selbst (vier Revisionen, nur erweiternd, wenige Sekunden).

**Zurück auf 1.6.0** geht es nur mit der Sicherung von vor dem Update, eingespielt von
1.6.0 in eine leere Datenbank. Die Schritte:
[`BETRIEB.md`](de/BETRIEB.md#zurück-auf-die-vorige-version). Was seit dem Update entstand,
ist dann nicht dabei.

Geprobt am 02.01.2027 mit Demo-Daten, aus den Quellen beider Fassungen gestartet (nicht mit
den veröffentlichten Abbildern): das Update, je ein Prozess beider Fassungen an derselben
Datenbank, eine Sicherung von 1.6.0, eingespielt von 1.7.0, und der Weg zurück, dieselbe
Sicherung eingespielt von 1.6.0 in eine leere Datenbank. Solange noch ein Prozess mit 1.6.0
läuft, zeigt er Hinweise auf beobachtete Seiten nicht; mit 1.7.0 sind sie da.

## Prüfung vor der Freigabe

Zwei Prüfer, die nicht daran gebaut haben, lasen alle Änderungen seit 1.6.0: acht Befunde im Code,
keiner schwer, und 22 in den Dokumenten. Alle sind behoben und nachgeprüft
([Prüfbericht](superpowers/reviews/2027-01-01-bedienbarkeit-tickets-und-wiki.md#unabhängige-prüfung)).

## Bekannte Grenzen

Wie in [`RELEASE-1.6.0.md`](RELEASE-1.6.0.md#bekannte-grenzen); ASVS 5.0: 198 erfüllt, 51
nicht anwendbar, 4 Lücken als dokumentierte Abweichungen
([`SICHERHEIT.md`](de/SICHERHEIT.md)).

## Übergabe an Jan

Getaggt und veröffentlicht wird nur von Jan. Die Schritte:

1. Der Tag nennt den Commit von `main`, der diese Versionen trägt, wenn die CI dort in allen
   Jobs grün ist.
2. Den Tag `v1.7.0` setzen und unter GitHub → Releases veröffentlichen. `release.yml`
   veröffentlicht `ghcr.io/<owner>/to-herd-cats-ai:1.7.0`, `:1.7` und `:latest`, das Chart
   und das Abbild `to-herd-cats-ai-convert`; es bricht ab, bevor etwas erscheint, wenn
   Versionen, Chart oder `RELEASED` nicht zusammenpassen.
3. Die Abnahmen gegen echtes Google und echte Postfächer (J6, J1) stehen weiter aus
   ([`RELEASE-1.1.0.md`](RELEASE-1.1.0.md#gegen-stubs-belegt-gegen-google-offen)).
