---
name: compliance-check
description: 'Prüft ein Vorhaben, eine Produktfunktion oder eine geschäftliche Initiative auf Compliance: welche Vorschriften gelten, welche Freigaben nötig sind und wo Risiken liegen. Passt, wenn eine Funktion personenbezogene Daten berührt, wenn Marketing oder Produktteam etwas mit rechtlichen Folgen planen oder wenn vor dem Start geklärt werden muss, welche Freigaben und Anforderungen einzelner Länder gelten. Typische Anfragen: „Dürfen wir das?“, „Ist das DSGVO-konform?“, „Welche Freigaben brauchen wir dafür?“, „Prüfe diesen Auftragsverarbeitungsvertrag“.'
license: Apache-2.0
metadata:
  source: https://github.com/anthropics/knowledge-work-plugins
  commit: f25a35d97b8f776bae5361a19172c4d23b7694d6
  path: legal/skills/compliance-check/SKILL.md
  language: de
---

# Compliance-Prüfung

Prüfe ein geplantes Vorhaben, eine Produktfunktion, eine Marketingkampagne oder eine geschäftliche Initiative auf Compliance.

**Wichtig**: Dieser Skill unterstützt juristische Arbeitsabläufe, ersetzt aber keine Rechtsberatung. Compliance-Einschätzungen sollten von qualifizierten Juristinnen oder Juristen geprüft werden. Rechtliche Anforderungen ändern sich häufig. Gleiche den aktuellen Stand immer mit maßgeblichen Quellen ab.

## Was ich von dir brauche

Beschreibe, was du vorhast. Beispiele:
- „Wir wollen ein Empfehlungsprogramm mit Geldprämien starten“
- „Wir bauen eine biometrische Anmeldung in unsere mobile App ein“
- „Wir müssen Daten von Kundschaft aus der EU in unserem Rechenzentrum in den USA verarbeiten“
- „Das Marketing möchte Kundenstimmen in Anzeigen verwenden“

## Ergebnis

```markdown
## Compliance-Prüfung: [Vorhaben]

### Zusammenfassung
[Kurze Einschätzung: Umsetzen / Umsetzen unter Auflagen / Weitere Prüfung nötig]

### Geltende Vorschriften und Richtlinien
| Vorschrift/Richtlinie | Bedeutung für das Vorhaben | Wichtigste Anforderungen |
|-----------------------|----------------------------|--------------------------|
| [DSGVO / CCPA / HIPAA / usw.] | [Warum sie gilt] | [Was zu tun ist] |

### Anforderungen
| # | Anforderung | Stand | Nötige Maßnahme |
|---|-------------|-------|-----------------|
| 1 | [Anforderung] | [Erfüllt / Nicht erfüllt / Unklar] | [Was zu tun ist] |

### Risikobereiche
| Risiko | Schwere | Gegenmaßnahme |
|--------|---------|---------------|
| [Risiko] | [Hoch/Mittel/Gering] | [Wie damit umzugehen ist] |

### Empfohlene Maßnahmen
1. [Wichtigste Maßnahme]
2. [Zweitwichtigste Maßnahme]
3. [Drittwichtigste Maßnahme]

### Nötige Freigaben
| Freigabe durch | Grund | Stand |
|----------------|-------|-------|
| [Person/Team] | [Grund] | [Ausstehend] |

### Empfohlene weitere Prüfung
[Bereiche, in denen eine externe Kanzlei oder eine Fachprüfung ratsam ist]
```

## Datenschutzvorschriften im Überblick

### DSGVO (Datenschutz-Grundverordnung)

**Geltungsbereich**: Gilt für die Verarbeitung personenbezogener Daten von Personen in der EU/im EWR, unabhängig vom Sitz der verarbeitenden Organisation.

