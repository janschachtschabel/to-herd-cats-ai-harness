---
name: kb-article
description: 'Entwirft einen Artikel für die Wissensdatenbank aus einem gelösten Problem oder einer häufigen Frage. Passt, wenn sich die Lösung eines Tickets zum Selbstnachlesen lohnt, dieselbe Frage immer wieder kommt, eine Übergangslösung veröffentlicht oder die Kundschaft über ein bekanntes Problem informiert werden soll. Typische Anfragen: „Mach daraus einen Hilfeartikel“, „Schreib eine FAQ dazu“, „Dokumentiere die Lösung für die Kundschaft“.'
license: Apache-2.0
metadata:
  source: https://github.com/anthropics/knowledge-work-plugins
  commit: f25a35d97b8f776bae5361a19172c4d23b7694d6
  path: customer-support/skills/kb-article/SKILL.md
  language: de
---

# Artikel für die Wissensdatenbank

Entwirf aus einem gelösten Supportfall, einer häufigen Frage oder einer dokumentierten Übergangslösung einen veröffentlichungsreifen Artikel für die Wissensdatenbank. Gliedere den Inhalt so, dass er sich gut finden lässt und die Kundschaft sich selbst helfen kann.

## Ablauf

### 1. Ausgangsmaterial verstehen

Werte die Angaben aus und ermittle:

- **Was war das Problem?** Das ursprüngliche Anliegen, die Frage oder der Fehler
- **Was war die Lösung?** Die Behebung, Übergangslösung oder Antwort
- **Wen betrifft es?** Art der Nutzung, Tarif oder Konfiguration
- **Wie häufig kommt es vor?** Einmalig oder wiederkehrend
- **Welche Artikelart passt am besten?** Anleitung, Fehlerbehebung, FAQ, bekanntes Problem oder Referenz (siehe Artikelarten weiter unten)

Wenn ein Ticket genannt ist, schlage den vollständigen Hintergrund nach:

- **eure Supportplattform**: Rufe den Ticketverlauf, die Lösung und interne Notizen ab
- **eure Wissensdatenbank**: Prüfe, ob es schon einen ähnlichen Artikel gibt (aktualisieren oder neu anlegen)
- **eure Projektverwaltung**: Prüfe, ob es dazu einen Fehlerbericht oder Funktionswunsch gibt

### 2. Artikel entwerfen

Nutze Aufbau, Formatierungsregeln und Hinweise zur Auffindbarkeit weiter unten:

- Halte dich an die Vorlage der gewählten Artikelart (Anleitung, Fehlerbehebung, FAQ, bekanntes Problem oder Referenz)
- Wende die Hinweise zur Auffindbarkeit an: Titel in der Sprache der Kundschaft, erster Satz in einfachen Worten, genaue Fehlermeldungen, gängige Synonyme
- Halte den Text leicht überfliegbar: Überschriften, nummerierte Schritte, kurze Absätze

### 3. Artikel ausgeben

Gib den Entwurf mit Metadaten aus:

```
## Entwurf für die Wissensdatenbank

**Titel:** [Titel des Artikels]
**Art:** [Anleitung / Fehlerbehebung / FAQ / Bekanntes Problem / Referenz]
**Kategorie:** [Produktbereich oder Thema]
**Tags:** [Suchbare Tags]
**Zielgruppe:** [Alle / Administration / Entwicklung / Bestimmter Tarif]

---

[Vollständiger Artikel nach der passenden Vorlage unten]

---

### Hinweise zur Veröffentlichung
- **Quelle:** [Ticketnummer, Kundengespräch oder interne Diskussion]
- **Zu aktualisierende Artikel:** [Falls sich der Inhalt mit vorhandenen überschneidet]
- **Prüfung nötig durch:** [Fachperson oder Team, falls die technische Richtigkeit zu prüfen ist]
- **Vorgeschlagener Prüftermin:** [Wann der Inhalt erneut auf Richtigkeit geprüft wird]
```

### 4. Nächste Schritte anbieten

Wenn der Artikel fertig ist:
- „Soll ich prüfen, ob es in eurer Wissensdatenbank schon einen ähnlichen Artikel gibt?“
- „Soll ich die technische Tiefe für eine andere Zielgruppe anpassen?“
- „Soll ich einen ergänzenden Artikel entwerfen (z. B. eine Anleitung zu dieser Fehlerbehebung)?“
- „Soll ich eine rein interne Fassung mit mehr technischen Einzelheiten erstellen?“

---

