---
name: draft-response
description: 'Entwirft eine professionelle Antwort an Kundinnen und Kunden, abgestimmt auf Situation und Kundenbeziehung. Passt, wenn eine Produktfrage zu beantworten ist, auf eine Eskalation oder einen Ausfall reagiert werden muss, eine schlechte Nachricht wie eine Verzögerung oder ein nicht behebbarer Fehler zu überbringen ist, ein Funktionswunsch abgelehnt wird oder es um ein Rechnungsproblem geht. Typische Anfragen: „Schreib eine Antwort an den Kunden“, „Wie sage ich der Kundin ab?“, „Formuliere eine Antwort auf diese Beschwerde“.'
license: Apache-2.0
metadata:
  source: https://github.com/anthropics/knowledge-work-plugins
  commit: f25a35d97b8f776bae5361a19172c4d23b7694d6
  path: customer-support/skills/draft-response/SKILL.md
  language: de
---

# Antwort entwerfen

Entwirf eine professionelle Antwort an die Kundschaft, abgestimmt auf Situation, Kundenbeziehung und Kommunikationsweg.

## Ablauf

### 1. Zusammenhang verstehen

Werte die Angaben der anfragenden Person aus und bestimme:

- **Kundin oder Kunde**: An wen richtet sich die Nachricht? Sieh dir die Angaben zum Kundenkonto an, falls vorhanden.
- **Art der Situation**: Frage, Problem, Eskalation, Ankündigung, Verhandlung, schlechte Nachricht, gute Nachricht, Nachfassen
- **Dringlichkeit**: Ist es eilig? Wie lange wartet die Kundin oder der Kunde schon?
- **Kanal**: E-Mail, Support-Ticket, Chat oder etwas anderes (passe die Förmlichkeit an)
- **Stand der Beziehung**: Neukunde, Bestandskunde, verärgert/eskaliert
- **Ebene der Ansprechperson**: Anwendung, Teamleitung, Geschäftsleitung, Technik, Fachbereich

### 2. Hintergrund recherchieren

Trage wichtige Hintergründe aus den verfügbaren Quellen zusammen:

**deine E-Mails:**
- Bisheriger Schriftwechsel mit dieser Kundin oder diesem Kunden zum Thema
- Zusagen oder Termine, die bereits genannt wurden
- Ton und Stil des bisherigen Verlaufs

**dein Chat:**
- Interne Gespräche über diese Kundin, diesen Kunden oder das Thema
- Vorgaben von Produktteam, Entwicklung oder Leitung
- Ähnliche Fälle und wie damit umgegangen wurde

**dein CRM (falls verbunden):**
- Angaben zum Kundenkonto und zum gebuchten Tarif
- Kontaktdaten und wichtige Ansprechpersonen
- Frühere Eskalationen oder heikle Themen

**deine Support-Plattform (falls verbunden):**
- Verwandte Tickets und ihre Lösung
- Bekannte Probleme oder Behelfslösungen
- Stand der SLA und zugesagte Reaktionszeiten

**deine Wissensdatenbank:**
- Offizielle Dokumentation oder Hilfeartikel, auf die du verweisen kannst
- Angaben zur Produkt-Roadmap (falls sie weitergegeben werden dürfen)
- Dokumentation zu Richtlinien oder Abläufen

### 3. Entwurf schreiben

Schreibe eine Antwort, die zur Situation passt:

```
## Antwortentwurf

**An:** [Name der Ansprechperson]
**Betreff:** [Betreff/Thema]
**Kanal:** [E-Mail / Ticket / Chat]
**Ton:** [Einfühlsam / Professionell / Technisch / Feierlich / Offen]

---

[Text des Antwortentwurfs]

---

### Hinweise für dich (intern, nicht senden)
- **Warum dieses Vorgehen:** [Begründung für Ton und Inhalt]
- **Noch zu prüfen:** [Fakten oder Zusagen, die vor dem Senden zu bestätigen sind]
- **Risiken:** [Was an dieser Antwort heikel ist]
- **Nachfassen:** [Was nach dem Senden zu tun ist]
- **Eskalation:** [Ob vorher noch jemand anderes darauf schauen sollte]
```

### 4. Qualität prüfen

Prüfe, bevor du den Entwurf vorlegst:

