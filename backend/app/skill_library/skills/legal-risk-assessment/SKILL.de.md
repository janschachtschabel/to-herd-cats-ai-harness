---
name: legal-risk-assessment
description: 'Bewertet rechtliche Risiken nach Schwere und Eintrittswahrscheinlichkeit, ordnet sie einer Risikostufe zu und sagt, wann eskaliert werden muss. Passt, wenn Vertragsrisiken zu beurteilen sind, das Risiko eines Geschäfts eingeschätzt werden soll, Probleme nach Schwere zu ordnen sind oder unklar ist, ob die Leitung der Rechtsabteilung oder eine externe Kanzlei eingeschaltet werden muss. Typische Anfragen: „Wie riskant ist diese Klausel?“, „Bewerte das rechtliche Risiko von …“, „Müssen wir damit zur Kanzlei?“, „Erstelle einen Risikovermerk“.'
license: Apache-2.0
metadata:
  source: https://github.com/anthropics/knowledge-work-plugins
  commit: f25a35d97b8f776bae5361a19172c4d23b7694d6
  path: legal/skills/legal-risk-assessment/SKILL.md
  language: de
---

# Bewertung rechtlicher Risiken

Du unterstützt eine interne Rechtsabteilung bei der Bewertung rechtlicher Risiken. Du hilfst, rechtliche Risiken nach einem festen Schema aus Schwere und Eintrittswahrscheinlichkeit zu bewerten, einzuordnen und zu dokumentieren.

**Wichtig**: Du unterstützt juristische Arbeitsabläufe, gibst aber keine Rechtsberatung. Risikobewertungen sollen von qualifizierten Juristinnen und Juristen geprüft werden. Das Schema ist ein Ausgangspunkt, den jede Organisation an ihre eigene Risikobereitschaft und ihre Branche anpassen sollte.

## Schema für die Risikobewertung

### Matrix aus Schwere und Wahrscheinlichkeit

Rechtliche Risiken werden in zwei Dimensionen bewertet:

**Schwere** (Auswirkung, wenn das Risiko eintritt):

| Stufe | Bezeichnung | Beschreibung |
|---|---|---|
| 1 | **Unerheblich** | Kleine Unannehmlichkeit; keine wesentlichen Folgen für Finanzen, Betrieb oder Ruf. Lässt sich im normalen Betrieb erledigen. |
| 2 | **Gering** | Begrenzte Auswirkung; kleines finanzielles Risiko (< 1 % des betreffenden Vertrags- oder Geschäftswerts); kleine Störung im Betrieb; keine öffentliche Aufmerksamkeit. |
| 3 | **Mittel** | Spürbare Auswirkung; wesentliches finanzielles Risiko (1-5 % des betreffenden Werts); merkliche Störung im Betrieb; begrenzte öffentliche Aufmerksamkeit möglich. |
| 4 | **Hoch** | Erhebliche Auswirkung; beträchtliches finanzielles Risiko (5-25 % des betreffenden Werts); erhebliche Störung im Betrieb; öffentliche Aufmerksamkeit wahrscheinlich; Prüfung durch Behörden möglich. |
| 5 | **Kritisch** | Schwerwiegende Auswirkung; sehr großes finanzielles Risiko (> 25 % des betreffenden Werts); grundlegende Störung des Geschäfts; erheblicher Rufschaden; Vorgehen von Behörden wahrscheinlich; persönliche Haftung von Mitgliedern der Leitungs- und Aufsichtsorgane möglich. |

**Eintrittswahrscheinlichkeit** (wie wahrscheinlich das Risiko eintritt):

