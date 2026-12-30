---
name: process-doc
description: 'Dokumentiert einen Geschäftsprozess mit Ablaufdiagramm, RACI-Matrix und Arbeitsanweisung (SOP). Passt, wenn ein Ablauf nur in den Köpfen Einzelner steckt und aufgeschrieben werden soll, wenn zu klären ist, wer wofür zuständig ist, wenn für eine Übergabe oder ein Audit eine Arbeitsanweisung gebraucht wird oder wenn Ausnahmen und Sonderfälle festzuhalten sind. Typische Anfragen: „Dokumentiere unseren Prozess für …“, „Schreib eine Arbeitsanweisung“, „Erstelle eine RACI-Matrix“, „Wer macht bei uns eigentlich was?“.'
license: Apache-2.0
metadata:
  source: https://github.com/anthropics/knowledge-work-plugins
  commit: f25a35d97b8f776bae5361a19172c4d23b7694d6
  path: operations/skills/process-doc/SKILL.md
  language: de
---

# Prozessdokumentation

Dokumentiere einen Geschäftsprozess als vollständige Arbeitsanweisung (Standard Operating Procedure, SOP).

## So funktioniert es

Führe mich durch den Prozess: Beschreibe ihn, füge vorhandene Unterlagen ein oder nenne mir nur den Namen, dann stelle ich die richtigen Fragen. Ich erstelle daraus eine vollständige SOP.

## Ergebnis

```markdown
## Prozessdokument: [Name des Prozesses]
**Verantwortlich:** [Person/Team] | **Zuletzt aktualisiert:** [Datum] | **Überprüfung:** [Vierteljährlich/Jährlich]

### Zweck
[Warum es diesen Prozess gibt und was er bewirkt]

### Geltungsbereich
[Was dazugehört und was nicht]

### RACI-Matrix
| Schritt | Durchführung (R) | Verantwortung (A) | Beratung (C) | Information (I) |
|------|------------|-------------|-----------|----------|
| [Schritt] | [Wer führt ihn aus] | [Wer trägt die Verantwortung] | [Wen fragen] | [Wen informieren] |

### Prozessablauf
[ASCII-Ablaufdiagramm oder Beschreibung Schritt für Schritt]

### Schritte im Einzelnen

#### Schritt 1: [Name]
- **Wer**: [Rolle]
- **Wann**: [Auslöser oder Zeitpunkt]
- **Wie**: [Ausführliche Anleitung]
- **Ergebnis**: [Was dieser Schritt hervorbringt]

#### Schritt 2: [Name]
[Gleicher Aufbau]

### Ausnahmen und Sonderfälle
| Fall | Vorgehen |
|----------|-----------|
| [Ausnahme] | [Wie damit umzugehen ist] |

### Kennzahlen
| Kennzahl | Zielwert | Messung |
|--------|--------|----------------|
| [Kennzahl] | [Zielwert] | [Methode] |

### Zugehörige Dokumente
- [Link zu einem verwandten Prozess oder einer Richtlinie]
```

## Wenn Werkzeuge angebunden sind

Wenn **deine Wissensbasis** angebunden ist:
- Suche nach vorhandener Prozessdokumentation und aktualisiere sie, statt sie doppelt anzulegen
- Veröffentliche die fertige SOP im Wiki

Wenn **deine Aufgabenverwaltung** angebunden ist:
- Verknüpfe den Prozess mit zugehörigen Projekten und Abläufen
- Lege Aufgaben für die Verbesserung des Prozesses an

## Tipps

1. **Fang ruhig ungeordnet an**: Die Beschreibung muss nicht perfekt sein. Erzähl mir, wie es heute läuft, und ich bringe Ordnung hinein.
2. **Nimm die Ausnahmen auf**: „Normalerweise machen wir X, aber manchmal Y“ ist das Wertvollste, was man festhalten kann.
3. **Nenne die Personen**: Auch wenn sich Rollen ändern, hilft es zu wissen, wer heute was macht, um den Prozess richtig zu erfassen.

<!-- Source: https://github.com/anthropics/knowledge-work-plugins at commit f25a35d97b8f776bae5361a19172c4d23b7694d6, operations/skills/process-doc/SKILL.md.
     Licensed under the Apache License 2.0 (backend/app/skill_library/LICENSE of to-herd-cats-ai);
     translated into German and modified for to-herd-cats-ai (see backend/app/skill_library/NOTICE). -->
