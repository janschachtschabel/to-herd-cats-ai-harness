---
name: debug
description: 'Strukturierte Fehlersuche: nachstellen, eingrenzen, Ursache finden, beheben. Verwenden bei einer Fehlermeldung oder einem Stacktrace, bei Anfragen wie „Auf dem Testsystem geht es, in Produktion nicht“, „Seit dem Deployment ist etwas kaputt“, „Warum funktioniert das nicht?“ oder wenn sich etwas anders verhält als erwartet und die Ursache nicht offensichtlich ist.'
license: Apache-2.0
metadata:
  source: https://github.com/anthropics/knowledge-work-plugins
  commit: f25a35d97b8f776bae5361a19172c4d23b7694d6
  path: engineering/skills/debug/SKILL.md
  language: de
---

# Fehlersuche

Führe eine strukturierte Fehlersuche durch, um Probleme systematisch zu finden und zu beheben.

## So funktioniert es

```
┌─────────────────────────────────────────────────────────────────┐
│                           FEHLERSUCHE                           │
├─────────────────────────────────────────────────────────────────┤
│  Schritt 1: NACHSTELLEN                                         │
│  ✓ Erwartetes und tatsächliches Verhalten verstehen             │
│  ✓ Genaue Schritte zum Nachstellen bestimmen                    │
│  ✓ Umfang klären (seit wann? wer ist betroffen?)                │
│                                                                 │
│  Schritt 2: EINGRENZEN                                          │
│  ✓ Komponente, Dienst oder Codepfad eingrenzen                  │
│  ✓ Letzte Änderungen prüfen (Deployments, Konfiguration,        │
│    Abhängigkeiten)                                              │
│  ✓ Protokolle und Fehlermeldungen durchsehen                    │
│                                                                 │
│  Schritt 3: URSACHE FINDEN                                      │
│  ✓ Hypothesen aufstellen und prüfen                             │
│  ✓ Codepfad nachverfolgen                                       │
│  ✓ Eigentliche Ursache bestimmen (nicht nur Symptome)           │
│                                                                 │
│  Schritt 4: BEHEBEN                                             │
│  ✓ Lösung vorschlagen und erklären                              │
│  ✓ Nebenwirkungen und Grenzfälle bedenken                       │
│  ✓ Tests gegen ein erneutes Auftreten vorschlagen               │
└─────────────────────────────────────────────────────────────────┘
```

## Was ich von dir brauche

Beschreibe mir das Problem. Hilfreich ist alles davon:
- Fehlermeldung oder Stacktrace
- Schritte zum Nachstellen
- Was sich zuletzt geändert hat
- Protokolle oder Bildschirmfotos
- Erwartetes und tatsächliches Verhalten

## Ausgabe

```markdown
## Bericht zur Fehlersuche: [Problem in Kurzform]

### Nachstellen
- **Erwartet**: [Was passieren sollte]
- **Tatsächlich**: [Was stattdessen passiert]
- **Schritte**: [Wie sich der Fehler nachstellen lässt]

### Ursache
[Erklärung, warum der Fehler auftritt]

### Behebung
[Nötige Änderungen am Code oder an der Konfiguration]

### Vorbeugung
- [Test, der ergänzt werden sollte]
- [Absicherung, die eingebaut werden sollte]
```

## Wenn Konnektoren verfügbar sind

Wenn **euer Monitoring** verbunden ist:
- Rufe Protokolle, Fehlerraten und Messwerte aus der Zeit rund um das Problem ab
- Zeige Deployments und Konfigurationsänderungen aus jüngster Zeit, die damit zusammenhängen könnten

Wenn **eure Quellcodeverwaltung** verbunden ist:
- Finde neuere Commits und Pull Requests, die die betroffenen Codepfade berühren
- Prüfe, ob das Problem mit einer bestimmten Änderung zusammenhängt

Wenn **euer Projektverwaltungssystem** verbunden ist:
- Suche nach verwandten Fehlermeldungen oder bekannten Problemen
- Lege ein Ticket für die Behebung an, sobald sie feststeht

## Tipps

1. **Gib Fehlermeldungen wörtlich weiter**: Umschreibe sie nicht. Auf den genauen Wortlaut kommt es an.
2. **Sage, was sich geändert hat**: Deployments, aktualisierte Abhängigkeiten und Konfigurationsänderungen aus jüngster Zeit sind die Hauptverdächtigen.
3. **Nenne die Umstände**: „Auf dem Testsystem geht es, in Produktion nicht“ oder „Betrifft nur große Datenmengen“ grenzt das Problem schnell ein.

<!-- Source: https://github.com/anthropics/knowledge-work-plugins at commit f25a35d97b8f776bae5361a19172c4d23b7694d6, engineering/skills/debug/SKILL.md.
     Licensed under the Apache License 2.0 (backend/app/skill_library/LICENSE of to-herd-cats-ai);
     translated into German and modified for to-herd-cats-ai (see backend/app/skill_library/NOTICE). -->