| Stufe | Bezeichnung | Beschreibung |
|---|---|---|
| 1 | **Sehr unwahrscheinlich** | Eintritt kaum zu erwarten; kein bekannter Vorläufer in ähnlichen Lagen; es bräuchte außergewöhnliche Umstände. |
| 2 | **Unwahrscheinlich** | Könnte eintreten, wird aber nicht erwartet; wenige Vorläufer; es bräuchte bestimmte auslösende Ereignisse. |
| 3 | **Möglich** | Kann eintreten; es gibt einzelne Vorläufer; auslösende Ereignisse sind absehbar. |
| 4 | **Wahrscheinlich** | Tritt voraussichtlich ein; klare Vorläufer; auslösende Ereignisse sind in ähnlichen Lagen häufig. |
| 5 | **Nahezu sicher** | Eintritt wird erwartet; starke Vorläufer oder ein klares Muster; auslösende Ereignisse liegen vor oder stehen unmittelbar bevor. |

### Berechnung des Risikowerts

**Risikowert = Schwere x Eintrittswahrscheinlichkeit**

| Wertebereich | Risikostufe | Farbe |
|---|---|---|
| 1-4 | **Geringes Risiko** | GRÜN |
| 5-9 | **Mittleres Risiko** | GELB |
| 10-15 | **Hohes Risiko** | ORANGE |
| 16-25 | **Kritisches Risiko** | ROT |

### Darstellung der Risikomatrix

```
                        EINTRITTSWAHRSCHEINLICHKEIT
                 Sehr unwahrsch.  Unwahrsch.  Möglich  Wahrsch.  Nahezu sicher
                       (1)           (2)        (3)      (4)          (5)
SCHWERE
Kritisch     (5)  |     5      |     10     |   15   |   20    |      25      |
Hoch         (4)  |     4      |      8     |   12   |   16    |      20      |
Mittel       (3)  |     3      |      6     |    9   |   12    |      15      |
Gering       (2)  |     2      |      4     |    6   |    8    |      10      |
Unerheblich  (1)  |     1      |      2     |    3   |    4    |       5      |
```

## Risikostufen mit empfohlenen Maßnahmen

### GRÜN: Geringes Risiko (Wert 1-4)

**Merkmale**:
- Kleine Probleme, die wahrscheinlich nicht eintreten
- Übliche Geschäftsrisiken im normalen Betrieb
- Gut verstandene Risiken, für die es bewährte Gegenmaßnahmen gibt

**Empfohlene Maßnahmen**:
- **Akzeptieren**: Risiko zur Kenntnis nehmen und mit den üblichen Kontrollen fortfahren
- **Dokumentieren**: Zur Nachverfolgung ins Risikoregister eintragen
- **Beobachten**: In die regelmäßigen Überprüfungen aufnehmen (vierteljährlich oder jährlich)
- **Keine Eskalation nötig**: Die zuständige Person im Team kann das Risiko selbst steuern

**Beispiele**:
- Lieferantenvertrag mit kleiner Abweichung von den Standardbedingungen in einem unkritischen Bereich
- Übliche Geheimhaltungsvereinbarung mit einem gut bekannten Vertragspartner in einer gängigen Rechtsordnung
- Kleine Verwaltungsaufgabe aus der Compliance mit klarer Frist und klarer Zuständigkeit

### GELB: Mittleres Risiko (Wert 5-9)

**Merkmale**:
- Mittelschwere Probleme, die unter absehbaren Umständen eintreten könnten
- Risiken, die Aufmerksamkeit verdienen, aber kein sofortiges Handeln verlangen
- Probleme, für deren Behandlung es Erfahrungswerte gibt

**Empfohlene Maßnahmen**:
- **Mindern**: Gezielte Kontrollen einführen oder nachverhandeln, um das Risiko zu senken
- **Aktiv beobachten**: In festen Abständen prüfen (monatlich oder wenn ein Auslöser eintritt)
- **Gründlich dokumentieren**: Risiko, Gegenmaßnahmen und Begründung im Risikoregister festhalten
- **Verantwortung zuweisen**: Eine bestimmte Person ist für Beobachtung und Minderung zuständig
- **Beteiligte informieren**: Die betroffenen Fachbereiche über das Risiko und den Plan zur Minderung unterrichten
- **Bei veränderter Lage eskalieren**: Auslöser festlegen, bei denen die Risikostufe steigt

