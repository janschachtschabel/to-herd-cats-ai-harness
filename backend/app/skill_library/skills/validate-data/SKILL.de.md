---
name: validate-data
description: 'Prüft eine Analyse vor der Weitergabe auf Methodik, Richtigkeit und Verzerrungen. Verwenden, wenn eine Auswertung vor einer Präsentation gegengelesen werden soll, Berechnungen und Aggregationen stichprobenartig zu prüfen sind, das Ergebnis einer SQL-Abfrage plausibel aussehen muss oder unklar ist, ob die Daten die Schlussfolgerungen tragen. Typische Anfragen: „Kannst du meine Analyse prüfen?“, „Stimmen diese Zahlen?“, „Ist die Abfrage richtig?“, „Kann ich das so der Geschäftsleitung zeigen?“'
license: Apache-2.0
metadata:
  source: https://github.com/anthropics/knowledge-work-plugins
  commit: f25a35d97b8f776bae5361a19172c4d23b7694d6
  path: data/skills/validate-data/SKILL.md
  language: de
---

# Analyse vor der Weitergabe prüfen

Prüfe eine Analyse auf Richtigkeit, Methodik und mögliche Verzerrungen, bevor sie an die Beteiligten geht. Ergebnis sind eine Einschätzung der Belastbarkeit und Verbesserungsvorschläge.

## Ablauf

### 1. Methodik und Annahmen prüfen

Untersuche:

- **Fragestellung**: Beantwortet die Analyse die richtige Frage? Könnte man die Frage auch anders verstehen?
- **Datenauswahl**: Werden die richtigen Tabellen und Datensätze verwendet? Passt der Zeitraum?
- **Grundgesamtheit**: Ist die untersuchte Grundgesamtheit richtig abgegrenzt? Wird etwas unbeabsichtigt ausgeschlossen?
- **Definition der Kennzahlen**: Sind die Kennzahlen klar und einheitlich definiert? Entsprechen sie dem, was die Beteiligten darunter verstehen?
- **Ausgangswert und Vergleich**: Ist der Vergleich fair? Sind Zeiträume, Kohortengrößen und Rahmenbedingungen vergleichbar?

### 2. Checkliste vor der Weitergabe abarbeiten

Gehe die Checkliste weiter unten durch: Datenqualität, Berechnung, Plausibilität und Darstellung.

### 3. Auf typische Analysefehler prüfen

Prüfe systematisch anhand der ausführlichen Fehlersammlung weiter unten (Vervielfachung durch Joins, Survivorship Bias, Vergleich unvollständiger Zeiträume, wechselnder Nenner, Durchschnitt von Durchschnitten, abweichende Zeitzonen, Auswahlverzerrung).

### 4. Berechnungen und Aggregationen nachprüfen

Prüfe, wo möglich, stichprobenartig:

- Rechne einige wichtige Zahlen unabhängig nach
- Prüfe, ob Zwischensummen die Gesamtsumme ergeben
- Prüfe, ob Prozentwerte dort, wo es zu erwarten ist, (annähernd) 100 % ergeben
- Vergewissere dich, dass Vorjahres- und Vormonatsvergleiche die richtigen Vergleichszeiträume verwenden
- Stelle sicher, dass Filter bei allen Kennzahlen einheitlich angewendet sind

Wende die Plausibilitätsprüfungen weiter unten an (Größenordnung, Gegenprüfung, Warnzeichen).

### 5. Diagramme beurteilen

Wenn die Analyse Diagramme enthält:

- Beginnen die Achsen bei sinnvollen Werten (bei Balkendiagrammen bei null)?
- Sind die Skalen in Vergleichsdiagrammen einheitlich?
- Beschreiben die Diagrammtitel zutreffend, was zu sehen ist?
- Könnte die Darstellung jemanden in die Irre führen, der nur kurz hinschaut?
- Gibt es abgeschnittene Achsen, ungleiche Abstände oder 3D-Effekte, die den Eindruck verzerren?

### 6. Darstellung und Schlussfolgerungen bewerten

Prüfe, ob:

- die gezeigten Daten die Schlussfolgerungen stützen
- andere Erklärungen genannt werden
- Unsicherheiten angemessen vermittelt werden
- die Empfehlungen logisch aus den Ergebnissen folgen
- die Aussagen nur so bestimmt formuliert sind, wie es die Belege hergeben

### 7. Verbesserungen vorschlagen

Mache konkrete, umsetzbare Vorschläge:

