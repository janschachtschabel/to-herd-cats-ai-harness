# Tickets und Wiki im Alltag (01.01.2027)

Jan wollte wissen, ob sich die Oberfläche so gut bedienen lässt wie ausgereifte Werkzeuge
für Wissen und Aufgaben. Durchgegangen mit den Demo-Daten (1440 und 390 px) entlang der
Wege, die man täglich geht: ein Ticket finden, anlegen, zuordnen und weiterreichen; eine
Seite finden, darunter eine neue anlegen, auf beides verweisen. Gestaltung, Symbole und
Texte sind die eigenen.

| Nr. | Befund | Behoben durch |
| --- | --- | --- |
| T1 | Auf dem Board lässt sich nicht nach Worten suchen. | Textfeld, in der Adresse gemerkt (`q`); auch Schlüssel und angefangene Wörter. |
| T2 | Nur „Nur meine“, keine andere Person wählbar. | „Zugewiesen an“: ich, niemand, jede Person des Bereichs. |
| T3 | Filter hebt man einzeln auf. | „Filter zurücksetzen“. |
| T4 | Ein Ticket entsteht immer im ersten Status. | „+“ in jeder Spalte. |
| T5 | Person, Sprint und Epic trägt man erst nach dem Anlegen ein. | Im Dialog, mit den Filtern des Boards vorbelegt. |
| T6 | Ein neues Ticket verschwindet, wenn der Filter es nicht zeigt. | Ein Hinweis nennt es und führt hin. |
| T7 | Die Karte sagt nicht, wozu ein Ticket gehört; „Niemand“ steht auf jeder zweiten. | Übergeordnetes Ticket und Tags; ohne Person steht nichts. |
| T8 | „Neues Ticket“ in der Liste beginnt im eigenen Bereich. | Im gefilterten, sonst im zuletzt benutzten Bereich. |
| T9 | Vom Ticket führt kein Weg zu seinem Board. | Der Weg oben im Ticket. |
| T10 | Kein Link zum Weitergeben an Tickets und Seiten. | „Link kopieren“. |
| T11 | In großen Bereichen findet man Seiten im Baum nur durch Scrollen. | Filter nach Titel ab acht Seiten. |
| T12 | Eine Unterseite braucht den Umweg über die Seite und ihr Menü. | „+“ in der Zeile. |
| T13 | Zugeklapptes ist nach dem Neuladen wieder offen. | Der Browser merkt es sich (nur Kennungen). |
| T14 | Suchtreffer zeigen Reste von Markdown. | Bereinigt. |

Gegenprüfung des eigenen Umbaus:

| Nr. | Befund | Behoben durch |
| --- | --- | --- |
| G1 | Beim Anlegen wurde das übergeordnete Ticket vor dem Sprint gesperrt: Schließt jemand gleichzeitig den Sprint, warten beide aufeinander. | Erst der Sprint; Test mit echten Sperren. |
| G2 | Der Titelfilter blieb stehen, wenn man den Bereich wechselte. | Je Bereich ein eigener Baum. |
| G3 | „Filter zurücksetzen“ ließ gerade Getipptes stehen. | Das Feld wird mit geleert. |
| G4 | Die Filter brauchten zwei Zeilen, sobald ein Epic lang hieß. | Feste Breite der Auswahlfelder. |

Drei größere Umbauten bekommen je einen eigenen Entwurf und Pull Request (Jan, 1. Januar
2027): der Schnellzugriff oben, ein Ticket neben dem Board samt Karten von Hand ordnen, und
der Ausbau des Seitenbaums.

Gemeinsame Gegenprüfung der drei Umbauten (1. Januar 2027), der ganze Unterschied zur
Fassung davor:

| Nr. | Befund | Behoben durch |
| --- | --- | --- |
| G5 | Ein ungelesener Hinweis auf eine beobachtete Seite nennt, wer zuletzt schrieb. Änderte man die Seite danach selbst, stand dort der eigene Name. | Die eigene Änderung nimmt den Hinweis weg; Test. |
| G6 | Beim Ziehen im Seitenbaum verdeckte der mitgeführte Titel die Seite, auf die man zielt. | Er steht neben dem Zeiger. |

Rechte, Sperren, Reihenfolge der Sperren in der Datenbank, Versionen und das Zurücknehmen
eines Umzugs sind dabei ohne weiteren Befund gelesen worden.
