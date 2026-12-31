---
name: accessibility-review
description: Prüft einen Entwurf oder eine Seite auf Barrierefreiheit nach WCAG 2.1 AA. Verwenden bei Anfragen wie „Prüfe die Barrierefreiheit“, „Ist das barrierefrei?“, „Reicht der Kontrast?“ oder wenn ein Entwurf vor der Übergabe auf Farbkontrast, Tastaturbedienung, Größe der Touch-Ziele oder das Verhalten mit Screenreadern geprüft werden soll.
license: Apache-2.0
metadata:
  source: https://github.com/anthropics/knowledge-work-plugins
  commit: f25a35d97b8f776bae5361a19172c4d23b7694d6
  path: design/skills/accessibility-review/SKILL.md
  language: de
---

# Prüfung der Barrierefreiheit

Prüfe einen Entwurf oder eine Seite auf Barrierefreiheit nach WCAG 2.1 AA.

## Kurzübersicht WCAG 2.1 AA

### Wahrnehmbar
- **1.1.1** Nicht-Text-Inhalte haben einen Alternativtext
- **1.3.1** Informationen und Struktur werden semantisch vermittelt
- **1.4.3** Kontrastverhältnis >= 4.5:1 (normaler Text), >= 3:1 (großer Text)
- **1.4.11** Kontrast von Nicht-Text-Inhalten >= 3:1 (Bedienelemente, Grafiken)

### Bedienbar
- **2.1.1** Alle Funktionen sind mit der Tastatur nutzbar
- **2.4.3** Logische Fokusreihenfolge
- **2.4.7** Sichtbarer Fokus
- **2.5.5** Touch-Ziele >= 44x44 CSS-Pixel (Stufe AAA, empfohlen)

### Verständlich
- **3.2.1** Vorhersehbar beim Fokussieren (keine unerwarteten Änderungen)
- **3.3.1** Fehler werden erkannt und beschrieben
- **3.3.2** Beschriftungen oder Anweisungen für Eingaben

### Robust
- **4.1.2** Name, Rolle, Wert für alle Bedienelemente

## Häufige Probleme

1. Zu geringer Farbkontrast
2. Fehlende Beschriftungen in Formularen
3. Interaktive Elemente sind nicht mit der Tastatur erreichbar
4. Fehlender Alternativtext bei bedeutungstragenden Bildern
5. Fokusfallen in modalen Dialogen
6. Fehlende ARIA-Landmarks
7. Automatisch startende Medien ohne Steuerung
8. Zeitlimits ohne Möglichkeit zur Verlängerung

## Vorgehen beim Testen

1. Automatisierte Prüfung (findet etwa 30 % der Probleme)
2. Bedienung ausschließlich mit der Tastatur
3. Test mit Screenreadern (VoiceOver, NVDA)
4. Prüfung der Farbkontraste
5. Vergrößerung auf 200 %: Bleibt das Layout intakt?

## Ausgabe

```markdown
## Prüfung der Barrierefreiheit: [Name des Entwurfs oder der Seite]
**Standard:** WCAG 2.1 AA | **Datum:** [Datum]

### Zusammenfassung
**Gefundene Probleme:** [X] | **Kritisch:** [X] | **Schwerwiegend:** [X] | **Gering:** [X]

### Ergebnisse

#### Wahrnehmbar
| # | Problem | WCAG-Kriterium | Schweregrad | Empfehlung |
|---|---------|----------------|-------------|------------|
| 1 | [Problem] | [1.4.3 Kontrast] | 🔴 Kritisch | [Behebung] |

#### Bedienbar
| # | Problem | WCAG-Kriterium | Schweregrad | Empfehlung |
|---|---------|----------------|-------------|------------|
| 1 | [Problem] | [2.1.1 Tastatur] | 🟡 Schwerwiegend | [Behebung] |

#### Verständlich
| # | Problem | WCAG-Kriterium | Schweregrad | Empfehlung |
|---|---------|----------------|-------------|------------|
| 1 | [Problem] | [3.3.2 Beschriftungen] | 🟢 Gering | [Behebung] |

#### Robust
| # | Problem | WCAG-Kriterium | Schweregrad | Empfehlung |
|---|---------|----------------|-------------|------------|
| 1 | [Problem] | [4.1.2 Name, Rolle, Wert] | 🟡 Schwerwiegend | [Behebung] |

### Prüfung der Farbkontraste
| Element | Vordergrund | Hintergrund | Verhältnis | Erforderlich | Bestanden? |
|---------|-------------|-------------|------------|--------------|------------|
| [Fließtext] | [Farbe] | [Farbe] | [X]:1 | 4.5:1 | ✅/❌ |

### Tastaturbedienung
| Element | Tab-Reihenfolge | Eingabe-/Leertaste | Escape | Pfeiltasten |
|---------|-----------------|--------------------|--------|-------------|
| [Element] | [Position] | [Verhalten] | [Verhalten] | [Verhalten] |

### Screenreader
| Element | Ansage | Problem |
|---------|--------|---------|
| [Element] | [Was der Screenreader sagt] | [Problem, falls vorhanden] |

### Vorrangige Korrekturen
1. **[Kritische Korrektur]**: Betrifft [wen] und verhindert [was]
2. **[Schwerwiegende Korrektur]**: Verbessert [was] für [wen]
3. **[Geringe Korrektur]**: Wünschenswert
```

## Wenn Konnektoren verfügbar sind

Wenn **euer Designwerkzeug** verbunden ist:
- Lies Farbwerte, Schriftgrößen und Touch-Ziele direkt aus Figma aus
- Prüfe ARIA-Rollen und Tastaturverhalten der Komponenten in der Designspezifikation

Wenn **euer Projektverwaltungssystem** verbunden ist:
- Lege für jeden Befund ein Ticket mit Schweregrad und WCAG-Kriterium an
- Verknüpfe die Befunde mit vorhandenen Epics zur Verbesserung der Barrierefreiheit

## Tipps

1. **Beginne mit Kontrast und Tastatur**: Damit findest du die häufigsten und folgenreichsten Probleme.
2. **Teste mit echten Hilfsmitteln**: Meine Prüfung ist ein guter Anfang, aber Tests von Hand mit VoiceOver oder NVDA finden Dinge, die ich nicht erkennen kann.
3. **Priorisiere nach Auswirkung**: Behebe zuerst, was Menschen an der Nutzung hindert. Der Feinschliff kommt später.

<!-- Source: https://github.com/anthropics/knowledge-work-plugins at commit f25a35d97b8f776bae5361a19172c4d23b7694d6, design/skills/accessibility-review/SKILL.md.
     Licensed under the Apache License 2.0 (backend/app/skill_library/LICENSE of to-herd-cats-ai);
     translated into German and modified for to-herd-cats-ai (see backend/app/skill_library/NOTICE). -->
