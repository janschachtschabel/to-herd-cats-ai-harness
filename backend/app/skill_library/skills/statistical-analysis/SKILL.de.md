---
name: statistical-analysis
description: 'Wendet statistische Verfahren an: beschreibende Statistik, Trendanalyse, Erkennung von Ausreißern und Hypothesentests. Passt, wenn Verteilungen untersucht, Unterschiede auf Signifikanz geprüft, Auffälligkeiten gefunden, Korrelationen berechnet oder statistische Ergebnisse gedeutet werden sollen. Typische Anfragen: „Ist dieser Unterschied signifikant?“, „Werte den A/B-Test aus“, „Gibt es Ausreißer in den Daten?“, „Wie entwickelt sich die Kennzahl?“, „Hängt X mit Y zusammen?“.'
license: Apache-2.0
metadata:
  source: https://github.com/anthropics/knowledge-work-plugins
  commit: f25a35d97b8f776bae5361a19172c4d23b7694d6
  path: data/skills/statistical-analysis/SKILL.md
  language: de
---

# Statistische Analyse

Beschreibende Statistik, Trendanalyse, Erkennung von Ausreißern, Hypothesentests und Hinweise, wann bei statistischen Aussagen Vorsicht geboten ist.

## Vorgehen bei der beschreibenden Statistik

### Lagemaße

Wähle das passende Maß für die Mitte nach den Daten:

| Situation | Verwende | Grund |
|---|---|---|
| Symmetrische Verteilung, keine Ausreißer | Mittelwert | Effizientester Schätzer |
| Schiefe Verteilung | Median | Robust gegen Ausreißer |
| Kategoriale oder ordinale Daten | Modus | Einzige Möglichkeit bei nicht numerischen Daten |
| Stark schief mit Ausreißern (z. B. Umsatz pro Person) | Median + Mittelwert | Berichte beide; der Abstand zeigt die Schiefe |

**Berichte bei Geschäftskennzahlen immer Mittelwert und Median zusammen.** Weichen sie deutlich voneinander ab, sind die Daten schief und der Mittelwert allein führt in die Irre.

### Streuung

- **Standardabweichung**: Wie weit die Werte typischerweise vom Mittelwert entfernt liegen. Für normalverteilte Daten.
- **Interquartilsabstand (IQR)**: Abstand von p25 bis p75. Robust gegen Ausreißer. Für schiefe Daten.
- **Variationskoeffizient (CV)**: Standardabweichung / Mittelwert. Zum Vergleich der Streuung von Kennzahlen mit verschiedenen Größenordnungen.
- **Spannweite**: Maximum minus Minimum. Empfindlich gegen Ausreißer, zeigt aber schnell den Umfang der Daten.

### Perzentile im geschäftlichen Zusammenhang

Berichte wichtige Perzentile, sie sagen mehr aus als der Mittelwert allein:

```
p1:   Unterstes 1 % (Untergrenze / kleinster typischer Wert)
p5:   Unteres Ende des normalen Bereichs
p25:  Erstes Quartil
p50:  Median (typische Nutzung)
p75:  Drittes Quartil
p90:  Oberste 10 % / Vielnutzung
p95:  Oberes Ende des normalen Bereichs
p99:  Oberstes 1 % / extreme Nutzung
```

**Beispiel für eine Beschreibung**: „Eine Sitzung dauert im Median 4,2 Minuten. Die obersten 10 % der Nutzenden verbringen jedoch über 22 Minuten pro Sitzung und ziehen den Mittelwert auf 7,8 Minuten hoch.“

### Verteilungen beschreiben

Beschreibe jede numerische Verteilung, die du untersuchst:

- **Form**: Normalverteilt, rechtsschief, linksschief, zweigipflig, gleichverteilt, mit schweren Rändern
- **Mitte**: Mittelwert und Median (und der Abstand zwischen ihnen)
- **Streuung**: Standardabweichung oder IQR
- **Ausreißer**: Wie viele und wie extrem
- **Grenzen**: Gibt es eine natürliche Untergrenze (null) oder Obergrenze (100 %)?

