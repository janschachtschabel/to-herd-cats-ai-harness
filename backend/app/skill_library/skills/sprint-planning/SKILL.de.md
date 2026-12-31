---
name: sprint-planning
description: 'Plant einen Sprint: Umfang festlegen, Kapazität schätzen, Ziele setzen und einen Sprintplan entwerfen. Passt, wenn ein neuer Sprint beginnt, das Backlog mit der Verfügbarkeit des Teams abzugleichen ist (Urlaub und Termine eingerechnet), zu entscheiden ist, was Pflicht (P0) und was Kür ist, oder Unerledigtes aus dem letzten Sprint zu übernehmen ist. Typische Anfragen: „Plane den nächsten Sprint“, „Wie viel schaffen wir in zwei Wochen?“, „Was nehmen wir in den Sprint?“.'
license: Apache-2.0
metadata:
  source: https://github.com/anthropics/knowledge-work-plugins
  commit: f25a35d97b8f776bae5361a19172c4d23b7694d6
  path: product-management/skills/sprint-planning/SKILL.md
  language: de
---

# Sprintplanung

Plane einen Sprint: Lege den Umfang fest, schätze die Kapazität und setze klare Ziele.

## So funktioniert es

```
┌─────────────────────────────────────────────────────────────────┐
│                          SPRINTPLANUNG                          │
├─────────────────────────────────────────────────────────────────┤
│  ✓ Sprintziele und Erfolgskriterien festlegen                   │
│  ✓ Kapazität des Teams schätzen (Urlaub, Termine eingerechnet)  │
│  ✓ Backlog-Einträge abgrenzen und priorisieren                  │
│  ✓ Abhängigkeiten und Risiken ermitteln                         │
│  ✓ Sprintplan als Dokument erstellen                            │
└─────────────────────────────────────────────────────────────────┘
```

## Was ich von dir brauche

- **Team**: Wer gehört zum Team, und wer ist in diesem Sprint wie verfügbar?
- **Länge des Sprints**: Wie viele Tage/Wochen?
- **Backlog**: Was hat Priorität? (Aus dem Ticketsystem holen, einfügen oder beschreiben)
- **Übertrag**: Ist aus dem letzten Sprint etwas unerledigt?
- **Abhängigkeiten**: Wartet etwas auf andere Teams?

## Ergebnis

```markdown
## Sprintplan: [Name des Sprints]
**Zeitraum:** [Beginn] bis [Ende] | **Team:** [X] Personen in der Entwicklung
**Sprintziel:** [Ein klarer Satz, woran der Erfolg zu erkennen ist]

### Kapazität
| Person | Verfügbare Tage | Einplanung | Anmerkungen |
|--------|-----------------|------------|-------------|
| [Name] | [X] von [Y] | [X] Punkte/Stunden | [Urlaub, Rufbereitschaft usw.] |
| **Gesamt** | **[X]** | **[X] Punkte** | |

### Sprint-Backlog
| Priorität | Eintrag | Schätzung | Verantwortlich | Abhängigkeiten |
|-----------|---------|-----------|----------------|----------------|
| P0 | [Muss fertig werden] | [X] Pkt. | [Person] | [Keine / Blockiert durch X] |
| P1 | [Sollte fertig werden] | [X] Pkt. | [Person] | [Keine] |
| P2 | [Wenn Zeit bleibt] | [X] Pkt. | [Person] | [Keine] |

### Geplante Kapazität: [X] Punkte | Auslastung des Sprints: [X] Punkte ([X] % der Kapazität)

### Risiken
| Risiko | Auswirkung | Gegenmaßnahme |
|--------|------------|---------------|
| [Risiko] | [Was passiert] | [Was zu tun ist] |

### Definition of Done
- [ ] Code geprüft und zusammengeführt
- [ ] Tests bestanden
- [ ] Dokumentation aktualisiert (falls nötig)
- [ ] Abnahme durch das Produktteam

### Wichtige Termine
| Datum | Ereignis |
|-------|----------|
| [Datum] | Beginn des Sprints |
| [Datum] | Zwischenstand zur Sprintmitte |
| [Datum] | Ende des Sprints / Vorführung |
| [Datum] | Retrospektive |
```

## Tipps

1. **Lass Puffer**: Plane 70-80 % der Kapazität ein. Es kommt immer etwas dazwischen.
2. **Ein klares Sprintziel**: Lässt es sich nicht in einem Satz sagen, fehlt dem Sprint der Fokus.
3. **Benenne Einträge, die Kür sind**: So weißt du, was wegfallen kann, wenn etwas länger dauert als erwartet.
4. **Übertrage ehrlich**: Wurde etwas nicht fertig, kläre den Grund, bevor du es wieder zusagst.

<!-- Source: https://github.com/anthropics/knowledge-work-plugins at commit f25a35d97b8f776bae5361a19172c4d23b7694d6, product-management/skills/sprint-planning/SKILL.md.
     Licensed under the Apache License 2.0 (backend/app/skill_library/LICENSE of to-herd-cats-ai);
     translated into German and modified for to-herd-cats-ai (see backend/app/skill_library/NOTICE). -->
