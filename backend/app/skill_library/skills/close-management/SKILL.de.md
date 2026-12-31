---
name: close-management
description: 'Steuert den Monatsabschluss: Reihenfolge der Aufgaben, Abhängigkeiten und Stand der Bearbeitung. Passt, wenn der Abschlusskalender zu planen ist, der Fortschritt des Abschlusses verfolgt werden soll, Hindernisse zu finden sind oder die Abschlussarbeiten auf Tage verteilt werden müssen. Typische Anfragen: „Erstelle eine Checkliste für den Monatsabschluss“, „Wo stehen wir beim Abschluss?“, „Was blockiert den Abschluss?“, „Wie werden wir beim Monatsabschluss schneller?“.'
license: Apache-2.0
metadata:
  source: https://github.com/anthropics/knowledge-work-plugins
  commit: f25a35d97b8f776bae5361a19172c4d23b7694d6
  path: finance/skills/close-management/SKILL.md
  language: de
---

# Monatsabschluss steuern

**Wichtig**: Dieser Skill unterstützt die Abläufe beim Monatsabschluss, gibt aber keine Finanzberatung. Alle Abschlussarbeiten sollen von qualifizierten Fachleuten aus dem Finanz- und Rechnungswesen geprüft werden.

Checkliste für den Monatsabschluss, Reihenfolge und Abhängigkeiten der Aufgaben, Verfolgung des Stands und übliche Abschlussarbeiten nach Tagen.

## Checkliste für den Monatsabschluss

### Vorbereitung (letzte 2-3 Arbeitstage des Monats)

- [ ] Abschlusskalender und Erinnerungen an Fristen an alle Mitwirkenden senden
- [ ] Periodenabgrenzung (Cut-off) mit Kreditorenbuchhaltung, Debitorenbuchhaltung, Lohnabrechnung und Treasury abstimmen
- [ ] Prüfen, ob alle Vorsysteme normal arbeiten (ERP, Lohnabrechnung, Bank)
- [ ] Vorläufige Bankabstimmung abschließen (alles außer den Bewegungen des letzten Tages)
- [ ] Offene Bestellungen auf möglichen Abgrenzungsbedarf prüfen
- [ ] Prüfen, ob der Zeitplan der Lohnabrechnung zum Abschlussplan passt
- [ ] Angaben zu bekannten ungewöhnlichen Geschäftsvorfällen einholen

### Abschlusstag 1 (T+1: erster Arbeitstag nach Monatsende)

- [ ] Prüfen, ob alle Nebenbücher die Verarbeitung zum Periodenende abgeschlossen haben
- [ ] Abgrenzungen für erhaltene, aber noch nicht berechnete Waren und Leistungen buchen (Kreditoren)
- [ ] Lohnbuchungen und Lohnabgrenzung buchen (falls der Abrechnungszeitraum über das Monatsende reicht)
- [ ] Zahlungseingänge und Zahlungsausgänge bis zum Monatsende erfassen
- [ ] Konzerninterne Geschäftsvorfälle buchen und mit den Gegenparteien abstimmen
- [ ] Bankabstimmung mit dem endgültigen Kontoauszug abschließen
- [ ] Abschreibungslauf für das Anlagevermögen ausführen
- [ ] Auflösung der aktiven Rechnungsabgrenzung buchen

### Abschlusstag 2 (T+2)

- [ ] Buchungen zur Umsatzrealisierung und Anpassungen der abgegrenzten Umsätze abschließen
- [ ] Alle übrigen Abgrenzungsbuchungen vornehmen
- [ ] Abstimmung des Debitoren-Nebenbuchs abschließen
- [ ] Abstimmung des Kreditoren-Nebenbuchs abschließen
- [ ] Bestandskorrekturen erfassen (sofern zutreffend)
- [ ] Währungsumbewertung der Fremdwährungssalden buchen
- [ ] Mit der Abstimmung der Bilanzkonten beginnen

### Abschlusstag 3 (T+3)

