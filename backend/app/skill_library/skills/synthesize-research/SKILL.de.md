---
name: synthesize-research
description: 'Verdichtet Nutzerforschung aus Interviews, Umfragen und Rückmeldungen zu strukturierten Erkenntnissen. Passt, wenn ein Stapel Interviewnotizen, Umfrageantworten oder Support-Tickets ausgewertet werden soll, wenn Themen herauszuarbeiten und Erkenntnisse nach Häufigkeit und Wirkung zu ordnen sind oder wenn aus rohen Rückmeldungen Empfehlungen für die Roadmap werden sollen. Typische Anfragen: „Werte diese Interviews aus“, „Was sagen uns die Umfrageergebnisse?“, „Fasse das Kundenfeedback zusammen“, „Welche Themen stecken in den Tickets?“.'
license: Apache-2.0
metadata:
  source: https://github.com/anthropics/knowledge-work-plugins
  commit: f25a35d97b8f776bae5361a19172c4d23b7694d6
  path: product-management/skills/synthesize-research/SKILL.md
  language: de
---

# Nutzerforschung auswerten

Verdichte Nutzerforschung aus mehreren Quellen zu strukturierten Erkenntnissen und Empfehlungen.

## Ablauf

### 1. Material zusammentragen

Nimm Forschungsmaterial in jeder Kombination an:
- **Eingefügter Text**: Interviewnotizen, Transkripte, Umfrageantworten, Rückmeldungen
- **Hochgeladene Dateien**: Forschungsberichte, Tabellen, Zusammenfassungen von Aufzeichnungen
- **Deine Wissensdatenbank** (falls verbunden): Suche nach Forschungsberichten, Interviewnotizen und Umfrageergebnissen
- **Dein Werkzeug für Nutzerfeedback** (falls verbunden): Rufe aktuelle Support-Tickets, Funktionswünsche und Fehlermeldungen ab
- **Deine Produktanalyse** (falls verbunden): Rufe Nutzungsdaten, Funnel-Kennzahlen und Verhaltensdaten ab
- **Dein Werkzeug für Besprechungstranskripte** (falls verbunden): Rufe Interviewaufzeichnungen, Zusammenfassungen von Besprechungen und Gesprächsnotizen ab

Frage die Person, was vorliegt:
- Welche Art von Forschung? (Interviews, Umfragen, Usability-Tests, Analysedaten, Support-Tickets, Notizen aus Vertriebsgesprächen)
- Wie viele Quellen oder Teilnehmende?
- Gibt es eine bestimmte Frage oder Hypothese, die untersucht wird?
- Welche Entscheidungen soll diese Forschung stützen?

### 2. Material aufbereiten

Halte aus jeder Quelle fest:
- **Zentrale Beobachtungen**: Was haben die Nutzenden gesagt, getan oder erlebt?
- **Zitate**: Wörtliche Zitate, die wichtige Punkte veranschaulichen
- **Verhalten**: Was die Nutzenden tatsächlich getan haben (im Unterschied zu dem, was sie nach eigener Aussage tun)
- **Probleme**: Ärgernisse, Behelfslösungen und unerfüllte Bedürfnisse
- **Positive Signale**: Was gut funktioniert, Momente der Begeisterung
- **Kontext**: Nutzersegment, Anwendungsfall, Erfahrungsstand

### 3. Themen und Muster erkennen

Arbeite mit thematischer Analyse. Ausführliche Hinweise zu thematischer Analyse, Affinitätsdiagramm und Triangulation stehen unten unter **Methodik der Forschungsauswertung**.

Fasse Beobachtungen zu Themen zusammen, zähle, wie viele Teilnehmende sie betreffen, und schätze die Schwere der Auswirkungen ein. Halte Widersprüche und Überraschungen fest.

