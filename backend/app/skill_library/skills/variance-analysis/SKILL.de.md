---
name: variance-analysis
description: 'Zerlegt finanzielle Abweichungen in ihre Treiber, mit erläuterndem Text und Wasserfallanalyse. Passt bei Plan-Ist-Vergleichen, Veränderungen gegenüber Vorperioden, Umsatz- oder Kostenabweichungen und wenn Abweichungskommentare für die Leitung vorzubereiten sind. Typische Anfragen: „Warum liegen wir über dem Budget?“, „Erkläre die Abweichung zum Vormonat“, „Erstelle eine Abweichungsanalyse“, „Schreib den Kommentar zum Soll-Ist-Vergleich“.'
license: Apache-2.0
metadata:
  source: https://github.com/anthropics/knowledge-work-plugins
  commit: f25a35d97b8f776bae5361a19172c4d23b7694d6
  path: finance/skills/variance-analysis/SKILL.md
  language: de
---

# Abweichungsanalyse

**Wichtig**: Dieser Skill unterstützt bei Abweichungsanalysen, ersetzt aber keine Finanzberatung. Alle Analysen sollten von qualifizierten Finanzfachleuten geprüft werden, bevor sie in die Berichterstattung eingehen.

Verfahren zur Zerlegung von Abweichungen, Wesentlichkeitsgrenzen, erläuternde Texte, Aufbau von Wasserfalldiagrammen und Vergleiche von Budget, Ist und Prognose.

## Verfahren zur Zerlegung von Abweichungen

### Zerlegung nach Preis und Menge

Die grundlegendste Form der Abweichungszerlegung. Sie eignet sich für Umsatz, Herstellungskosten und jede Kennzahl, die sich als Preis x Menge ausdrücken lässt.

**Formel:**
```
Gesamtabweichung = Ist - Budget (oder Vorperiode)

Mengeneffekt     = (Ist-Menge - Budgetmenge) x Budgetpreis
Preiseffekt      = (Ist-Preis - Budgetpreis) x Ist-Menge
Mixeffekt        = Rest (Interaktionsterm) oder anteilig verteilt

Probe:           Mengeneffekt + Preiseffekt = Gesamtabweichung
                 (wenn der Mix in Preis- und Mengenterm enthalten ist)
```

**Zerlegung in drei Effekte (Mix getrennt):**
```
Mengeneffekt = (Ist-Menge - Budgetmenge) x Budgetpreis x Budgetmix
Preiseffekt  = (Ist-Preis - Budgetpreis) x Budgetmenge x Ist-Mix
Mixeffekt    = Budgetpreis x Budgetmenge x (Ist-Mix - Budgetmix)
```

**Beispiel: Umsatzabweichung**
- Budget: 10.000 Stück zu 50 € = 500.000 €
- Ist: 11.000 Stück zu 48 € = 528.000 €
- Gesamtabweichung: +28.000 € günstig
  - Mengeneffekt: +1.000 Stück x 50 € = +50.000 € (günstig: mehr Stück verkauft)
  - Preiseffekt: -2 € x 11.000 Stück = -22.000 € (ungünstig: niedrigerer durchschnittlicher Verkaufspreis)
  - Netto: +28.000 €

### Zerlegung nach Satz und Mix

Geeignet für die Analyse von Durchschnittssätzen über Segmente mit unterschiedlicher Wirtschaftlichkeit je Einheit.

**Formel:**
```
Satzeffekt = Summe von (Ist-Menge_i x (Ist-Satz_i - Budgetsatz_i))
Mixeffekt  = Summe von (Budgetsatz_i x (Ist-Menge_i - erwartete Menge_i beim Budgetmix))
```

**Beispiel: Abweichung der Bruttomarge**
- Produkt A: 60 % Marge, Produkt B: 40 % Marge
- Budgetmix: 50 % A, 50 % B → durchschnittliche Marge 50 %
- Ist-Mix: 40 % A, 60 % B → durchschnittliche Marge 48 %
- Der Mixeffekt erklärt 2 Prozentpunkte des Margenrückgangs

### Zerlegung nach Personalbestand und Vergütung

Geeignet für die Analyse von Abweichungen bei Gehältern und Personalkosten.

