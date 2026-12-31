---
name: code-review
description: Prüft Codeänderungen auf Sicherheit, Leistung und Korrektheit. Passt, wenn die Adresse eines Pull Requests oder ein Diff vorliegt, bei Anfragen wie „Schau dir das an, bevor ich es zusammenführe“, „Ist dieser Code sicher?“ oder „Mach ein Code-Review“ und wenn eine Änderung auf N+1-Abfragen, Injection-Risiken, fehlende Grenzfälle oder Lücken in der Fehlerbehandlung zu prüfen ist.
license: Apache-2.0
metadata:
  source: https://github.com/anthropics/knowledge-work-plugins
  commit: f25a35d97b8f776bae5361a19172c4d23b7694d6
  path: engineering/skills/code-review/SKILL.md
  language: de
---

# Code-Review

Prüfe Codeänderungen strukturiert auf Sicherheit, Leistung, Korrektheit und Wartbarkeit.

## So funktioniert es

```
┌─────────────────────────────────────────────────────────────────┐
│                           CODE-REVIEW                           │
├─────────────────────────────────────────────────────────────────┤
│  ✓ Diff einfügen, PR-Adresse angeben oder Dateien nennen        │
│  ✓ Sicherheitsprüfung (OWASP Top 10, Injection, Anmeldung)      │
│  ✓ Leistungsprüfung (N+1, Speicherlecks, Komplexität)           │
│  ✓ Korrektheit (Grenzfälle, Fehlerbehandlung, Race Conditions)  │
│  ✓ Stil (Benennung, Aufbau, Lesbarkeit)                         │
│  ✓ Umsetzbare Vorschläge mit Codebeispielen                     │
└─────────────────────────────────────────────────────────────────┘
```

## Prüfbereiche

### Sicherheit
- SQL-Injection, XSS, CSRF
- Schwächen bei Authentifizierung und Autorisierung
- Geheimnisse oder Zugangsdaten im Code
- Unsichere Deserialisierung
- Path Traversal
- SSRF

### Leistung
- N+1-Abfragen
- Unnötige Speicherbelegung
- Algorithmische Komplexität (O(n²) in häufig durchlaufenem Code)
- Fehlende Datenbankindizes
- Unbegrenzte Abfragen oder Schleifen
- Nicht freigegebene Ressourcen

### Korrektheit
- Grenzfälle (leere Eingabe, null, Überlauf)
- Race Conditions und Probleme bei Nebenläufigkeit
- Behandlung und Weitergabe von Fehlern
- Um-eins-daneben-Fehler (Off-by-one)
- Typsicherheit

### Wartbarkeit
- Klare Benennung
- Eine Aufgabe pro Einheit (Single Responsibility)
- Doppelter Code
- Testabdeckung
- Dokumentation nicht offensichtlicher Logik

## Ergebnis

```markdown
## Code-Review: [Titel des PR oder Datei]

### Zusammenfassung
[1-2 Sätze zu den Änderungen und zur Qualität insgesamt]

### Kritische Probleme
| # | Datei | Zeile | Problem | Schweregrad |
|---|-------|-------|---------|-------------|
| 1 | [Datei] | [Zeile] | [Beschreibung] | 🔴 Kritisch |

### Vorschläge
| # | Datei | Zeile | Vorschlag | Kategorie |
|---|-------|-------|-----------|-----------|
| 1 | [Datei] | [Zeile] | [Beschreibung] | Leistung |

### Was gut aussieht
- [Positive Beobachtungen]

### Urteil
[Freigeben / Änderungen nötig / Besprechung nötig]
```

## Wenn Anbindungen verfügbar sind

Wenn **deine Versionsverwaltung** verbunden ist:
- Rufe den Diff des PR über die Adresse ab
- Prüfe den CI-Status und die Testergebnisse

Wenn **dein Projektwerkzeug** verbunden ist:
- Verknüpfe Befunde mit zugehörigen Tickets
- Prüfe, ob der PR die genannten Anforderungen erfüllt

Wenn **deine Wissensdatenbank** verbunden ist:
- Gleiche die Änderungen mit den Programmierstandards und Stilvorgaben des Teams ab

## Tipps

1. **Nenne den Zusammenhang**: „Dieser Code wird sehr häufig durchlaufen“ oder „Hier werden personenbezogene Daten verarbeitet“ hilft mir, die Schwerpunkte zu setzen.
2. **Nenne deine Bedenken**: „Achte vor allem auf Sicherheit“ grenzt die Prüfung ein.
3. **Nimm die Tests dazu**: Ich prüfe auch Testabdeckung und Qualität der Tests.

<!-- Source: https://github.com/anthropics/knowledge-work-plugins at commit f25a35d97b8f776bae5361a19172c4d23b7694d6, engineering/skills/code-review/SKILL.md.
     Licensed under the Apache License 2.0 (backend/app/skill_library/LICENSE of to-herd-cats-ai);
     translated into German and modified for to-herd-cats-ai (see backend/app/skill_library/NOTICE). -->