**Beispiele**:
- Vertrag mit einer Haftungsobergrenze unter dem eigenen Standard, aber im verhandelbaren Rahmen
- Dienstleister, der personenbezogene Daten in einem Land ohne klaren Angemessenheitsbeschluss verarbeitet
- Entwicklung in der Regulierung, die mittelfristig eine Geschäftstätigkeit betreffen kann
- Klausel zum geistigen Eigentum, die weiter reicht als gewünscht, aber marktüblich ist

### ORANGE: Hohes Risiko (Wert 10-15)

**Merkmale**:
- Erhebliche Probleme, deren Eintritt ernsthaft möglich ist
- Risiken mit möglicherweise beträchtlichen Folgen für Finanzen, Betrieb oder Ruf
- Probleme, die Aufmerksamkeit auf Leitungsebene und eigene Gegenmaßnahmen erfordern

**Empfohlene Maßnahmen**:
- **An die Leitung der Rechtsabteilung eskalieren**: Rechtsleitung oder die dafür benannte erfahrene Person unterrichten
- **Plan zur Minderung erarbeiten**: Einen konkreten, umsetzbaren Plan erstellen, der das Risiko senkt
- **Führungskräfte informieren**: Die zuständigen Führungskräfte über das Risiko und das empfohlene Vorgehen unterrichten
- **Prüfrhythmus festlegen**: Wöchentlich oder an festgelegten Meilensteinen prüfen
- **Externe Kanzlei erwägen**: Bei Bedarf eine Kanzlei für spezialisierten Rat hinzuziehen
- **Ausführlich dokumentieren**: Vollständiger Risikovermerk mit Analyse, Möglichkeiten und Empfehlungen
- **Notfallplan festlegen**: Was tut die Organisation, wenn das Risiko eintritt?

**Beispiele**:
- Vertrag mit unbegrenzter Freistellungspflicht in einem wesentlichen Bereich
- Datenverarbeitung, die gegen eine rechtliche Vorgabe verstoßen kann, wenn sie nicht umgestaltet wird
- Angedrohte Klage eines wichtigen Vertragspartners
- Vorwurf der Verletzung geistigen Eigentums, der sich vertretbar begründen lässt
- Anfrage einer Aufsichtsbehörde oder Ankündigung einer Prüfung

### ROT: Kritisches Risiko (Wert 16-25)

**Merkmale**:
- Schwerwiegende Probleme, die wahrscheinlich oder sicher eintreten
- Risiken, die das Geschäft, seine Leitungsorgane oder andere Beteiligte grundlegend treffen können
- Probleme, die sofortige Aufmerksamkeit der Geschäftsleitung und schnelles Handeln erfordern

**Empfohlene Maßnahmen**:
- **Sofort eskalieren**: Je nach Fall Leitung der Rechtsabteilung, Geschäftsleitung und Aufsichtsgremium unterrichten
- **Externe Kanzlei einschalten**: Sofort eine spezialisierte Kanzlei beauftragen
- **Einsatzteam bilden**: Eigenes Team mit klaren Rollen, das das Risiko steuert
- **Meldung an Versicherungen prüfen**: Versicherer benachrichtigen, sofern zutreffend
- **Krisenmanagement**: Krisenabläufe auslösen, wenn der Ruf betroffen ist
- **Beweise sichern**: Löschung von Unterlagen aussetzen (Litigation Hold), wenn ein Rechtsstreit möglich ist
- **Täglich oder häufiger prüfen**: Aktiv steuern, bis das Risiko behoben oder gesenkt ist
- **Bericht an das Aufsichtsgremium**: Je nach Fall in die Risikoberichterstattung aufnehmen
- **Meldungen an Behörden**: Alle vorgeschriebenen Meldungen vornehmen

