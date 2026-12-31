---
name: roadmap-update
description: 'Aktualisiert eine Produkt-Roadmap, erstellt sie oder priorisiert sie neu. Passt, wenn ein neues Vorhaben aufgenommen wird und zu klären ist, was dafür weicht, wenn neue Informationen die Prioritäten verschieben, wenn sich Termine wegen einer verspäteten Abhängigkeit verschieben oder wenn eine Übersicht nach Jetzt, Als Nächstes und Später neu entstehen soll. Typische Anfragen: „Aktualisiere die Roadmap“, „Nimm dieses Vorhaben auf“, „Was müssen wir verschieben?“, „Priorisiere unser Backlog neu“, „Erstelle eine Roadmap fürs nächste Quartal“.'
license: Apache-2.0
metadata:
  source: https://github.com/anthropics/knowledge-work-plugins
  commit: f25a35d97b8f776bae5361a19172c4d23b7694d6
  path: product-management/skills/roadmap-update/SKILL.md
  language: de
---

# Roadmap aktualisieren

Aktualisiere eine Produkt-Roadmap, erstelle sie oder priorisiere sie neu.

## Ablauf

### 1. Aktuellen Stand verstehen

Wenn **dein Projektwerkzeug** verbunden ist:
- Rufe die aktuellen Roadmap-Einträge mit Status, Zuständigen und Terminen ab
- Erkenne Einträge, die überfällig, gefährdet oder vor Kurzem abgeschlossen sind
- Weise auf Einträge ohne klare Zuständigkeit oder Termin hin

Wenn kein Projektwerkzeug verbunden ist:
- Bitte die Person, ihre aktuelle Roadmap zu beschreiben, einzufügen oder hochzuladen
- Nimm jedes Format an: Liste, Tabelle, Tabellenkalkulation, Bildschirmfoto oder Beschreibung in Worten

### 2. Vorgehen klären

Frage, was die Person tun möchte:

**Eintrag hinzufügen**: Neue Funktion, neues Vorhaben oder neue Aufgabe für die Roadmap
- Erfasse: Name, Beschreibung, Priorität, geschätzter Aufwand, angestrebter Zeitraum, Zuständigkeit, Abhängigkeiten
- Schlage anhand der aktuellen Prioritäten und Kapazität vor, wo der Eintrag hineinpasst

**Status aktualisieren**: Status vorhandener Einträge ändern
- Möglichkeiten: nicht begonnen, in Arbeit, gefährdet, blockiert, abgeschlossen, gestrichen
- Bei „gefährdet“ oder „blockiert“: Frage nach dem Hindernis und dem Plan zur Abhilfe

**Neu priorisieren**: Reihenfolge oder Priorität von Einträgen ändern
- Frage, was sich geändert hat (neue Informationen, andere Strategie, andere Ressourcen, Rückmeldungen aus der Kundschaft)
- Wende bei Bedarf ein Priorisierungsverfahren an. RICE, MoSCoW, ICE und Nutzen gegen Aufwand stehen unten unter **Priorisierungsverfahren**
- Zeige den Vergleich von vorher und nachher

**Zeitplan verschieben**: Termine von Einträgen ändern
- Frage nach dem Grund (geänderter Umfang, verspätete Abhängigkeit, knappe Ressourcen)
- Ermittle die Folgen für abhängige Einträge
- Weise auf Einträge hin, die über feste Fristen hinausrutschen

**Neue Roadmap erstellen**: Eine Roadmap von Grund auf anlegen
- Frage nach dem Zeitraum (Quartal, Halbjahr, Jahr)
- Frage nach dem gewünschten Format (Jetzt/Als Nächstes/Später, Quartalsspalten, an OKRs ausgerichtet), siehe unten **Roadmap-Formate**
- Erfasse die Liste der Vorhaben, die hineinsollen

### 3. Roadmap-Übersicht erstellen

