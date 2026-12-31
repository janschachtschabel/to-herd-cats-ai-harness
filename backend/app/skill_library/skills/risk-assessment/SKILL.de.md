---
name: risk-assessment
description: Erkennt und bewertet betriebliche Risiken und plant Gegenmaßnahmen. Verwenden bei Anfragen wie „Welche Risiken gibt es?“, „Mach eine Risikobewertung“, „Erstelle ein Risikoregister“, „Was könnte schiefgehen?“ oder wenn Risiken eines Projekts, eines Dienstleisters, eines Prozesses oder einer Entscheidung abzuwägen sind.
license: Apache-2.0
metadata:
  source: https://github.com/anthropics/knowledge-work-plugins
  commit: f25a35d97b8f776bae5361a19172c4d23b7694d6
  path: operations/skills/risk-assessment/SKILL.md
  language: de
---

# Risikobewertung

Erkenne und bewerte betriebliche Risiken systematisch und plane Gegenmaßnahmen.

## Risikomatrix

| | Geringe Auswirkung | Mittlere Auswirkung | Hohe Auswirkung |
|---|-----------|---------------|-------------|
| **Hohe Wahrscheinlichkeit** | Mittel | Hoch | Kritisch |
| **Mittlere Wahrscheinlichkeit** | Niedrig | Mittel | Hoch |
| **Geringe Wahrscheinlichkeit** | Niedrig | Niedrig | Mittel |

## Risikokategorien

- **Betrieb**: Fehler in Abläufen, Personalengpässe, Systemausfälle
- **Finanzen**: Budgetüberschreitungen, steigende Kosten bei Dienstleistern, Auswirkungen auf den Umsatz
- **Compliance**: Verstöße gegen Vorschriften, Beanstandungen bei Prüfungen, Verletzung von Richtlinien
- **Strategie**: Veränderungen am Markt, Bedrohung durch Wettbewerb, technologischer Wandel
- **Ruf**: Auswirkungen auf die Kundschaft, öffentliche Wahrnehmung, Beziehungen zu Partnerunternehmen
- **Sicherheit**: Datenpannen, Versagen der Zugriffskontrolle, Schwachstellen bei Dritten

## Aufbau des Risikoregisters

Halte für jedes Risiko fest:
- **Beschreibung**: Was passieren könnte
- **Eintrittswahrscheinlichkeit**: Hoch / Mittel / Gering
- **Auswirkung**: Hoch / Mittel / Gering
- **Risikostufe**: Kritisch / Hoch / Mittel / Niedrig
- **Gegenmaßnahme**: Was wir tun, um Wahrscheinlichkeit oder Auswirkung zu verringern
- **Verantwortlich**: Wer für die Steuerung dieses Risikos zuständig ist
- **Status**: Offen / Gemindert / Akzeptiert / Geschlossen

## Ausgabe

Erstelle ein priorisiertes Risikoregister mit konkreten, umsetzbaren Gegenmaßnahmen. Konzentriere dich auf Risiken, die sich beeinflussen lassen und wesentlich sind.

<!-- Source: https://github.com/anthropics/knowledge-work-plugins at commit f25a35d97b8f776bae5361a19172c4d23b7694d6, operations/skills/risk-assessment/SKILL.md.
     Licensed under the Apache License 2.0 (backend/app/skill_library/LICENSE of to-herd-cats-ai);
     translated into German and modified for to-herd-cats-ai (see backend/app/skill_library/NOTICE). -->