Erstelle eine Prioritätenmatrix:
- **Häufig + große Wirkung**: Erkenntnisse mit höchster Priorität
- **Selten + große Wirkung**: Wichtig für bestimmte Segmente
- **Häufig + geringe Wirkung**: Verbesserungen, die den Alltag erleichtern
- **Selten + geringe Wirkung**: Festhalten, aber zurückstellen

### 4. Auswertung erstellen

Erstelle eine strukturierte Auswertung:

#### Überblick über die Forschung
- Methodik: welche Arten von Forschung, wie viele Teilnehmende oder Quellen
- Forschungsfrage(n): was herausgefunden werden sollte
- Zeitraum: wann die Forschung stattgefunden hat

#### Zentrale Erkenntnisse
Für jede wichtige Erkenntnis (strebe 5-8 an):
- **Aussage**: Ein klarer Satz, der die Erkenntnis beschreibt
- **Belege**: Stützende Zitate, Datenpunkte oder Beobachtungen (mit Quellenangabe)
- **Häufigkeit**: Wie viele Teilnehmende oder Quellen die Erkenntnis stützen
- **Wirkung**: Wie stark sie das Nutzungserlebnis oder das Geschäft beeinflusst
- **Sicherheit**: Hoch (starke Belege), Mittel (deutliche Hinweise), Niedrig (erstes Signal)

Ordne die Erkenntnisse nach Priorität (Häufigkeit x Wirkung).

#### Nutzersegmente und Personas
Wenn die Forschung klar unterscheidbare Nutzersegmente zeigt:
- Name und Beschreibung des Segments
- Wesentliche Merkmale und Verhaltensweisen
- Besondere Bedürfnisse und Probleme
- Geschätzte Größe, falls Daten vorliegen

#### Chancenfelder
Leite aus den Erkenntnissen Chancenfelder ab:
- Welche Bedürfnisse sind nicht oder nur unzureichend erfüllt?
- Wo reichen die heutigen Lösungen nicht aus?
- Welche neuen Möglichkeiten würden Nutzen schaffen?
- Geordnet nach möglicher Wirkung

#### Empfehlungen
Konkrete, umsetzbare Empfehlungen:
- Was gebaut, geändert oder weiter untersucht werden sollte
- Mit Bezug auf bestimmte Erkenntnisse
- Geordnet nach Wirkung und Machbarkeit

#### Offene Fragen
Was die Forschung nicht beantwortet hat:
- Wissenslücken
- Bereiche, die weiter untersucht werden müssen
- Vorschläge für anschließende Forschungsmethoden

### 5. Prüfen und ausbauen

Wenn die Auswertung steht:
- Frage, ob einzelne Erkenntnisse mehr Tiefe oder eine andere Darstellung brauchen
- Biete an, bestimmte Unterlagen zu erstellen: Persona-Beschreibungen, Übersichten der Chancenfelder, Präsentationen der Ergebnisse
- Biete an, für offene Fragen einen Plan für weitere Forschung zu erstellen
- Biete an, die Folgen für das Produkt zu entwerfen (wie die Erkenntnisse die Roadmap beeinflussen sollten)

## Methodik der Forschungsauswertung

### Thematische Analyse
Das Kernverfahren, um qualitative Forschung zu verdichten:

1. **Einlesen**: Lies alle Daten durch. Verschaffe dir einen Gesamteindruck, bevor du etwas codierst.
2. **Erstes Codieren**: Geh die Daten systematisch durch. Versieh jede Beobachtung, jedes Zitat und jeden Datenpunkt mit beschreibenden Codes. Sei dabei großzügig: Codes lassen sich später leichter zusammenlegen als aufteilen.
3. **Themen entwickeln**: Fasse verwandte Codes zu möglichen Themen zusammen. Ein Thema erfasst etwas Wichtiges an den Daten im Hinblick auf die Forschungsfrage.
4. **Themen überprüfen**: Halte die Themen gegen die Daten. Ist jedes Thema ausreichend belegt? Grenzen sich die Themen voneinander ab? Ergeben sie zusammen ein stimmiges Bild?
5. **Themen schärfen**: Definiere und benenne jedes Thema klar. Beschreibe in 1-2 Sätzen, was es erfasst.
6. **Bericht**: Schreibe die Themen als Erkenntnisse mit Belegen auf.

