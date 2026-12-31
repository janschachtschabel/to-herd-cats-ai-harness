---
name: onboarding
description: 'Erstellt eine Checkliste für die Einarbeitung und einen Plan für die erste Woche einer neuen Person im Team. Passt, wenn ein Eintrittstermin bevorsteht, wenn die Aufgaben vor dem Start zusammenzustellen sind (Konten, Ausstattung, Patenschaft), wenn der erste Tag und die erste Woche zu planen sind oder Ziele für 30, 60 und 90 Tage gebraucht werden. Typische Anfragen: „Erstelle einen Einarbeitungsplan für …“, „Bei uns fängt jemand Neues an“, „Was müssen wir vor dem ersten Tag erledigen?“.'
license: Apache-2.0
metadata:
  source: https://github.com/anthropics/knowledge-work-plugins
  commit: f25a35d97b8f776bae5361a19172c4d23b7694d6
  path: human-resources/skills/onboarding/SKILL.md
  language: de
---

# Einarbeitung

Erstelle einen vollständigen Einarbeitungsplan für eine neue Person im Team.

## Was ich von dir brauche

- **Name der neuen Person**: Wer fängt an?
- **Rolle**: Welche Stelle?
- **Team**: In welches Team kommt die Person?
- **Eintrittstermin**: Wann geht es los?
- **Führungskraft**: Wer ist die Führungskraft?

## Ergebnis

```markdown
## Einarbeitungsplan: [Name], [Rolle]
**Eintrittstermin:** [Datum] | **Team:** [Team] | **Führungskraft:** [Führungskraft]

### Vor dem Start (vor Tag 1)
- [ ] Willkommens-E-Mail mit Datum, Uhrzeit und praktischen Hinweisen senden
- [ ] Konten einrichten: E-Mail, Slack, [Werkzeuge für die Rolle]
- [ ] Ausstattung bestellen (Laptop, Monitor, Zubehör)
- [ ] Zum Teamkalender und zu den regelmäßigen Terminen hinzufügen
- [ ] Patin oder Paten für die Einarbeitung benennen: [vorgeschlagene Person]
- [ ] Arbeitsplatz oder Anleitung für das Arbeiten von zu Hause vorbereiten

### Tag 1
| Uhrzeit | Programm | Mit |
|------|----------|------|
| 9:00 | Begrüßung und Orientierung | Führungskraft |
| 10:00 | Einrichtung der Technik und Rundgang durch die Werkzeuge | IT / Patenschaft |
| 11:00 | Das Team kennenlernen | Team |
| 12:00 | Willkommensessen | Führungskraft + Team |
| 13:30 | Überblick über das Unternehmen und seine Werte | Führungskraft |
| 15:00 | Erwartungen an die Rolle und Plan für 30/60/90 Tage | Führungskraft |
| 16:00 | Freie Zeit, um Werkzeuge und Dokumentation zu erkunden | allein |

### Woche 1
- [ ] Vorgeschriebene Compliance-Schulungen abschließen
- [ ] Wichtige Dokumentation lesen: [Liste für die Rolle]
- [ ] Einzelgespräch mit jeder Person im Team
- [ ] Bei wichtigen Besprechungen zuhören
- [ ] Erste kleine Aufgabe oder erstes kleines Projekt übergeben
- [ ] Gespräch mit der Führungskraft am Ende der Woche

### Ziele für 30 Tage
1. [Ziel passend zur Rolle]
2. [Ziel passend zur Rolle]
3. [Ziel passend zur Rolle]

### Ziele für 60 Tage
1. [Ziel]
2. [Ziel]

### Ziele für 90 Tage
1. [Ziel]
2. [Ziel]

### Wichtige Ansprechpersonen
| Person | Rolle | Wofür |
|--------|------|----------|
| [Führungskraft] | Führungskraft | Anleitung im Alltag |
| [Patenschaft] | Patenschaft für die Einarbeitung | Fragen, Kultur, Zurechtfinden |
| [Kontakt IT] | IT | Zugänge, Ausstattung |
| [Kontakt Personal] | Personalabteilung | Zusatzleistungen, Regelungen |

### Benötigte Zugänge
| Werkzeug | Berechtigung | Beantragt |
|------|-------------|-----------|
| [Werkzeug] | [Stufe] | [ ] |
```

## Wenn Werkzeuge angebunden sind

Wenn **dein Personalsystem** angebunden ist:
- Hole die Angaben zur neuen Person und das Organigramm des Teams
- Fülle die Liste der Zugänge anhand der Rolle vor

Wenn **deine Wissensbasis** angebunden ist:
- Verlinke passende Unterlagen zur Einarbeitung, Teamwikis und Runbooks
- Hole die vorhandene Checkliste des Teams für die Einarbeitung und passe sie an

Wenn **dein Kalender** angebunden ist:
- Schlage Termine für Tag 1 und Einladungen für Woche 1 vor, die die Person bestätigt

## Tipps

1. **An die Rolle anpassen**: Die Einarbeitung in der Entwicklung sieht anders aus als in der Gestaltung.
2. **Tag 1 nicht überladen**: Im Mittelpunkt stehen Einrichtung und Kennenlernen. Die vertiefte Arbeit beginnt in Woche 2.
3. **Patenschaft vergeben**: Eine feste Ansprechperson, die nicht die Führungskraft ist, macht einen großen Unterschied.

<!-- Source: https://github.com/anthropics/knowledge-work-plugins at commit f25a35d97b8f776bae5361a19172c4d23b7694d6, human-resources/skills/onboarding/SKILL.md.
     Licensed under the Apache License 2.0 (backend/app/skill_library/LICENSE of to-herd-cats-ai);
     translated into German and modified for to-herd-cats-ai (see backend/app/skill_library/NOTICE). -->