**Wichtigste Pflichten für die Rechtsabteilung**:
- **Rechtsgrundlage**: Für jede Verarbeitungstätigkeit die Rechtsgrundlage bestimmen und dokumentieren (Einwilligung, Vertrag, berechtigtes Interesse, rechtliche Verpflichtung, lebenswichtige Interessen, öffentliche Aufgabe)
- **Rechte betroffener Personen**: Anträge auf Auskunft, Berichtigung, Löschung, Datenübertragbarkeit, Einschränkung der Verarbeitung und Widersprüche innerhalb eines Monats nach Eingang beantworten (bei komplexen Anträgen um zwei weitere Monate verlängerbar, Art. 12 Abs. 3 DSGVO)
- **Datenschutz-Folgenabschätzung (DSFA)**: Erforderlich, wenn die Verarbeitung voraussichtlich ein hohes Risiko für die betroffenen Personen mit sich bringt
- **Meldung von Datenschutzverletzungen**: Die Aufsichtsbehörde innerhalb von 72 Stunden nach Bekanntwerden einer Verletzung des Schutzes personenbezogener Daten benachrichtigen; bei hohem Risiko auch die betroffenen Personen unverzüglich
- **Verzeichnis von Verarbeitungstätigkeiten**: Das Verzeichnis nach Artikel 30 führen
- **Internationale Datenübermittlungen**: Geeignete Garantien für Übermittlungen in Länder außerhalb des EWR sicherstellen (Standardvertragsklauseln (SCC), Angemessenheitsbeschlüsse, verbindliche interne Datenschutzvorschriften (BCR))
- **Datenschutzbeauftragte**: Eine Person als Datenschutzbeauftragte benennen, wenn dies vorgeschrieben ist (Behörde, umfangreiche Verarbeitung besonderer Kategorien, umfangreiche systematische Überwachung; in Deutschland nach § 38 BDSG in der Regel auch ab 20 Personen, die ständig mit der automatisierten Verarbeitung personenbezogener Daten beschäftigt sind)

**Typische Berührungspunkte für die Rechtsabteilung**:
- Auftragsverarbeitungsverträge (AVV) von Dienstleistern auf DSGVO-Konformität prüfen
- Produktteams zu den Anforderungen von Datenschutz durch Technikgestaltung („Privacy by Design“) beraten
- Anfragen von Aufsichtsbehörden beantworten
- Instrumente für grenzüberschreitende Datenübermittlungen verwalten
- Einwilligungsverfahren und Datenschutzhinweise prüfen

### CCPA / CPRA (California Consumer Privacy Act / California Privacy Rights Act, Datenschutzgesetze Kaliforniens)

**Geltungsbereich**: Gilt für Unternehmen, die personenbezogene Informationen von Personen mit Wohnsitz in Kalifornien erheben und bestimmte Schwellenwerte bei Umsatz, Datenmenge oder Datenverkauf erreichen.

**Wichtigste Pflichten**:
- **Recht auf Auskunft**: Verbraucherinnen und Verbraucher können Auskunft darüber verlangen, welche personenbezogenen Informationen erhoben, genutzt und weitergegeben werden
- **Recht auf Löschung**: Sie können die Löschung ihrer personenbezogenen Informationen verlangen
- **Recht auf Widerspruch (Opt-out)**: Sie können dem Verkauf oder der Weitergabe personenbezogener Informationen widersprechen
- **Recht auf Berichtigung**: Sie können die Berichtigung unrichtiger personenbezogener Informationen verlangen (durch CPRA ergänzt)
- **Recht auf eingeschränkte Nutzung sensibler personenbezogener Informationen**: Sie können die Nutzung sensibler Informationen auf bestimmte Zwecke beschränken (durch CPRA ergänzt)
- **Benachteiligungsverbot**: Wer diese Rechte ausübt, darf nicht benachteiligt werden
- **Datenschutzhinweis**: Bei oder vor der Erhebung muss ein Datenschutzhinweis die Kategorien der erhobenen personenbezogenen Informationen und die Zwecke beschreiben
- **Verträge mit Dienstleistern**: Verträge müssen die Nutzung personenbezogener Informationen auf den vereinbarten Geschäftszweck beschränken

**Antwortfristen**:
- Eingang innerhalb von 10 Arbeitstagen bestätigen
- Inhaltlich innerhalb von 45 Kalendertagen antworten (mit Mitteilung um 45 Tage verlängerbar)

### Weitere wichtige Vorschriften

| Vorschrift | Rechtsraum | Wichtigste Besonderheiten |
|---|---|---|
| **LGPD** (Brasilien) | Brasilien | Ähnlich der DSGVO; Datenschutzbeauftragte sind zu benennen; Durchsetzung durch die nationale Datenschutzbehörde (ANPD) |
| **POPIA** (Südafrika) | Südafrika | Aufsicht durch den Information Regulator; Verarbeitungen sind zu registrieren |
| **PIPEDA** (Kanada) | Kanada (Bundesebene) | Beruht auf Einwilligung; Aufsicht durch das OPC; wird derzeit modernisiert |
| **PDPA** (Singapur) | Singapur | Sperrliste gegen Werbeanrufe („Do Not Call“); Meldepflicht bei Datenschutzverletzungen; Durchsetzung durch die PDPC |
| **Privacy Act** (Australien) | Australien | Australische Datenschutzgrundsätze (APPs); Regelung für meldepflichtige Datenschutzverletzungen |
| **PIPL** (China) | China | Strenge Regeln für grenzüberschreitende Übermittlungen; Pflicht zur Datenspeicherung im Inland; Aufsicht durch die CAC |
| **UK GDPR** | Vereinigtes Königreich | Britische Fassung nach dem Brexit; Aufsicht durch das ICO; ähnlich der DSGVO der EU mit eigenen Angemessenheitsregelungen |