### Affinitätsdiagramm
Ein gemeinschaftliches Verfahren, um Beobachtungen zu gruppieren:

1. **Beobachtungen festhalten**: Schreibe jede einzelne Beobachtung, jedes Zitat und jeden Datenpunkt auf eine eigene Notiz
2. **Gruppieren**: Lege verwandte Notizen nach Ähnlichkeit zusammen. Lege keine Kategorien vorab fest, sondern lass sie aus den Daten entstehen.
3. **Gruppen benennen**: Gib jeder Gruppe einen beschreibenden Namen, der das Gemeinsame trifft
4. **Gruppen ordnen**: Fasse Gruppen zu übergeordneten Gruppen zusammen, wenn sich Muster zeigen
5. **Themen erkennen**: Die Gruppen und ihre Beziehungen machen die zentralen Themen sichtbar

**Tipps zum Affinitätsdiagramm**:
- Eine Beobachtung pro Notiz. Fasse nicht mehrere Erkenntnisse zusammen.
- Verschiebe Notizen frei zwischen den Gruppen. Die erste Einteilung ist selten die beste.
- Wird eine Gruppe zu groß, enthält sie wahrscheinlich mehrere Themen. Teile sie auf.
- Ausreißer sind interessant. Zwinge nicht jede Beobachtung in eine Gruppe.
- Das Gruppieren selbst ist so wertvoll wie das Ergebnis. Es schafft ein gemeinsames Verständnis.

### Triangulation
Stütze Erkenntnisse, indem du mehrere Datenquellen kombinierst:

- **Methodentriangulation**: Gleiche Frage, verschiedene Methoden (Interviews + Umfrage + Analysedaten)
- **Quellentriangulation**: Gleiche Methode, verschiedene Teilnehmende oder Segmente
- **Zeitliche Triangulation**: Gleiche Beobachtung zu verschiedenen Zeitpunkten

Eine Erkenntnis, die mehrere Quellen und Methoden stützen, ist viel belastbarer als eine aus einer einzigen Quelle. Widersprechen sich Quellen, ist das aufschlussreich: Dahinter können verschiedene Nutzersegmente oder Kontexte stecken.

## Interviewnotizen auswerten

### Erkenntnisse aus Interviewnotizen gewinnen
Halte für jedes Interview fest:

**Beobachtungen**: Was hat die teilnehmende Person nach eigener Schilderung getan, erlebt oder empfunden?
- Unterscheide Verhalten (was sie tut) von Einstellungen (was sie denkt oder fühlt)
- Notiere den Kontext: wann, wo, mit wem, wie oft
- Markiere Behelfslösungen. Hinter ihnen stecken unerfüllte Bedürfnisse.

**Wörtliche Zitate**: Aussagen im Wortlaut, die einen Punkt besonders gut veranschaulichen
- Gute Zitate sind konkret und lebendig, nicht allgemein
- Ordne sie einem Teilnehmertyp zu, keinem Namen: „Administration in einem Großunternehmen, Team mit 200 Personen“, nicht „Sarah“
- Ein Zitat ist ein Beleg, keine Erkenntnis. Die Erkenntnis ist deine Deutung dessen, was das Zitat bedeutet.

**Verhalten und geäußerte Vorlieben**: Was Menschen TUN, unterscheidet sich oft von dem, was sie nach eigener AUSSAGE wollen
- Beobachtetes Verhalten ist ein stärkerer Beleg als geäußerte Vorlieben
- Wenn eine teilnehmende Person sagt „Ich will Funktion X“, ihr Arbeitsablauf aber zeigt, dass sie ähnliche Funktionen nie nutzt, halte den Widerspruch fest
- Achte auf Vorlieben, die sich im tatsächlichen Verhalten zeigen