- Weitere Auswertungen, die die Schlussfolgerungen stärken würden
- Vorbehalte oder Einschränkungen, die genannt werden sollten
- Bessere Diagramme oder Formulierungen für zentrale Punkte
- Fehlende Hintergrundinformationen, die die Beteiligten erwarten würden

### 8. Belastbarkeit einschätzen

Ordne die Analyse einer von drei Stufen zu:

**Kann weitergegeben werden**: Die Analyse ist methodisch solide, die Berechnungen sind geprüft, Vorbehalte sind genannt. Kleinere Verbesserungsvorschläge, aber nichts, was der Weitergabe im Weg steht.

**Mit Vorbehalten weitergeben**: Die Analyse ist weitgehend richtig, hat aber bestimmte Einschränkungen oder Annahmen, die den Beteiligten mitgeteilt werden müssen. Führe die nötigen Vorbehalte auf.

**Muss überarbeitet werden**: Es gibt konkrete Fehler, methodische Mängel oder fehlende Auswertungen, die vor der Weitergabe behoben werden sollten. Führe die nötigen Änderungen nach Priorität geordnet auf.

## Ausgabeformat

```
## Prüfbericht

### Gesamteinschätzung: [Kann weitergegeben werden | Mit Vorbehalten weitergeben | Muss überarbeitet werden]

### Prüfung der Methodik
[Erkenntnisse zu Vorgehen, Datenauswahl, Definitionen]

### Gefundene Probleme
1. [Schweregrad: Hoch/Mittel/Niedrig] [Beschreibung des Problems und seiner Auswirkung]
2. ...

### Stichproben der Berechnungen
- [Kennzahl]: [Bestätigt / Abweichung gefunden]
- ...

### Prüfung der Diagramme
[Mängel an Diagrammen oder an der visuellen Darstellung]

### Verbesserungsvorschläge
1. [Verbesserung und warum sie wichtig ist]
2. ...

### Notwendige Vorbehalte für die Beteiligten
- [Vorbehalt, der mitgeteilt werden muss]
- ...
```

---

## Checkliste vor der Weitergabe

Gehe diese Checkliste durch, bevor eine Analyse an die Beteiligten geht.

### Prüfung der Datenqualität

- [ ] **Quellen geprüft**: Es steht fest, welche Tabellen und Datenquellen verwendet wurden. Sind es die richtigen für diese Frage?
- [ ] **Aktualität**: Die Daten sind für die Analyse aktuell genug. Der Datenstand („Stand: …“) ist angegeben.
- [ ] **Vollständigkeit**: Keine unerwarteten Lücken in Zeitreihen, keine fehlenden Segmente.
- [ ] **Umgang mit NULL-Werten**: Der Anteil der NULL-Werte in wichtigen Spalten ist geprüft. Sie sind angemessen behandelt (ausgeschlossen, ersetzt oder gekennzeichnet).
- [ ] **Dubletten**: Es gibt nachweislich keine Doppelzählungen durch falsche Joins oder doppelte Quelldatensätze.
- [ ] **Filter geprüft**: Alle WHERE-Bedingungen und Filter stimmen. Nichts wird unbeabsichtigt ausgeschlossen.

### Prüfung der Berechnungen

- [ ] **Aggregationslogik**: GROUP BY enthält alle nicht aggregierten Spalten. Die Aggregationsebene passt zur Granularität der Analyse.
- [ ] **Richtiger Nenner**: Quoten und Prozentwerte verwenden den richtigen Nenner. Kein Nenner ist null.
- [ ] **Zeiträume abgestimmt**: Verglichene Zeiträume sind gleich lang. Unvollständige Zeiträume sind ausgeschlossen oder gekennzeichnet.
- [ ] **Richtige Joins**: Die JOIN-Typen passen (INNER oder LEFT). n:m-Joins haben die Anzahlen nicht aufgebläht.
- [ ] **Definition der Kennzahlen**: Die Kennzahlen entsprechen der Definition der Beteiligten. Abweichungen sind vermerkt.
- [ ] **Zwischensummen gehen auf**: Die Teile ergeben das Ganze, wo es zu erwarten ist. Falls nicht, ist der Grund erklärt (z. B. Überschneidungen).

### Prüfung der Plausibilität

- [ ] **Wertebereich**: Die Zahlen liegen in einem plausiblen Bereich. Der Umsatz ist nicht negativ. Prozentwerte liegen zwischen 0 und 100 %.
- [ ] **Stetiger Verlauf**: Keine unerklärten Sprünge oder Einbrüche in Zeitreihen.
- [ ] **Abgleich**: Die wichtigsten Zahlen stimmen mit anderen bekannten Quellen überein (Dashboards, frühere Berichte, Finanzdaten).
- [ ] **Größenordnung**: Der Gesamtumsatz liegt in der erwarteten Größenordnung. Die Nutzerzahlen passen zu bekannten Werten.
- [ ] **Grenzfälle**: Was passiert an den Rändern? Leere Segmente, Zeiträume ohne Aktivität, neu hinzugekommene Einheiten.

