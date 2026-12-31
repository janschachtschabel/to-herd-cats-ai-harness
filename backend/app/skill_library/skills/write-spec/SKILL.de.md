---
name: write-spec
description: 'Schreibt aus einer Problembeschreibung oder Idee eine Spezifikation oder ein Anforderungsdokument (PRD) für eine Funktion. Passt, wenn aus einer vagen Idee oder einem Wunsch der Kundschaft ein gegliedertes Dokument werden soll, wenn der Umfang einer Funktion mit Zielen und Nicht-Zielen abzustecken ist, wenn Erfolgskennzahlen und Abnahmekriterien fehlen oder wenn ein großes Vorhaben in Phasen zerlegt werden soll. Typische Anfragen: „Schreib eine Spezifikation für …“, „Erstelle ein PRD“, „Welche Anforderungen hat …?“, „Formuliere User Stories und Abnahmekriterien“.'
license: Apache-2.0
metadata:
  source: https://github.com/anthropics/knowledge-work-plugins
  commit: f25a35d97b8f776bae5361a19172c4d23b7694d6
  path: product-management/skills/write-spec/SKILL.md
  language: de
---

# Spezifikation schreiben

Schreibe eine Spezifikation für eine Funktion oder ein Anforderungsdokument (Product Requirements Document, PRD).

## Ablauf

### 1. Die Funktion verstehen

Frage die Person, was spezifiziert werden soll. Alles davon ist als Ausgangspunkt in Ordnung:
- Der Name einer Funktion („SSO-Unterstützung“)
- Eine Problembeschreibung („Großkunden fragen immer wieder nach zentraler Anmeldung“)
- Ein Wunsch der Kundschaft („Unsere Kundschaft möchte ihre Daten als CSV exportieren“)
- Eine vage Idee („Wir sollten etwas dagegen tun, dass so viele beim Einstieg abspringen“)

### 2. Zusammenhang klären

Frage die Person nach den folgenden Punkten. Führe ein Gespräch und stelle nicht alle Fragen auf einmal. Beginne mit den wichtigsten und schließe Lücken nach und nach:

- **Problem**: Welches Problem wird gelöst? Wer hat es?
- **Zielgruppe**: Welchem Segment oder welchen Segmenten dient die Funktion?
- **Erfolgskennzahlen**: Woran erkennen wir, dass es funktioniert hat?
- **Rahmenbedingungen**: Technische Grenzen, Zeitplan, rechtliche Vorgaben, Abhängigkeiten
- **Vorgeschichte**: Gab es schon einen Versuch? Gibt es bestehende Lösungen?

### 3. Zusammenhang aus angebundenen Werkzeugen holen

Wenn **deine Aufgabenverwaltung** angebunden ist:
- Suche nach verwandten Tickets, Epics oder Funktionen
- Übernimm vorhandene Anforderungen oder Abnahmekriterien
- Ermittle Abhängigkeiten von anderen Aufgaben

Wenn **deine Wissensbasis** angebunden ist:
- Suche nach verwandten Untersuchungen, früheren Spezifikationen oder Entwurfsdokumenten
- Übernimm passende Erkenntnisse aus der Nutzerforschung
- Finde zugehörige Besprechungsnotizen oder festgehaltene Entscheidungen

Wenn **dein Gestaltungswerkzeug** angebunden ist:
- Ziehe zugehörige Mockups, Wireframes oder Entwurfsstudien heran
- Suche im Designsystem nach Komponenten, die für die Funktion wichtig sind

Sind diese Werkzeuge nicht angebunden, arbeite allein mit dem, was die Person dir gibt. Bitte sie nicht, Werkzeuge anzubinden, sondern mach mit den vorhandenen Informationen weiter.

### 4. PRD schreiben

Erstelle ein gegliedertes PRD mit diesen Abschnitten. Was in jeden Abschnitt gehört, steht ausführlich unten unter **Aufbau des PRD**.

- **Problembeschreibung**: Das Problem, wen es betrifft und was es kostet, es nicht zu lösen (2-3 Sätze)
- **Ziele**: 3-5 konkrete, messbare Ergebnisse, die an Kennzahlen der Nutzung oder des Geschäfts hängen
- **Nicht-Ziele**: 3-5 Dinge, die ausdrücklich nicht dazugehören, jeweils kurz begründet
- **User Stories**: Übliche Form („Als [Rolle] möchte ich [Fähigkeit], damit [Nutzen]“), nach Persona geordnet
- **Anforderungen**: Eingeteilt in Muss (P0), Wünschenswert (P1) und Spätere Überlegungen (P2), jeweils mit Abnahmekriterien
- **Erfolgskennzahlen**: Frühindikatoren (ändern sich schnell) und Spätindikatoren (ändern sich mit der Zeit), mit konkreten Zielwerten
- **Offene Fragen**: Ungeklärte Fragen mit der Angabe, wer sie beantworten muss (Entwicklung, Gestaltung, Recht, Daten)
- **Überlegungen zum Zeitplan**: Feste Fristen, Abhängigkeiten und Phasen