```
Gesamtabweichung der Vergütung = Ist-Vergütung - Budgetvergütung

Zerlegen in:
1. Bestandsabweichung    = (Ist-Personalbestand - Budgetbestand) x durchschnittliche Budgetvergütung
2. Satzabweichung        = (durchschnittliche Ist-Vergütung - durchschnittliche Budgetvergütung) x Budgetbestand
3. Mixabweichung         = Unterschied durch Verschiebungen zwischen Stufen/Abteilungen
4. Zeitliche Abweichung  = Einstellungen früher/später als geplant (anteiliger Periodeneffekt)
5. Fluktuationseffekt    = Einsparungen durch ungeplante Abgänge (teilweise durch Kosten der Nachbesetzung aufgezehrt)
```

### Zerlegung nach Ausgabenkategorien

Geeignet für die Analyse der Betriebskosten, wenn eine Zerlegung nach Preis und Menge nicht möglich ist.

```
Gesamtabweichung der Betriebskosten = Ist-Betriebskosten - Budgetbetriebskosten

Zerlegen nach:
1. Personalabhängige Kosten      (Gehälter, Zusatzleistungen, Lohnnebenkosten, Personalgewinnung)
2. Mengenabhängige Kosten        (Hosting, Transaktionsgebühren, Provisionen, Versand)
3. Frei disponible Ausgaben      (Reisen, Veranstaltungen, externe Dienstleistungen, Marketingprogramme)
4. Vertragliche/fixe Kosten      (Miete, Versicherungen, Softwarelizenzen, Abonnements)
5. Einmalige Kosten              (Abfindungen, Vergleiche, Abschreibungen, Projektkosten)
6. Zeitliche Verschiebung        (Ausgaben, die gegenüber dem Plan in andere Perioden gerutscht sind)
```

## Wesentlichkeitsgrenzen und Auslöser für eine Untersuchung

### Grenzen festlegen

Wesentlichkeitsgrenzen bestimmen, welche Abweichungen untersucht und erläutert werden müssen. Lege die Grenzen anhand dieser Punkte fest:

1. **Wesentlichkeit für den Abschluss:** Üblich sind 1-5 % einer zentralen Bezugsgröße (Umsatz, Bilanzsumme, Jahresüberschuss)
2. **Größe der Position:** Für größere Positionen sind niedrigere prozentuale Grenzen angebracht
3. **Schwankung:** Stark schwankende Positionen brauchen eventuell höhere Grenzen, damit kein Rauschen gemeldet wird
4. **Aufmerksamkeit der Leitung:** Ab welcher Abweichung würde eine Entscheidung anders ausfallen?

### Empfohlener Rahmen für die Grenzen

| Art des Vergleichs | Betragsgrenze in Euro | Prozentuale Grenze | Auslöser |
|--------------------|-------------------------|--------------------|----------|
| Ist zu Budget | Je nach Organisation | 10 % | Eine der beiden überschritten |
| Ist zu Vorperiode | Je nach Organisation | 15 % | Eine der beiden überschritten |
| Ist zu Prognose | Je nach Organisation | 5 % | Eine der beiden überschritten |
| Fortlaufend (Monat zu Monat) | Je nach Organisation | 20 % | Eine der beiden überschritten |

*Lege die Betragsgrenzen nach der Größe deiner Organisation fest. Übliche Praxis: 0,5 bis 1 % des Umsatzes für Positionen der Gewinn-und-Verlust-Rechnung.*

### Reihenfolge der Untersuchung

Überschreiten mehrere Abweichungen die Grenzen, untersuche sie in dieser Reihenfolge:

1. **Größte absolute Abweichung in Euro:** stärkste Wirkung auf die Gewinn-und-Verlust-Rechnung
2. **Größte prozentuale Abweichung:** kann auf ein Prozessproblem oder einen Fehler hindeuten
3. **Unerwartete Richtung:** Abweichung entgegen dem Trend oder der Erwartung
4. **Neue Abweichung:** eine Position, die im Plan lag und nun abweicht
5. **Kumulierte/fortlaufende Abweichung:** wächst mit jeder Periode

## Erläuternde Texte zu Abweichungen

### Aufbau jeder Erläuterung

