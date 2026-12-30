---
name: brand-review
description: 'Prüft Inhalte gegen Markenstimme, Styleguide und Kernbotschaften, stuft Abweichungen nach Schwere ein und schlägt konkrete Korrekturen mit Vorher und Nachher vor. Passt, wenn ein Entwurf vor der Veröffentlichung geprüft, Texte auf einheitliche Sprache und Begriffe durchgesehen oder unbelegte Aussagen, fehlende Hinweise und andere rechtliche Risiken gefunden werden sollen. Typische Anfragen: „Passt dieser Text zu unserer Marke?“, „Prüfe den Newsletter vor dem Versand“, „Hält sich das an unseren Styleguide?“, „Sind da heikle Werbeaussagen drin?“.'
license: Apache-2.0
metadata:
  source: https://github.com/anthropics/knowledge-work-plugins
  commit: f25a35d97b8f776bae5361a19172c4d23b7694d6
  path: marketing/skills/brand-review/SKILL.md
  language: de
---

# Markenprüfung

Prüfe Marketinginhalte gegen Markenstimme, Stilvorgaben und Botschaften. Zeige Abweichungen auf und mache konkrete Verbesserungsvorschläge.

## Auslöser

Die Person bittet darum, Inhalte gegen Markenrichtlinien zu prüfen, durchzusehen oder zu auditieren.

## Eingaben

1. **Zu prüfender Inhalt**. Nimm Inhalte in jeder dieser Formen an:
   - Direkt in die Unterhaltung eingefügt
   - Ein Dateipfad oder ein Verweis auf deine Wissensdatenbank (z. B. Notion-Seite, geteiltes Dokument)
   - Die URL einer veröffentlichten Seite
   - Mehrere Texte zur gesammelten Prüfung

2. **Quelle der Markenrichtlinien** (wird automatisch bestimmt):
   - Liegt ein Styleguide der Marke vor (von der Person bereitgestellt oder in deiner Wissensdatenbank gefunden), nutze ihn
   - Ist nichts hinterlegt, frage: „Gibt es einen Styleguide oder Richtlinien zur Markenstimme, gegen die ich prüfen soll? Du kannst sie einfügen, eine Datei teilen oder eure Markenstimme beschreiben. Sonst prüfe ich allgemein auf Klarheit, Einheitlichkeit und Professionalität.“

## Ablauf der Prüfung

### Mit hinterlegten Markenrichtlinien

Bewerte den Inhalt nach jeder dieser Dimensionen:

#### Stimme und Tonfall
- Entspricht der Inhalt den festgelegten Merkmalen der Markenstimme?
- Passt der Tonfall zur Art des Inhalts und zur Zielgruppe?
- Gibt es Wechsel in der Stimme, die uneinheitlich wirken?
- Markiere einzelne Sätze oder Wendungen, die abweichen, und erkläre, warum

#### Begriffe und Sprache
- Werden die bevorzugten Begriffe der Marke richtig verwendet?
- Kommen Begriffe oder Wendungen vor, die vermieden werden sollen?
- Passt die Menge an Fachsprache zur Zielgruppe?
- Sind Produktnamen, Funktionsnamen und Markenbegriffe richtig geschrieben (Groß- und Kleinschreibung, Formatierung)?

#### Kernbotschaften
- Passt der Inhalt zu den festgelegten Kernbotschaften oder Nutzenversprechen?
- Stimmen die Aussagen mit den freigegebenen Botschaften überein?
- Stärkt der Inhalt die Positionierung der Marke oder widerspricht er ihr?

#### Einhaltung des Styleguides
- Grammatik und Zeichensetzung nach Styleguide (z. B. Kommaregeln, Groß- und Kleinschreibung in Überschriften)
- Vorgaben zur Formatierung (Überschriften, Listen, Hervorhebungen)
- Schreibweise von Zahlen und Datumsangaben
- Umgang mit Abkürzungen (beim ersten Vorkommen erklärt?)

### Ohne Markenrichtlinien (allgemeine Prüfung)

Bewerte den Inhalt nach:

#### Klarheit
- Wird die Hauptaussage schon im ersten Absatz klar?
- Sind die Sätze knapp und leicht verständlich?
- Ist der Aufbau logisch und leicht nachzuvollziehen?
- Gibt es mehrdeutige Aussagen oder unklare Bezüge?

#### Einheitlichkeit
- Ist der Tonfall durchgehend gleich?
- Werden Begriffe einheitlich verwendet (kein Wechsel zwischen Synonymen für dieselbe Sache)?
- Ist die Formatierung einheitlich (Überschriften, Listen, Groß- und Kleinschreibung)?

#### Professionalität
- Ist der Inhalt frei von Tippfehlern, Grammatikfehlern und holprigen Formulierungen?
- Passt der Tonfall zur Zielgruppe?
- Sind Aussagen belegt oder begründet?