## Trendanalyse und Prognose

### Trends erkennen

**Gleitende Durchschnitte**, um Rauschen zu glätten:
```python
# Gleitender 7-Tage-Durchschnitt (gut für Tagesdaten mit Wochenmuster)
df['ma_7d'] = df['metric'].rolling(window=7, min_periods=1).mean()

# Gleitender 28-Tage-Durchschnitt (glättet Wochen- UND Monatsmuster)
df['ma_28d'] = df['metric'].rolling(window=28, min_periods=1).mean()
```

**Vergleich von Zeiträumen**:
- Zur Vorwoche (WoW): Vergleich mit demselben Wochentag der Vorwoche
- Zum Vormonat (MoM): Vergleich mit demselben Zeitraum des Vormonats
- Zum Vorjahr (YoY): Bester Maßstab für saisonale Geschäfte
- Zum selben Tag im Vorjahr: Vergleich mit einem bestimmten Kalendertag

**Wachstumsraten**:
```
Einfaches Wachstum: (aktuell - vorher) / vorher
CAGR (durchschnittliches jährliches Wachstum): (Endwert / Anfangswert) ^ (1 / Jahre) - 1
Logarithmisches Wachstum: ln(aktuell / vorher)  -- besser bei stark schwankenden Reihen
```

### Saisonalität erkennen

Prüfe auf wiederkehrende Muster:
1. Zeichne die rohe Zeitreihe und sieh sie dir zuerst an
2. Berechne Durchschnitte je Wochentag: Gibt es ein klares Wochenmuster?
3. Berechne Durchschnitte je Kalendermonat: Gibt es einen Jahresverlauf?
4. Vergleiche Zeiträume immer mit dem Vorjahr oder mit demselben Zeitraum, damit du Trend und Saisonalität nicht vermischst

### Prognosen (einfache Verfahren)

Verwende für die Geschäftsanalyse (nicht für Data Science) einfache Verfahren:

- **Naive Prognose**: Morgen = heute. Dient als Vergleichsbasis.
- **Saisonal naive Prognose**: Morgen = derselbe Tag der Vorwoche oder des Vorjahres.
- **Linearer Trend**: Lege eine Gerade durch die bisherigen Daten. Nur bei klar linearem Verlauf.
- **Prognose mit gleitendem Durchschnitt**: Nimm den Durchschnitt der letzten Zeit als Prognose.

**Nenne immer die Unsicherheit**. Gib eine Spanne an, keinen einzelnen Wert:
- „Nach dem Trend der letzten 3 Monate erwarten wir im nächsten Monat 10.000-12.000 Registrierungen“
- NICHT „Wir werden im nächsten Monat genau 11.234 Registrierungen haben“

**Wann du an Data Science verweisen solltest**: Bei nichtlinearen Trends, mehreren überlagerten Saisonmustern, äußeren Einflüssen (Marketingausgaben, Feiertage) oder wenn von der Genauigkeit der Prognose abhängt, wie Mittel verteilt werden.

## Ausreißer und Auffälligkeiten erkennen

### Statistische Verfahren

**Z-Wert-Verfahren** (für normalverteilte Daten):
```python
z_scores = (df['value'] - df['value'].mean()) / df['value'].std()
outliers = df[abs(z_scores) > 3]  # Mehr als 3 Standardabweichungen
```

**IQR-Verfahren** (robust bei nicht normalverteilten Daten):
```python
Q1 = df['value'].quantile(0.25)
Q3 = df['value'].quantile(0.75)
IQR = Q3 - Q1
lower_bound = Q1 - 1.5 * IQR
upper_bound = Q3 + 1.5 * IQR
outliers = df[(df['value'] < lower_bound) | (df['value'] > upper_bound)]
```

**Perzentilverfahren** (am einfachsten):
```python
outliers = df[(df['value'] < df['value'].quantile(0.01)) |
              (df['value'] > df['value'].quantile(0.99))]
```

### Mit Ausreißern umgehen

Entferne Ausreißer NICHT automatisch. Gehe stattdessen so vor:

1. **Untersuchen**: Ist es ein Datenfehler, ein echter Extremwert oder eine andere Grundgesamtheit?
2. **Datenfehler**: Korrigieren oder entfernen (z. B. negatives Alter, Zeitstempel aus dem Jahr 1970)
3. **Echte Extremwerte**: Behalten, aber robuste Statistik erwägen (Median statt Mittelwert)
4. **Andere Grundgesamtheit**: Abtrennen und gesondert untersuchen (z. B. Großunternehmen und kleine oder mittlere Unternehmen)

**Berichte, was du getan hast**: „Wir haben 47 Datensätze (0,3 %) mit Transaktionsbeträgen >50.000 € ausgeschlossen. Es sind Großbestellungen von Großunternehmen, die gesondert untersucht werden.“

### Auffälligkeiten in Zeitreihen erkennen

So findest du ungewöhnliche Werte in einer Zeitreihe:

1. Berechne den erwarteten Wert (gleitender Durchschnitt oder derselbe Zeitraum im Vorjahr)
2. Berechne die Abweichung vom erwarteten Wert
3. Markiere Abweichungen jenseits einer Schwelle (üblich sind 2-3 Standardabweichungen der Residuen)
4. Unterscheide einzelne Ausreißer (ein ungewöhnlicher Wert) von Bruchpunkten (dauerhafte Verschiebung)

## Grundlagen des Hypothesentests

### Wann er passt

Nutze einen Hypothesentest, wenn du klären musst, ob ein beobachteter Unterschied wahrscheinlich echt ist oder auch Zufall sein könnte. Häufige Fälle:

- Ergebnisse eines A/B-Tests: Ist Variante B wirklich besser als A?
- Vergleich von vorher und nachher: Hat die Produktänderung die Kennzahl wirklich bewegt?
- Vergleich von Segmenten: Bleiben Großunternehmen wirklich länger Kunde?

### Das Vorgehen

1. **Nullhypothese (H0)**: Es gibt keinen Unterschied (die Grundannahme)
2. **Alternativhypothese (H1)**: Es gibt einen Unterschied
3. **Signifikanzniveau (Alpha) wählen**: Üblich ist 0,05 (5 % Wahrscheinlichkeit für einen falsch positiven Befund)
4. **Prüfgröße und p-Wert berechnen**
5. **Deuten**: Ist p < Alpha, verwirf H0 (Hinweis auf einen echten Unterschied)

### Gängige Tests

| Fall | Test | Wann er passt |
|---|---|---|
| Mittelwerte zweier Gruppen vergleichen | t-Test (unabhängig) | Normalverteilte Daten, zwei Gruppen |
| Anteile zweier Gruppen vergleichen | z-Test für Anteile | Konversionsraten, Ja-Nein-Ergebnisse |
| Gepaarte Messungen vergleichen | Gepaarter t-Test | Vorher und nachher bei denselben Einheiten |
| Mittelwerte von 3+ Gruppen vergleichen | ANOVA (Varianzanalyse) | Mehrere Segmente oder Varianten |
| Nicht normalverteilte Daten, zwei Gruppen | Mann-Whitney-U-Test | Schiefe Kennzahlen, ordinale Daten |
| Zusammenhang zwischen Kategorien | Chi-Quadrat-Test | Zwei kategoriale Variablen |

### Praktische und statistische Signifikanz

**Statistische Signifikanz** bedeutet: Der Unterschied ist wahrscheinlich kein Zufall.

**Praktische Signifikanz** bedeutet: Der Unterschied ist groß genug, um für geschäftliche Entscheidungen eine Rolle zu spielen.

Ein Unterschied kann statistisch signifikant und praktisch bedeutungslos sein (häufig bei großen Stichproben). Berichte immer:
- **Effektstärke**: Wie groß ist der Unterschied? (z. B. „Variante B hat die Konversionsrate um 0,3 Prozentpunkte verbessert“)
- **Konfidenzintervall**: In welchem Bereich liegt der wahre Effekt plausiblerweise?
- **Geschäftliche Wirkung**: Was bedeutet das für Umsatz, Nutzerzahlen oder andere geschäftliche Größen?