```
[Position]: [Günstige/Ungünstige] Abweichung von [Betrag] € ([Prozentsatz] %)
gegenüber [Vergleichsbasis] für [Periode]

Treiber: [Beschreibung des wichtigsten Treibers]
[2-3 Sätze, die den geschäftlichen Grund der Abweichung erklären und die
beitragenden Faktoren genau beziffern]

Ausblick: [Einmalig / Setzt sich voraussichtlich fort / Verbessert sich / Verschlechtert sich]
Maßnahme: [Keine nötig / Beobachten / Weiter untersuchen / Prognose anpassen]
```

### Checkliste für gute Erläuterungen

Gute Erläuterungen zu Abweichungen sind:

- [ ] **Konkret:** Sie nennen den tatsächlichen Treiber, nicht nur „höher als erwartet“
- [ ] **Beziffert:** Sie nennen die Wirkung jedes Treibers in Euro und Prozent
- [ ] **Ursächlich:** Sie erklären, WARUM es passiert ist, nicht nur, WAS passiert ist
- [ ] **Vorausschauend:** Sie sagen, ob sich die Abweichung voraussichtlich fortsetzt
- [ ] **Handlungsorientiert:** Sie nennen nötige Folgeschritte oder Entscheidungen
- [ ] **Knapp:** 2-4 Sätze, kein Absatz voller Füllwörter

### Häufige Fehler in Erläuterungen

- „Der Umsatz lag wegen höherer Umsätze über dem Budget“ (Zirkelschluss, erklärt nichts)
- „Die Ausgaben waren in dieser Periode erhöht“ (vage: Welche Ausgaben? Warum?)
- „Zeitliche Verschiebung“, ohne zu sagen, was früher oder später kam und wann es sich ausgleicht
- „Einmalig“, ohne zu erklären, worum es ging
- „Verschiedene kleine Posten“ bei einer wesentlichen Abweichung (muss weiter zerlegt werden)
- Nur den größten Treiber betrachten und gegenläufige Posten übergehen

## Aufbau von Wasserfalldiagrammen

### Idee

Ein Wasserfalldiagramm (auch Brückendiagramm) zeigt, wie man über eine Reihe positiver und negativer Beiträge von einem Wert zum anderen kommt. Es macht die Zerlegung einer Abweichung sichtbar.

### Datenaufbau

```
Startwert:   [Betrag der Basis/des Budgets/der Vorperiode]
Treiber:     [Liste der beitragenden Faktoren mit Vorzeichen]
Endwert:     [Betrag Ist/aktuelle Periode]

Probe:       Startwert + Summe aller Treiber = Endwert
```

### Wasserfall als Text

Steht kein Werkzeug für Diagramme bereit, stelle den Wasserfall als Text dar:

```
WASSERFALL: Umsatz, Q4 Ist zu Q4 Budget

Umsatz Q4 Budget                                     10.000 TEUR
  |
  |--[+] Mengenwachstum (Neukunden)                  +800 TEUR
  |--[+] Mehrumsatz mit Bestandskunden               +400 TEUR
  |--[-] Preissenkungen / Rabatte                    -200 TEUR
  |--[-] Abwanderung / Vertragsverkleinerung         -350 TEUR
  |--[+] Günstige Wechselkurse                       +50 TEUR
  |--[-] Zeitliche Verschiebung (Abschlüsse in Q1)   -150 TEUR
  |
Umsatz Q4 Ist                                        10.550 TEUR

Nettoabweichung: +550 TEUR (+5,5 % günstig)
```

### Abstimmungstabelle zur Brücke

Ergänze den Wasserfall um eine Abstimmungstabelle:

| Treiber | Betrag | Anteil an der Abweichung | Kumuliert |
|---------|--------|--------------------------|-----------|
| Mengenwachstum | +800 TEUR | 145 % | +800 TEUR |
| Mehrumsatz mit Bestandskunden | +400 TEUR | 73 % | +1.200 TEUR |
| Preissenkungen | -200 TEUR | -36 % | +1.000 TEUR |
| Abwanderung / Vertragsverkleinerung | -350 TEUR | -64 % | +650 TEUR |
| Günstige Wechselkurse | +50 TEUR | 9 % | +700 TEUR |
| Zeitliche Verschiebung (spätere Abschlüsse) | -150 TEUR | -27 % | +550 TEUR |
| **Gesamtabweichung** | **+550 TEUR** | **100 %** | |