## Checkliste für Auftragsverarbeitungsverträge (AVV)

Prüfe bei einem Auftragsverarbeitungsvertrag oder einem entsprechenden Vertragszusatz (englisch „Data Processing Agreement“ oder „Data Processing Addendum“, DPA) Folgendes:

### Pflichtangaben (Artikel 28 DSGVO)

- [ ] **Gegenstand und Dauer**: Umfang und Laufzeit der Verarbeitung sind klar festgelegt
- [ ] **Art und Zweck**: Es ist konkret beschrieben, welche Verarbeitung stattfindet und warum
- [ ] **Art der personenbezogenen Daten**: Die Kategorien der verarbeiteten personenbezogenen Daten sind genannt
- [ ] **Kategorien betroffener Personen**: Es ist genannt, wessen personenbezogene Daten verarbeitet werden
- [ ] **Pflichten und Rechte des Verantwortlichen**: Weisungs- und Kontrollrechte des Verantwortlichen sind geregelt

### Pflichten des Auftragsverarbeiters

- [ ] **Verarbeitung nur auf dokumentierte Weisung**: Der Auftragsverarbeiter verpflichtet sich, nur nach Weisung des Verantwortlichen zu verarbeiten (Ausnahme: gesetzliche Pflichten)
- [ ] **Vertraulichkeit**: Die zur Verarbeitung befugten Personen sind zur Vertraulichkeit verpflichtet
- [ ] **Sicherheitsmaßnahmen**: Geeignete technische und organisatorische Maßnahmen sind beschrieben (Verweis auf Artikel 32)
- [ ] **Anforderungen an Unterauftragsverarbeiter**:
  - [ ] Schriftliche Genehmigung erforderlich (allgemein oder im Einzelfall)
  - [ ] Bei allgemeiner Genehmigung: Mitteilung von Änderungen mit Möglichkeit zum Einspruch
  - [ ] Unterauftragsverarbeiter sind durch schriftliche Vereinbarung an dieselben Pflichten gebunden
  - [ ] Der Auftragsverarbeiter haftet weiterhin für die Leistung der Unterauftragsverarbeiter
- [ ] **Unterstützung bei Rechten betroffener Personen**: Der Auftragsverarbeiter unterstützt den Verantwortlichen bei der Beantwortung von Anträgen betroffener Personen
- [ ] **Unterstützung bei Sicherheit und Datenschutzverletzungen**: Der Auftragsverarbeiter unterstützt bei Sicherheitspflichten, Meldungen von Datenschutzverletzungen, Datenschutz-Folgenabschätzungen und vorheriger Konsultation
- [ ] **Löschung oder Rückgabe**: Bei Vertragsende werden alle personenbezogenen Daten nach Wahl des Verantwortlichen gelöscht oder zurückgegeben und vorhandene Kopien gelöscht, sofern keine gesetzliche Aufbewahrungspflicht besteht
- [ ] **Prüfrechte**: Der Verantwortliche darf Prüfungen und Inspektionen durchführen (oder Prüfberichte Dritter akzeptieren)
- [ ] **Meldung von Datenschutzverletzungen**: Der Auftragsverarbeiter meldet dem Verantwortlichen Verletzungen des Schutzes personenbezogener Daten unverzüglich (idealerweise innerhalb von 24-48 Stunden; der Verantwortliche muss die gesetzliche Frist von 72 Stunden einhalten können)

### Internationale Datenübermittlungen

- [ ] **Übermittlungsinstrument benannt**: SCC, Angemessenheitsbeschluss, BCR oder ein anderes gültiges Instrument
- [ ] **Fassung der SCC**: Gegebenenfalls werden die aktuellen SCC der EU verwendet (Fassung vom Juni 2021)
- [ ] **Richtiges Modul**: Das passende SCC-Modul ist gewählt (C2P, C2C, P2P, P2C; C = Verantwortlicher, P = Auftragsverarbeiter)
- [ ] **Transfer-Folgenabschätzung**: Liegt vor, wenn in Länder ohne Angemessenheitsbeschluss übermittelt wird
- [ ] **Zusätzliche Maßnahmen**: Technische, organisatorische oder vertragliche Maßnahmen schließen die Lücken, die die Transfer-Folgenabschätzung gezeigt hat
- [ ] **Zusatz für das Vereinigte Königreich**: Sind personenbezogene Daten aus dem Vereinigten Königreich betroffen, ist das „UK International Data Transfer Addendum“ enthalten