## Aufbau und Formatierung von Artikeln

### Bestandteile jedes Artikels

Jeder Artikel in der Wissensdatenbank sollte enthalten:

1. **Titel**: Klar, gut zu finden, beschreibt das Ergebnis oder das Problem (kein interner Fachjargon)
2. **Überblick**: 1-2 Sätze dazu, worum es geht und für wen der Artikel ist
3. **Hauptteil**: Gliederung passend zur Artikelart
4. **Verwandte Artikel**: Links zu passenden ergänzenden Inhalten
5. **Metadaten**: Kategorie, Tags, Zielgruppe, Datum der letzten Aktualisierung

### Formatierungsregeln

- **Überschriften (H2, H3)** gliedern den Inhalt in überschaubare Abschnitte
- **Nummerierte Listen** für Schritte in fester Reihenfolge
- **Aufzählungen** für Punkte ohne feste Reihenfolge
- **Fettdruck** für Namen von Bedienelementen, Schlüsselbegriffe und Hervorhebungen
- **Code-Blöcke** für Befehle, API-Aufrufe, Fehlermeldungen und Konfigurationswerte
- **Tabellen** für Vergleiche, Optionen oder Referenzdaten
- **Hinweiskästen** für Warnungen, Tipps und wichtige Einschränkungen
- **Kurze Absätze**: höchstens 2-4 Sätze
- **Ein Gedanke pro Abschnitt**: Behandelt ein Abschnitt zwei Themen, teile ihn auf

## Schreiben für gute Auffindbarkeit

Artikel nützen nichts, wenn die Kundschaft sie nicht findet. Optimiere jeden Artikel für die Suche:

### Gute Titel

| Guter Titel | Schlechter Titel | Warum |
|-------------|------------------|-------|
| „So richten Sie SSO mit Okta ein“ | „SSO-Einrichtung“ | Konkret, enthält den Namen des Werkzeugs, nach dem die Kundschaft sucht |
| „Lösung: Dashboard zeigt eine leere Seite“ | „Dashboard-Problem“ | Enthält das Symptom, das die Kundschaft erlebt |
| „API: Ratenbegrenzung und Kontingente“ | „Informationen zur API“ | Enthält genau die Begriffe, nach denen die Kundschaft sucht |
| „Fehler ‚Connection refused‘ beim Importieren von Daten“ | „Probleme beim Import“ | Enthält die genaue Fehlermeldung |

### Suchbegriffe

- **Genaue Fehlermeldungen aufnehmen**: Die Kundschaft kopiert Fehlertexte in die Suche
- **Die Sprache der Kundschaft verwenden**, nicht interne Begriffe: „kann mich nicht anmelden“ statt „Authentifizierungsfehler“
- **Gängige Synonyme aufnehmen**: „löschen/entfernen“, „Dashboard/Startseite“, „exportieren/herunterladen“
- **Andere Formulierungen ergänzen**: Beschreibe dasselbe Problem im Überblick aus verschiedenen Blickwinkeln
- **Mit Produktbereichen taggen**: Kategorie und Tags sollen dazu passen, wie die Kundschaft über das Produkt denkt

### Muster für den ersten Satz

Beginne jeden Artikel mit einem Satz, der das Problem oder die Aufgabe in einfachen Worten wiedergibt:

- **Anleitung**: „In dieser Anleitung erfahren Sie, wie Sie [X erledigen].“
- **Fehlerbehebung**: „Wenn bei Ihnen [Symptom] auftritt, erklärt dieser Artikel, wie Sie das Problem beheben.“
- **FAQ**: „[Frage in den Worten der Kundschaft]? Hier ist die Antwort.“
- **Bekanntes Problem**: „Bei einigen Kundinnen und Kunden tritt derzeit [Symptom] auf. Hier lesen Sie, was wir darüber wissen und wie Sie es umgehen.“

## Vorlagen nach Artikelart

### Anleitungen

**Zweck**: Schritt für Schritt durch eine Aufgabe führen.

**Aufbau**:
```
# So [erledigen Sie die Aufgabe]

[Überblick: worum es in dieser Anleitung geht und wann Sie sie brauchen]

## Voraussetzungen
- [Was vor Beginn nötig ist]

## Schritte
### 1. [Aktion]
[Anweisung mit genauen Angaben]

### 2. [Aktion]
[Anweisung]

## Ergebnis prüfen
[Woran Sie erkennen, dass es geklappt hat]

## Häufige Probleme
- [Problem]: [Lösung]

## Verwandte Artikel
- [Links]
```