*Hinweis: Einzelne Treiber können über 100 % liegen, wenn es gegenläufige Posten gibt.*

### Gute Praxis für Wasserfalldiagramme

1. Ordne die Treiber vom größten positiven zum größten negativen (oder in einer fachlich sinnvollen Reihenfolge)
2. Beschränke dich auf höchstens 5-8 Treiber und fasse kleinere Posten unter „Sonstiges“ zusammen
3. Prüfe, ob der Wasserfall aufgeht (Start + Treiber = Ende)
4. Nutze Farben: Grün für günstig, Rot für ungünstig (in grafischen Diagrammen)
5. Beschrifte jeden Balken mit Betrag und kurzer Beschreibung
6. Füge einen Summenbalken „Gesamtabweichung“ hinzu

## Vergleiche von Budget, Ist und Prognose

### Rahmen für den Dreifachvergleich

| Kennzahl | Budget | Prognose | Ist | Abw. Budget (€) | Abw. Budget (%) | Abw. Prognose (€) | Abw. Prognose (%) |
|----------|--------|----------|-----|-----------------|-----------------|-------------------|-------------------|
| Umsatz | X € | X € | X € | X € | X % | X € | X % |
| Herstellungskosten | X € | X € | X € | X € | X % | X € | X % |
| Bruttoergebnis | X € | X € | X € | X € | X % | X € | X % |

### Wann welcher Vergleich passt

- **Ist zu Budget:** Jährliche Leistungsmessung, Entscheidungen über Vergütung, Berichte an Aufsichtsgremien. Das Budget wird zu Jahresbeginn festgelegt und in der Regel nicht geändert.
- **Ist zu Prognose:** Operative Steuerung, frühes Erkennen von Problemen. Die Prognose wird regelmäßig (monatlich oder vierteljährlich) an die aktuellen Erwartungen angepasst.
- **Prognose zu Budget:** Zeigt, wie sich die Erwartungen seit der Planung verändert haben. Hilfreich, um Schwächen in der Planungsgenauigkeit zu erkennen.
- **Ist zu Vorperiode:** Trendanalyse, Entwicklung von Periode zu Periode. Hilfreich, wenn das Budget wenig aussagt (neue Geschäftsfelder, nach einer Übernahme).
- **Ist zu Vorjahr:** Analyse des Wachstums gegenüber dem Vorjahr, saisonbereinigter Vergleich.

### Analyse der Prognosegenauigkeit

Verfolge, wie genau Prognosen über die Zeit sind, um die Planung zu verbessern:

```
Prognosegenauigkeit = 1 - |Ist - Prognose| / |Ist|

MAPE (mittlerer absoluter prozentualer Fehler) = Durchschnitt von |Ist - Prognose| / |Ist| über alle Perioden
```

| Periode | Prognose | Ist | Abweichung | Genauigkeit |
|---------|----------|-----|------------|-------------|
| Jan     | X €      | X € | X € (X %)    | XX %         |
| Feb     | X €      | X € | X € (X %)    | XX %         |
| ...     | ...      | ... | ...        | ...         |
| **Mittel** |       |     | **MAPE**   | **XX %**     |

### Entwicklung der Abweichungen

Verfolge, wie sich Abweichungen über das Jahr entwickeln, um systematische Verzerrungen zu erkennen:

- **Durchgehend günstig:** Das Budget ist möglicherweise zu vorsichtig (eingebaute Puffer)
- **Durchgehend ungünstig:** Das Budget ist möglicherweise zu ehrgeizig, oder es gibt Probleme in der Umsetzung
- **Zunehmend ungünstig:** Die Leistung lässt nach, oder die Ziele sind unrealistisch
- **Abnehmende Abweichung:** Die Prognosen werden im Jahresverlauf genauer (normales Muster)
- **Stark schwankend:** Das Geschäft ist schwer vorhersehbar, oder das Prognoseverfahren ist schwach

<!-- Source: https://github.com/anthropics/knowledge-work-plugins at commit f25a35d97b8f776bae5361a19172c4d23b7694d6, finance/skills/variance-analysis/SKILL.md.
     Licensed under the Apache License 2.0 (backend/app/skill_library/LICENSE of to-herd-cats-ai);
     translated into German and modified for to-herd-cats-ai (see backend/app/skill_library/NOTICE). -->