### 5. Prüfen und überarbeiten

Wenn das PRD steht:
- Frage die Person, ob Abschnitte angepasst werden sollen
- Biete an, einzelne Abschnitte zu vertiefen
- Biete weitere Unterlagen an (Briefing für die Gestaltung, Aufteilung in Entwicklungstickets, Kurzvorstellung für Beteiligte)

## Aufbau des PRD

### Problembeschreibung
- Beschreibe das Problem in 2-3 Sätzen
- Wer hat dieses Problem und wie oft?
- Was kostet es, das Problem nicht zu lösen (Ärger für die Betroffenen, Folgen fürs Geschäft, Risiko im Wettbewerb)?
- Stütze dich auf Belege: Nutzerforschung, Supportdaten, Kennzahlen oder Rückmeldungen der Kundschaft

### Ziele
- 3-5 konkrete, messbare Ergebnisse, die diese Funktion erreichen soll
- Jedes Ziel soll die Frage beantworten: „Woran erkennen wir, dass es gelungen ist?“
- Unterscheide Ziele für die Nutzenden (was sie davon haben) und Ziele fürs Geschäft (was das Unternehmen davon hat)
- Ziele beschreiben Wirkungen, nicht Lieferungen („Zeit bis zum ersten Nutzen um 50 % senken“, nicht „Einrichtungsassistenten bauen“)

### Nicht-Ziele
- 3-5 Dinge, die diese Funktion ausdrücklich NICHT leisten wird
- Angrenzende Fähigkeiten, die nicht zu dieser Version gehören
- Erkläre zu jedem Nicht-Ziel kurz, warum es nicht dazugehört (zu wenig Wirkung, zu komplex, eigenes Vorhaben, zu früh)
- Nicht-Ziele verhindern, dass der Umfang während der Umsetzung schleichend wächst, und klären die Erwartungen der Beteiligten

### User Stories
Schreibe User Stories in der üblichen Form: „Als [Rolle] möchte ich [Fähigkeit], damit [Nutzen]“

Hinweise:
- Die Rolle soll genau genug sein, um etwas auszusagen („Administration eines Großunternehmens“ statt nur „nutzende Person“)
- Die Fähigkeit beschreibt, was erreicht werden soll, nicht wie
- Der Nutzen erklärt das „Warum“: Welchen Wert bringt es?
- Berücksichtige Sonderfälle: Fehlerzustände, leere Zustände, Grenzwerte
- Nimm verschiedene Rollen auf, wenn die Funktion mehreren Personas dient
- Ordne nach Priorität, die wichtigsten Stories zuerst

Beispiel:
- „Als Teamadministration möchte ich SSO für meine Organisation einrichten, damit sich alle im Team mit ihren Firmenzugangsdaten anmelden können“
- „Als Teammitglied möchte ich automatisch zur SSO-Anmeldung meiner Firma weitergeleitet werden, damit ich mir kein eigenes Passwort merken muss“
- „Als Teamadministration möchte ich sehen, wer sich bereits über SSO angemeldet hat, damit ich prüfen kann, ob die Einführung funktioniert“

### Anforderungen

**Muss (P0)**: Ohne diese Punkte kann die Funktion nicht ausgeliefert werden. Sie bilden die kleinste brauchbare Fassung. Frage: „Löst die Funktion das Kernproblem noch, wenn wir das streichen?“ Lautet die Antwort nein, ist es P0.

**Wünschenswert (P1)**: Verbessert das Erlebnis deutlich, aber der Kernfall funktioniert auch ohne. Diese Punkte folgen oft kurz nach dem Start.

**Spätere Überlegungen (P2)**: Gehört ausdrücklich nicht zu Version 1, der Entwurf soll es aber später ermöglichen. Wer das festhält, vermeidet Architekturentscheidungen, die es später unbeabsichtigt erschweren.

Für jede Anforderung:
- Beschreibe das erwartete Verhalten klar und eindeutig
- Nenne Abnahmekriterien (siehe unten)
- Vermerke technische Überlegungen oder Grenzen
- Kennzeichne Abhängigkeiten von anderen Teams oder Systemen

