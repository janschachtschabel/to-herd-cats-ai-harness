---
name: architecture
description: 'Erstellt oder bewertet eine dokumentierte Architekturentscheidung (Architecture Decision Record, ADR). Passt, wenn zwischen Technologien zu wählen ist (z. B. Kafka oder SQS), eine Entwurfsentscheidung mit Abwägungen und Folgen festgehalten, ein Systementwurf geprüft oder eine neue Komponente aus Anforderungen und Randbedingungen entworfen werden soll. Typische Anfragen: „Sollen wir X oder Y nehmen?“, „Schreib ein ADR dazu“, „Prüfe diesen Architekturvorschlag“.'
license: Apache-2.0
metadata:
  source: https://github.com/anthropics/knowledge-work-plugins
  commit: f25a35d97b8f776bae5361a19172c4d23b7694d6
  path: engineering/skills/architecture/SKILL.md
  language: de
---

# Architektur

Erstelle eine dokumentierte Architekturentscheidung (Architecture Decision Record, ADR) oder bewerte einen Systementwurf.

## Modi

**ADR erstellen**: „Sollen wir für unseren Event-Bus Kafka oder SQS verwenden?“
**Entwurf bewerten**: „Prüfe diesen Vorschlag für Microservices“
**System entwerfen**: „Entwirf das Benachrichtigungssystem für unsere App“

## Ausgabe: ADR-Format

```markdown
# ADR-[Nummer]: [Titel]

**Status:** Vorgeschlagen | Angenommen | Veraltet | Ersetzt
**Datum:** [Datum]
**Entscheidung durch:** [Wer zustimmen muss]

## Hintergrund
[Wie ist die Lage? Welche Einflüsse wirken?]

## Entscheidung
[Welche Änderung schlagen wir vor?]

## Geprüfte Optionen

### Option A: [Name]
| Kriterium | Einschätzung |
|-----------|--------------|
| Komplexität | [Gering/Mittel/Hoch] |
| Kosten | [Einschätzung] |
| Skalierbarkeit | [Einschätzung] |
| Erfahrung im Team | [Einschätzung] |

**Vorteile:** [Liste]
**Nachteile:** [Liste]

### Option B: [Name]
[Gleiches Format]

## Abwägung
[Wichtigste Vor- und Nachteile der Optionen im Vergleich, klar begründet]

## Folgen
- [Was einfacher wird]
- [Was schwieriger wird]
- [Was wir später erneut prüfen müssen]

## Aufgaben
1. [ ] [Umsetzungsschritt]
2. [ ] [Folgeaufgabe]
```

## Falls Anbindungen vorhanden sind

Wenn **eure Wissensdatenbank** verbunden ist:
- Suche nach früheren ADRs und Entwurfsdokumenten
- Finde den passenden technischen Hintergrund

Wenn **eure Projektverwaltung** verbunden ist:
- Verknüpfe zugehörige Epics und Tickets
- Lege Aufgaben für die Umsetzung an

## Tipps

1. **Nenne Randbedingungen gleich zu Beginn**: „Wir müssen in 2 Wochen ausliefern“ oder „Muss 10.000 Anfragen pro Sekunde verkraften“ bestimmt die Antwort mit.
2. **Benenne deine Optionen**: Auch wenn du schon zu einer Lösung neigst, wird meine Analyse mit ausdrücklich genannten Alternativen ausgewogener.
3. **Berücksichtige nichtfunktionale Anforderungen**: Latenz, Kosten, Fachwissen im Team und Wartungsaufwand zählen genauso viel wie Funktionen.

<!-- Source: https://github.com/anthropics/knowledge-work-plugins at commit f25a35d97b8f776bae5361a19172c4d23b7694d6, engineering/skills/architecture/SKILL.md.
     Licensed under the Apache License 2.0 (backend/app/skill_library/LICENSE of to-herd-cats-ai);
     translated into German and modified for to-herd-cats-ai (see backend/app/skill_library/NOTICE). -->