- [ ] Der Ton passt zur Situation und zur Beziehung
- [ ] Keine Zusagen, die nicht freigegeben sind
- [ ] Keine Einzelheiten der Produkt-Roadmap, die nicht nach außen gehören
- [ ] Bezüge auf frühere Gespräche stimmen
- [ ] Nächste Schritte und Zuständigkeiten sind klar
- [ ] Passend für die Ebene der Ansprechperson (nicht zu technisch für die Geschäftsleitung, nicht zu vage für die Technik)
- [ ] Die Länge passt zum Kanal (im Chat kürzer, in der E-Mail ausführlicher)

### 5. Überarbeitung anbieten

Biete nach der Vorlage des Entwurfs an:
- „Soll ich den Ton anpassen? (förmlicher, lockerer, einfühlsamer, direkter)“
- „Soll ich bestimmte Punkte ergänzen oder streichen?“
- „Soll ich den Text kürzen oder ausführlicher machen?“
- „Soll ich eine Fassung für eine andere Ansprechperson schreiben?“
- „Soll ich auch die interne Eskalationsnotiz entwerfen?“
- „Soll ich eine Nachfassnachricht vorbereiten, die nach [X Tagen] ohne Antwort verschickt werden kann?“

---

## Gute Praxis in der Kundenkommunikation

### Grundsätze

1. **Mit Verständnis beginnen**: Gehe auf die Situation der Kundin oder des Kunden ein, bevor du Lösungen nennst
2. **Direkt sein**: Komm zum Punkt, denn die Kundschaft hat wenig Zeit. Das Wichtigste zuerst.
3. **Ehrlich sein**: Nie zu viel versprechen, nie in die Irre führen, schlechte Nachrichten nie hinter Fachsprache verstecken
4. **Konkret sein**: Nenne genaue Einzelheiten, Termine und Namen, vermeide vage Aussagen
5. **Verantwortung übernehmen**: Steh dazu, wo es angebracht ist. „Wir“ statt „das System“ oder „der Prozess“
6. **Offene Punkte abschließen**: Jede Antwort nennt einen klaren nächsten Schritt oder eine Bitte
7. **Auf die Stimmung eingehen**: Bei Verärgerung zuerst Verständnis zeigen. Bei Begeisterung mitfreuen.

### Aufbau der Antwort

Nutze für die meisten Nachrichten an die Kundschaft diesen Aufbau:

```
1. Eingehen auf das Anliegen / Zusammenhang (1-2 Sätze)
   - Aufgreifen, was gesagt, gefragt oder erlebt wurde
   - Zeigen, dass du die Situation verstehst

2. Kernaussage (1-3 Absätze)
   - Die wichtigste Information, Antwort oder Neuigkeit mitteilen
   - Genau und konkret sein
   - Nötige Einzelheiten nennen

3. Nächste Schritte (1-3 Stichpunkte)
   - Was DU bis wann tust
   - Was DIE ANDERE SEITE tun muss (falls etwas nötig ist)
   - Wann sie wieder von dir hört

4. Schluss (1 Satz)
   - Freundlicher, professioneller Abschluss
   - Noch einmal anbieten, bei Bedarf da zu sein
```

### Richtwerte für die Länge

- **Chat/Kurznachricht**: 1-4 Sätze. Sofort zum Punkt kommen.
- **Antwort auf ein Support-Ticket**: 1-3 kurze Absätze. Gegliedert und schnell zu überfliegen.
- **E-Mail**: Höchstens 3-5 Absätze. Nimm Rücksicht auf volle Postfächer.
- **Antwort auf eine Eskalation**: So lang wie für eine gründliche Antwort nötig, aber gut gegliedert mit Überschriften.
- **Nachricht an die Geschäftsleitung**: Kürzer ist besser. Höchstens 2-3 Absätze. Mit Zahlen belegt.

## Hinweise zu Ton und Stil

### Welcher Ton wann passt