**Hinweise auf die Dringlichkeit**: Wie wichtig ist das der teilnehmenden Person?
- Emotionale Sprache: Ärger, Begeisterung, Resignation
- Häufigkeit: Wie oft tritt das Problem bei ihr auf?
- Behelfslösungen: Wie viel Aufwand treibt sie, um das Problem zu umgehen?
- Auswirkung: Welche Folgen hat es, wenn etwas schiefgeht?

### Interviewübergreifende Analyse
Wenn die einzelnen Interviews ausgewertet sind:
- Suche nach Mustern: Welche Beobachtungen tauchen bei mehreren Teilnehmenden auf?
- Notiere die Häufigkeit: Wie viele Teilnehmende haben das jeweilige Thema erwähnt?
- Erkenne Segmente: Zeigen verschiedene Arten von Nutzenden verschiedene Muster?
- Mache Widersprüche sichtbar: Wo sind sich die Teilnehmenden uneinig? Das weist oft auf bedeutsame Segmente hin.
- Finde Überraschungen: Was hat deine bisherigen Annahmen infrage gestellt?

## Umfragedaten deuten

### Quantitative Umfrageauswertung
- **Rücklaufquote**: Wie repräsentativ ist die Stichprobe? Eine niedrige Rücklaufquote kann die Ergebnisse verzerren.
- **Verteilung**: Sieh dir die Form der Antworten an, nicht nur die Mittelwerte. Eine zweigipflige Verteilung (viele 1er und 5er) sagt etwas anderes aus als eine Normalverteilung (viele 3er).
- **Segmentierung**: Schlüssele die Antworten nach Nutzersegment auf. Gesamtwerte können wichtige Unterschiede verdecken.
- **Statistische Signifikanz**: Sei bei kleinen Stichproben vorsichtig, aus kleinen Unterschieden Schlüsse zu ziehen.
- **Vergleichswerte**: Wie stehen die Werte im Vergleich zum Branchendurchschnitt oder zu früheren Umfragen?

### Auswertung offener Antworten
- Behandle offene Antworten wie kleine Interviewnotizen
- Codiere jede Antwort mit Themen
- Zähle, wie häufig die Themen in den Antworten vorkommen
- Wähle zu jedem Thema repräsentative Zitate aus
- Achte auf Themen, die in den offenen Antworten auftauchen, aber nicht in den vorgegebenen Fragen. An diese Fragen hatte vorher niemand gedacht.

### Häufige Fehler bei der Umfrageauswertung
- Mittelwerte ohne Verteilung berichten. Ein Mittelwert von 3,5 kann bedeuten, dass alle lauwarm urteilen oder dass die Hälfte begeistert und die Hälfte verärgert ist.
- Verzerrung durch fehlende Antworten übersehen. Wer nicht geantwortet hat, kann sich systematisch von den anderen unterscheiden.
- Kleine Unterschiede überdeuten. Eine Änderung des NPS um 0,1 Punkte ist Rauschen, kein Signal.
- Likert-Skalen wie Intervalldaten behandeln. Der Abstand zwischen „Stimme voll zu“ und „Stimme zu“ ist nicht unbedingt derselbe wie zwischen „Stimme zu“ und „Neutral“.
- In Kreuztabellen Korrelation mit Ursache verwechseln.

## Qualitative und quantitative Erkenntnisse verbinden

### Der Kreislauf aus qualitativer und quantitativer Forschung
- **Zuerst qualitativ**: Interviews und Beobachtung zeigen, WAS geschieht und WARUM. Sie liefern Hypothesen.
- **Quantitative Überprüfung**: Umfragen und Analysedaten zeigen, WIE STARK und WIE VIELE. Sie prüfen Hypothesen im großen Maßstab.
- **Qualitative Vertiefung**: Kehre zu qualitativen Methoden zurück, um unerwartete quantitative Ergebnisse zu verstehen.

