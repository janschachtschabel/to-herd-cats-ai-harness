---
name: runbook
description: 'Erstellt oder aktualisiert ein Runbook für eine wiederkehrende Aufgabe oder einen festen Ablauf im Betrieb. Passt, wenn eine Aufgabe so beschrieben werden soll, dass Rufbereitschaft oder Betrieb sie jederzeit wiederholen können, wenn Wissen aus den Köpfen in genaue Schritte und Befehle übersetzt wird, wenn einem Ablauf Fehlersuche und Rückweg fehlen oder wenn Eskalationswege festzuhalten sind. Typische Anfragen: „Schreib ein Runbook für …“, „Dokumentiere diesen Ablauf“, „Was tun, wenn das schiefgeht?“, „Erstelle eine Betriebsanleitung“.'
license: Apache-2.0
metadata:
  source: https://github.com/anthropics/knowledge-work-plugins
  commit: f25a35d97b8f776bae5361a19172c4d23b7694d6
  path: operations/skills/runbook/SKILL.md
  language: de
---

# Runbook

Erstelle ein Runbook, das eine wiederkehrende Aufgabe oder einen festen Ablauf Schritt für Schritt beschreibt.

## Ausgabe

```markdown
## Runbook: [Name der Aufgabe]
**Zuständig:** [Team/Person] | **Häufigkeit:** [Täglich/Wöchentlich/Monatlich/Bei Bedarf]
**Zuletzt aktualisiert:** [Datum] | **Zuletzt ausgeführt:** [Datum]

### Zweck
[Was dieses Runbook leistet und wann es zu verwenden ist]

### Voraussetzungen
- [ ] [Nötiger Zugang oder nötige Berechtigung]
- [ ] [Benötigtes Werkzeug oder System]
- [ ] [Benötigte Daten oder Eingaben]

### Ablauf

#### Schritt 1: [Name]
```
[Genauer Befehl, genaue Handlung oder Anweisung]
```
**Erwartetes Ergebnis:** [Was geschehen soll]
**Wenn es fehlschlägt:** [Was zu tun ist]

#### Schritt 2: [Name]
```
[Genauer Befehl, genaue Handlung oder Anweisung]
```
**Erwartetes Ergebnis:** [Was geschehen soll]
**Wenn es fehlschlägt:** [Was zu tun ist]

### Erfolgskontrolle
- [ ] [Woran zu erkennen ist, dass die Aufgabe erfolgreich abgeschlossen ist]
- [ ] [Was zu prüfen ist]

### Fehlersuche
| Symptom | Wahrscheinliche Ursache | Abhilfe |
|---------|-------------|-----|
| [Was zu sehen ist] | [Warum] | [Was zu tun ist] |

### Rückgängig machen
[Wie sich das zurücknehmen lässt, wenn etwas schiefgeht]

### Eskalation
| Situation | Kontakt | Kontaktweg |
|-----------|---------|--------|
| [Wann zu eskalieren ist] | [Wer] | [Wie die Person zu erreichen ist] |

### Verlauf
| Datum | Ausgeführt von | Anmerkungen |
|------|--------|-------|
| [Datum] | [Person] | [Probleme oder Beobachtungen] |
```

## Wenn Anbindungen verfügbar sind

Wenn **deine Wissensdatenbank** verbunden ist:
- Suche nach vorhandenen Runbooks, um sie zu aktualisieren, statt neu anzufangen
- Veröffentliche das fertige Runbook im Wiki des Betriebs

Wenn **dein Werkzeug für IT-Servicemanagement** verbunden ist:
- Verknüpfe das Runbook mit den passenden Störungsarten und Änderungsanträgen
- Übernimm die Kontakte für die Eskalation aus den Bereitschaftsplänen

## Tipps

1. **Sei übergenau**: „Führe das Skript aus“ ist kein Schritt. „Führe `python sync.py --prod --dry-run` auf dem Betriebsserver aus“ ist einer.
2. **Beschreibe Fehlerfälle**: Was bei jedem Schritt schiefgehen kann und was dann zu tun ist.
3. **Erprobe das Runbook**: Lass jemanden danach arbeiten, der den Ablauf nicht kennt. Bessere die Stellen nach, an denen es hakt.

<!-- Source: https://github.com/anthropics/knowledge-work-plugins at commit f25a35d97b8f776bae5361a19172c4d23b7694d6, operations/skills/runbook/SKILL.md.
     Licensed under the Apache License 2.0 (backend/app/skill_library/LICENSE of to-herd-cats-ai);
     translated into German and modified for to-herd-cats-ai (see backend/app/skill_library/NOTICE). -->