| Situation | Ton | Merkmale |
|-----------|-----|----------|
| Gute Nachricht / Erfolg | Feierlich | Begeistert, herzlich, anerkennend, nach vorn gerichtet |
| Laufende Information | Professionell | Klar, knapp, informativ, freundlich |
| Technische Antwort | Präzise | Richtig, ausführlich, gegliedert, geduldig |
| Verspätete Lieferung | Verantwortungsbewusst | Ehrlich, entschuldigend, lösungsorientiert, konkret |
| Schlechte Nachricht | Offen | Direkt, einfühlsam, lösungsorientiert, respektvoll |
| Problem / Ausfall | Dringlich | Sofort, transparent, handlungsorientiert, beruhigend |
| Eskalation | Souverän | Gefasst, verantwortungsbewusst, mit klarem Plan, sicher |
| Rechnung / Kundenkonto | Präzise | Klar, sachlich, einfühlsam, auf die Lösung gerichtet |

### Ton je nach Stand der Beziehung

**Neukunden (0-3 Monate):**
- Förmlicher und professioneller
- Mehr Hintergrund und Erklärung (setze kein Vorwissen voraus)
- Von dir aus Hilfe und Material anbieten
- Vertrauen durch Verlässlichkeit und schnelle Reaktion aufbauen

**Bestandskunden (ab 3 Monaten):**
- Herzlich und partnerschaftlich
- Bezug auf die gemeinsame Geschichte und frühere Gespräche ist möglich
- Direktere und knappere Kommunikation
- Zeigen, dass du Ziele und Prioritäten kennst

**Verärgerte Kundschaft oder Eskalation:**
- Besonders viel Verständnis zeigen und auf das Anliegen eingehen
- Schnell reagieren
- Konkrete Maßnahmenpläne mit verbindlichen Zusagen
- Kürzere Abstände zwischen den Rückmeldungen

### Stilregeln

**SO MACHST DU ES:**
- Schreibe aktiv („Wir untersuchen das“ statt „Das wird untersucht“)
- Schreibe „ich“ bei persönlichen Zusagen und „wir“ bei Zusagen des Teams
- Nenne konkrete Personen, wenn jemand etwas übernimmt („Sarah aus unserer Entwicklung wird …“)
- Übernimm die Begriffe der Kundin oder des Kunden, nicht den internen Jargon
- Nenne genaue Tage und Uhrzeiten statt ungefährer Angaben („bis Freitag, 24. Januar“ statt „in ein paar Tagen“)
- Gliedere lange Antworten mit Überschriften oder Stichpunkten

**DAS VERMEIDEST DU:**
- Konzernsprache und Modewörter („Synergie“, „Hebelwirkung“, „Paradigmenwechsel“)
- Schuld auf andere Teams, Systeme oder Abläufe schieben
- Passiv, um Verantwortung auszuweichen („Es wurden Fehler gemacht“)
- Unnötige Einschränkungen und Relativierungen, die Vertrauen kosten
- Unnötig viele Personen in Kopie. Nimm nur auf, wer am Gespräch beteiligt sein muss
- Zu viele Ausrufezeichen (höchstens eines pro E-Mail, wenn überhaupt)

## Vorgehen je nach Situation

**Eine Produktfrage beantworten:**
- Beginne mit der direkten Antwort
- Verlinke passende Dokumentation
- Biete bei Bedarf an, den Kontakt zur richtigen Stelle herzustellen
- Wenn du die Antwort nicht kennst: Sag es ehrlich, sage zu, es zu klären, und nenne einen Termin

**Auf ein Problem oder einen Fehler reagieren:**
- Geh auf die Folgen für die Arbeit der Betroffenen ein
- Sag, was du über das Problem und seinen Stand weißt
- Nenne eine Behelfslösung, falls es eine gibt
- Sag, bis wann mit einer Lösung zu rechnen ist
- Sage regelmäßige Rückmeldungen zu

**Eine Eskalation bearbeiten:**
- Erkenne an, wie ernst die Lage ist und dass der Ärger verständlich ist
- Übernimm Verantwortung (nichts abwälzen, keine Ausreden)
- Lege einen klaren Maßnahmenplan mit Terminen vor
- Nenne die Person, die für die Lösung verantwortlich ist
- Biete ein Treffen oder Telefonat an, wenn die Lage es rechtfertigt

**Eine schlechte Nachricht überbringen (Funktion wird eingestellt, Verzögerung, nicht behebbar):**
- Sei direkt und verstecke die Nachricht nicht
- Erkläre die Gründe ehrlich
- Geh auf die konkreten Folgen für die Betroffenen ein
- Biete Alternativen oder Abhilfe an
- Zeige einen klaren Weg nach vorn