Erstelle eine Roadmap-Ansicht mit:

#### Statusüberblick
Kurze Zusammenfassung: X Einträge in Arbeit, Y in diesem Zeitraum abgeschlossen, Z gefährdet.

#### Roadmap-Einträge
Zeige für jeden Eintrag:
- Name und Beschreibung in einer Zeile
- Status (im Plan / gefährdet / blockiert / abgeschlossen / nicht begonnen)
- Angestrebter Zeitraum oder Termin
- Zuständigkeit
- Wichtigste Abhängigkeiten

Gruppiere die Einträge:
- Nach Zeitraum (Jetzt / Als Nächstes / Später) oder nach Quartal, je nach Format
- Oder nach Thema oder Ziel, wenn die Person das vorzieht

#### Risiken und Abhängigkeiten
- Blockierte oder gefährdete Einträge mit Einzelheiten
- Teamübergreifende Abhängigkeiten und ihr Stand
- Einträge, deren feste Frist näher rückt

#### Änderungen in dieser Fassung
Fasse bei einer Aktualisierung einer vorhandenen Roadmap zusammen, was sich geändert hat:
- Hinzugefügte, entfernte oder neu priorisierte Einträge
- Verschobene Termine
- Geänderte Status

### 4. Nächste Schritte anbieten

Wenn die Roadmap steht:
- Biete an, sie für eine bestimmte Zielgruppe aufzubereiten (Kurzfassung für die Leitung, Einzelheiten für die Entwicklung, Fassung für die Kundschaft)
- Biete an, eine Mitteilung über die Änderungen der Roadmap zu entwerfen
- Ist ein Projektwerkzeug verbunden, biete an, den Status der Tickets zu aktualisieren

## Roadmap-Formate

### Jetzt / Als Nächstes / Später
Das einfachste und oft wirksamste Roadmap-Format:

- **Jetzt** (aktueller Sprint oder Monat): Zugesagte Arbeit. Umfang und Zeitplan sind recht sicher. Daran arbeitet das Team gerade.
- **Als Nächstes** (nächste 1-3 Monate): Geplante Arbeit. Das Was ist recht sicher, das genaue Wann weniger. Umfang und Priorität stehen fest, begonnen ist noch nichts.
- **Später** (3-6+ Monate): Die Richtung. Strategische Wetten und Chancen, die ihr verfolgen wollt, deren Umfang und Zeitpunkt aber offen sind.

Wann es passt: Für die meisten Teams, meistens. Besonders gut für die Kommunikation nach außen oder mit der Leitung, weil es keine falsche Termingenauigkeit vortäuscht.

### Quartalsthemen
Gliedere die Roadmap nach 2-3 Themen pro Quartal:

- Jedes Thema steht für ein strategisches Feld, in das investiert wird (z. B. „Reif für Großunternehmen“, „Aktivierung verbessern“, „Erweiterbarkeit der Plattform“)
- Führe unter jedem Thema die konkret geplanten Vorhaben auf
- Themen sollten sich den OKRs des Unternehmens oder Teams zuordnen lassen
- Mit diesem Format lässt sich leicht erklären, WARUM ihr baut, was ihr baut

Wann es passt: Wenn du zeigen musst, dass die Arbeit zur Strategie passt. Gut für Planungstreffen und die Kommunikation mit der Leitung.

### An OKRs ausgerichtete Roadmap
Ordne die Roadmap-Einträge direkt Zielen (Objectives) und Schlüsselergebnissen (Key Results) zu:

- Beginne mit den OKRs des Teams für den Zeitraum
- Führe unter jedem Schlüsselergebnis die Vorhaben auf, die diese Kennzahl bewegen sollen
- Nenne für jedes Vorhaben die erwartete Wirkung auf das Schlüsselergebnis
- So entsteht eine klare Verbindung zwischen dem, was ihr baut, und dem, was ihr messt