**Bewährtes Vorgehen**:
- Stelle in jedem Schritt die Handlung an den Anfang
- Nenne den genauen Weg: „Öffnen Sie Einstellungen > Integrationen > API-Schlüssel“
- Beschreibe, was nach jedem Schritt zu sehen sein sollte („Es erscheint eine grüne Bestätigung“)
- Probiere die Schritte selbst aus oder gleiche sie mit einem kürzlich gelösten Ticket ab

### Artikel zur Fehlerbehebung

**Zweck**: Ein bestimmtes Problem eingrenzen und lösen.

**Aufbau**:
```
# [Beschreibung des Problems: was zu sehen ist]

## Symptome
- [Was Sie beobachten]

## Ursache
[Warum das geschieht: kurz und ohne Fachjargon]

## Lösung
### Möglichkeit 1: [Wichtigste Lösung]
[Schritte]

### Möglichkeit 2: [Alternative, falls Möglichkeit 1 nicht hilft]
[Schritte]

## Vorbeugung
[Wie sich das künftig vermeiden lässt]

## Das Problem besteht weiter?
[Wo Sie Hilfe bekommen]
```

**Bewährtes Vorgehen**:
- Beginne mit den Symptomen, nicht mit den Ursachen. Die Kundschaft sucht nach dem, was sie sieht.
- Biete möglichst mehrere Lösungen an (die wahrscheinlichste zuerst)
- Nimm einen Abschnitt „Das Problem besteht weiter?“ auf, der zum Support führt
- Ist die eigentliche Ursache kompliziert, halte die Erklärung für die Kundschaft einfach

### FAQ-Artikel

**Zweck**: Schnelle Antwort auf eine häufige Frage.

**Aufbau**:
```
# [Frage in den Worten der Kundschaft]

[Direkte Antwort in 1-3 Sätzen]

## Einzelheiten
[Weiterer Hintergrund, Besonderheiten oder Erklärung, falls nötig]

## Verwandte Fragen
- [Link zu verwandter FAQ]
- [Link zu verwandter FAQ]
```

**Bewährtes Vorgehen**:
- Beantworte die Frage im ersten Satz
- Fasse dich kurz. Braucht die Antwort eine Schritt-für-Schritt-Beschreibung, ist es eine Anleitung und keine FAQ.
- Gruppiere verwandte FAQs und verlinke sie untereinander

### Artikel zu bekannten Problemen

**Zweck**: Einen bekannten Fehler oder eine Einschränkung mit einer Übergangslösung dokumentieren.

**Aufbau**:
```
# [Bekanntes Problem]: [Kurze Beschreibung]

**Status:** [Wird untersucht / Übergangslösung verfügbar / Behebung in Arbeit / Gelöst]
**Betroffen:** [Wer oder was betroffen ist]
**Zuletzt aktualisiert:** [Datum]

## Symptome
[Was sich bei Ihnen zeigt]

## Übergangslösung
[Schritte, um das Problem zu umgehen, oder „Keine Übergangslösung verfügbar“]

## Zeitplan für die Behebung
[Voraussichtlicher Termin oder aktueller Stand]

## Aktualisierungen
- [Datum]: [Neuigkeit]
```

**Bewährtes Vorgehen**:
- Halte den Status aktuell. Nichts zerstört Vertrauen schneller als ein veralteter Artikel zu einem bekannten Problem.
- Aktualisiere den Artikel, sobald die Behebung ausgeliefert ist, und kennzeichne ihn als gelöst
- Lass ihn nach der Lösung noch 30 Tage online, weil manche weiterhin nach den alten Symptomen suchen

## Rhythmus für Prüfung und Pflege

Wissensdatenbanken veralten ohne Pflege. Halte dich an diesen Plan:

| Aufgabe | Häufigkeit | Wer |
|---------|------------|-----|
| **Prüfung neuer Artikel** | Vor der Veröffentlichung | Gegenlesen im Team, bei technischen Inhalten auch eine Fachperson |
| **Prüfung auf Richtigkeit** | Vierteljährlich | Das Supportteam prüft die meistgelesenen Artikel |
| **Suche nach veralteten Inhalten** | Monatlich | Artikel kennzeichnen, die seit mindestens 6 Monaten nicht aktualisiert wurden |
| **Aktualisierung bekannter Probleme** | Wöchentlich | Status aller offenen bekannten Probleme aktualisieren |
| **Auswertung der Nutzung** | Monatlich | Prüfen, welche Artikel als wenig hilfreich bewertet werden oder hohe Absprungraten haben |
| **Lückenanalyse** | Vierteljährlich | Häufige Ticketthemen ohne passenden Artikel ermitteln |

