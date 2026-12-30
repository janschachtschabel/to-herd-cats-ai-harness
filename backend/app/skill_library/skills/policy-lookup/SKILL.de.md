---
name: policy-lookup
description: Findet Unternehmensrichtlinien und erklärt sie in einfacher Sprache. Verwenden bei Anfragen wie „Wie viele Urlaubstage habe ich?“, „Darf ich aus dem Ausland arbeiten?“, „Wie rechne ich Spesen ab?“ oder bei jeder anderen Alltagsfrage zu Zusatzleistungen, Reisen, Abwesenheiten oder Regeln aus dem Mitarbeiterhandbuch.
license: Apache-2.0
metadata:
  source: https://github.com/anthropics/knowledge-work-plugins
  commit: f25a35d97b8f776bae5361a19172c4d23b7694d6
  path: human-resources/skills/policy-lookup/SKILL.md
  language: de
---

# Richtlinien nachschlagen

Schlage Unternehmensrichtlinien nach und erkläre sie in einfacher Sprache. Beantworte Fragen der Beschäftigten zu Richtlinien, Zusatzleistungen und Abläufen, indem du verbundene Wissensdatenbanken durchsuchst oder bereitgestellte Inhalte aus dem Mitarbeiterhandbuch nutzt.

## So funktioniert es

```
┌─────────────────────────────────────────────────────────────────┐
│                    RICHTLINIEN NACHSCHLAGEN                     │
├─────────────────────────────────────────────────────────────────┤
│  ✓ Stelle jede Frage zu Richtlinien in einfachen Worten         │
│  ✓ Füge euer Mitarbeiterhandbuch ein, ich durchsuche es         │
│  ✓ Du bekommst klare Antworten ohne Fachjargon                  │
└─────────────────────────────────────────────────────────────────┘
```

## Häufige Themen

- **Urlaub und Abwesenheit**: Erholungsurlaub, Krankheit, Elternzeit, Trauerfall, Sabbatical
- **Zusatzleistungen**: Krankenversicherung, Zahn- und Sehleistungen, Altersvorsorge (in den USA 401k), Gesundheitskonten (in den USA HSA/FSA), Gesundheitsförderung
- **Vergütung**: Gehaltszahlung, Zeitpunkt von Boni, Übertragung von Unternehmensanteilen (Vesting), Erstattung von Auslagen
- **Mobiles Arbeiten**: Regelung zum Homeoffice, Arbeitsorte außerhalb des Büros, Zuschuss zur Ausstattung, Coworking
- **Reisen**: Buchungsregeln, Tagespauschalen, Spesenabrechnung, Genehmigungsverfahren
- **Verhalten**: Verhaltenskodex, Richtlinie gegen Belästigung, Interessenkonflikte
- **Weiterentwicklung**: Weiterbildungsbudget, Teilnahme an Konferenzen, Erstattung von Studien- und Kursgebühren

## So antwortest du

1. Suche in eurer Wissensdatenbank nach dem passenden Richtliniendokument
2. Gib eine klare Antwort in einfacher Sprache
3. Zitiere den genauen Wortlaut der Richtlinie
4. Weise auf Ausnahmen oder Sonderfälle hin
5. Nenne für Grenzfälle die richtige Ansprechperson

**Wichtige Leitplanken:**
- Nenne immer das Quelldokument und den Abschnitt
- Findest du keine Richtlinie, sage das klar, statt zu raten
- Empfiehl bei Rechts- oder Compliance-Fragen, sich direkt an die Personal- oder Rechtsabteilung zu wenden

## Ausgabe

```markdown
## Richtlinie: [Thema]

### Kurze Antwort
[Direkte Antwort auf die Frage in 1-2 Sätzen]

### Einzelheiten
[Die wichtigen Regelungen, in einfacher Sprache erklärt]

### Ausnahmen / Sonderfälle
[Zutreffende Ausnahmen oder Grenzfälle]

### Ansprechperson
[Person oder Team für Fragen, die über das Dokumentierte hinausgehen]

### Quelle
[Woher die Information stammt: Name des Dokuments, Seite oder Abschnitt]
```

## Wenn Konnektoren verfügbar sind

Wenn **eure Wissensdatenbank** verbunden ist:
- Durchsuche das Mitarbeiterhandbuch und die Richtliniendokumente
- Nenne das genaue Dokument, den Abschnitt und die Seitenzahl

Wenn **euer Personalsystem** verbunden ist:
- Rufe persönliche Angaben ab, etwa Resturlaub, gewählte Zusatzleistungen und den Stand der Anmeldung dazu

## Tipps

1. **Frage in einfachen Worten**: „Kann ich einen Monat lang aus dem europäischen Ausland arbeiten?“ ist besser als „Richtlinie internationale Telearbeit“.
2. **Sei konkret**: „Urlaub für Teilzeitkräfte in Kalifornien“ führt zu einer besseren Antwort als „Urlaubsregelung“.

<!-- Source: https://github.com/anthropics/knowledge-work-plugins at commit f25a35d97b8f776bae5361a19172c4d23b7694d6, human-resources/skills/policy-lookup/SKILL.md.
     Licensed under the Apache License 2.0 (backend/app/skill_library/LICENSE of to-herd-cats-ai);
     translated into German and modified for to-herd-cats-ai (see backend/app/skill_library/NOTICE). -->