- [ ] Alle Abstimmungen der Bilanzkonten abschließen
- [ ] Bei der Abstimmung erkannte Korrekturbuchungen vornehmen
- [ ] Konzerninterne Abstimmung und Eliminierungsbuchungen abschließen
- [ ] Vorläufige Saldenliste und Gewinn- und Verlustrechnung erstellen
- [ ] Vorläufige Abweichungsanalyse der Gewinn- und Verlustrechnung durchführen
- [ ] Wesentliche Abweichungen untersuchen und klären

### Abschlusstag 4 (T+4)

- [ ] Steuerbuchungen vornehmen (Ertragsteuern, Umsatzsteuer, Grundsteuer)
- [ ] Eigenkapitalentwicklung abschließen (aktienbasierte Vergütung, eigene Anteile)
- [ ] Alle Buchungen fertigstellen: vorläufiger Abschluss (Soft Close)
- [ ] Entwurf der Abschlussunterlagen erstellen (GuV, Bilanz, Kapitalflussrechnung)
- [ ] Ausführliche Abweichungsanalyse durchführen und Abweichungen erläutern
- [ ] Durchsicht der Abschlussunterlagen und wichtigsten Kennzahlen durch die Leitung

### Abschlusstag 5 (T+5)

- [ ] Letzte Anpassungen aus der Durchsicht der Leitung buchen
- [ ] Abschlussunterlagen fertigstellen: endgültiger Abschluss (Hard Close)
- [ ] Periode im ERP oder Hauptbuch sperren
- [ ] Berichtspaket an die Empfängerinnen und Empfänger verteilen
- [ ] Prognosen anhand der Ist-Zahlen aktualisieren
- [ ] Rückblick auf den Abschluss halten und Verbesserungen für den Ablauf festhalten

## Reihenfolge und Abhängigkeiten der Aufgaben

### Übersicht der Abhängigkeiten

Die Aufgaben sind danach geordnet, was fertig sein muss, bevor die nächste beginnen kann:

```
STUFE 1 (keine Abhängigkeiten, Beginn sofort an T+1):
├── Zahlungseingänge und -ausgänge erfassen
├── Kontoauszüge abrufen
├── Lohnabrechnung verarbeiten und abgrenzen
├── Abschreibungslauf für das Anlagevermögen
├── Aktive Rechnungsabgrenzung auflösen
├── Kreditorische Abgrenzungen vorbereiten
└── Konzerninterne Geschäftsvorfälle buchen

STUFE 2 (setzt Stufe 1 voraus):
├── Bankabstimmung (braucht: Zahlungsbuchungen + Kontoauszug)
├── Umsatzrealisierung (braucht: endgültige Rechnungs- und Lieferdaten)
├── Abstimmung Debitoren-Nebenbuch (braucht: alle Umsatz- und Zahlungsbuchungen)
├── Abstimmung Kreditoren-Nebenbuch (braucht: alle Kreditorenbuchungen und Abgrenzungen)
├── Währungsumbewertung (braucht: alle Fremdwährungsbuchungen)
└── Übrige Abgrenzungsbuchungen (braucht: Durchsicht aller Quelldaten)

STUFE 3 (setzt Stufe 2 voraus):
├── Alle Abstimmungen der Bilanzkonten (braucht: alle Buchungen)
├── Konzerninterne Abstimmung (braucht: Buchungen beider Seiten)
├── Korrekturbuchungen aus den Abstimmungen
└── Vorläufige Saldenliste

STUFE 4 (setzt Stufe 3 voraus):
├── Steuerbuchungen (braucht: endgültiges Ergebnis vor Steuern)
├── Eigenkapitalentwicklung
├── Konsolidierung und Eliminierungen
├── Entwurf der Abschlussunterlagen
└── Vorläufige Abweichungsanalyse

STUFE 5 (setzt Stufe 4 voraus):
├── Durchsicht durch die Leitung
├── Letzte Anpassungen
├── Endgültiger Abschluss und Sperren der Periode
├── Berichtspaket
└── Aktualisierte Prognosen
```

### Kritischer Pfad

Der kritische Pfad bestimmt, wie lange der Abschluss mindestens dauert. Ein typischer kritischer Pfad:

```
Zahlungs-, Kreditoren- und Debitorenbuchungen → Abstimmung der Nebenbücher →
  Abstimmung der Bilanzkonten → Steuerbuchungen → Entwurf der Abschlussunterlagen →
  Durchsicht durch die Leitung → Endgültiger Abschluss
```

So wird der Abschluss kürzer:
- Buchungen der Stufe 1 automatisieren (Abschreibungen, Auflösung der Rechnungsabgrenzung, Standardabgrenzungen)
- Konten schon während des Monats abstimmen (laufende Abstimmung)
- Voneinander unabhängige Abstimmungen parallel bearbeiten
- Klare Fristen setzen, deren Versäumnis Folgen hat
- Einheitliche Vorlagen verwenden, damit Abstimmungen schneller vorbereitet sind

## Stand verfolgen und berichten

### Übersicht zum Stand des Abschlusses

Verfolge jede Abschlussaufgabe mit diesen Angaben:

| Aufgabe | Verantwortlich | Frist | Status | Hindernis | Anmerkungen |
|------|-------|----------|--------|---------|-------|
| [Name der Aufgabe] | [Person/Rolle] | [Tag T+N] | Nicht begonnen / In Arbeit / Erledigt / Blockiert | [Falls blockiert: wodurch] | [Anmerkungen] |

### Bedeutung der Status

- **Nicht begonnen:** Die Aufgabe hat noch nicht angefangen (wartet vielleicht auf Vorarbeiten)
- **In Arbeit:** Die Aufgabe wird gerade bearbeitet
- **Erledigt:** Die Aufgabe ist fertig und wurde geprüft und freigegeben
- **Blockiert:** Die Aufgabe kommt wegen einer Abhängigkeit, fehlender Daten oder eines Problems nicht weiter
- **Gefährdet:** Die Aufgabe ist in Arbeit, hält ihre Frist aber vielleicht nicht ein

### Tägliche Kurzbesprechung zum Abschluss (empfohlen)

Haltet während des Abschlusses täglich eine kurze Besprechung (15 Minuten):

1. **Übersicht durchgehen:** Offene Aufgaben ansehen und Rückstände benennen
2. **Hindernisse erkennen:** Alles ansprechen, was die Fertigstellung einer Aufgabe verhindert
3. **Umverteilen oder eskalieren:** Zuständigkeiten anpassen oder Hindernisse weitergeben, damit sie schnell gelöst werden
4. **Zeitplan aktualisieren:** Sind Aufgaben gefährdet, die Folgen für den gesamten Abschlussplan einschätzen

### Kennzahlen, die sich über die Zeit lohnen

| Kennzahl | Definition | Ziel |
|--------|-----------|--------|
| Dauer des Abschlusses | Arbeitstage vom Periodenende bis zum endgültigen Abschluss | Mit der Zeit senken |
| Zahl der Korrekturbuchungen nach dem vorläufigen Abschluss | Buchungen während der Durchsicht durch die Leitung | So wenige wie möglich |
| Zahl der verspäteten Aufgaben | Nach ihrer Frist erledigte Aufgaben | Null |
| Zahl der Abstimmungsdifferenzen | Abstimmungsposten, die untersucht werden müssen | Mit der Zeit senken |
| Zahl der nachträglichen Berichtigungen | Nach dem Abschluss gefundene Fehler | Null |

## Übliche Abschlussarbeiten nach Tagen

### Typischer Abschlusskalender über 5 Tage

| Tag | Wichtigste Arbeiten | Zuständig |
|-----|---------------|-------------|
| **T+1** | Zahlungsbuchungen, Lohn, kreditorische Abgrenzungen, Abschreibungen, Auflösung der Rechnungsabgrenzung, konzerninterne Buchungen | Buchhaltung, Lohnabrechnung |
| **T+2** | Umsatzrealisierung, übrige Abgrenzungen, Abstimmung der Nebenbücher (Debitoren, Kreditoren, Anlagen), Währungsumbewertung | Umsatzbuchhaltung, Kreditoren- und Debitorenbuchhaltung, Treasury |
| **T+3** | Abstimmung der Bilanzkonten, konzerninterne Abstimmung, Eliminierungen, vorläufige Saldenliste, vorläufige Abweichungsanalyse | Buchhaltung, Konsolidierung |
| **T+4** | Steuerbuchungen, Eigenkapitalentwicklung, Entwurf der Abschlussunterlagen, ausführliche Abweichungsanalyse, Durchsicht durch die Leitung | Steuern, Leitung Rechnungswesen, Finanzplanung und -analyse |
| **T+5** | Letzte Anpassungen, endgültiger Abschluss, Sperren der Periode, Verteilen des Berichtspakets, aktualisierte Prognose, Rückblick | Leitung Rechnungswesen, Finanzplanung und -analyse, Finanzleitung |