### Lebenszyklus eines Artikels

1. **Entwurf**: Geschrieben, muss noch geprüft werden
2. **Veröffentlicht**: Online und für die Kundschaft zugänglich
3. **Zu aktualisieren**: Zur Überarbeitung vorgemerkt (Produktänderung, Rückmeldung oder Alter)
4. **Archiviert**: Nicht mehr aktuell, aber zum Nachschlagen aufbewahrt
5. **Entfernt**: Aus der Wissensdatenbank genommen

### Aktualisieren oder neu anlegen

**Vorhandenen Artikel aktualisieren**, wenn:
- sich das Produkt geändert hat und die Schritte angepasst werden müssen
- der Artikel weitgehend stimmt, aber ein Detail fehlt
- Rückmeldungen zeigen, dass ein bestimmter Abschnitt die Kundschaft verwirrt
- eine bessere Übergangslösung oder Lösung gefunden wurde

**Neuen Artikel anlegen**, wenn:
- eine neue Funktion oder ein neuer Produktbereich dokumentiert werden muss
- ein gelöstes Ticket eine Lücke zeigt, weil es zu diesem Thema noch keinen Artikel gibt
- der vorhandene Artikel zu viele Themen abdeckt und aufgeteilt werden sollte
- eine andere Zielgruppe dieselben Informationen in anderer Form braucht

## Verlinkung und Kategorien

### Aufbau der Kategorien

Ordne die Artikel in eine Gliederung ein, die der Denkweise der Kundschaft entspricht:

```
Erste Schritte
├── Konto einrichten
├── Erstkonfiguration
└── Schnellstartanleitungen

Funktionen und Anleitungen
├── [Funktionsbereich 1]
├── [Funktionsbereich 2]
└── [Funktionsbereich 3]

Integrationen
├── [Integration 1]
├── [Integration 2]
└── API-Referenz

Fehlerbehebung
├── Häufige Fehler
├── Leistungsprobleme
└── Bekannte Probleme

Abrechnung und Konto
├── Tarife und Preise
├── Fragen zur Abrechnung
└── Kontoverwaltung
```

### Gute Verlinkung

- **Von der Fehlerbehebung zur Anleitung verlinken**: „Hinweise zur Einrichtung finden Sie unter [So konfigurieren Sie X]“
- **Von der Anleitung zur Fehlerbehebung verlinken**: „Falls Fehler auftreten, lesen Sie [Fehlerbehebung für X]“
- **Von der FAQ zu ausführlichen Artikeln verlinken**: „Eine vollständige Beschreibung finden Sie unter [Leitfaden zu X]“
- **Von bekannten Problemen zu Übergangslösungen verlinken**: Halte den Weg vom Problem zur Lösung kurz
- **Relative Links verwenden** innerhalb der Wissensdatenbank: Sie überstehen Umbauten besser als absolute Adressen
- **Zirkuläre Links vermeiden**: Verweist A auf B, sollte B nur dann auf A zurückverweisen, wenn beide Artikel wirklich als Einstieg taugen

## Bewährtes Vorgehen beim Schreiben

1. Schreibe für Menschen, die verärgert sind und eine Antwort suchen: klar, direkt und hilfreich
2. Jeder Artikel sollte sich mit den Wörtern finden lassen, die die Kundschaft eintippen würde
3. Teste deine Artikel: Führe die Schritte selbst aus oder lass sie von jemandem ausführen, der das Thema nicht kennt
4. Halte Artikel eng gefasst: ein Problem, eine Lösung. Teile einen Artikel, der zu lang wird
5. Pflege konsequent: Ein falscher Artikel ist schlimmer als keiner
6. Halte fest, was fehlt: Jedes Ticket, das ein Artikel hätte beantworten können, zeigt eine Lücke
7. Miss die Wirkung: Artikel, die niemand liest oder die keine Tickets einsparen, müssen verbessert oder entfernt werden

<!-- Source: https://github.com/anthropics/knowledge-work-plugins at commit f25a35d97b8f776bae5361a19172c4d23b7694d6, customer-support/skills/kb-article/SKILL.md.
     Licensed under the Apache License 2.0 (backend/app/skill_library/LICENSE of to-herd-cats-ai);
     translated into German and modified for to-herd-cats-ai (see backend/app/skill_library/NOTICE). -->
