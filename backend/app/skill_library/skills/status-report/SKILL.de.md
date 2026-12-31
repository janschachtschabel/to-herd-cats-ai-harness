---
name: status-report
description: 'Erstellt einen Statusbericht mit Kennzahlen, Risiken und nächsten Schritten. Passt für den wöchentlichen oder monatlichen Bericht an die Leitung, für einen Überblick über den Projektstand mit Ampelstatus (grün, gelb, rot), wenn Risiken und Entscheidungen vor die Beteiligten gebracht werden müssen oder wenn aus vielen Einträgen im Projektwerkzeug ein gut lesbarer Bericht werden soll. Typische Anfragen: „Schreib den Wochenbericht“, „Wie steht das Projekt?“, „Fasse den Monat für die Geschäftsführung zusammen“, „Erstelle einen Projektstatus“.'
license: Apache-2.0
metadata:
  source: https://github.com/anthropics/knowledge-work-plugins
  commit: f25a35d97b8f776bae5361a19172c4d23b7694d6
  path: operations/skills/status-report/SKILL.md
  language: de
---

# Statusbericht

Erstelle einen ausgereiften Statusbericht für die Leitung oder andere Beteiligte. Gerüste für Risikomatrizen und Definitionen der Schweregrade stehen im Skill **risk-assessment**.

## Ausgabe

```markdown
## Statusbericht: [Projekt/Team], [Zeitraum]
**Verfasst von:** [Name] | **Datum:** [Datum]

### Zusammenfassung für die Leitung
[Überblick in 3-4 Sätzen: was im Plan liegt, was Aufmerksamkeit braucht, wichtigste Erfolge]

### Gesamtstatus: 🟢 Im Plan / 🟡 Gefährdet / 🔴 Nicht im Plan

### Wichtigste Kennzahlen
| Kennzahl | Ziel | Ist | Trend | Status |
|--------|--------|--------|-------|--------|
| [Kennzahl] | [Ziel] | [Ist] | [steigend/fallend/gleichbleibend] | 🟢/🟡/🔴 |

### Erreicht in diesem Zeitraum
- [Erfolg 1]
- [Erfolg 2]

### In Arbeit
| Vorhaben | Zuständig | Status | Voraussichtlich fertig | Anmerkungen |
|------|-------|--------|-----|-------|
| [Vorhaben] | [Person] | [Status] | [Datum] | [Kontext] |

### Risiken und Probleme
| Risiko/Problem | Auswirkung | Gegenmaßnahme | Zuständig |
|------------|--------|------------|-------|
| [Risiko] | [Auswirkung] | [Was wir tun] | [Wer] |

### Nötige Entscheidungen
| Entscheidung | Kontext | Frist | Empfehlung |
|----------|---------|----------|--------------------|
| [Entscheidung] | [Warum sie wichtig ist] | [Wann] | [Was ich empfehle] |

### Prioritäten im nächsten Zeitraum
1. [Priorität 1]
2. [Priorität 2]
3. [Priorität 3]
```

## Wenn Anbindungen verfügbar sind

Wenn **dein Projektwerkzeug** verbunden ist:
- Rufe Projektstatus, abgeschlossene Einträge und anstehende Meilensteine ab
- Erkenne gefährdete Einträge und überfällige Aufgaben

Wenn **dein Chat** verbunden ist:
- Durchsuche aktuelle Gespräche im Team nach Entscheidungen und Hindernissen, die in den Bericht gehören
- Biete an, den fertigen Bericht in einem Kanal zu veröffentlichen

Wenn **dein Kalender** verbunden ist:
- Verweise auf wichtige Besprechungen und Entscheidungen aus dem Berichtszeitraum

## Tipps

1. **Beginne mit dem Wichtigsten**: Vielbeschäftigte Führungskräfte lesen die ersten 3 Zeilen. Nutze sie gut.
2. **Sei ehrlich bei Risiken**: Wer Probleme früh anspricht, schafft Vertrauen. Überraschungen zerstören es.
3. **Mach Entscheidungen einfach**: Liefere zu jeder nötigen Entscheidung den Kontext und eine Empfehlung.

<!-- Source: https://github.com/anthropics/knowledge-work-plugins at commit f25a35d97b8f776bae5361a19172c4d23b7694d6, operations/skills/status-report/SKILL.md.
     Licensed under the Apache License 2.0 (backend/app/skill_library/LICENSE of to-herd-cats-ai);
     translated into German and modified for to-herd-cats-ai (see backend/app/skill_library/NOTICE). -->
