---
name: customer-escalation
description: 'Bereitet eine Eskalation an Entwicklung, Produktmanagement oder Geschäftsleitung mit allen nötigen Hintergründen auf. Verwenden, wenn ein Fehler über den normalen Support hinaus die Entwicklung braucht, mehrere Kundinnen und Kunden dasselbe Problem melden, jemand mit Kündigung droht oder ein Fall länger als im SLA vereinbart ungelöst ist. Typische Anfragen: „Das müssen wir eskalieren“, „Der Kunde droht mit Kündigung“, „Das Ticket liegt schon viel zu lange“, „Schreib das für die Entwicklung zusammen“.'
license: Apache-2.0
metadata:
  source: https://github.com/anthropics/knowledge-work-plugins
  commit: f25a35d97b8f776bae5361a19172c4d23b7694d6
  path: customer-support/skills/customer-escalation/SKILL.md
  language: de
---

# Eskalation von Kundenproblemen

Bereite ein Support-Problem als strukturierte Eskalation für Entwicklung, Produktmanagement oder Geschäftsleitung auf. Dazu trägst du die Hintergründe zusammen, ordnest die Schritte zum Nachstellen, schätzt die geschäftlichen Auswirkungen ein und bestimmst die richtige Stelle für die Eskalation.

## Ablauf

### 1. Problem verstehen

Lies die Eingabe und kläre:

- **Was defekt ist oder gebraucht wird**: Das eigentliche technische oder fachliche Problem
- **Wer betroffen ist**: Bestimmte Kundinnen und Kunden, ein Segment oder alle
- **Seit wann**: Wann hat es begonnen? Wie lange wartet die Kundschaft schon?
- **Was schon versucht wurde**: Bisherige Fehlersuche und Behelfslösungen
- **Warum gerade jetzt eskalieren**: Weshalb reicht der normale Support nicht mehr aus?

Prüfe anhand der Kriterien unter „Eskalieren oder im Support lösen?“ weiter unten, ob eine Eskalation gerechtfertigt ist.

### 2. Hintergründe zusammentragen

Trage die wichtigen Informationen aus den verfügbaren Quellen zusammen:

- **euer Support-System**: Verwandte Tickets, zeitlicher Verlauf der Kommunikation, bisherige Fehlersuche
- **euer CRM** (falls verbunden): Kontodaten, wichtige Kontaktpersonen, frühere Eskalationen
- **euer Chat**: Interne Gespräche über dieses Problem, ähnliche Meldungen anderer Kundinnen und Kunden
- **euer Projektverwaltungssystem** (falls verbunden): Zugehörige Fehlermeldungen oder Funktionswünsche, Stand in der Entwicklung
- **eure Wissensdatenbank**: Bekannte Probleme oder Behelfslösungen, passende Dokumentation

### 3. Geschäftliche Auswirkungen einschätzen

Beziffere die Auswirkungen anhand der Dimensionen weiter unten:

- **Breite**: Wie viele Kundinnen und Kunden oder Personen sind betroffen? Werden es mehr?
- **Tiefe**: Ist die Arbeit blockiert oder nur erschwert?
- **Dauer**: Wie lange besteht das Problem schon?
- **Umsatz**: Welcher jährlich wiederkehrende Umsatz (ARR) ist gefährdet? Sind laufende Abschlüsse betroffen?
- **Zeitdruck**: Gibt es eine feste Frist?

### 4. Zuständige Stelle bestimmen

Bestimme anhand der Eskalationsstufen weiter unten die richtige Stelle: L2-Support, Entwicklung, Produktmanagement, Sicherheit oder Geschäftsleitung.

### 5. Schritte zum Nachstellen ordnen (bei Fehlern)

Handelt es sich um einen Fehler, beschreibe nach den Empfehlungen weiter unten klare Schritte zum Nachstellen, mit Angaben zur Umgebung und mit Belegen.

### 6. Eskalation verfassen

