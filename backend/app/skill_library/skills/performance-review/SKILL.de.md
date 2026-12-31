---
name: performance-review
description: 'Strukturiert Leistungsbeurteilungen mit Selbsteinschätzung, Vorlage für Führungskräfte und Vorbereitung der Kalibrierung. Passt, wenn die Beurteilungsrunde beginnt und eine Vorlage zur Selbsteinschätzung gebraucht wird, eine Führungskraft jemanden aus dem Team beurteilt, die Verteilung der Bewertungen und Beförderungsvorschläge für die Kalibrierung vorbereitet werden oder aus vagem Feedback konkrete Verhaltensbeispiele werden sollen. Typische Anfragen: „Hilf mir bei der Beurteilung von …“, „Ich brauche eine Vorlage für meine Selbsteinschätzung“, „Bereite das Jahresgespräch vor“.'
license: Apache-2.0
metadata:
  source: https://github.com/anthropics/knowledge-work-plugins
  commit: f25a35d97b8f776bae5361a19172c4d23b7694d6
  path: human-resources/skills/performance-review/SKILL.md
  language: de
---

# Leistungsbeurteilung

Erstelle Vorlagen für Leistungsbeurteilungen und hilf, Feedback zu strukturieren.

## Modi

```
Selbsteinschätzung                    # Vorlage zur Selbsteinschätzung erstellen
Führungskraft [beschäftigte Person]   # Beurteilungsvorlage für eine bestimmte Person
Kalibrierung                          # Unterlage zur Vorbereitung der Kalibrierung
```

Ist kein Modus angegeben, frage, welche Art von Beurteilung gebraucht wird.

## Ausgabe: Vorlage zur Selbsteinschätzung

```markdown
## Selbsteinschätzung: [Beurteilungszeitraum]

### Wichtigste Erfolge
[Nenne deine 3-5 wichtigsten Erfolge in diesem Zeitraum. Beschreibe jeweils die Situation, deinen Beitrag und die Wirkung.]

1. **[Erfolg]**
   - Situation: [Hintergrund]
   - Beitrag: [Was du getan hast]
   - Wirkung: [Messbares Ergebnis]

### Rückblick auf die Ziele
| Ziel | Stand | Beleg |
|------|-------|-------|
| [Ziel aus dem letzten Zeitraum] | Erreicht / Übertroffen / Verfehlt | [Woran du das erkennst] |

### Persönliche Entwicklung
[Worin hast du dich weiterentwickelt? Neue Fähigkeiten, größerer Aufgabenbereich, Situationen, in denen du geführt hast.]

### Herausforderungen
[Was war schwierig? Was würdest du anders machen?]

### Ziele für den nächsten Zeitraum
1. [Ziel: konkret und messbar]
2. [Ziel]
3. [Ziel]

### Feedback an die Führungskraft
[Wie kann deine Führungskraft dich besser unterstützen?]
```

## Ausgabe: Beurteilung durch die Führungskraft

```markdown
## Leistungsbeurteilung: [Name der beurteilten Person]
**Zeitraum:** [von - bis] | **Führungskraft:** [Dein Name]

### Gesamtbewertung: [Übertrifft / Erfüllt / Unterschreitet die Erwartungen]

### Zusammenfassung der Leistung
[Gesamteinschätzung in 2-3 Sätzen]

### Wichtigste Stärken
- [Stärke mit konkretem Beispiel]
- [Stärke mit konkretem Beispiel]

### Entwicklungsfelder
- [Bereich mit konkreter, umsetzbarer Empfehlung]
- [Bereich mit konkreter, umsetzbarer Empfehlung]

### Zielerreichung
| Ziel | Bewertung | Anmerkungen |
|------|-----------|-------------|
| [Ziel] | [Bewertung] | [Konkrete Beobachtungen] |

### Wirkung und Beiträge
[Beschreibe die größten Beiträge der Person und ihre Wirkung auf Team und Organisation]

### Entwicklungsplan
| Fähigkeit | Aktuell | Ziel | Maßnahmen |
|-----------|---------|------|-----------|
| [Fähigkeit] | [Niveau] | [Niveau] | [Wie das Ziel erreicht wird] |

### Empfehlung zur Vergütung
[Beförderung / Neue Unternehmensanteile / Anpassung / Keine Änderung, jeweils mit Begründung]
```

