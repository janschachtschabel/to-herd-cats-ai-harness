---
name: incident-response
description: 'Führt durch die Bearbeitung einer Störung: einschätzen, informieren, beheben und das Postmortem schreiben. Passt bei Meldungen wie „Wir haben eine Störung“, „Die Produktion steht“ oder „Das System ist ausgefallen“, bei einem Alarm, dessen Schweregrad einzuschätzen ist, für eine Statusmeldung während der Störung oder für eine Nachbetrachtung ohne Schuldzuweisung nach der Behebung („Schreib das Postmortem“).'
license: Apache-2.0
metadata:
  source: https://github.com/anthropics/knowledge-work-plugins
  commit: f25a35d97b8f776bae5361a19172c4d23b7694d6
  path: engineering/skills/incident-response/SKILL.md
  language: de
---

# Störungsbearbeitung

Begleite eine Störung von der Erkennung bis zum Postmortem.

## Modi

```
neu [Beschreibung]    # Eine neue Störung anlegen
update [Stand]        # Eine Statusmeldung veröffentlichen
postmortem            # Postmortem aus den Daten der Störung erstellen
```

Ist kein Modus angegeben, frage, in welcher Phase sich die Störung befindet.

## So funktioniert es

```
┌─────────────────────────────────────────────────────────────────┐
│                       STÖRUNGSBEARBEITUNG                       │
├─────────────────────────────────────────────────────────────────┤
│  Phase 1: EINSCHÄTZEN                                           │
│  ✓ Schweregrad bestimmen (SEV1-4)                               │
│  ✓ Betroffene Systeme und Personen ermitteln                    │
│  ✓ Rollen vergeben (Einsatzleitung, Kommunikation, Technik)     │
│                                                                 │
│  Phase 2: INFORMIEREN                                           │
│  ✓ Interne Statusmeldung entwerfen                              │
│  ✓ Nachricht an die Kundschaft entwerfen (falls nötig)          │
│  ✓ Krisenraum und Takt der Meldungen festlegen                  │
│                                                                 │
│  Phase 3: EINDÄMMEN                                             │
│  ✓ Ergriffene Gegenmaßnahmen dokumentieren                      │
│  ✓ Zeitlichen Ablauf festhalten                                 │
│  ✓ Behebung bestätigen                                          │
│                                                                 │
│  Phase 4: POSTMORTEM                                            │
│  ✓ Postmortem ohne Schuldzuweisung                              │
│  ✓ Zeitlichen Ablauf rekonstruieren                             │
│  ✓ Grundursache analysieren (5-Why-Methode)                     │
│  ✓ Maßnahmen mit Verantwortlichen                               │
└─────────────────────────────────────────────────────────────────┘
```

## Einstufung des Schweregrads

| Stufe | Kriterien | Reaktionszeit |
|-------|-----------|---------------|
| SEV1 | Dienst ausgefallen, alle betroffen | Sofort, alle verfügbaren Kräfte |
| SEV2 | Wichtige Funktion beeinträchtigt, viele betroffen | Innerhalb von 15 Minuten |
| SEV3 | Problem mit einer kleineren Funktion, einige betroffen | Innerhalb von 1 Stunde |
| SEV4 | Kosmetisches Problem oder geringe Auswirkung | Am nächsten Arbeitstag |

## Hinweise zur Kommunikation

Informiere in regelmäßigen Abständen klar und sachlich. Nenne: was passiert, wer betroffen ist, was wir tun und wann die nächste Meldung kommt.

## Ergebnis: Statusmeldung

```markdown
## Statusmeldung zur Störung: [Titel]
**Schweregrad:** SEV[1-4] | **Status:** Wird untersucht | Ursache gefunden | Wird beobachtet | Behoben
**Auswirkung:** [Wer/was ist betroffen]
**Letzte Aktualisierung:** [Zeitstempel]

### Aktueller Stand
[Was wir jetzt wissen]

### Ergriffene Maßnahmen
- [Maßnahme 1]
- [Maßnahme 2]

### Nächste Schritte
- [Was als Nächstes passiert und bis wann voraussichtlich]

### Zeitlicher Ablauf
| Zeit | Ereignis |
|------|----------|
| [HH:MM] | [Ereignis] |
```

## Ergebnis: Postmortem

```markdown
## Postmortem: [Titel der Störung]
**Datum:** [Datum] | **Dauer:** [X Stunden] | **Schweregrad:** SEV[X]
**Verfasst von:** [Namen] | **Status:** Entwurf

### Zusammenfassung
[2-3 Sätze in einfacher Sprache]

### Auswirkung
- [Betroffene Personen]
- [Dauer der Auswirkung]
- [Geschäftliche Auswirkung, falls bezifferbar]

### Zeitlicher Ablauf
| Zeit (UTC) | Ereignis |
|------------|----------|
| [HH:MM] | [Ereignis] |

### Grundursache
[Ausführliche Erklärung, was die Störung verursacht hat]

### 5-Why-Analyse
1. Warum trat [Symptom] auf? → [Weil …]
2. Warum trat [Ursache 1] auf? → [Weil …]
3. Warum trat [Ursache 2] auf? → [Weil …]
4. Warum trat [Ursache 3] auf? → [Weil …]
5. Warum trat [Ursache 4] auf? → [Grundursache]

### Was gut lief
- [Was funktioniert hat]

### Was schlecht lief
- [Was nicht funktioniert hat]

### Maßnahmen
| Maßnahme | Verantwortlich | Priorität | Fällig am |
|----------|----------------|-----------|-----------|
| [Maßnahme] | [Person] | P0/P1/P2 | [Datum] |

### Lehren
[Wichtigste Erkenntnisse für das Team]
```

## Wenn Anbindungen verfügbar sind

Wenn **deine Systemüberwachung** verbunden ist:
- Rufe Einzelheiten und Messwerte des Alarms ab
- Zeige Verläufe der betroffenen Messwerte

Wenn **dein Werkzeug für Störungsmanagement** verbunden ist:
- Lege die Störung in PagerDuty/Opsgenie an oder aktualisiere sie
- Alarmiere die Rufbereitschaft

Wenn **dein Chat** verbunden ist:
- Veröffentliche Statusmeldungen im Störungskanal
- Lege einen Kanal als Krisenraum an

## Tipps

1. **Fang sofort an zu schreiben**: Warte nicht, bis alle Informationen vorliegen. Ergänze, sobald du mehr weißt.
2. **Bleib bei den Fakten**: Was wir wissen, was wir getan haben, was als Nächstes kommt. Keine Spekulation.
3. **Postmortems weisen keine Schuld zu**: Betrachte Systeme und Abläufe, nicht einzelne Personen.

<!-- Source: https://github.com/anthropics/knowledge-work-plugins at commit f25a35d97b8f776bae5361a19172c4d23b7694d6, engineering/skills/incident-response/SKILL.md.
     Licensed under the Apache License 2.0 (backend/app/skill_library/LICENSE of to-herd-cats-ai);
     translated into German and modified for to-herd-cats-ai (see backend/app/skill_library/NOTICE). -->
