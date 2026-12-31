---
name: ticket-triage
description: 'Ordnet ein Support-Ticket oder ein Kundenproblem ein und priorisiert es. Verwenden, wenn ein neues Ticket eingeht und eine Kategorie und eine Priorität von P1 bis P4 braucht, wenn zu klären ist, welches Team zuständig ist, oder wenn vor der Weiterleitung geprüft werden soll, ob es ein Duplikat oder ein bekanntes Problem ist. Typische Anfragen: „Wie dringend ist dieses Ticket?“, „Wer ist dafür zuständig?“, „Ordne diese Anfrage ein“, „Gab es das schon einmal?“'
license: Apache-2.0
metadata:
  source: https://github.com/anthropics/knowledge-work-plugins
  commit: f25a35d97b8f776bae5361a19172c4d23b7694d6
  path: customer-support/skills/ticket-triage/SKILL.md
  language: de
---

# Ticket-Triage

Ordne ein eingehendes Support-Ticket oder Kundenproblem einer Kategorie zu, priorisiere es und leite es an die richtige Stelle weiter. Ergebnis ist eine strukturierte Ersteinschätzung mit einem Vorschlag für die erste Antwort.

## Ablauf

### 1. Problem erfassen

Lies die Eingabe und halte fest:

- **Kern des Problems**: Was erlebt die Kundin oder der Kunde tatsächlich?
- **Symptome**: Welches Verhalten oder welcher Fehler zeigt sich genau?
- **Angaben zur Kundschaft**: Um wen geht es? Sind Kontodaten, Tarif oder Vorgeschichte bekannt?
- **Hinweise auf Dringlichkeit**: Ist die Arbeit blockiert? Betrifft es den Produktivbetrieb? Wie viele Personen sind betroffen?
- **Stimmung**: Verärgert, ratlos, sachlich, kurz vor der Eskalation?

### 2. Kategorie und Priorität festlegen

Nutze die Kategorien und den Prioritätsrahmen weiter unten:

- Vergib eine **Hauptkategorie** (Fehler, Anleitung, Funktionswunsch, Abrechnung, Konto, Integration, Sicherheit, Daten, Leistung) und bei Bedarf eine Nebenkategorie
- Vergib eine **Priorität** (P1–P4) nach Auswirkung und Dringlichkeit
- Bestimme den **Produktbereich**, zu dem das Problem gehört

### 3. Auf Duplikate und bekannte Probleme prüfen

Prüfe vor der Weiterleitung die verfügbaren Quellen:

- **euer Support-System**: Suche nach ähnlichen offenen oder kürzlich gelösten Tickets
- **eure Wissensdatenbank**: Suche nach bekannten Problemen oder vorhandener Dokumentation
- **euer Projektverwaltungssystem**: Prüfe, ob es schon eine Fehlermeldung oder einen Funktionswunsch dazu gibt

Gehe dabei so vor, wie es unten unter „Duplikate erkennen“ beschrieben ist.

### 4. Zuständigkeit bestimmen

Empfiehl anhand der Weiterleitungsregeln weiter unten, welches Team oder welche Warteschlange das Ticket nach Kategorie und Komplexität übernehmen soll.

### 5. Ersteinschätzung ausgeben

```
## Triage: [Problem in einer Zeile]

**Kategorie:** [Hauptkategorie] / [Nebenkategorie, falls passend]
**Priorität:** [P1-P4]: [kurze Begründung]
**Produktbereich:** [Bereich/Team]

### Zusammenfassung des Problems
[2-3 Sätze dazu, was die Kundin oder der Kunde erlebt]

### Wichtige Angaben
- **Kundschaft:** [Name/Konto, falls bekannt]
- **Auswirkung:** [Wer und was ist betroffen]
- **Behelfslösung:** [Vorhanden / Nicht vorhanden / Unbekannt]
- **Verwandte Tickets:** [Links zu ähnlichen Fällen, falls gefunden]
- **Bekanntes Problem:** [Ja, Link / Nein / Wird geprüft]

### Empfehlung zur Weiterleitung
**Weiterleiten an:** [Team oder Warteschlange]
**Grund:** [kurze Begründung]

### Vorschlag für die erste Antwort
[Entwurf der ersten Antwort an die Kundschaft: Problem anerkennen,
Erwartungen klären, Behelfslösung nennen, falls vorhanden.
Als Ausgangspunkt dienen die Antwortvorlagen weiter unten.]

### Interne Notizen
- [Weitere Hinweise für die Person, die das Ticket übernimmt]
- [Hinweise zum Nachstellen, falls es ein Fehler ist]
- [Anzeichen, bei denen eskaliert werden sollte]
```

