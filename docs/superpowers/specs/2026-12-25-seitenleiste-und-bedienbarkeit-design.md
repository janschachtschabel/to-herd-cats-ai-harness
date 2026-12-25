# Seitenleiste und Bedienbarkeit

Auftrag (Jan, 25.12.2026): Die Einträge der Seitenleiste waren „sehr viel und
unübersichtlich“. Bereiche sollen sich auf- und zuklappen lassen, zuletzt Genutztes soll
aufgeklappt sein; eine bessere Idee ist willkommen. Danach die ganze App auf gute
Nutzbarkeit prüfen. Jan lässt selbstständig arbeiten; die Entscheidungen hier sind
Claudes, Jan kann jede ändern.

## Befund

Die Inhaberin sah rund 30 Einträge in sieben Abschnitten, davon 13 der Verwaltung, die
unter dem Fensterrand lagen. Nichts ließ sich zuklappen. Die täglichen Einträge (Tickets,
Kalender) standen unter den Kanälen und wanderten mit deren Zahl nach unten. „Meine
Aufgaben“ meinte Aufträge an Agenten, „Aufgabe“ ist zugleich eine Ticket-Art.

## Wege

1. **Nur Klappgruppen.** Kleinster Umbau; die Verwaltung bleibt der längste Block.
2. **Klappgruppen, kurze Listen und eine eigene Verwaltungsleiste (gewählt).** Weniger
   Einträge auf einmal, ohne dass etwas verschwindet.
3. **Baum: Bereich → Kanäle, Board, Wiki.** Löst doppelte Bereichsnamen, wird mit Teams
   aber vier Ebenen tief und nimmt die Slack-artige Kanalliste, die Jan wollte.

## Entwurf

- Fest oben: Suche, Aktivität. Dann die Gruppen Arbeit, Bereiche, Kanäle,
  Direktnachrichten, KI-Agenten. Fest unten: „Verwaltung“ (mit der Zahl wartender Konten).
- **Auf und zu:** Die Überschrift ist der Schalter. Was eine Person selbst auf- oder
  zuklappt, bleibt so. Sonst sind beim Öffnen der App die drei zuletzt genutzten Gruppen
  offen (ohne Vorgeschichte: Arbeit, Bereiche, Kanäle). Wer eine Seite einer Gruppe
  öffnet, klappt sie auf. Von selbst klappt nichts zu, solange die App offen ist.
- **Zugeklappt** zeigt eine Gruppe noch, wo man gerade ist und was auf einen wartet
  (Ungelesenes, Freigaben).
- **Lange Listen** zeigen höchstens 7 Einträge: den offenen, die mit Ungelesenem, die
  zuletzt genutzten, dann der Reihe nach. „Weitere anzeigen“ zeigt alle.
- **Verwaltung:** Unter `/admin` zeigt die Leiste die Verwaltungsseiten nach Themen
  (Personen und Zugang, KI, Verbindungen, Kontrolle, Betrieb) und „Zurück“ zur Seite,
  von der man kam. Die Übersicht `/admin` ordnet ihre Karten gleich.
- Gemerkt wird je Person in diesem Browser (`localStorage`, nur Kennungen).
- Namen: „Direkt“ → „Direktnachrichten“, „Mit Agenten“ → „KI-Agenten“, „Meine Aufgaben“ →
  „Automatische Aufgaben“.
- Teams (eigener Auftrag): Die Gruppe Bereiche nimmt Untergruppen auf.

## Danach

Alle Ansichten in Bildern als Laie durchgehen (Verwalterin, Mitglied, Gast, schmal),
Befunde in `docs/superpowers/reviews/2026-12-25-bedienbarkeit.md`, beheben, gegenprüfen.