### Wege der Verbindung
- Nutze quantitative Daten, um qualitative Erkenntnisse zu gewichten. Ein Thema aus Interviews ist wichtiger, wenn Nutzungsdaten zeigen, dass es viele Nutzende betrifft.
- Nutze qualitative Daten, um quantitative Auffälligkeiten zu erklären. Eine sinkende Kundenbindung ist eine Zahl; Interviews zeigen, dass eine verwirrende Änderung beim Einstieg dahintersteckt.
- Stelle verbundene Belege vor: „47 % der Befragten berichten von Schwierigkeiten mit X (Umfrage), und Interviews zeigen, dass Y der Grund ist (qualitative Erkenntnis).“

### Wenn sich Quellen widersprechen
- Quantitative und qualitative Quellen können Verschiedenes erzählen. Das ist ein Signal, kein Fehler.
- Prüfe, ob der Widerspruch daher kommt, dass verschiedene Gruppen gemessen wurden
- Prüfe, ob sich geäußerte Vorlieben (Umfrage) vom tatsächlichen Verhalten (Analysedaten) unterscheiden
- Prüfe, ob die quantitative Frage wirklich das erfasst hat, was du annimmst
- Berichte den Widerspruch ehrlich und untersuche ihn weiter, statt dich für eine Quelle zu entscheiden

## Personas aus der Forschung entwickeln

### Belegte Personas erstellen
Personas sollen aus Forschungsdaten entstehen, nicht aus der Vorstellung:

1. **Verhaltensmuster erkennen**: Suche unter den Teilnehmenden nach Gruppen mit ähnlichem Verhalten, ähnlichen Zielen und ähnlichem Kontext
2. **Unterscheidungsmerkmale festlegen**: Welche Dimensionen trennen eine Gruppe von einer anderen? (z. B. Unternehmensgröße, technische Kenntnisse, Nutzungshäufigkeit, wichtigster Anwendungsfall)
3. **Persona-Profile erstellen**: Für jede Verhaltensgruppe:
   - Name und kurze Beschreibung
   - Wesentliche Verhaltensweisen und Ziele
   - Probleme und Bedürfnisse
   - Kontext (Rolle, Unternehmen, eingesetzte Werkzeuge)
   - Repräsentative Zitate
4. **Mit Daten prüfen**: Lässt sich die Größe jedes Persona-Segments mit quantitativen Daten bestimmen?

### Persona-Vorlage
```
[Name der Persona]: [Beschreibung in einer Zeile]

Wer das ist:
- Rolle, Art und Größe des Unternehmens, Erfahrungsstand
- Wie die Person das Produkt gefunden hat und eingestiegen ist

Was die Person erreichen will:
- Wichtigste Ziele und Aufgaben (Jobs to be done)
- Woran sie Erfolg misst

Wie die Person das Produkt nutzt:
- Häufigkeit und Tiefe der Nutzung
- Wichtigste Arbeitsabläufe und genutzte Funktionen
- Werkzeuge, die sie neben diesem Produkt nutzt

Wichtigste Probleme:
- Die 3 größten Ärgernisse oder unerfüllten Bedürfnisse
- Behelfslösungen, die sie sich geschaffen hat

Worauf die Person Wert legt:
- Was ihr an einer Lösung am wichtigsten ist
- Was sie zum Wechseln oder Kündigen bewegen würde

Repräsentative Zitate:
- 2-3 wörtliche Zitate, die die Sicht dieser Persona wiedergeben
```

### Häufige Fehler bei Personas
- Demografische Personas: über Alter, Geschlecht oder Wohnort statt über Verhalten definiert. Verhalten sagt Produktbedürfnisse besser voraus als Demografie.
- Zu viele Personas: 3-5 sind ideal. Mit mehr lässt sich nicht mehr arbeiten.
- Erfundene Personas: aus Annahmen statt aus Forschungsdaten entstanden.
- Starre Personas: nie aktualisiert, obwohl sich Produkt und Markt weiterentwickeln.
- Personas ohne Folgen: Eine Persona, die keine Produktentscheidung verändert, ist nutzlos.