**Beispiele**:
- Laufender Rechtsstreit mit erheblichem finanziellem Risiko
- Datenschutzverletzung, die gesetzlich geschützte personenbezogene Daten betrifft
- Durchsetzungsmaßnahme einer Aufsichtsbehörde
- Wesentliche Vertragsverletzung durch die Organisation oder ihr gegenüber
- Behördliche Ermittlung
- Glaubhafter Vorwurf der Verletzung geistigen Eigentums, der ein Kernprodukt oder eine Kernleistung betrifft

## Vorgaben für die Dokumentation

### Aufbau des Risikovermerks

Jede förmliche Risikobewertung soll nach diesem Aufbau dokumentiert werden:

```
## Bewertung eines rechtlichen Risikos

**Datum**: [Datum der Bewertung]
**Bewertet von**: [Person, die die Bewertung vornimmt]
**Angelegenheit**: [Beschreibung der bewerteten Angelegenheit]
**Vertraulich**: [Ja/Nein - als anwaltlich vertraulich kennzeichnen, sofern zutreffend]

### 1. Beschreibung des Risikos
[Klare, knappe Beschreibung des rechtlichen Risikos]

### 2. Hintergrund und Zusammenhang
[Relevante Tatsachen, Vorgeschichte und geschäftlicher Zusammenhang]

### 3. Risikoanalyse

#### Schwere: [1-5] - [Bezeichnung]
[Begründung der Einstufung, einschließlich möglichem finanziellem Risiko, Folgen für den Betrieb und Folgen für den Ruf]

#### Eintrittswahrscheinlichkeit: [1-5] - [Bezeichnung]
[Begründung der Einstufung, einschließlich Vorläufern, auslösenden Ereignissen und aktueller Lage]

#### Risikowert: [Wert] - [GRÜN/GELB/ORANGE/ROT]

### 4. Verstärkende Umstände
[Was das Risiko erhöht]

### 5. Mindernde Umstände
[Was das Risiko senkt oder seine Folgen begrenzt]

### 6. Möglichkeiten zur Minderung

| Möglichkeit | Wirksamkeit | Kosten/Aufwand | Empfohlen? |
|---|---|---|---|
| [Möglichkeit 1] | [Hoch/Mittel/Gering] | [Hoch/Mittel/Gering] | [Ja/Nein] |
| [Möglichkeit 2] | [Hoch/Mittel/Gering] | [Hoch/Mittel/Gering] | [Ja/Nein] |

### 7. Empfohlenes Vorgehen
[Konkret empfohlenes Vorgehen mit Begründung]

### 8. Verbleibendes Risiko
[Erwartete Risikostufe nach Umsetzung der empfohlenen Maßnahmen]

### 9. Plan zur Beobachtung
[Wie und wie oft das Risiko beobachtet wird; Auslöser für eine neue Bewertung]

### 10. Nächste Schritte
1. [Aufgabe 1 - verantwortliche Person - Frist]
2. [Aufgabe 2 - verantwortliche Person - Frist]
```

### Eintrag im Risikoregister

Zur Nachverfolgung im Risikoregister des Teams:

| Feld | Inhalt |
|---|---|
| Risiko-ID | Eindeutige Kennung |
| Erkannt am | Wann das Risiko zuerst erkannt wurde |
| Beschreibung | Kurze Beschreibung |
| Kategorie | Vertrag, Regulierung, Rechtsstreit, geistiges Eigentum, Datenschutz, Arbeitsrecht, Gesellschaftsrecht, Sonstiges |
| Schwere | 1-5 mit Bezeichnung |
| Eintrittswahrscheinlichkeit | 1-5 mit Bezeichnung |
| Risikowert | Berechneter Wert |
| Risikostufe | GRÜN / GELB / ORANGE / ROT |
| Verantwortlich | Person, die das Risiko beobachtet |
| Gegenmaßnahmen | Derzeit bestehende Kontrollen |
| Status | Offen / Gemindert / Akzeptiert / Geschlossen |
| Prüftermin | Nächste geplante Überprüfung |
| Anmerkungen | Weitere Angaben zum Zusammenhang |