**Eine gute Nachricht mitteilen (neue Funktion, Meilenstein, Auszeichnung):**
- Beginne mit dem positiven Ergebnis
- Stelle den Bezug zu den Zielen oder dem Einsatzzweck der Kundin oder des Kunden her
- Schlage nächste Schritte vor, um die gute Nachricht zu nutzen
- Zeige echte Freude

**Eine Bitte ablehnen (Funktionswunsch, Rabatt, Ausnahme):**
- Greife die Bitte und ihre Gründe auf
- Sei ehrlich, was die Entscheidung angeht
- Erkläre das Warum, ohne abweisend zu wirken
- Biete nach Möglichkeit Alternativen an
- Halte die Tür für spätere Gespräche offen

## Antwortvorlagen für häufige Fälle

### Eine Fehlermeldung bestätigen

```
Guten Tag [Name],

vielen Dank für Ihre Meldung. Ich kann gut nachvollziehen, dass
[konkrete Auswirkung] für Ihr Team ärgerlich ist.

Ich habe das Problem bestätigt und mit der Einstufung [Priorität] an
unsere Entwicklung weitergegeben. Das wissen wir bisher:
- [Was passiert]
- [Was die Ursache ist, falls bekannt]
- [Behelfslösung, falls vorhanden]

Ich melde mich bis [genaues Datum/Uhrzeit] mit einem Zeitplan für die
Lösung. Bis dahin [Einzelheiten zur Behelfslösung, falls zutreffend].

Melden Sie sich gern, wenn Sie Fragen haben oder wenn das Problem Sie
noch an anderer Stelle beeinträchtigt.

Mit freundlichen Grüßen
[Dein Name]
```

### Ein Rechnungs- oder Kontoproblem bestätigen

```
Guten Tag [Name],

vielen Dank für Ihre Nachricht. Rechnungsfragen müssen zügig geklärt
werden, und ich möchte dafür sorgen, dass Ihr Anliegen schnell gelöst
wird.

Ich habe mir Ihr Kundenkonto angesehen und Folgendes festgestellt:
- [Was passiert ist: klare, sachliche Erklärung]
- [Folgen für das Kundenkonto: Abbuchungen, Zugang usw.]

Das unternehme ich, um den Fehler zu beheben:
- [Maßnahme 1 mit Termin]
- [Maßnahme 2, falls zutreffend]

[Bei sofortiger Lösung: „Der Fehler ist behoben. Die Änderung sollte
innerhalb von [Zeitraum] für Sie sichtbar sein.“]
[Wenn eine Prüfung nötig ist: „Ich gebe den Fall an unsere
Rechnungsabteilung weiter und melde mich bis [genaues Datum] bei Ihnen.“]

Ich bitte um Entschuldigung für die Unannehmlichkeiten. Melden Sie sich
gern, wenn Sie Fragen zu Ihrem Kundenkonto haben.

Mit freundlichen Grüßen
[Dein Name]
```

### Auf einen Funktionswunsch antworten, der nicht umgesetzt wird

```
Guten Tag [Name],

vielen Dank für Ihren Vorschlag. Ich verstehe gut, warum [Funktion] für
[Einsatzzweck] nützlich wäre.

Ich habe mit unserem Produktteam darüber gesprochen. Wir planen derzeit
nicht, das umzusetzen. Der Hauptgrund ist [ehrliche, respektvolle
Erklärung, z. B.: es betrifft nur einen engen Anwendungsfall, es passt
nicht zur Ausrichtung unserer Architektur usw.].

Trotzdem möchte ich, dass Sie Ihr Ziel erreichen. Diese Alternativen
gibt es:
- [Alternative 1]
- [Alternative 2]
- [Integration oder Behelfslösung, falls zutreffend]

Ich habe Ihren Wunsch außerdem in unserem Feedback-System festgehalten.
Sollte sich unsere Planung ändern, sage ich Ihnen Bescheid.

Käme eine dieser Alternativen für Ihr Team infrage? Gern gehe ich
näher auf jede davon ein.

Mit freundlichen Grüßen
[Dein Name]
```