## Größe von Chancen einschätzen

### Größe einer Chance schätzen
Schätze für jede Erkenntnis und jedes Chancenfeld:

- **Erreichbare Nutzende**: Wie viele würden davon profitieren? Stütze die Schätzung auf Produktanalyse, Umfragedaten oder Marktdaten.
- **Häufigkeit**: Wie oft haben die Betroffenen das Problem? (Täglich, wöchentlich, monatlich, einmalig)
- **Schwere**: Wie stark beeinträchtigt das Problem die Betroffenen, wenn es auftritt? (Blockiert die Arbeit, deutliches Hindernis, kleines Ärgernis)
- **Zahlungsbereitschaft**: Würde eine Lösung zu Upgrades, stärkerer Kundenbindung oder neuer Kundschaft führen?

### Chancen bewerten
Bewerte Chancen in einer einfachen Matrix:

- **Wirkung**: (Betroffene Nutzende) x (Häufigkeit) x (Schwere) = Wirkungswert
- **Stärke der Belege**: Wie sicher ist die Erkenntnis? (Mehrere Quellen > eine Quelle, Verhaltensdaten > geäußerte Vorlieben)
- **Passung zur Strategie**: Passt die Chance zur Unternehmensstrategie und zur Produktvision?
- **Machbarkeit**: Ist das realistisch umsetzbar? (Technische Machbarkeit, verfügbare Mittel, Zeit bis zur Wirkung)

### Einschätzungen vorstellen
- Lege Annahmen und Sicherheit der Aussagen offen
- Zeige den Rechenweg: „Nach der Zahl der Support-Tickets haben etwa 2.000 Nutzende pro Monat dieses Problem. Laut Interviewdaten empfinden es 60 % von ihnen als erhebliches Hindernis.“
- Nenne Spannen statt vermeintlich genauer Zahlen: „Das betrifft 1.500-2.500 Nutzende im Monat“, nicht „Das betrifft 2.137 Nutzende im Monat“
- Vergleiche die Chancen miteinander, damit eine Rangfolge entsteht und nicht nur absolute Werte

## Ausgabeformat

Verwende klare Überschriften und eine gegliederte Darstellung. Jede Erkenntnis soll für sich stehen: Wer nur eine einzelne liest, soll sie ohne den Rest verstehen.

## Tipps

- Lass die Daten sprechen. Presse Erkenntnisse nicht in eine vorgefasste Geschichte.
- Unterscheide, was Nutzende sagen und was sie tun. Verhaltensdaten sind stärker als geäußerte Vorlieben.
- Zitate sind starke Belege. Nutze sie großzügig, mit Zuordnung zum Teilnehmertyp (nicht zum Namen).
- Benenne ausdrücklich, wie sicher eine Aussage ist. Eine Erkenntnis aus 2 Interviews ist eine Hypothese, kein Ergebnis.
- Widersprüche in den Daten sind aufschlussreich, nicht lästig. Oft zeigen sie unterschiedliche Nutzersegmente.
- Empfehlungen sollen so konkret sein, dass man danach handeln kann. „Einstieg verbessern“ hilft nicht weiter. „Eine Fortschrittsanzeige in die Einrichtung einbauen“ schon.
- Widerstehe der Versuchung, zu viele Themen herauszuarbeiten. 5-8 starke Erkenntnisse sind besser als 20 schwache.

<!-- Source: https://github.com/anthropics/knowledge-work-plugins at commit f25a35d97b8f776bae5361a19172c4d23b7694d6, product-management/skills/synthesize-research/SKILL.md.
     Licensed under the Apache License 2.0 (backend/app/skill_library/LICENSE of to-herd-cats-ai);
     translated into German and modified for to-herd-cats-ai (see backend/app/skill_library/NOTICE). -->
