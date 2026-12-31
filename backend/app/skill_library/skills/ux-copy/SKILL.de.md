---
name: ux-copy
description: 'Schreibt oder prüft Texte für Benutzeroberflächen: kurze Hinweistexte, Fehlermeldungen, Leerzustände, Handlungsaufforderungen. Passt bei Anfragen wie „Schreib den Text für …“, „Was soll auf diesem Button stehen?“, „Prüfe diese Fehlermeldung“ oder wenn ein Button benannt, ein Bestätigungsdialog formuliert, ein Leerzustand gefüllt oder ein Einführungstext geschrieben werden soll.'
license: Apache-2.0
metadata:
  source: https://github.com/anthropics/knowledge-work-plugins
  commit: f25a35d97b8f776bae5361a19172c4d23b7694d6
  path: design/skills/ux-copy/SKILL.md
  language: de
---

# UX-Texte

Schreibe oder prüfe UX-Texte für jede Stelle einer Benutzeroberfläche.

## Was ich von dir brauche

- **Zusammenhang**: Um welche Ansicht, welchen Ablauf oder welche Funktion geht es?
- **Situation der nutzenden Person**: Was möchte sie gerade tun? Wie fühlt sie sich dabei?
- **Ton**: Förmlich, freundlich, verspielt, beruhigend?
- **Einschränkungen**: Zeichenbegrenzung, Richtlinien der Plattform?

## Grundsätze

1. **Klar**: Sag genau, was gemeint ist. Kein Fachjargon, nichts Mehrdeutiges.
2. **Knapp**: Verwende so wenige Wörter wie möglich, ohne dass etwas von der Bedeutung verloren geht.
3. **Einheitlich**: Überall dieselben Begriffe für dieselben Dinge.
4. **Nützlich**: Jedes Wort soll der Person helfen, ihr Ziel zu erreichen.
5. **Menschlich**: Schreibe wie ein hilfsbereiter Mensch, nicht wie ein Roboter.

## Textmuster

### Handlungsaufforderungen (CTAs)
- Nenne die Handlung mit einem Verb: „Kostenlos testen“, „Änderungen speichern“, „Bericht herunterladen“
- Sei konkret: „Konto erstellen“ statt „Absenden“
- Die Beschriftung muss zu dem passen, was danach geschieht

### Fehlermeldungen
Aufbau: Was ist passiert + Warum + Wie lässt es sich beheben
- „Zahlung fehlgeschlagen. Ihre Bank hat die Karte abgelehnt. Versuchen Sie es mit einer anderen Karte oder wenden Sie sich an Ihre Bank.“

### Leerzustände
Aufbau: Was ist das hier + Warum ist es leer + Wie geht es los
- „Noch keine Projekte. Erstellen Sie Ihr erstes Projekt, um mit Ihrem Team zusammenzuarbeiten.“

### Bestätigungsdialoge
- Mach die Aktion deutlich: „3 Dateien löschen?“ statt „Sind Sie sicher?“
- Beschreibe die Folgen: „Das lässt sich nicht rückgängig machen“
- Beschrifte Buttons mit der Aktion: „Dateien löschen“ / „Dateien behalten“ statt „OK“ / „Abbrechen“

### Tooltips
- Knapp, hilfreich, nie selbstverständlich

### Ladezustände
- Erwartungen klären, Unsicherheit nehmen

### Einführung für neue Nutzende
- Schrittweise vorgehen, immer nur ein Konzept auf einmal

## Stimme und Ton

Passe den Ton an die Situation an:
- **Erfolg**: Erfreut, aber nicht übertrieben
- **Fehler**: Einfühlsam und hilfreich
- **Warnung**: Klar und mit einem Hinweis, was zu tun ist
- **Neutral**: Informativ und knapp

## Ausgabe

```markdown
## UX-Text: [Zusammenhang]

### Empfohlener Text
**[Element]**: [Text]

### Alternativen
| Option | Text | Ton | Geeignet für |
|--------|------|-----|--------------|
| A | [Text] | [Ton] | [Wann einsetzen] |
| B | [Text] | [Ton] | [Wann einsetzen] |
| C | [Text] | [Ton] | [Wann einsetzen] |

### Begründung
[Warum dieser Text funktioniert: Situation der nutzenden Person, Klarheit, Handlungsorientierung]

### Hinweise zur Übersetzung
[Was Übersetzende wissen sollten: zu vermeidende Redewendungen, längere Texte in anderen Sprachen, kultureller Hintergrund]
```

## Falls Anbindungen vorhanden sind

Wenn **eure Wissensdatenbank** verbunden ist:
- Rufe eure Richtlinien zur Markenstimme und den Leitfaden für Texte ab
- Prüfe, ob es schon Textmuster und Vorgaben zur Terminologie gibt

Wenn **euer Designwerkzeug** verbunden ist:
- Sieh dir die Ansicht in Figma an, um den gesamten Ablauf zu verstehen
- Prüfe Zeichenbegrenzungen und Vorgaben des Layouts im Entwurf

## Tipps

1. **Beschreibe den Zusammenhang genau**: „Fehlermeldung bei fehlgeschlagener Zahlung“ ist besser als „Fehlermeldung“.
2. **Nenne eure Markenstimme**: „Wir sind professionell, aber herzlich“ hilft mir, euren Ton zu treffen.
3. **Bedenke die Gefühlslage der nutzenden Person**: Fehlermeldungen brauchen Einfühlungsvermögen. Erfolgsmeldungen dürfen Freude zeigen.

<!-- Source: https://github.com/anthropics/knowledge-work-plugins at commit f25a35d97b8f776bae5361a19172c4d23b7694d6, design/skills/ux-copy/SKILL.md.
     Licensed under the Apache License 2.0 (backend/app/skill_library/LICENSE of to-herd-cats-ai);
     translated into German and modified for to-herd-cats-ai (see backend/app/skill_library/NOTICE). -->