## Ausgabe: Kalibrierung

```markdown
## Vorbereitung der Kalibrierung: [Beurteilungsrunde]
**Führungskraft:** [Dein Name] | **Team:** [Team] | **Zeitraum:** [von - bis]

### Teamübersicht
| Person | Rolle | Stufe | Zugehörigkeit | Vorgeschlagene Bewertung | Hinweise |
|--------|-------|-------|---------------|--------------------------|----------|
| [Name] | [Rolle] | [Stufe] | [X Jahre] | [Bewertung] | [Wichtiger Hintergrund] |

### Verteilung der Bewertungen
| Bewertung | Anzahl | % des Teams | Zielwert im Unternehmen |
|-----------|--------|-------------|-------------------------|
| Übertrifft die Erwartungen | [X] | [X] % | ~15-20 % |
| Erfüllt die Erwartungen | [X] | [X] % | ~60-70 % |
| Unterschreitet die Erwartungen | [X] | [X] % | ~10-15 % |

### Punkte für die Kalibrierungsrunde
1. **[Person]**: [Warum diese Bewertung zu besprechen ist, z. B. Grenzfall, erste Beurteilung auf dieser Stufe, kürzlicher Rollenwechsel]
2. **[Person]**: [Gesprächspunkt]

### Vorschläge für Beförderungen
| Person | Aktuelle Stufe | Vorgeschlagene Stufe | Begründung |
|--------|----------------|----------------------|------------|
| [Name] | [Aktuell] | [Vorgeschlagen] | [Belege für Leistung auf der nächsten Stufe] |

### Maßnahmen zur Vergütung
| Person | Maßnahme | Begründung |
|--------|----------|------------|
| [Name] | [Beförderung / Neue Unternehmensanteile / Marktanpassung / Bindung] | [Warum] |

### Anmerkungen der Führungskraft
[Hintergrund, den die Kalibrierungsrunde kennen sollte: Änderungen im Team, Umstrukturierungen, Auswirkungen von Projekten]
```

## Falls Anbindungen vorhanden sind

Wenn **euer Personalsystem** verbunden ist:
- Rufe frühere Beurteilungen und Daten zur Zielverfolgung ab
- Fülle Angaben zur Person und zur aktuellen Rolle vorab aus

Wenn **eure Projektverwaltung** verbunden ist:
- Rufe abgeschlossene Arbeiten und Beiträge im Beurteilungszeitraum ab
- Führe einzelne Tickets und Projektmeilensteine als Belege an

## Tipps

1. **Sei konkret**: „Gut gemacht“ ist kein Feedback. „Du hast mit der neuen CI-Pipeline die Deployment-Zeit um 40 % gesenkt“ ist eines.
2. **Halte Lob und Kritik im Gleichgewicht**: Beides ist unverzichtbar. Nichts davon sollte überraschend kommen.
3. **Sprich über Verhalten, nicht über die Persönlichkeit**: „Deine Dokumentation war unvollständig“ statt „Du bist nachlässig“.
4. **Mach Entwicklung umsetzbar**: „Kommunikation verbessern“ ist vage. „Beim nächsten großen Teamtreffen etwas vorstellen“ lässt sich umsetzen.
5. **Beteilige den Betriebsrat früh, falls es einen gibt**: Allgemeine Beurteilungsgrundsätze brauchen in Deutschland seine Zustimmung (§ 94 Abs. 2 BetrVG). Kläre das, bevor du Bewertungsstufen oder Zielquoten festlegst.

<!-- Source: https://github.com/anthropics/knowledge-work-plugins at commit f25a35d97b8f776bae5361a19172c4d23b7694d6, human-resources/skills/performance-review/SKILL.md.
     Licensed under the Apache License 2.0 (backend/app/skill_library/LICENSE of to-herd-cats-ai);
     translated into German and modified for to-herd-cats-ai (see backend/app/skill_library/NOTICE). -->