### Offene Fragen
- Fragen, die vor oder während der Umsetzung beantwortet werden müssen
- Gib zu jeder an, wer sie beantworten soll (Entwicklung, Gestaltung, Recht, Daten, weitere Beteiligte)
- Trenne blockierende Fragen (vor Beginn zu klären) von nicht blockierenden (während der Umsetzung zu klären)

### Überlegungen zum Zeitplan
- Feste Fristen (vertragliche Zusagen, Veranstaltungen, gesetzliche Stichtage)
- Abhängigkeiten von Arbeiten oder Veröffentlichungen anderer Teams
- Vorschlag für Phasen, wenn die Funktion für eine Veröffentlichung zu groß ist

## User Stories schreiben

Gute User Stories sind:
- **Unabhängig**: Lassen sich für sich entwickeln und ausliefern
- **Verhandelbar**: Über Einzelheiten kann man sprechen, die Story ist kein Vertrag
- **Wertvoll**: Bringen den Nutzenden etwas (nicht nur dem Team)
- **Schätzbar**: Das Team kann den Aufwand grob schätzen
- **Klein**: In einem Sprint oder einer Iteration zu schaffen
- **Prüfbar**: Es gibt einen klaren Weg festzustellen, ob es funktioniert

### Häufige Fehler bei User Stories
- Zu vage: „Als nutzende Person möchte ich, dass das Produkt schneller ist“. Was genau soll schneller sein?
- Gibt die Lösung vor: „Als nutzende Person möchte ich ein Auswahlmenü“. Beschreibe den Bedarf, nicht das Bedienelement
- Kein Nutzen: „Als nutzende Person möchte ich auf eine Schaltfläche klicken“. Warum? Was wird damit erreicht?
- Zu groß: „Als nutzende Person möchte ich mein Team verwalten“. Zerlege das in einzelne Fähigkeiten
- Blick nach innen: „Als Entwicklungsteam möchten wir die Datenbank umbauen“. Das ist eine Aufgabe, keine User Story

## Anforderungen einordnen

### MoSCoW-Methode
- **Must have (Muss)**: Ohne diese Punkte ist die Funktion nicht brauchbar. Nicht verhandelbar.
- **Should have (Soll)**: Wichtig, aber für den Start nicht entscheidend. Folgt mit hoher Priorität kurz danach.
- **Could have (Kann)**: Wünschenswert, wenn Zeit bleibt. Ein Verzicht verzögert die Auslieferung nicht.
- **Won't have (diesmal nicht)**: Gehört ausdrücklich nicht dazu. Kommt für spätere Versionen vielleicht wieder infrage.

### Tipps zum Einordnen
- Sei bei P0 streng. Je knapper die Muss-Liste, desto schneller könnt ihr ausliefern und lernen.
- Wenn alles P0 ist, ist nichts P0. Hinterfrage jedes Muss: „Würden wir ohne das wirklich nicht ausliefern?“
- P1 sind Dinge, von denen ihr überzeugt seid, sie bald zu bauen, keine Wunschliste.
- P2 ist eine Versicherung für die Architektur: Diese Punkte lenken Entwurfsentscheidungen, auch wenn ihr sie jetzt nicht baut.

## Erfolgskennzahlen festlegen

### Frühindikatoren
Kennzahlen, die sich nach dem Start schnell ändern (Tage bis Wochen):
- **Annahmequote**: % der infrage kommenden Personen, die die Funktion ausprobieren
- **Aktivierungsquote**: % der Personen, die die Kernaktion abschließen
- **Erledigungsquote**: % der Personen, die ihr Ziel erreichen
- **Bearbeitungsdauer**: Wie lange der Kernablauf dauert
- **Fehlerquote**: Wie oft Personen auf Fehler oder in Sackgassen stoßen
- **Nutzungshäufigkeit**: Wie oft Personen die Funktion wieder verwenden

### Spätindikatoren
Kennzahlen, die sich erst mit der Zeit entwickeln (Wochen bis Monate):
- **Wirkung auf die Bindung**: Bleiben durch diese Funktion mehr Personen dabei?
- **Wirkung auf den Umsatz**: Führt sie zu höheren Tarifen, Ausbau oder neuem Umsatz?
- **Veränderung von NPS und Zufriedenheit**: Verbessert sie, wie das Produkt wahrgenommen wird?
- **Weniger Supportanfragen**: Entlastet sie den Support?
- **Gewinnquote im Wettbewerb**: Hilft sie, mehr Aufträge zu gewinnen?