### Prüfung der Darstellung

- [ ] **Richtige Diagramme**: Balkendiagramme beginnen bei null. Achsen sind beschriftet. Skalen sind in allen Teildiagrammen einheitlich.
- [ ] **Zahlenformat**: Angemessene Genauigkeit. Einheitliche Darstellung von Währungen und Prozentwerten. Tausendertrennzeichen, wo nötig.
- [ ] **Klare Titel**: Titel nennen die Erkenntnis, nicht nur die Kennzahl. Zeiträume sind angegeben.
- [ ] **Offene Vorbehalte**: Bekannte Einschränkungen und Annahmen sind ausdrücklich genannt.
- [ ] **Reproduzierbarkeit**: Jemand anderes könnte die Analyse anhand der Dokumentation nachvollziehen.

## Typische Fehler in der Datenanalyse

### Vervielfachung durch Joins

**Das Problem**: Ein n:m-Join vervielfacht unbemerkt Zeilen und bläht Anzahlen und Summen auf.

**So erkennst du es**:
```sql
-- Zeilenzahl vor und nach dem Join prüfen
SELECT COUNT(*) FROM table_a;  -- 1.000
SELECT COUNT(*) FROM table_a a JOIN table_b b ON a.id = b.a_id;  -- 3.500 (Achtung!)
```

**So vermeidest du es**:
- Prüfe nach Joins immer die Zeilenzahl
- Steigt die Anzahl, untersuche die Join-Beziehung (ist sie wirklich 1:1 oder doch 1:n?)
- Verwende `COUNT(DISTINCT a.id)` statt `COUNT(*)`, wenn du Einheiten über Joins hinweg zählst

### Survivorship Bias (Verzerrung zugunsten der Verbliebenen)

**Das Problem**: Es wird nur untersucht, was heute noch vorhanden ist. Gelöschtes, Abgewandertes oder Gescheitertes bleibt außen vor.

**Beispiele**:
- Wer das Verhalten der „aktuellen Nutzerschaft“ untersucht, übersieht alle, die abgewandert sind
- Der Blick auf „Unternehmen, die unser Produkt nutzen“ lässt jene außer Acht, die es getestet und sich dagegen entschieden haben
- Es werden Merkmale „erfolgreicher“ Fälle untersucht, ohne die „erfolglosen“ einzubeziehen

**So vermeidest du es**: Frage „Wer fehlt in diesem Datensatz?“, bevor du Schlüsse ziehst.

### Vergleich unvollständiger Zeiträume

**Das Problem**: Ein unvollständiger Zeitraum wird mit einem vollständigen verglichen.

**Beispiele**:
- „Der Umsatz im Januar liegt bei 500.000 €, im Dezember waren es 800.000 €“, aber der Januar ist noch nicht vorbei
- „Die Registrierungen sind diese Woche zurückgegangen“, abgefragt am Mittwoch und verglichen mit der ganzen Vorwoche

**So vermeidest du es**: Filtere immer auf vollständige Zeiträume oder vergleiche bis zum gleichen Tag des Monats oder über gleich viele Tage.

### Wechselnder Nenner

**Das Problem**: Der Nenner ändert sich zwischen den Zeiträumen, die Quoten sind dadurch nicht vergleichbar.

**Beispiele**:
- Die Konversionsrate steigt, weil anders gezählt wird, wer als „berechtigt“ gilt
- Die Abwanderungsrate ändert sich, weil die Definition von „aktiv“ angepasst wurde

**So vermeidest du es**: Verwende für alle verglichenen Zeiträume dieselben Definitionen. Vermerke jede Änderung einer Definition.

### Durchschnitt von Durchschnitten

**Das Problem**: Wer bereits berechnete Durchschnitte mittelt, erhält bei unterschiedlich großen Gruppen falsche Ergebnisse.

**Beispiel**:
- Gruppe A: 100 Personen, durchschnittlicher Umsatz 50 €
- Gruppe B: 10 Personen, durchschnittlicher Umsatz 200 €
- Falsch: Durchschnitt der Durchschnitte = (50 € + 200 €) / 2 = 125 €
- Richtig: gewichteter Durchschnitt = (100*50 € + 10*200 €) / 110 = 63,64 €