### Hinweise zur Stichprobengröße

- Kleine Stichproben liefern unzuverlässige Ergebnisse, auch bei signifikanten p-Werten
- Faustregel für Anteile: Für eine Mindestverlässlichkeit sind wenigstens 30 Ereignisse je Gruppe nötig
- Um kleine Effekte zu erkennen (z. B. eine Änderung der Konversionsrate um 1 %), brauchst du womöglich Tausende Beobachtungen je Gruppe
- Ist deine Stichprobe klein, sag es: „Mit nur 200 Beobachtungen je Gruppe können wir Effekte unter X % kaum erkennen“

## Wann bei statistischen Aussagen Vorsicht geboten ist

### Korrelation ist keine Ursache

Wenn du eine Korrelation findest, ziehe ausdrücklich in Betracht:
- **Umgekehrte Ursache**: Vielleicht verursacht B A und nicht A B
- **Störvariablen**: Vielleicht verursacht C sowohl A als auch B
- **Zufall**: Bei genügend Variablen treten Scheinkorrelationen unweigerlich auf

**Was du sagen kannst**: „Wer Funktion X nutzt, hat eine um 30 % höhere Bindung“
**Was du ohne weitere Belege nicht sagen kannst**: „Funktion X bewirkt eine um 30 % höhere Bindung“

### Das Problem des mehrfachen Testens

Wenn du viele Hypothesen prüfst, sind einige zufällig „signifikant“:
- Prüfst du 20 Kennzahlen bei p=0,05, ist im Schnitt etwa 1 fälschlich signifikant
- Hast du viele Segmente angesehen, bevor du ein abweichendes gefunden hast, halte das fest
- Korrigiere für mehrfaches Testen mit der Bonferroni-Korrektur (Alpha durch die Zahl der Tests teilen) oder berichte, wie viele Tests gelaufen sind

### Simpson-Paradoxon

Ein Trend in zusammengefassten Daten kann sich umkehren, wenn man die Daten nach Segmenten aufteilt:
- Prüfe immer, ob die Schlussfolgerung in den wichtigen Segmenten gilt
- Beispiel: Die Konversionsrate steigt insgesamt, sinkt aber in jedem einzelnen Segment, weil sich die Zusammensetzung zu einem Segment mit höherer Konversionsrate verschoben hat

### Verzerrung durch Überlebende (Survivorship Bias)

Du kannst nur untersuchen, was „überlebt“ hat und deshalb in deinem Datensatz steht:
- Wer nur aktive Nutzende untersucht, übersieht die Abgewanderten
- Wer nur erfolgreiche Unternehmen untersucht, übersieht die gescheiterten
- Frage immer: „Wer fehlt in diesem Datensatz, und würde sich die Schlussfolgerung ändern, wenn diese Fälle enthalten wären?“

### Ökologischer Fehlschluss

Trends in zusammengefassten Daten gelten nicht unbedingt für einzelne Menschen:
- „Länder mit höherem X haben höheres Y“ bedeutet NICHT „Menschen mit höherem X haben höheres Y“
- Sei vorsichtig, wenn du Ergebnisse auf Gruppenebene auf Einzelfälle überträgst

### Festlegung auf genaue Zahlen

Hüte dich vor falscher Genauigkeit:
- „Die Abwanderung wird im nächsten Quartal 4,73 % betragen“ klingt sicherer, als es gerechtfertigt ist
- Nenne lieber Spannen: „Nach den bisherigen Werten erwarten wir eine Abwanderung von 4-6 %“
- Runde angemessen: „Etwa 5 %“ ist oft ehrlicher als „4,73 %“

<!-- Source: https://github.com/anthropics/knowledge-work-plugins at commit f25a35d97b8f776bae5361a19172c4d23b7694d6, data/skills/statistical-analysis/SKILL.md.
     Licensed under the Apache License 2.0 (backend/app/skill_library/LICENSE of to-herd-cats-ai);
     translated into German and modified for to-herd-cats-ai (see backend/app/skill_library/NOTICE). -->