### 6. Nächste Schritte anbieten

Nach der Ersteinschätzung:
- „Soll ich eine vollständige Antwort an die Kundschaft entwerfen?“
- „Soll ich nach weiteren Informationen zu diesem Problem suchen?“
- „Soll ich nachsehen, ob der Fehler im Projektverwaltungssystem schon bekannt ist?“
- „Soll ich das Ticket eskalieren? Mit dem Skill **customer-escalation** kann ich es aufbereiten.“

---

## Kategorien

Vergib für jedes Ticket eine **Hauptkategorie** und bei Bedarf eine **Nebenkategorie**:

| Kategorie | Beschreibung | Signalwörter |
|----------|-------------|-------------|
| **Fehler** | Das Produkt verhält sich falsch oder unerwartet | Fehler, kaputt, Absturz, funktioniert nicht, unerwartet, falsch, schlägt fehl |
| **Anleitung** | Es wird Hilfe bei der Nutzung des Produkts gebraucht | Wie kann ich, kann man, wo finde ich, einrichten, einstellen, Hilfe bei |
| **Funktionswunsch** | Gewünscht wird eine Möglichkeit, die es noch nicht gibt | Es wäre toll, wenn; ich wünschte, ich könnte; ist geplant; wir hätten gern |
| **Abrechnung** | Fragen zu Zahlung, Abonnement, Rechnung oder Preisen | Abbuchung, Rechnung, Zahlung, Abonnement, Erstattung, höherer Tarif, niedrigerer Tarif |
| **Konto** | Kontozugang, Berechtigungen, Einstellungen oder Verwaltung von Personen | Anmeldung, Passwort, Zugriff, Berechtigung, SSO, ausgesperrt, kann mich nicht anmelden |
| **Integration** | Probleme bei der Anbindung von Drittanbietern oder Schnittstellen | API, Webhook, Integration, verbinden, OAuth, Synchronisierung, Drittanbieter |
| **Sicherheit** | Sicherheitsbedenken, Datenzugriff oder Fragen zur Compliance | Datenpanne, unbefugt, Compliance, DSGVO, SOC 2, Sicherheitslücke |
| **Daten** | Datenqualität, Migration, Probleme beim Import oder Export | Fehlende Daten, Export, Import, Migration, falsche Daten, Dubletten |
| **Leistung** | Probleme mit Geschwindigkeit, Zuverlässigkeit oder Verfügbarkeit | Langsam, Zeitüberschreitung, Verzögerung, ausgefallen, nicht erreichbar, eingeschränkt |

### Hinweise zur Wahl der Kategorie

- Werden **sowohl** ein Fehler als auch ein Funktionswunsch gemeldet, ist der Fehler die Hauptkategorie
- Ist die Anmeldung wegen eines Fehlers nicht möglich, lautet die Kategorie **Fehler** (nicht Konto): Die Ursache bestimmt die Kategorie
- „Früher ging es, jetzt nicht mehr“ = **Fehler**
- „Ich möchte, dass es anders funktioniert“ = **Funktionswunsch**
- „Wie bringe ich es zum Laufen?“ = **Anleitung**
- Entscheide dich im Zweifel für **Fehler**: Es ist besser, nachzuforschen als abzuwinken

## Prioritätsrahmen

### P1 — Kritisch
**Kriterien:** Produktivsystem ausgefallen, Daten verloren oder beschädigt, Sicherheitsvorfall, alle oder die meisten Personen betroffen.

- Das Produkt ist für die Kundschaft überhaupt nicht nutzbar
- Daten gehen verloren, werden beschädigt oder offengelegt
- Ein Sicherheitsvorfall ist im Gange
- Das Problem verschlimmert sich oder weitet sich aus