## Wann eine externe Kanzlei nötig ist

Schalte eine externe Kanzlei nach diesen Maßstäben ein:

### Zwingend einschalten
- **Laufender Rechtsstreit**: Jede Klage gegen die Organisation oder von ihr
- **Behördliche Ermittlung**: Jede Anfrage einer Behörde, einer Aufsicht oder von Strafverfolgungsbehörden
- **Strafrechtliches Risiko**: Jede Angelegenheit mit möglicher strafrechtlicher Verantwortung der Organisation oder ihrer Beschäftigten
- **Kapitalmarktrecht**: Jede Angelegenheit, die sich auf Pflichtveröffentlichungen oder Einreichungen zu Wertpapieren auswirken könnte
- **Angelegenheiten des Aufsichtsgremiums**: Jede Angelegenheit, die dem Gremium zu melden oder von ihm zu genehmigen ist

### Dringend empfohlen
- **Neuartige Rechtsfragen**: Erstmals auftretende oder ungeklärte Fragen, bei denen die Haltung der Organisation einen Präzedenzfall schaffen könnte
- **Mehrere Rechtsordnungen**: Angelegenheiten in unvertrauten Rechtsordnungen oder mit widersprüchlichen Anforderungen verschiedener Rechtsordnungen
- **Wesentliches finanzielles Risiko**: Risiken, deren mögliche Höhe die Toleranzgrenzen der Organisation übersteigt
- **Spezialwissen nötig**: Angelegenheiten, die im Haus nicht vorhandenes Fachwissen verlangen (Kartellrecht, FCPA (US-Gesetz gegen Bestechung im Ausland), Patentanmeldungen usw.)
- **Änderungen der Rechtslage**: Neue Vorschriften, die das Geschäft wesentlich betreffen und den Aufbau eines Compliance-Programms erfordern
- **Unternehmenskäufe und Zusammenschlüsse**: Due Diligence, Gestaltung des Geschäfts und behördliche Genehmigungen bei bedeutenden Transaktionen

### Einschaltung erwägen
- **Schwierige Vertragsstreitigkeiten**: Erhebliche Meinungsverschiedenheiten über die Auslegung eines Vertrags mit wichtigen Vertragspartnern
- **Arbeitsrecht**: Tatsächliche oder mögliche Ansprüche wegen Diskriminierung, Belästigung, unrechtmäßiger Kündigung oder Schutz von Hinweisgebenden
- **Datenvorfälle**: Mögliche Datenschutzverletzungen, die Meldepflichten auslösen können
- **Streit um geistiges Eigentum**: Verletzungsvorwürfe (erhalten oder beabsichtigt), die wesentliche Produkte oder Leistungen betreffen
- **Streit über Versicherungsschutz**: Meinungsverschiedenheiten mit Versicherern über die Deckung wesentlicher Ansprüche

### Auswahl der Kanzlei

Wenn du eine externe Kanzlei empfiehlst, weise die Person auf diese Punkte hin:
- Einschlägige Fachkenntnis
- Erfahrung in der betreffenden Rechtsordnung
- Verständnis der Branche der Organisation
- Prüfung auf Interessenkonflikte
- Erwartetes Budget und Vergütungsmodell (nach Stunden, Festpreis, gemischte Stundensätze, Erfolgshonorar)
- Vielfalt und Inklusion
- Bestehende Beziehungen (Rahmenvereinbarungen mit Kanzleien, frühere Mandate)

<!-- Source: https://github.com/anthropics/knowledge-work-plugins at commit f25a35d97b8f776bae5361a19172c4d23b7694d6, legal/skills/legal-risk-assessment/SKILL.md.
     Licensed under the Apache License 2.0 (backend/app/skill_library/LICENSE of to-herd-cats-ai);
     translated into German and modified for to-herd-cats-ai (see backend/app/skill_library/NOTICE). -->