### Zielwerte setzen
- Zielwerte sind konkret: „50 % Annahme innerhalb von 30 Tagen“, nicht „hohe Annahme“
- Leite Zielwerte aus vergleichbaren Funktionen, Branchenwerten oder ausdrücklichen Annahmen ab
- Lege eine Schwelle für „Erfolg“ und ein ehrgeizigeres Ziel fest
- Bestimme, wie gemessen wird: welches Werkzeug, welche Abfrage, welcher Zeitraum
- Gib an, wann ausgewertet wird: 1 Woche, 1 Monat, 1 Quartal nach dem Start

## Abnahmekriterien

Schreibe Abnahmekriterien in der Form Angenommen/Wenn/Dann (Given/When/Then) oder als Checkliste:

**Angenommen/Wenn/Dann**:
- Angenommen, [Voraussetzung oder Zusammenhang]
- Wenn [Handlung der Person]
- Dann [erwartetes Ergebnis]

Beispiel:
- Angenommen, die Administration hat SSO für ihre Organisation eingerichtet
- Wenn ein Teammitglied die Anmeldeseite öffnet
- Dann wird es automatisch zum SSO-Anbieter der Organisation weitergeleitet

**Als Checkliste**:
- [ ] Die Administration kann in den Einstellungen der Organisation die URL des SSO-Anbieters eintragen
- [ ] Teammitglieder sehen auf der Anmeldeseite die Schaltfläche „Mit SSO anmelden“
- [ ] Die Anmeldung über SSO legt ein neues Konto an, wenn noch keines besteht
- [ ] Die Anmeldung über SSO wird mit dem bestehenden Konto verknüpft, wenn die E-Mail-Adresse übereinstimmt
- [ ] Fehlgeschlagene SSO-Versuche zeigen eine verständliche Fehlermeldung

### Tipps für Abnahmekriterien
- Decke den Normalfall, Fehlerfälle und Sonderfälle ab
- Beschreibe das erwartete Verhalten genau, nicht die Umsetzung
- Nimm auch auf, was NICHT passieren darf (negative Testfälle)
- Jedes Kriterium soll für sich prüfbar sein
- Vermeide mehrdeutige Wörter wie „schnell“, „benutzerfreundlich“, „intuitiv“. Lege fest, was sie konkret bedeuten

## Umfang steuern

### Schleichendes Wachstum erkennen
Der Umfang wächst schleichend (Scope Creep), wenn:
- Nach der Freigabe der Spezifikation immer neue Anforderungen dazukommen
- Sich „kleine“ Ergänzungen zu einem deutlich größeren Vorhaben summieren
- Das Team Funktionen baut, um die niemand gebeten hat („wenn wir schon dabei sind …“)
- Der Starttermin sich verschiebt, ohne dass der Umfang ausdrücklich neu festgelegt wird
- Beteiligte Anforderungen hinzufügen, ohne etwas zu streichen

### Schleichendes Wachstum verhindern
- Schreibe in jede Spezifikation ausdrückliche Nicht-Ziele
- Verlange, dass bei jeder Erweiterung etwas anderes entfällt oder der Zeitplan verlängert wird
- Trenne in der Spezifikation klar zwischen „Version 1“ und „Version 2“
- Prüfe die Spezifikation an der ursprünglichen Problembeschreibung: Dient ihr alles?
- Begrenze Untersuchungen zeitlich: „Wenn wir X nicht in 2 Tagen klären, streichen wir es“
- Führe einen „Themenspeicher“ für gute Ideen, die nicht zum Umfang gehören

## Form des Ergebnisses

Verwende Markdown mit klaren Überschriften. Das Dokument soll sich überfliegen lassen: Wer wenig Zeit hat, soll das Wesentliche schon aus Überschriften und fettem Text erfassen.

## Tipps

- Beziehe beim Umfang klar Stellung. Eine knappe, genau abgegrenzte Spezifikation ist besser als eine ausufernde, vage.
- Ist die Idee für eine Spezifikation zu groß, schlage Phasen vor und spezifiziere die erste.
- Erfolgskennzahlen sind konkret und messbar, nicht vage („Nutzungserlebnis verbessern“).
- Nicht-Ziele sind so wichtig wie Ziele. Sie verhindern, dass der Umfang während der Umsetzung schleichend wächst.
- Offene Fragen sollen wirklich offen sein. Nimm keine auf, die du aus dem Zusammenhang selbst beantworten kannst.

<!-- Source: https://github.com/anthropics/knowledge-work-plugins at commit f25a35d97b8f776bae5361a19172c4d23b7694d6, product-management/skills/write-spec/SKILL.md.
     Licensed under the Apache License 2.0 (backend/app/skill_library/LICENSE of to-herd-cats-ai);
     translated into German and modified for to-herd-cats-ai (see backend/app/skill_library/NOTICE). -->