Wann es passt: Organisationen, die mit OKRs arbeiten. Gut, um für jedes Vorhaben ein klares Warum mit messbaren Ergebnissen sicherzustellen.

### Zeitstrahl und Gantt-Ansicht
Kalenderansicht mit Einträgen auf einem Zeitstrahl:

- Zeigt Beginn, Ende und Dauer
- Macht Paralleles und Aufeinanderfolgendes sichtbar
- Hilft, Ressourcenkonflikte zu erkennen
- Zeigt Abhängigkeiten zwischen Einträgen

Wann es passt: Umsetzungsplanung mit der Entwicklung. Terminkonflikte erkennen. NICHT gut für die Kommunikation nach außen (weckt Erwartungen an eine Genauigkeit, die es nicht gibt).

## Priorisierungsverfahren

### RICE-Wert
Bewerte jedes Vorhaben nach vier Dimensionen und berechne dann RICE = (Reichweite x Wirkung x Sicherheit) / Aufwand

- **Reichweite** (Reach): Wie viele Nutzende oder Kundinnen und Kunden betrifft das in einem bestimmten Zeitraum? Nimm konkrete Zahlen (z. B. „500 Nutzende pro Quartal“).
- **Wirkung** (Impact): Wie viel bewirkt das bei jeder erreichten Person? Bewerte auf einer Skala: 3 = sehr groß, 2 = groß, 1 = mittel, 0,5 = gering, 0,25 = minimal.
- **Sicherheit** (Confidence): Wie sicher sind die Schätzungen von Reichweite und Wirkung? 100 % = hoch (mit Daten belegt), 80 % = mittel (einige Belege), 50 % = niedrig (Bauchgefühl).
- **Aufwand** (Effort): Wie viele Personenmonate Arbeit? Rechne Entwicklung, Design und alle anderen Beteiligten ein.

Wann es passt: Wenn du eine Priorisierung mit Zahlen brauchst, die sich begründen lässt. Gut, um ein großes Backlog von Vorhaben zu vergleichen. Weniger gut für strategische Wetten, deren Wirkung schwer zu schätzen ist.

### MoSCoW
Teile die Einträge ein in Must have, Should have, Could have und Won't have:

- **Must have** (muss): Ohne diese Einträge ist die Roadmap gescheitert. Nicht verhandelbare Zusagen.
- **Should have** (sollte): Wichtig und erwartet, aber die Lieferung ist auch ohne sie tragfähig.
- **Could have** (könnte): Wünschenswert, aber klar nachrangig. Nur aufnehmen, wenn die Kapazität reicht.
- **Won't have** (diesmal nicht): In diesem Zeitraum ausdrücklich nicht enthalten. Der Klarheit wegen wichtig aufzuführen.

Wann es passt: Umfang eines Releases oder Quartals festlegen. Mit Beteiligten aushandeln, was hineinpasst. Gut, um Gespräche über Prioritäten zu erzwingen.

### ICE-Wert
Einfacher als RICE. Bewerte jeden Eintrag von 1-10 nach drei Dimensionen:

- **Wirkung** (Impact): Wie stark bewegt das die Zielkennzahl?
- **Sicherheit** (Confidence): Wie sicher ist die Schätzung der Wirkung?
- **Einfachheit** (Ease): Wie einfach ist die Umsetzung? (Gegenteil von Aufwand: höher = einfacher)

ICE-Wert = Wirkung x Sicherheit x Einfachheit

Wann es passt: Schnelle Priorisierung eines Backlogs von Funktionen. Gut für Produkte in einer frühen Phase oder wenn für RICE nicht genug Daten vorliegen.

### Matrix aus Nutzen und Aufwand
Ordne die Vorhaben in eine 2x2-Matrix ein:

- **Hoher Nutzen, geringer Aufwand** (schnelle Erfolge): Mach diese zuerst.
- **Hoher Nutzen, hoher Aufwand** (große Wetten): Plane sie sorgfältig. Sie sind die Investition wert, brauchen aber einen sauber abgesteckten Umfang.
- **Geringer Nutzen, geringer Aufwand** (Lückenfüller): Mach diese, wenn Kapazität frei ist.
- **Geringer Nutzen, hoher Aufwand** (Geldgräber): Lass sie bleiben. Nimm sie aus dem Backlog.

Wann es passt: Anschauliche Priorisierung in Planungsrunden des Teams. Gut, um ein gemeinsames Verständnis der Abwägungen zu schaffen.

## Abhängigkeiten erfassen

### Abhängigkeiten erkennen
Suche in diesen Kategorien nach Abhängigkeiten:

- **Technische Abhängigkeiten**: Funktion B braucht Vorarbeiten an der Infrastruktur aus Funktion A
- **Abhängigkeiten von Teams**: Die Funktion braucht Arbeit eines anderen Teams (Design, Plattform, Daten)
- **Externe Abhängigkeiten**: Warten auf eine Lieferfirma, ein Partnerunternehmen oder eine Anbindung von Dritten
- **Abhängigkeiten von Wissen**: Vor dem Start werden Ergebnisse aus Forschung oder Untersuchungen gebraucht
- **Abhängigkeiten in der Reihenfolge**: Funktion A muss ausgeliefert sein, bevor Funktion B beginnt (gemeinsamer Code, Ablauf für die Nutzenden)

### Mit Abhängigkeiten umgehen
- Führe alle Abhängigkeiten ausdrücklich in der Roadmap auf
- Gib jeder Abhängigkeit eine zuständige Person (wer sorgt dafür, dass sie aufgelöst wird?)
- Setze ein Datum „gebraucht bis“: Wann muss die Abhängigkeit für den abhängigen Eintrag gelöst sein?
- Plane um Abhängigkeiten herum Puffer ein. Sie sind die riskantesten Einträge jeder Roadmap.
- Weise früh auf Abhängigkeiten über Teamgrenzen hinweg hin. Sie brauchen Abstimmung.
- Halte einen Ausweichplan bereit: Was tut ihr, wenn sich die Abhängigkeit verspätet?

### Abhängigkeiten verringern
- Lässt sich eine einfachere Fassung bauen, die ohne die Abhängigkeit auskommt?
- Lässt sich mit einer vereinbarten Schnittstelle oder einem Mock parallel arbeiten?
- Lässt sich die Reihenfolge ändern, sodass die Abhängigkeit früher erledigt wird?
- Kann dein Team die Arbeit selbst übernehmen, damit die Abstimmung zwischen Teams entfällt?

## Kapazitätsplanung

### Kapazität schätzen
- Beginne mit der Zahl der Personen in der Entwicklung und dem Zeitraum
- Zieh bekannte Zeiten ab: Besprechungen, Rufbereitschaft, Vorstellungsgespräche, Feiertage, Urlaub
- Gängige Faustregel: In der Entwicklung fließen 60-70 % der Zeit in geplante Arbeit an Funktionen
- Berücksichtige die Einarbeitungszeit neuer Teammitglieder

### Kapazität verteilen
Eine gesunde Verteilung für die meisten Produktteams:

- **70 % geplante Funktionen**: Roadmap-Einträge, die strategische Ziele voranbringen
- **20 % technische Gesundheit**: Technische Schulden, Zuverlässigkeit, Leistung, gute Arbeitsbedingungen für die Entwicklung
- **10 % Ungeplantes**: Puffer für dringende Probleme, schnelle Erfolge und Anfragen anderer Teams

Passe die Anteile an die Lage des Teams an:
- Neues Produkt: mehr Arbeit an Funktionen, weniger an technischen Schulden
- Ausgereiftes Produkt: mehr Einsatz für technische Schulden und Zuverlässigkeit
- Nach einer Störung: mehr Zuverlässigkeit, weniger Funktionen
- Schnelles Wachstum: mehr Skalierbarkeit und Leistung