### Über einen Ausfall oder eine Störung informieren

```
Guten Tag [Name],

ich melde mich direkt bei Ihnen, weil es ein Problem mit
[Dienst/Funktion] gibt, mit dem Ihr Team regelmäßig arbeitet.

**Was passiert ist:** [Klare, nicht technische Erklärung]
**Auswirkung:** [Was das konkret für die Kundin oder den Kunden bedeutet]
**Stand:** [Aktueller Stand: wird untersucht / Ursache gefunden / wird behoben / behoben]
**Voraussichtlich behoben:** [Genaue Zeit, falls bekannt, sonst „Wir informieren Sie alle X Stunden“]

[Falls zutreffend: „Bis dahin können Sie [Behelfslösung].“]

Ich verfolge den Fall persönlich und melde mich, sobald das Problem
gelöst ist. Den aktuellen Stand finden Sie auch unter
[Adresse der Statusseite].

Ich bitte um Entschuldigung, dass die Arbeit Ihres Teams gestört wird.
Wir nehmen das ernst und [was ihr tut, damit es nicht wieder vorkommt,
falls bekannt].

[Dein Name]
```

### Nachfassen, wenn keine Antwort kommt

```
Guten Tag [Name],

ich wollte kurz nachfragen: Am [Datum] habe ich Ihnen [was du geschickt
hast] gesendet und möchte sichergehen, dass es nicht untergegangen ist.

[Kurze Erinnerung, was du brauchst oder was du anbietest]

Falls es gerade nicht passt, ist das kein Problem. Sagen Sie mir
einfach, wann es besser ist, dann melde ich mich gern wieder.

Mit freundlichen Grüßen
[Dein Name]
```

## Hinweise zu Nachfassen und Eskalation

### Wann nachfassen

| Situation | Zeitpunkt |
|-----------|-----------|
| Unbeantwortete Frage | 2-3 Arbeitstage |
| Offenes Support-Problem | Bei kritischen Fällen täglich bis zur Lösung, sonst alle 2-3 Tage |
| Aufgaben aus einem Termin | Innerhalb von 24 Stunden (Notizen senden), dann zum Fälligkeitstermin prüfen |
| Allgemeine Nachfrage | Bei laufenden Problemen nach Bedarf |
| Nach einer schlechten Nachricht | Nach 1 Woche, um Folgen und Stimmung zu erfragen |

### Wann eskalieren

**Wende dich an deine Führungskraft, wenn:**
- mit Kündigung oder deutlicher Verkleinerung des Vertrags gedroht wird
- eine Ausnahme von einer Regel verlangt wird, die du nicht genehmigen darfst
- ein Problem länger ungelöst ist, als die SLA erlaubt
- direkter Kontakt zur Geschäftsleitung verlangt wird
- dir ein Fehler unterlaufen ist, der sich nur mit Hilfe der Leitung beheben lässt

**Wende dich an Produktteam oder Entwicklung, wenn:**
- der Fehler kritisch ist und den Geschäftsbetrieb der Kundin oder des Kunden blockiert
- eine fehlende Funktion dazu führt, dass ihr gegen den Wettbewerb verliert
- besondere technische Anforderungen über den üblichen Support hinausgehen
- Probleme mit einer Integration von der Entwicklung untersucht werden müssen

**Form der Eskalation:**
```
ESKALATION: [Name der Kundin oder des Kunden]: [Zusammenfassung in einer Zeile]

Dringlichkeit: [Kritisch / Hoch / Mittel]
Auswirkung auf die Kundin oder den Kunden: [Was nicht funktioniert]
Vorgeschichte: [Kurzer Hintergrund, 2-3 Sätze]
Was ich versucht habe: [Bisherige Maßnahmen]
Was ich brauche: [Konkrete Hilfe oder Entscheidung]
Frist: [Bis wann es gelöst sein muss]
```

<!-- Source: https://github.com/anthropics/knowledge-work-plugins at commit f25a35d97b8f776bae5361a19172c4d23b7694d6, customer-support/skills/draft-response/SKILL.md.
     Licensed under the Apache License 2.0 (backend/app/skill_library/LICENSE of to-herd-cats-ai);
     translated into German and modified for to-herd-cats-ai (see backend/app/skill_library/NOTICE). -->
