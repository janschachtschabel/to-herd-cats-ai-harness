# Bedienoberfläche, geprüft mit den Regeln von Astryx (26.12.2026)

Jan: „prüfe die bedienoberfläche ab und verbessere sie usability und nutzbarkeit mit hilfe
von https://github.com/meta/astryx“. Durchgesehen: die 55 Ansichten des Rundgangs, die
Bauteile im Code (`components/ui`, `features/shared`) und die Seiten dahinter, gemessen an
den Leitfäden, die Astryx zu jedem Bauteil mitliefert (Stand `678d2cb`, MIT-Lizenz). Auf der
Prüfung vom 25.12. (`2026-12-25-bedienbarkeit.md`) wird aufgebaut.

## Warum nicht auf Astryx umsteigen

Astryx ist ein eigenes Designsystem von Meta: noch Beta (0.7.x, mit häufigen Änderungen),
mit eigener Stilsprache (StyleX) und eigenem Grund-Stylesheet. Unsere Oberfläche steht auf
Radix, Tailwind und shadcn; Tastaturbedienung, Fokus, dunkles Design und rund 2.000 Tests
hängen daran. Ein Umstieg tauschte jede Ansicht aus und hielte lange zwei Stilsysteme
nebeneinander, ohne dass jemand die App dadurch leichter bediente. Übernommen werden die
Regeln und Muster, gebaut mit unseren Bauteilen. Code von Astryx ist nicht enthalten.

## Befunde

| Nr. | Befund | Regel bei Astryx | Behoben durch |
| --- | --- | --- | --- |
| U1 | Von 57 Knöpfen, die nur ein Symbol zeigen, sagen die meisten nicht, was sie tun. | Tooltip: an jedem Symbolknopf, kurz. | Jeder Symbolknopf zeigt seinen Namen bei Maus und Tastatur. |
| U2 | Nach „Überall abmelden“, „In den Papierkorb“ oder „Speichern“ im Dialog bleibt die App stumm. | Toast: wenige Worte, Rückgängig, wo es geht; Fehler nie als Toast. | Kurze Rückmeldung unten, beim Papierkorb und beim Lösen einer Seite mit „Rückgängig“. |
| U3 | Zeiten stehen in Listen immer voll da („26.12.2026, 14:05“). | Timestamp: Neues relativ, Älteres absolut, voll beim Zeigen. | „vor 5 Minuten“, „heute, 14:05“, „gestern, …“; Protokoll und Sicherung bleiben genau. |
| U4 | Leere Ansichten sind ein grauer Satz; ob etwas fehlt oder nur gefiltert ist, bleibt offen. | EmptyState: Titel, nächster Schritt; bei Filtern „Filter zurücksetzen“. | Symbol, und wo man etwas tun kann, der Knopf dazu; „Filter zurücksetzen“ bei Tickets, Dateien, Skills und Protokoll. |
| U5 | Bestätigungen melden sich Vorleseprogrammen als gewöhnlicher Dialog. | AlertDialog: eigene Rolle. | Die Rolle im gemeinsamen Bestätigungsdialog; der Fokus lag schon auf Abbrechen. |
| U6 | Der Weg nach oben sieht überall anders aus: `›`, `/`, „Zurück zu …“. | Breadcrumbs: ein Bauteil über der Überschrift. | Ein gemeinsames Bauteil bei Seite, Ticket, Person, Gruppe. |
| U7 | Nachrichten zeigen nur Namen; wer spricht, sieht man erst beim Lesen. | ChatMessage: Avatar je Absender. | Bild oder Initialen neben jeder Nachricht, Symbol bei Agenten. |
| U8 | Suchtreffer zeigen rohes Markdown (`**`, `##`, `\|`). | Vorschau ist Text. | Auszüge ohne Auszeichnung. |
| U9 | Aktivität: schwere Kästen, nur ein kleiner Knopf öffnet, keine Tage. | Zeilen mit Trennlinien statt Karten für dichte Listen. | Zeilen, nach Tagen gruppiert, die ganze Zeile öffnet. |
| U10 | E-Mail: „Neue Mail“ steht zwischen den Umschaltern. | Eine klare Hauptaktion je Bereich. | „Neue Mail“ im Seitenkopf, Umschalter als Reiter. |
| U11 | Ticket: Feldaktionen sehen aus wie Text; an einem Drive-Link stehen bis zu acht Textknöpfe. | Zeilenaktionen: die wichtigste sichtbar, der Rest im Menü. | Umrandete Knöpfe; „Weitere Aktionen“ am Link. |
| U12 | Ticket ohne Kommentare: ein riesiges leeres Feld. | Leere Zustände kompakt. | Der Kasten wächst mit dem Inhalt. |
| U13 | Personenverwaltung: bis zu vier Textknöpfe je Zeile. | wie U11 | „Bearbeiten“ und ein Menü. |
| U14 | Freigabekarte zeigt `create_ticket: space_id=…`. | Folgen in Worten. | Was geschieht, steht in Worten; Einzelheiten bleiben darunter. |
| U15 | Fortschritt eines Epics: Farben ohne Erklärung. | Status nie nur über Farbe. | Legende in Worten mit Anzahl. |
| U16 | „Mitglieder und Einstellungen“ und die Seite eines Agenten sind sehr lang. | Lange Seiten brauchen Sprungmarken. | „Auf dieser Seite“ mit Sprüngen. |
| U17 | Wer sein KI-Modell verliert, findet unter `/chat` „Nicht gefunden“. | Leerer Zustand nennt Grund und Ausweg. | Die Seite sagt, warum es keinen Chat gibt. |
| U18 | Bei 390 px berührt das Kalendermenü den Rand. | Abstand zum Rand. | Alle Menüs halten Abstand. |