**So vermeidest du es**: Aggregiere immer aus den Rohdaten. Bilde nie den Durchschnitt aus bereits aggregierten Durchschnitten.

### Abweichende Zeitzonen

**Das Problem**: Verschiedene Datenquellen verwenden verschiedene Zeitzonen, die Daten passen dadurch nicht zusammen.

**Beispiele**:
- Zeitstempel von Ereignissen in UTC, angezeigte Datumsangaben dagegen in Ortszeit
- Tageswerte, die zu unterschiedlichen Uhrzeiten abgegrenzt werden

**So vermeidest du es**: Rechne alle Zeitstempel vor der Analyse in eine einzige Zeitzone um (empfohlen: UTC). Dokumentiere die verwendete Zeitzone.

### Auswahlverzerrung bei der Segmentierung

**Das Problem**: Segmente werden über das Ergebnis definiert, das gemessen werden soll. So entsteht ein Zirkelschluss.

**Beispiele**:
- „Wer die Einführung abgeschlossen hat, bleibt häufiger dabei“: natürlich, diese Personen haben sich selbst ausgewählt
- „Unsere aktivsten Konten bringen mehr Umsatz“: zu den aktivsten Konten zählen sie ja erst, WEIL sie Umsatz bringen

**So vermeidest du es**: Definiere Segmente anhand von Merkmalen, die schon vor der Maßnahme vorlagen, nicht anhand der Ergebnisse.

### Weitere statistische Fallen

- **Simpson-Paradoxon**: Ein Trend kehrt sich um, je nachdem, ob die Daten zusammengefasst oder nach Segmenten betrachtet werden
- **Korrelation als Ursache dargestellt**, ohne dass es Belege dafür gibt
- **Kleine Stichproben**, die zu unzuverlässigen Schlüssen führen
- **Ausreißer, die Durchschnitte unverhältnismäßig beeinflussen** (wäre der Median besser?)
- **Mehrfaches Testen und Herauspicken** signifikanter Ergebnisse
- **Look-ahead Bias (Vorgriff auf spätere Informationen)**: Vergangene Ereignisse werden mit Wissen erklärt, das damals noch nicht vorlag
- **Gezielt gewählte Zeiträume**, die eine bestimmte Darstellung begünstigen

## Plausibilität der Ergebnisse prüfen

### Prüfung der Größenordnung

Prüfe jede wichtige Zahl der Analyse darauf, ob sie auf den ersten Blick glaubwürdig ist:

| Art der Kennzahl | Plausibilitätsprüfung |
|---|---|
| Nutzerzahlen | Passt der Wert zu den bekannten Zahlen der monatlich und täglich Aktiven (MAU/DAU)? |
| Umsatz | Stimmt die Größenordnung verglichen mit dem bekannten jährlich wiederkehrenden Umsatz (ARR)? |
| Konversionsraten | Liegt der Wert zwischen 0 % und 100 %? Passt er zu den Zahlen im Dashboard? |
| Wachstumsraten | Ist ein Wachstum von 50 % und mehr gegenüber dem Vormonat realistisch oder liegt ein Datenproblem vor? |
| Durchschnitte | Ist der Durchschnitt angesichts der bekannten Verteilung plausibel? |
| Prozentwerte | Ergeben die Prozentwerte der Segmente zusammen etwa 100 %? |

### Verfahren zur Gegenprüfung

1. **Berechne dieselbe Kennzahl auf zwei verschiedenen Wegen** und prüfe, ob die Ergebnisse übereinstimmen
2. **Prüfe einzelne Datensätze stichprobenartig**: Wähle einige konkrete Fälle aus und verfolge ihre Daten von Hand
3. **Vergleiche mit bekannten Werten**: Gleiche mit veröffentlichten Dashboards, Finanzberichten oder früheren Analysen ab
4. **Rechne rückwärts**: Wenn der Gesamtumsatz X beträgt, ergibt dann der Umsatz pro Person mal Anzahl der Personen ungefähr X?
5. **Prüfe die Grenzfälle**: Was passiert, wenn du auf einen einzelnen Tag, eine einzelne Person oder eine einzelne Kategorie filterst? Sind diese Teilergebnisse sinnvoll?

### Warnzeichen, denen du nachgehen solltest