```
## ESKALATION: [Zusammenfassung in einer Zeile]

**Schweregrad:** [Kritisch / Hoch / Mittel]
**Zuständiges Team:** [Entwicklung / Produktmanagement / Sicherheit / Geschäftsleitung]
**Gemeldet von:** [Dein Name/Team]
**Datum:** [Heutiges Datum]

### Auswirkungen
- **Betroffene Kundschaft:** [Wer und wie viele]
- **Auswirkung auf die Arbeit:** [Was nicht mehr möglich ist]
- **Gefährdeter Umsatz:** [Falls zutreffend]
- **Bisherige Wartezeit:** [Wie lange das Problem schon besteht]

### Beschreibung des Problems
[Klare, knappe Beschreibung des Problems in 3-5 Sätzen]

### Was schon versucht wurde
1. [Schritt der Fehlersuche und Ergebnis]
2. [Schritt der Fehlersuche und Ergebnis]
3. [Schritt der Fehlersuche und Ergebnis]

### Schritte zum Nachstellen
[Falls zutreffend, im folgenden Format]
1. [Schritt]
2. [Schritt]
3. [Schritt]
Erwartet: [X]
Tatsächlich: [Y]
Umgebung: [Angaben]

### Kommunikation mit der Kundschaft
- **Letzte Nachricht an die Kundschaft:** [Datum und Inhalt]
- **Erwartung der Kundschaft:** [Was sie bis wann erwartet]
- **Eskalationsrisiko:** [Droht eine weitere Eskalation, wenn bis X keine Lösung vorliegt?]

### Was gebraucht wird
- [Konkrete Bitte: „Ursache untersuchen“, „Behebung vorziehen“,
  „Produktentscheidung zu X treffen“, „Ausnahme für Y genehmigen“]
- **Frist:** [Bis wann eine Lösung oder ein Zwischenstand nötig ist]

### Weitere Hintergründe
- [Verwandte Tickets oder Links]
- [Interne Gesprächsverläufe]
- [Dokumentation oder Protokolle]
```

### 7. Nächste Schritte anbieten

Nachdem die Eskalation verfasst ist:
- „Soll ich das in einem Chat-Kanal des zuständigen Teams veröffentlichen?“
- „Soll ich der Kundschaft einen Zwischenbescheid schicken?“
- „Soll ich eine Erinnerung zum Nachfassen einrichten?“
- „Soll ich eine Nachricht an die Kundschaft mit dem aktuellen Stand entwerfen?“

---

## Eskalieren oder im Support lösen?

### Im Support lösen, wenn:
- es eine dokumentierte Lösung oder bekannte Behelfslösung gibt
- es ein Konfigurations- oder Einrichtungsproblem ist, das du beheben kannst
- die Kundschaft Anleitung oder Schulung braucht, keine Fehlerbehebung
- es eine bekannte Einschränkung mit dokumentierter Alternative ist
- ähnliche Tickets früher im Support gelöst wurden

### Eskalieren, wenn:
- **Technik**: Der Fehler ist bestätigt und braucht eine Codeänderung, die Infrastruktur muss untersucht werden, Daten sind beschädigt oder verloren
- **Komplexität**: Der Support kann das Problem nicht selbst eingrenzen, es braucht Zugriffe, die der Support nicht hat, oder es geht um eine individuelle Anpassung
- **Auswirkung**: Mehrere Kundinnen und Kunden sind betroffen, das Produktivsystem ist ausgefallen, die Datenintegrität ist gefährdet, es gibt Sicherheitsbedenken
- **Geschäft**: Ein wichtiges Kundenkonto ist gefährdet, eine SLA-Verletzung droht oder ist eingetreten, die Kundschaft verlangt die Geschäftsleitung
- **Zeit**: Der Fall ist länger offen, als das SLA erlaubt, die Kundschaft wartet unzumutbar lange, über die normalen Support-Wege geht es nicht voran
- **Muster**: Dasselbe Problem wird von 3 oder mehr Kundinnen und Kunden gemeldet, ein angeblich behobenes Problem kehrt wieder, der Schweregrad nimmt mit der Zeit zu

## Eskalationsstufen

### L1 → L2 (Eskalation im Support)
**Von:** Erstkontakt im Support
**An:** Erfahrener Support, technische Fachleute im Support
**Wann:** Das Problem braucht eine gründlichere Untersuchung, spezielles Produktwissen oder eine fortgeschrittene Fehlersuche
**Was dazugehört:** Zusammenfassung des Tickets, bisherige Schritte, Angaben zur Kundschaft