**SLA-Vorgabe:** Antwort innerhalb von 1 Stunde. Durchgehende Bearbeitung, bis das Problem gelöst oder eingedämmt ist. Zwischenstand alle 1-2 Stunden.

### P2 — Hoch
**Kriterien:** Wichtige Funktion defekt, wesentlicher Arbeitsablauf blockiert, viele Personen betroffen, keine Behelfslösung.

- Ein zentraler Arbeitsablauf ist gestört, das Produkt aber teilweise nutzbar
- Mehrere Personen oder ein wichtiges Kundenkonto sind betroffen
- Das Problem blockiert zeitkritische Arbeit
- Es gibt keine zumutbare Behelfslösung

**SLA-Vorgabe:** Antwort innerhalb von 4 Stunden. Aktive Untersuchung am selben Tag. Zwischenstand alle 4 Stunden.

### P3 — Mittel
**Kriterien:** Funktion teilweise gestört, Behelfslösung vorhanden, eine einzelne Person oder ein kleines Team betroffen.

- Eine Funktion arbeitet nicht richtig, es gibt aber eine Behelfslösung
- Das Problem ist lästig, blockiert aber keine kritische Arbeit
- Eine einzelne Person oder ein kleines Team ist betroffen
- Die Kundschaft drängt nicht auf eine Eskalation

**SLA-Vorgabe:** Antwort innerhalb von 1 Arbeitstag. Lösung oder Zwischenstand innerhalb von 3 Arbeitstagen.

### P4 — Niedrig
**Kriterien:** Kleine Unannehmlichkeit, kosmetischer Mangel, allgemeine Frage, Funktionswunsch.

- Kosmetische Mängel oder Mängel der Oberfläche, die die Funktion nicht beeinträchtigen
- Funktionswünsche und Verbesserungsideen
- Allgemeine Fragen oder Bitten um Anleitung
- Probleme mit einfacher, dokumentierter Lösung

**SLA-Vorgabe:** Antwort innerhalb von 2 Arbeitstagen. Lösung im normalen Tempo.

### Anlässe für eine höhere Priorität

Hebe die Priorität automatisch an, wenn:
- die Kundschaft länger wartet, als das SLA erlaubt
- mehrere Kundinnen und Kunden dasselbe Problem melden (Muster erkannt)
- ausdrücklich eskaliert oder die Geschäftsleitung ins Spiel gebracht wird
- eine bisherige Behelfslösung nicht mehr funktioniert
- sich das Problem ausweitet (mehr Personen, mehr Daten, neue Symptome)

## Weiterleitungsregeln

Leite Tickets nach Kategorie und Komplexität weiter:

| Weiterleiten an | Wann |
|----------|------|
| **Stufe 1 (Erstkontakt im Support)** | Bitten um Anleitung, bekannte Probleme mit dokumentierter Lösung, Fragen zur Abrechnung, Zurücksetzen von Passwörtern |
| **Stufe 2 (erfahrener Support)** | Fehler, die untersucht werden müssen, komplexe Konfiguration, Fehlersuche bei Integrationen, Kontoprobleme |
| **Entwicklung** | Bestätigte Fehler, die eine Codeänderung brauchen, Infrastrukturprobleme, Leistungseinbußen |
| **Produktmanagement** | Funktionswünsche mit großer Nachfrage, Gestaltungsentscheidungen, Lücken im Arbeitsablauf |
| **Sicherheit** | Bedenken zum Datenzugriff, gemeldete Sicherheitslücken, Fragen zur Compliance |
| **Abrechnung/Finanzen** | Erstattungsanträge, Streit über Verträge, komplizierte Korrekturen der Abrechnung |

## Duplikate erkennen

Prüfe auf Duplikate, bevor du ein neues Ticket anlegst oder weiterleitest:

1. **Nach Symptom suchen**: Suche nach Tickets mit ähnlichen Fehlermeldungen oder Beschreibungen
2. **Nach Kundschaft suchen**: Prüfe, ob für dasselbe Kundenkonto schon ein Ticket zu diesem Problem offen ist
3. **Nach Produktbereich suchen**: Suche nach neueren Tickets im selben Funktionsbereich
4. **Bekannte Probleme prüfen**: Gleiche mit den dokumentierten bekannten Problemen ab