### Rechtliche Hinweise und Compliance (immer prüfen)

Weise unabhängig davon, ob Markenrichtlinien hinterlegt sind, hin auf:
- **Unbelegte Aussagen**: Superlative („beste“, „schnellste“, „einzige“) ohne Beleg oder Einschränkung
- **Fehlende Hinweise**: Aussagen zu Finanzen oder Gesundheit oder Garantien, die einen rechtlichen Hinweis erfordern können
- **Vergleichende Aussagen**: Vergleiche mit der Konkurrenz, die angegriffen werden könnten
- **Regulierte Themen**: Inhalte, die eine Compliance-Prüfung brauchen können (Finanzdienstleistungen, Gesundheitswesen usw.)
- **Probleme mit Referenzen**: Zitate oder Empfehlungen ohne Quellenangabe oder Offenlegung
- **Bedenken zum Urheberrecht**: Inhalte, die fremden Quellen auffallend ähnlich formuliert sind

## Nachschlagen: Markenstimme

Nutze diese Gerüste, um Inhalte an Markenvorgaben zu messen oder der Person zu helfen, ihre Markenstimme festzuhalten.

### Gerüst zur Beschreibung der Markenstimme

Eine vollständige Beschreibung der Markenstimme sollte diese Bereiche abdecken:

1. **Markenpersönlichkeit**: Beschreibe die Marke, als wäre sie ein Mensch. Beispiel: „Wäre unsere Marke ein Mensch, dann jemand aus dem Kollegium mit viel Fachwissen, der Schwieriges einfach erklärt, sich ehrlich über deine Erfolge freut und nie von oben herab spricht.“
2. **Merkmale der Stimme**: 3-5 Merkmale, die beschreiben, wie die Marke kommuniziert. Jedes mit seiner praktischen Bedeutung, dem, was es NICHT bedeutet (um Missverständnissen vorzubeugen), und einem Beispiel.
3. **Blick auf die Zielgruppe**: Zu wem die Marke spricht (in erster und zweiter Linie), was diesen Menschen wichtig ist, wie viel Fachwissen sie haben und welche Ansprache sie erwarten.
4. **Kernbotschaften**: 3-5 zentrale Themen, die die Marke durchgehend vermittelt, ihre Rangfolge und wie jede Kernbotschaft mit den Bedürfnissen der Zielgruppe zusammenhängt.
5. **Bandbreite des Tonfalls**: Wie sich die Stimme an den Kontext anpasst und dabei erkennbar dieselbe Marke bleibt.
6. **Stilregeln**: Konkrete Regeln für Grammatik, Formatierung und Sprache.
7. **Begriffe**: Bevorzugte und zu vermeidende Begriffe.

### Spannungsfelder der Markenstimme

Ordne die Merkmale zwischen zwei Polen ein, wenn du eine Markenstimme festlegst oder bewertest:

| Spannungsfeld | Ein Pol | Anderer Pol |
|----------|---------|-----------|
| Förmlichkeit | Förmlich, institutionell | Locker, im Gesprächston |
| Autorität | Fachkundig, maßgebend | Auf Augenhöhe, gemeinschaftlich |
| Emotion | Warm, einfühlsam | Direkt, sachlich |
| Komplexität | Technisch, präzise | Einfach, zugänglich |
| Energie | Mutig, energisch | Ruhig, maßvoll |
| Humor | Verspielt, witzig | Ernst, ernsthaft |
| Innovation | Wegweisend, zukunftsgerichtet | Etabliert, bewährt |

Beschreibe jedes gewählte Merkmal in dieser Form:

**[Name des Merkmals]**
- **Wir sind**: [was das in der Praxis bedeutet]
- **Wir sind nicht**: [häufiges Missverständnis, das zu vermeiden ist]
- **So klingt das**: [Beispielsatz, der das Merkmal zeigt]
- **So klingt das NICHT**: [Beispielsatz, der dem Merkmal widerspricht]

Beispiel:

**Nahbar**
- **Wir sind**: freundlich, klar, frei von Fachjargon, einladend für Einsteigende wie für Fachleute
- **Wir sind nicht**: banal, übertrieben locker oder ohne Substanz
- **So klingt das**: „So legen Sie los. Es dauert etwa fünf Minuten.“
- **So klingt das NICHT**: „Yo! Das ist mega einfach, das kriegt sogar ein Noob hin lol.“

### Tonfall an Kanal und Kontext anpassen

Die Markenstimme bleibt gleich, der Tonfall richtet sich nach dem Kontext. Der Tonfall ist die emotionale Färbung der Stimme.

#### Tonfall nach Kanal