- Eine Kennzahl hat sich gegenüber dem Vorzeitraum um mehr als 50 % verändert, ohne dass es einen erkennbaren Grund gibt
- Anzahlen oder Summen sind exakt runde Zahlen (deutet auf ein Problem mit einem Filter oder Standardwert hin)
- Quoten liegen genau bei 0 % oder 100 % (kann auf unvollständige Daten hinweisen)
- Die Ergebnisse bestätigen die Hypothese perfekt (die Wirklichkeit ist meist weniger eindeutig)
- Zeiträume oder Segmente haben identische Werte (deutet darauf hin, dass die Abfrage eine Dimension ignoriert)

## Dokumentationsstandards für die Reproduzierbarkeit

### Vorlage für die Dokumentation einer Analyse

Jede nicht triviale Analyse sollte Folgendes enthalten:

```markdown
## Analyse: [Titel]

### Frage
[Die konkrete Frage, die beantwortet wird]

### Datenquellen
- Tabelle: [schema.table_name] (Stand: [Datum])
- Tabelle: [schema.other_table] (Stand: [Datum])
- Datei: [Dateiname] (Quelle: [Herkunft])

### Definitionen
- [Kennzahl A]: [Genaue Berechnung]
- [Segment X]: [Genaue Regel für die Zugehörigkeit]
- [Zeitraum]: [Anfangsdatum] bis [Enddatum], [Zeitzone]

### Methodik
1. [Schritt 1 des Vorgehens]
2. [Schritt 2]
3. [Schritt 3]

### Annahmen und Einschränkungen
- [Annahme 1 und warum sie vertretbar ist]
- [Einschränkung 1 und ihre mögliche Auswirkung auf die Schlussfolgerungen]

### Wichtigste Erkenntnisse
1. [Erkenntnis 1 mit Belegen]
2. [Erkenntnis 2 mit Belegen]

### SQL-Abfragen
[Alle verwendeten Abfragen, mit Kommentaren]

### Vorbehalte
- [Was man wissen sollte, bevor man auf dieser Grundlage handelt]
```

### Dokumentation des Codes

Für jeden Code (SQL, Python), der wiederverwendet werden könnte:

```python
"""
Analyse: Monatliche Kundenbindung nach Kohorten
Erstellt von: [Name]
Datum: [Datum]
Datenquelle: Tabelle events, Tabelle users
Zuletzt geprüft: [Datum], Abweichung der Ergebnisse vom Dashboard höchstens 2 %

Zweck:
    Berechnet monatliche Bindungskohorten anhand des Datums der ersten Aktivität.

Annahmen:
    - „Aktiv“ heißt: mindestens ein Ereignis im Monat
    - Ohne Test- und interne Konten (user_type != 'internal')
    - Durchgehend Datumsangaben in UTC

Ausgabe:
    Matrix der Kundenbindung nach Kohorten mit Zeilen je cohort_month und Spalten je months_since_signup.
    Die Werte sind Bindungsraten (0-100 %).
"""
```

### Versionsverwaltung für Analysen

- Lege Abfragen und Code in einer Versionsverwaltung (git) oder einer gemeinsamen Dokumentenablage ab
- Vermerke das Datum des verwendeten Datenstands
- Wird eine Analyse mit aktualisierten Daten wiederholt, dokumentiere, was sich geändert hat und warum
- Verlinke bei wiederkehrenden Analysen frühere Fassungen, damit sich Trends vergleichen lassen

## Beispiele

```
Prüfe diese Umsatzanalyse zum Quartal, bevor ich sie an die Geschäftsleitung schicke: [Analyse]
```

```
Sieh dir meine Analyse zur Abwanderung an. Ich vergleiche die Raten aus Q4 mit Q3, aber in Q4 ist der Messzeitraum kürzer
```

```
Hier sind eine SQL-Abfrage und ihre Ergebnisse zu unserem Konversionstrichter. Stimmt die Logik? [Abfrage + Ergebnisse]
```

## Tipps

- Führe diese Prüfung vor jeder wichtigen Präsentation oder Entscheidung durch
- Auch schnelle Analysen profitieren von einer Plausibilitätsprüfung: Sie dauert eine Minute und kann deine Glaubwürdigkeit retten
- Findet die Prüfung Probleme, behebe sie und prüfe erneut
- Gib das Prüfergebnis zusammen mit der Analyse weiter, um das Vertrauen der Beteiligten zu stärken

<!-- Source: https://github.com/anthropics/knowledge-work-plugins at commit f25a35d97b8f776bae5361a19172c4d23b7694d6, data/skills/validate-data/SKILL.md.
     Licensed under the Apache License 2.0 (backend/app/skill_library/LICENSE of to-herd-cats-ai);
     translated into German and modified for to-herd-cats-ai (see backend/app/skill_library/NOTICE). -->