### Praktische Gesichtspunkte

- [ ] **Haftung**: Die Haftungsregeln des AVV stimmen mit dem Hauptvertrag überein (oder widersprechen ihm nicht)
- [ ] **Laufzeit**: Die Laufzeit des AVV passt zum Hauptvertrag
- [ ] **Datenstandorte**: Die Orte der Verarbeitung sind genannt und annehmbar
- [ ] **Sicherheitsstandards**: Bestimmte Sicherheitsstandards oder Zertifizierungen sind gefordert (SOC 2, ISO 27001 usw.)
- [ ] **Versicherung**: Für die Datenverarbeitung besteht ausreichender Versicherungsschutz

### Häufige Probleme in AVV

| Problem | Risiko | Übliche Position |
|---|---|---|
| Pauschale Genehmigung von Unterauftragsverarbeitern ohne Mitteilung | Verlust der Kontrolle über die Verarbeitungskette | Mitteilung mit Einspruchsrecht verlangen |
| Meldefrist bei Datenschutzverletzungen > 72 Stunden | Die rechtzeitige Meldung an die Behörde kann scheitern | Meldung innerhalb von 24-48 Stunden verlangen |
| Keine Prüfrechte (oder nur über Berichte Dritter) | Einhaltung lässt sich nicht überprüfen | SOC 2 Typ II + Prüfrecht aus begründetem Anlass akzeptieren |
| Keine Frist für die Datenlöschung | Daten werden unbegrenzt aufbewahrt | Löschung innerhalb von 30-90 Tagen nach Vertragsende verlangen |
| Keine Verarbeitungsorte genannt | Daten könnten überall verarbeitet werden | Offenlegung der Verarbeitungsorte verlangen |
| Veraltete SCC | Übermittlungsinstrument ungültig | Aktuelle SCC der EU verlangen (Fassung 2021) |

## Umgang mit Anträgen betroffener Personen

### Eingang des Antrags

Wenn ein Antrag einer betroffenen Person eingeht:

1. **Bestimme die Art des Antrags**:
   - Auskunft (Kopie der personenbezogenen Daten)
   - Berichtigung (Korrektur unrichtiger Daten)
   - Löschung („Recht auf Vergessenwerden“)
   - Einschränkung der Verarbeitung
   - Datenübertragbarkeit (strukturiertes, maschinenlesbares Format)
   - Widerspruch gegen die Verarbeitung
   - Widerspruch gegen Verkauf/Weitergabe (CCPA/CPRA)
   - Eingeschränkte Nutzung sensibler personenbezogener Informationen (CPRA)

2. **Bestimme die geltenden Vorschriften**:
   - Wo befindet sich die betroffene Person?
   - Welche Gesetze gelten aufgrund der Standorte und Tätigkeiten deiner Organisation?
   - Welche konkreten Anforderungen und Fristen gelten?

3. **Prüfe die Identität**:
   - Stelle sicher, dass die antragstellende Person die ist, für die sie sich ausgibt
   - Nutze angemessene Prüfverfahren, die der Sensibilität der Daten entsprechen
   - Verlange keine übermäßigen Nachweise

4. **Protokolliere den Antrag**:
   - Eingangsdatum
   - Art des Antrags
   - Identität der antragstellenden Person
   - Geltende Vorschrift
   - Antwortfrist
   - Für die Bearbeitung zuständige Person

### Antwortfristen

| Vorschrift | Eingangsbestätigung | Inhaltliche Antwort | Verlängerung |
|---|---|---|---|
| DSGVO | Nicht festgelegt (gute Praxis: zeitnah) | 1 Monat | +2 Monate (mit Mitteilung) |
| CCPA/CPRA | 10 Arbeitstage | 45 Kalendertage | +45 Tage (mit Mitteilung) |
| UK GDPR | Nicht festgelegt (gute Praxis: zeitnah) | 1 Monat | +2 Monate (mit Mitteilung) |
| LGPD | Nicht festgelegt | 15 Tage | Nur eingeschränkt verlängerbar |

### Ausnahmen

Prüfe vor der Erfüllung eines Antrags, ob Ausnahmen gelten:

**Häufige Ausnahmen in mehreren Vorschriften**:
- Geltendmachung oder Verteidigung von Rechtsansprüchen
- Gesetzliche Aufbewahrungspflichten
- Öffentliches Interesse oder Ausübung öffentlicher Gewalt
- Freiheit der Meinungsäußerung und Information (bei Löschanträgen)
- Archivzwecke im öffentlichen Interesse oder wissenschaftliche/historische Forschung