### Beschleunigter Abschluss (Ziel: 3 Tage)

Für Organisationen, die schneller abschließen wollen:

| Tag | Wichtigste Arbeiten |
|-----|---------------|
| **T+1** | Alle Buchungen (automatisch + von Hand), alle Abstimmungen der Nebenbücher, Bankabstimmung, konzerninterne Abstimmung, vorläufige Saldenliste |
| **T+2** | Alle Abstimmungen der Bilanzkonten, Steuerbuchungen, Konsolidierung, Entwurf der Abschlussunterlagen, Abweichungsanalyse, Durchsicht durch die Leitung |
| **T+3** | Letzte Anpassungen, endgültiger Abschluss, Berichtspaket, aktualisierte Prognose |

**Voraussetzungen für einen Abschluss in 3 Tagen:**
- Automatisierte wiederkehrende Buchungen (Abschreibungen, Auflösungen, Standardabgrenzungen)
- Laufende Abstimmung während des Monats (nicht alles zum Monatsende)
- Automatisierte Eliminierung konzerninterner Posten
- Vorbereitende Arbeiten vor Monatsende erledigt (Cut-off, geschätzte Abgrenzungen)
- Ein Team mit eigenem Entscheidungsspielraum, klaren Zuständigkeiten und möglichst wenigen Übergaben
- Anbindung der Vorsysteme in Echtzeit oder nahezu in Echtzeit

## Den Abschluss verbessern

### Häufige Engpässe und Lösungen

| Engpass | Ursache | Lösung |
|-----------|-----------|---------|
| Späte kreditorische Abgrenzungen | Warten auf die Bestätigung der Ausgaben durch die Abteilungen | Abgrenzungen laufend schätzen; Fristen für den Cut-off setzen |
| Buchungen von Hand | Wiederkehrende Buchungen werden jeden Monat neu von Hand vorbereitet | Wiederkehrende Standardbuchungen im ERP automatisieren |
| Langsame Abstimmungen | Jeden Monat Beginn bei null | Laufende oder rollierende Abstimmung einführen |
| Konzerninterne Verzögerungen | Warten auf die Bestätigung der Gegenpartei | Konzerninternen Abgleich automatisieren; strengere Fristen setzen |
| Änderungen aus der Durchsicht der Leitung | Große Anpassungen werden erst bei der Durchsicht erkannt | Vorprüfung verbessern; dem Team ermöglichen, Probleme früher zu finden |
| Fehlende Belege | Hektische Suche nach Unterlagen beim Abschluss | Unterlagen den ganzen Monat über pflegen |

### Fragen für den Rückblick

Stellt nach jedem Abschluss diese Fragen:
1. Was lief bei diesem Abschluss gut und sollte so bleiben?
2. Was hat länger gedauert als erwartet, und warum?
3. Auf welche Hindernisse sind wir gestoßen, und wie können wir sie vermeiden?
4. Gab es Überraschungen im Ergebnis, die wir früher hätten erkennen sollen?
5. Was können wir für den nächsten Monat automatisieren oder vereinfachen?

<!-- Source: https://github.com/anthropics/knowledge-work-plugins at commit f25a35d97b8f776bae5361a19172c4d23b7694d6, finance/skills/close-management/SKILL.md.
     Licensed under the Apache License 2.0 (backend/app/skill_library/LICENSE of to-herd-cats-ai);
     translated into German and modified for to-herd-cats-ai (see backend/app/skill_library/NOTICE). -->