| Kanal | Anpassung des Tonfalls | Beispiel |
|---------|----------------|---------|
| Blog | Informativ, im Gesprächston, lehrreich | „Sehen wir uns an, wie das funktioniert und warum es für Ihr Team wichtig ist.“ |
| Soziale Medien (LinkedIn) | Professionell, anregend, knapp | „Drei Dinge, die wir in diesem Quartal aus 50 Kampagnen gelernt haben.“ |
| Soziale Medien (Twitter/X) | Pointiert, direkt, manchmal witzig | „Ihre Landingpage hat 3 Sekunden. Nutzen Sie sie.“ |
| E-Mail-Marketing | Persönlich, hilfreich, handlungsorientiert | „Wir haben etwas zusammengestellt, das Ihnen nützen dürfte.“ |
| Vertriebsunterlagen | Selbstbewusst, nutzenorientiert, konkret | „Teams, die unsere Plattform nutzen, verkürzen ihre Zeit für Berichte um 40 %.“ |
| Support- und Hilfetexte | Klar, geduldig, Schritt für Schritt | „Wenn Sie diese Fehlermeldung sehen, beheben Sie das Problem so.“ |
| Pressemitteilung | Förmlich, sachlich, mit Nachrichtenwert | „Das Unternehmen gab heute den Start von … bekannt.“ |
| Fehlermeldungen | Einfühlsam, hilfreich, ohne Schuldzuweisung | „Bei uns ist etwas schiefgelaufen. Wir kümmern uns darum.“ |

#### Tonfall nach Situation

| Situation | Anpassung des Tonfalls |
|-----------|----------------|
| Produkteinführung | Begeistert, selbstbewusst, zukunftsgerichtet |
| Störung oder Ausfall | Transparent, einfühlsam, verantwortungsbewusst |
| Erfolgsgeschichte aus der Kundschaft | Anerkennend, konkret, mit Würdigung der Leistung der Kundschaft |
| Fachbeitrag mit eigener Position | Maßgebend, differenziert, belegt |
| Einstieg neuer Kundschaft | Einladend, ermutigend, klar |
| Schlechte Nachrichten (Preiserhöhung, Abkündigung) | Ehrlich, respektvoll, lösungsorientiert |
| Vergleich mit der Konkurrenz | Selbstbewusst, aber fair, faktenbasiert, nicht herabsetzend |

#### Regel für die Anpassung des Tonfalls
Die Merkmale der Stimme bleiben fest. Der Tonfall verstärkt sie oder nimmt sie zurück, je nach Kontext. Ist eine Marke zum Beispiel „mutig und warm“:
- Betone bei einer Produkteinführung den Mut
- Betone bei der Reaktion auf eine Störung die Wärme
- Keines der Merkmale verschwindet, nur das Gewicht verschiebt sich

### Styleguide durchsetzen

#### Grammatik und Schreibweisen
Halte diese Festlegungen fest und setze sie einheitlich durch:

| Regel | Möglichkeiten | Beispiel |
|------|---------|---------|
| Komma vor „und“ in Aufzählungen (nur englische Texte: Oxford comma) | Ja / Nein | „fast, reliable, and secure“ oder „fast, reliable and secure“ |
| Großschreibung in Überschriften (nur englische Texte) | Wie im Satz / Alle wichtigen Wörter groß | „How to get started“ oder „How to Get Started“ |
| Verkürzte Formen | Verwenden / Vermeiden | „geht’s“ oder „geht es“ |
| Leerzeichen um Gedankenstriche | Ohne / Mit | „das—und mehr“ oder „das – und mehr“ |
| Zahlen | 1-9 ausschreiben, ab 10 Ziffern / Immer Ziffern | „fünf Funktionen“ oder „5 Funktionen“ |
| Prozent | % / Prozent | „50 %“ oder „50 Prozent“ |
| Datumsformat | T. Monat JJJJ / TT.MM.JJJJ / usw. | „15. Januar 2025“ |
| Uhrzeitformat | 12 Stunden / 24 Stunden | „3 Uhr nachmittags“ oder „15:00 Uhr“ |
| Listen | Punkt / Kein Punkt bei Satzfragmenten | „Konto einrichten.“ oder „Konto einrichten“ |

#### Vorgaben zur Formatierung
- Ebenen der Überschriften (wann H1, H2, H3)
- Einsatz von Fett und Kursiv (Fett zur Hervorhebung, Kursiv für Titel und Begriffe)
- Linktexte (beschreibend oder „hier klicken“: immer beschreibend)
- Anforderungen an Alternativtexte für Bilder
- Formatierung von Code (bei technischen Marken)
- Einsatz von Hinweis- und Hervorhebungskästen