**Besonderheiten der eigenen Organisation**:
- Aufbewahrung wegen Rechtsstreits: Daten, die einer solchen Aufbewahrungsanordnung („Legal Hold“) unterliegen, dürfen nicht gelöscht werden
- Vorgeschriebene Aufbewahrung: Für Finanzunterlagen, Personalunterlagen und andere Kategorien können gesetzliche Aufbewahrungsfristen gelten
- Rechte Dritter: Die Erfüllung des Antrags könnte die Rechte anderer beeinträchtigen

### Ablauf der Beantwortung

1. Trage alle personenbezogenen Daten der antragstellenden Person aus allen Systemen zusammen
2. Wende etwaige Ausnahmen an und dokumentiere ihre Grundlage
3. Bereite die Antwort vor: Erfülle den Antrag oder erkläre, warum er ganz oder teilweise nicht erfüllt werden kann
4. Bei vollständiger oder teilweiser Ablehnung: Nenne die genaue Rechtsgrundlage der Ablehnung
5. Weise die antragstellende Person auf ihr Recht hin, sich bei der Aufsichtsbehörde zu beschweren
6. Dokumentiere die Antwort und bewahre Nachweise über Antrag und Antwort auf

## Grundlagen der Rechtsbeobachtung

### Was zu beobachten ist

Behalte Entwicklungen in diesen Bereichen im Blick:
- **Hinweise der Behörden**: Neue oder aktualisierte Leitlinien von Aufsichtsbehörden (ICO, CNIL, FTC, Generalstaatsanwaltschaften der US-Bundesstaaten usw.)
- **Durchsetzungsmaßnahmen**: Bußgelder, Anordnungen und Vergleiche, die Schwerpunkte der Behörden erkennen lassen
- **Gesetzesänderungen**: Neue Datenschutzgesetze, Änderungen bestehender Gesetze, Durchführungsvorschriften
- **Branchenstandards**: Aktualisierungen von ISO 27001, SOC 2, NIST-Rahmenwerken und branchenspezifischen Anforderungen
- **Grenzüberschreitende Übermittlungen**: Angemessenheitsbeschlüsse, neue Fassungen der SCC, Pflichten zur Datenspeicherung im Inland

### Vorgehen bei der Beobachtung

1. **Mitteilungen der Aufsichtsbehörden abonnieren** (Newsletter, RSS-Feeds, amtliche Bekanntmachungen)
2. **Einschlägige Fachveröffentlichungen verfolgen**, um neue Entwicklungen einordnen zu können
3. **Mitteilungen der Branchenverbände auswerten**, um branchenspezifische Hinweise zu erhalten
4. **Einen Fristenkalender führen** mit bekannten Fristen, Terminen des Inkrafttretens und Compliance-Meilensteinen
5. **Die Rechtsabteilung informieren** über wesentliche Entwicklungen, die die Verarbeitungstätigkeiten der Organisation betreffen

### Wann zu eskalieren ist

Lege rechtliche Entwicklungen der Leitung der Rechtsabteilung oder der Geschäftsleitung vor, wenn:
- eine neue Vorschrift oder Leitlinie das Kerngeschäft der Organisation unmittelbar betrifft
- eine Durchsetzungsmaßnahme in der Branche der Organisation auf verstärkte behördliche Kontrolle hindeutet
- eine Compliance-Frist näher rückt, die Änderungen in der Organisation erfordert
- ein Übermittlungsinstrument, auf das sich die Organisation stützt, angefochten oder für ungültig erklärt wird
- eine Aufsichtsbehörde eine Anfrage oder Untersuchung zur Organisation einleitet

## Tipps

1. **Werde konkret**: „Wir wollen allen registrierten Personen eine E-Mail schicken“ ist besser als „Marketingkampagne“.
2. **Nenne die Länder**: Compliance-Anforderungen unterscheiden sich je nach Rechtsraum.
3. **Nenne die Daten**: Welche personenbezogenen Daten sind betroffen? Davon hängen die meisten Compliance-Anforderungen ab.

<!-- Source: https://github.com/anthropics/knowledge-work-plugins at commit f25a35d97b8f776bae5361a19172c4d23b7694d6, legal/skills/compliance-check/SKILL.md.
     Licensed under the Apache License 2.0 (backend/app/skill_library/LICENSE of to-herd-cats-ai);
     translated into German and modified for to-herd-cats-ai (see backend/app/skill_library/NOTICE). -->