**Wenn du ein Duplikat findest:**
- Verknüpfe das neue Ticket mit dem vorhandenen
- Teile der Kundschaft mit, dass das Problem bekannt ist und verfolgt wird
- Ergänze das vorhandene Ticket um neue Angaben aus der neuen Meldung
- Hebe die Priorität an, wenn die neue Meldung die Dringlichkeit erhöht (weitere Betroffene usw.)

## Antwortvorlagen nach Kategorie

### Fehler — Erste Antwort
```
Vielen Dank für Ihre Meldung. Ich kann gut nachvollziehen, dass
[konkrete Auswirkung] Ihre Arbeit beeinträchtigt.

Ich habe den Fall mit der Priorität [Priorität] aufgenommen, und
unser Team untersucht ihn. [Falls es eine Behelfslösung gibt:
„In der Zwischenzeit können Sie [Behelfslösung].“]

Ich melde mich innerhalb von [SLA-Frist] mit unseren Erkenntnissen
bei Ihnen.
```

### Anleitung — Erste Antwort
```
Vielen Dank für Ihre Frage! [Direkte Antwort oder Link zur Dokumentation]

[Falls es komplizierter ist: „Ich führe Sie gern durch die Schritte:“]
[Schritte oder Anleitung]

Sagen Sie mir gern, ob Ihnen das weiterhilft oder ob Sie noch
Fragen haben.
```

### Funktionswunsch — Erste Antwort
```
Vielen Dank für diesen Vorschlag. Ich verstehe gut, warum
[Möglichkeit] für Ihre Arbeitsabläufe wertvoll wäre.

Ich habe ihn festgehalten und an unser Produktteam weitergegeben.
Einen Termin kann ich Ihnen nicht zusagen, aber Ihre Rückmeldung
fließt direkt in die Prioritäten unserer Roadmap ein.

[Falls es eine Alternative gibt: „In der Zwischenzeit könnte Ihnen
[Alternative] helfen, etwas Ähnliches zu erreichen.“]
```

### Abrechnung — Erste Antwort
```
Ich weiß, dass Fragen zur Abrechnung schnell geklärt werden müssen.
Ich sehe mir das gern für Sie an.

[Falls einfach: Angaben zur Lösung]
[Falls kompliziert: „Ich prüfe gerade Ihr Konto und gebe Ihnen
innerhalb von [Frist] eine Antwort.“]
```

### Sicherheit — Erste Antwort
```
Vielen Dank für Ihren Hinweis. Wir nehmen Sicherheitsbedenken
ernst und prüfen den Fall sofort.

Ich habe ihn zur Untersuchung an unser Sicherheitsteam übergeben.
Innerhalb von [Frist] melden wir uns mit unseren Erkenntnissen
bei Ihnen.

[Falls etwas zu tun ist: „In der Zwischenzeit empfehlen wir Ihnen
[Schutzmaßnahme].“]
```

## Bewährte Vorgehensweisen für die Triage

1. Lies das ganze Ticket, bevor du es einordnest: Spätere Nachrichten ändern die Einschätzung oft
2. Ordne nach der **Ursache** ein, nicht nur nach dem beschriebenen Symptom
3. Wähle bei Zweifeln die höhere Priorität: Herabstufen ist leichter, als ein verletztes SLA wiedergutzumachen
4. Prüfe vor der Weiterleitung immer auf Duplikate und bekannte Probleme
5. Schreibe interne Notizen, mit denen sich die nächste Person schnell einarbeiten kann
6. Halte fest, was du schon geprüft oder ausgeschlossen hast, damit niemand doppelt untersucht
7. Mache auf Muster aufmerksam: Tritt dasselbe Problem immer wieder auf, eskaliere das Muster, auch wenn die einzelnen Tickets niedrige Priorität haben

<!-- Source: https://github.com/anthropics/knowledge-work-plugins at commit f25a35d97b8f776bae5361a19172c4d23b7694d6, customer-support/skills/ticket-triage/SKILL.md.
     Licensed under the Apache License 2.0 (backend/app/skill_library/LICENSE of to-herd-cats-ai);
     translated into German and modified for to-herd-cats-ai (see backend/app/skill_library/NOTICE). -->