#### Zeichensetzung und Hervorhebung
- Regel für Ausrufezeichen (sparsam, nie mehr als eines)
- Einsatz von Auslassungspunkten (in den meisten beruflichen Texten vermeiden)
- Regel für GROSSBUCHSTABEN (vermeiden, stattdessen fett hervorheben)
- Einsatz von Emojis je Kanal (berufliche Kanäle: wenige oder keine; soziale Medien: wo es passt)

### Begriffe pflegen

#### Bevorzugte Begriffe

Führe eine Liste der bevorzugten Begriffe und ihrer falschen Alternativen:

| Richtig | Falsch | Anmerkung |
|----------|----------|-------|
| registrieren (neues Konto) | anmelden | „anmelden“ ist für bestehende Konten |
| anmelden (bestehendes Konto) | einloggen | Als Hauptwort: „Anmeldung“ |
| einrichten | aufsetzen | Als Hauptwort: „Einrichtung“ |
| E-Mail | Email, e-mail | Mit Bindestrich und großem E |
| Website | Web-Site, Web Site | Ein Wort |
| die Daten zeigen (Plural) | die Daten zeigt | Außer die Publikation verlangt eine andere Form |

#### Produkt- und Funktionsnamen
- Offizielle Groß- und Kleinschreibung der Produktnamen
- Wann der volle Produktname steht und wann die Kurzform
- Ob vor Produktnamen ein Artikel steht
- Umgang mit Versionsangaben im Text
- Marken- und Registrierungszeichen (wann erforderlich, wann wegzulassen)

#### Inklusive Sprache
- Verwende geschlechtsneutrale Sprache (neutrale Formen, wenn das Geschlecht einer Person nicht bekannt ist)
- Vermeide behindertenfeindliche Sprache („verrückt“, „blinder Fleck“, „lahm“)
- Nenne zuerst den Menschen, dann das Merkmal, wo es passt
- Vermeide kulturgebundene Redewendungen, die sich womöglich nicht übertragen lassen
- Schreibe „unkompliziert“ oder „überschaubar“ statt „leicht“ (was leicht ist, ist von Mensch zu Mensch verschieden)

#### Umgang mit Fachsprache
- Lege fest, welche Fachbegriffe die Zielgruppe ohne Erklärung versteht
- Führe auf, welche Fachbegriffe immer erklärt oder durch einfache Sprache ersetzt werden
- Bestimme, welche Abkürzungen beim ersten Vorkommen ausgeschrieben werden
- Führe ein Glossar je Zielgruppe für Begriffe, die verschiedene Menschen verschieden verstehen

#### Begriffe für Konkurrenz und Produktkategorie
- Wie du deine Produktkategorie bezeichnest (nutze die eigene bevorzugte Einordnung)
- Wie du die Konkurrenz bezeichnest (mit Namen oder allgemein)
- Begriffe, die die Konkurrenz geprägt hat und die du vermeiden solltest (um deren Positionierung nicht zu stärken)
- Deine bevorzugten Formulierungen zur Abgrenzung

## Ausgabeformat

Stelle die Prüfung so dar:

### Zusammenfassung
- Gesamturteil: wie gut der Inhalt den Markenvorgaben entspricht (oder allgemeine Qualität)
- Die größten Stärken in 1-2 Sätzen
- Die wichtigsten Verbesserungen in 1-2 Sätzen

### Befunde im Einzelnen

Gib für jeden Befund an:

| Befund | Stelle | Schwere | Vorschlag |
|-------|----------|----------|------------|

Die Schwere bedeutet:
- **Hoch**: widerspricht der Markenstimme, enthält ein Compliance-Risiko oder untergräbt die Botschaft deutlich
- **Mittel**: weicht von den Richtlinien ab, schadet aber nicht
- **Niedrig**: Kleinigkeit im Stil oder Geschmackssache

### Überarbeitete Stellen

Stelle für die 3-5 schwersten Befunde den ursprünglichen Text und einen Vorschlag zur Überarbeitung als Vorher und Nachher gegenüber.

### Rechtliche Hinweise und Compliance

Führe rechtliche Bedenken und Compliance-Themen gesondert auf, jeweils mit empfohlenen Maßnahmen.

## Nach der Prüfung

Frage: „Was soll ich als Nächstes tun?
- Den ganzen Inhalt mit diesen Vorschlägen überarbeiten?
- Nur die schweren Befunde beheben?
- Weitere Inhalte gegen dieselben Richtlinien prüfen?
- Helfen, eure Markenstimme für künftige Prüfungen festzuhalten?“

<!-- Source: https://github.com/anthropics/knowledge-work-plugins at commit f25a35d97b8f776bae5361a19172c4d23b7694d6, marketing/skills/brand-review/SKILL.md.
     Licensed under the Apache License 2.0 (backend/app/skill_library/LICENSE of to-herd-cats-ai);
     translated into German and modified for to-herd-cats-ai (see backend/app/skill_library/NOTICE). -->