### L2 → Entwicklung
**Von:** Erfahrener Support
**An:** Entwicklungsteam (des betroffenen Produktbereichs)
**Wann:** Bestätigter Fehler, Infrastrukturproblem, nötige Codeänderung, Untersuchung auf Systemebene erforderlich
**Was dazugehört:** Vollständige Schritte zum Nachstellen, Angaben zur Umgebung, Protokolle oder Fehlermeldungen, geschäftliche Auswirkungen, zeitliche Erwartungen der Kundschaft

### L2 → Produktmanagement
**Von:** Erfahrener Support
**An:** Produktmanagement
**Wann:** Eine fehlende Funktion bereitet der Kundschaft Schwierigkeiten, eine Gestaltungsentscheidung ist nötig, der Arbeitsablauf entspricht nicht den Erwartungen, widersprüchliche Kundenwünsche müssen priorisiert werden
**Was dazugehört:** Anwendungsfall der Kundschaft, geschäftliche Auswirkungen, Häufigkeit des Wunsches, Wettbewerbsdruck (falls bekannt)

### Jede Stufe → Sicherheit
**Von:** Jede Support-Stufe
**An:** Sicherheitsteam
**Wann:** Mögliche Offenlegung von Daten, unbefugter Zugriff, gemeldete Sicherheitslücke, Bedenken zur Compliance
**Was dazugehört:** Was beobachtet wurde, wer oder was möglicherweise betroffen ist, bereits ergriffene Sofortmaßnahmen zur Eindämmung, Einschätzung der Dringlichkeit
**Hinweis:** Sicherheitsfälle überspringen die normale Stufenfolge. Eskaliere sofort, unabhängig von deiner Stufe

### Jede Stufe → Geschäftsleitung
**Von:** Jede Stufe (meist L2 oder Teamleitung)
**An:** Leitung des Supports, Geschäftsleitung
**Wann:** Ein umsatzstarkes Kundenkonto droht mit Kündigung, das SLA ist bei einem kritischen Konto verletzt, eine bereichsübergreifende Entscheidung oder eine Ausnahme von den Richtlinien ist nötig, es drohen Schäden für den Ruf oder rechtliche Risiken
**Was dazugehört:** Vollständiger geschäftlicher Hintergrund, gefährdeter Umsatz, bisherige Versuche, die konkret benötigte Entscheidung oder Maßnahme, Frist

## Einschätzung der geschäftlichen Auswirkungen

Beziffere die Auswirkungen bei einer Eskalation, wo immer es möglich ist:

### Dimensionen der Auswirkung

| Dimension | Zu klärende Fragen |
|-----------|-------------------|
| **Breite** | Wie viele Kundinnen und Kunden oder Personen sind betroffen? Werden es mehr? |
| **Tiefe** | Wie schwer sind sie betroffen? Ist die Arbeit blockiert oder nur erschwert? |
| **Dauer** | Wie lange besteht das Problem schon? Wann wird es kritisch? |
| **Umsatz** | Welcher jährlich wiederkehrende Umsatz (ARR) ist gefährdet? Sind laufende Abschlüsse betroffen? |
| **Ruf** | Könnte der Fall öffentlich werden? Geht es um einen Referenzkunden? |
| **Vertrag** | Werden SLAs verletzt? Gibt es vertragliche Pflichten? |

### Schweregrade in Kurzform

- **Kritisch**: Produktivsystem ausgefallen, Daten gefährdet, Sicherheitsvorfall oder mehrere wichtige Kundenkonten betroffen. Muss sofort bearbeitet werden.
- **Hoch**: Wichtige Funktion defekt, wichtiges Kundenkonto blockiert, SLA gefährdet. Muss noch am selben Tag bearbeitet werden.
- **Mittel**: Erhebliches Problem mit Behelfslösung, geschäftlich wichtig, aber nicht dringend. Muss diese Woche bearbeitet werden.

## Schritte zum Nachstellen beschreiben

Gute Schritte zum Nachstellen sind das Wertvollste an der Eskalation eines Fehlers. Halte dich an diese Empfehlungen:

1. **Beginne mit einem sauberen Ausgangszustand**: Beschreibe den Ausgangspunkt (Kontotyp, Konfiguration, Berechtigungen)
2. **Sei konkret**: „Klicke oben rechts auf der Seite ‚Dashboard‘ auf ‚Exportieren‘“, nicht „versuche zu exportieren“
3. **Nenne genaue Werte**: Gib konkrete Eingaben, Datumsangaben und IDs an, nicht „gib irgendwelche Daten ein“
4. **Halte die Umgebung fest**: Browser, Betriebssystem, Kontotyp, Feature-Flags, Tarif
5. **Halte die Häufigkeit fest**: Lässt sich der Fehler immer nachstellen? Tritt er nur manchmal auf? Nur unter bestimmten Bedingungen?
6. **Füge Belege bei**: Bildschirmfotos, Fehlermeldungen (genauer Wortlaut), Netzwerkprotokolle, Konsolenausgaben
7. **Halte fest, was du ausgeschlossen hast**: „In Chrome und Firefox getestet, gleiches Verhalten“, „Hängt nicht am Konto, auch mit einem Testkonto nachgestellt“

## Nachfassen nach der Eskalation

Eskaliere nicht, um den Fall dann zu vergessen. Bleib für die Beziehung zur Kundschaft verantwortlich.

| Schweregrad | Internes Nachfassen | Nachricht an die Kundschaft |
|----------|-------------------|-----------------|
| **Kritisch** | Alle 2 Stunden | Alle 2-4 Stunden (oder nach SLA) |
| **Hoch** | Alle 4 Stunden | Alle 4-8 Stunden |
| **Mittel** | Täglich | Alle 1-2 Arbeitstage |

### Was beim Nachfassen zu tun ist
- Frage beim zuständigen Team nach dem Fortschritt
- Informiere die Kundschaft auch dann, wenn es nichts Neues gibt („Wir untersuchen den Fall weiter. Das wissen wir bisher: …“)
- Passe den Schweregrad an, wenn sich die Lage ändert (zum Besseren oder Schlechteren)
- Halte alle Zwischenstände im Ticket fest, damit der Verlauf nachvollziehbar bleibt
- Schließe den Fall nach der Lösung sauber ab: Lass dir die Lösung von der Kundschaft bestätigen, aktualisiere die interne Erfassung und halte die Erkenntnisse fest

## Eskalation zurücknehmen

Nicht jede Eskalation bleibt bestehen. Nimm sie zurück, wenn:
- die Ursache gefunden ist und der Support das Problem selbst lösen kann
- eine Behelfslösung gefunden ist, mit der die Kundschaft weiterarbeiten kann
- sich das Problem von selbst erledigt (halte die Ursache trotzdem fest)
- neue Erkenntnisse den Schweregrad verändern

Wenn du eine Eskalation zurücknimmst:
- Informiere das Team, an das du eskaliert hast
- Trage die Lösung im Ticket nach
- Teile der Kundschaft die Lösung mit
- Halte die Erkenntnisse für später fest

## Bewährte Vorgehensweisen bei Eskalationen

1. Beziffere immer die Auswirkungen: Unklare Eskalationen werden zurückgestellt
2. Füge bei Fehlern die Schritte zum Nachstellen bei: Das braucht die Entwicklung am dringendsten
3. Sage klar, was du brauchst: „untersuchen“, „beheben“ und „entscheiden“ sind verschiedene Bitten
4. Setze eine Frist und teile sie mit: Dringlichkeit ohne Frist ist mehrdeutig
5. Bleib für die Beziehung zur Kundschaft verantwortlich, auch wenn du das technische Problem eskaliert hast
6. Fasse von dir aus nach: Warte nicht, bis das zuständige Team auf dich zukommt
7. Dokumentiere alles: Der Verlauf einer Eskalation hilft, Muster zu erkennen und Abläufe zu verbessern

<!-- Source: https://github.com/anthropics/knowledge-work-plugins at commit f25a35d97b8f776bae5361a19172c4d23b7694d6, customer-support/skills/customer-escalation/SKILL.md.
     Licensed under the Apache License 2.0 (backend/app/skill_library/LICENSE of to-herd-cats-ai);
     translated into German and modified for to-herd-cats-ai (see backend/app/skill_library/NOTICE). -->