### Kapazität und Anspruch
- Übersteigen die Zusagen der Roadmap die Kapazität, muss etwas weichen
- Löse Kapazitätsprobleme nicht, indem du so tust, als könnten die Menschen mehr leisten. Löse sie, indem du den Umfang kürzt.
- Frage bei jeder Ergänzung der Roadmap: „Was fällt dafür weg?“
- Lieber weniger zusagen und zuverlässig liefern als zu viel zusagen und enttäuschen

## Änderungen der Roadmap mitteilen

### Wann sich die Roadmap ändert
Häufige Anlässe für Änderungen der Roadmap:
- Neue strategische Priorität der Leitung
- Rückmeldungen aus der Kundschaft oder Forschung, die Prioritäten verändern
- Technische Erkenntnisse, die Schätzungen verändern
- Verspätete Abhängigkeit eines anderen Teams
- Veränderte Ressourcen (das Team wächst oder schrumpft, eine Schlüsselperson geht)
- Schritt der Konkurrenz, der eine Antwort verlangt

### Wie du Änderungen mitteilst
1. **Änderung benennen**: Sage direkt, was sich ändert und warum
2. **Grund erklären**: Welche neue Information hat zu dieser Entscheidung geführt?
3. **Abwägung zeigen**: Was wurde zurückgestellt, um Platz zu schaffen? Oder was verspätet sich?
4. **Neuen Plan zeigen**: Aktualisierte Roadmap mit den Änderungen
5. **Folgen anerkennen**: Wen betrifft das und wie? Beteiligte, die mit zurückgestellten Einträgen gerechnet haben, müssen es direkt erfahren.

### Ständiges Umwerfen der Roadmap vermeiden
- Ändere die Roadmap nicht bei jeder neuen Information. Lege eine Schwelle für Änderungen fest.
- Bündele Aktualisierungen der Roadmap in einem natürlichen Rhythmus (monatlich, vierteljährlich), außer etwas ist wirklich dringend.
- Unterscheide „Änderung der Roadmap“ (strategische Neupriorisierung) von „Anpassung des Umfangs“ (normale Verfeinerung in der Umsetzung).
- Halte fest, wie oft sich die Roadmap ändert. Häufige Änderungen können auf eine unklare Strategie hinweisen, nicht auf gute Reaktionsfähigkeit.

## Ausgabeformat

Verwende ein klares, schnell erfassbares Format. Für Roadmap-Einträge eignen sich Tabellen. Schreibe den Status als Text: **Erledigt**, **Im Plan**, **Gefährdet**, **Blockiert**, **Nicht begonnen**.

## Tipps

- Eine Roadmap ist ein Mittel der Kommunikation, kein Projektplan. Bleib auf der richtigen Flughöhe: Themen und Ergebnisse, nicht einzelne Aufgaben.
- Frage beim Neupriorisieren immer, was sich geändert hat. Prioritäten sollten sich wegen neuer Informationen verschieben, nicht aus einer Laune heraus.
- Weise früh auf Kapazitätsprobleme hin. Enthält die Roadmap mehr Arbeit, als das Team schaffen kann, sag es.
- Abhängigkeiten sind das größte Risiko für Roadmaps. Mach sie ausdrücklich sichtbar.
- Bittet die Person, etwas hinzuzufügen, frage immer, was dafür wegfällt oder verschoben wird. Bei gegebener Kapazität ist eine Roadmap ein Nullsummenspiel.

<!-- Source: https://github.com/anthropics/knowledge-work-plugins at commit f25a35d97b8f776bae5361a19172c4d23b7694d6, product-management/skills/roadmap-update/SKILL.md.
     Licensed under the Apache License 2.0 (backend/app/skill_library/LICENSE of to-herd-cats-ai);
     translated into German and modified for to-herd-cats-ai (see backend/app/skill_library/NOTICE). -->
