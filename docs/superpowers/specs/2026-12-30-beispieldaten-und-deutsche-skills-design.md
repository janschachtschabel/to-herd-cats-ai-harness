# Beispieldaten ausbauen, Skill-Vorlagen auf Deutsch

Stand: 30.12.2026. Anlass (Jan): „die beispieldaten sind auch nicht so optimal - das sollte
man noch verbessern und ausbauen. ist es ein problem das skillvorlage nur auf englisch sind?“

## Ziel

- Wer die Demo lädt, sieht einen Betrieb bei der Arbeit: zwei Teams, die Seiten, Gespräche,
  Tickets, Sprints und Termine, die zusammengehören und auf einander verweisen.
- Jede Skill-Vorlage gibt es auf Deutsch und Englisch; die Sprache wird beim Übernehmen gewählt.

Nicht das Ziel: Massendaten, Läufe von Agenten, Verbindungen nach außen. Beispiele für
KI-Chat, selbstständige Agenten und KI-gepflegte Wikis kommen dazu, sobald diese in main sind.

## Wege

1. *Skills:* a) deutsche Datei je Vorlage neben der englischen; b) 40 weitere Vorlagen mit
   eigenem Namen; c) Übersetzung durch das KI-Modell beim Übernehmen. Gewählt: a). Bei b) stünde
   alles doppelt in der Liste, bei c) hinge der Text am Modell und wäre ungeprüft.
2. *Demo:* a) die vorhandenen Bausteine umschreiben; b) ein weiterer Teil `company`, der auf
   ihnen aufbaut. Gewählt: b). Tests, Rundgang und Anleitungen verweisen auf den Grundstock.

## Skills

- `skills/<name>/SKILL.de.md`, im Manifest `german: {sha256, translated_from}`:
  `translated_from` ist der Hash der englischen Datei, die übersetzt wurde; ändert sie sich,
  meldet die Prüfung die Übersetzung als veraltet. Apache-2.0: Quelle, Lizenz und
  Änderungshinweis stehen in jeder Datei und in `NOTICE`.
- API: `language` (`de`|`en`, ohne Angabe `en`) bei Vorschau, Übernehmen und Auffrischen. Ein
  übernommener Skill gilt als unverändert, wenn er einer der beiden Fassungen gleicht.
- Oberfläche: Vorauswahl ist die Sprache der Oberfläche. Keine Migration, keine Einstellung.

## Demo: Teil `company`

Er kommt nach allem anderen und braucht Seiten, Nachrichten, Tickets, Sprints und Kalender; in
beiden Sprachen, nur über die öffentliche API, ohne Netz nach außen.

- *Geschichte:* Das Team Nord führt bei der Hafenlogistik Möwe GmbH die Einsatzplanung ein
  (Projekt Kranich). Der Kundenservice nimmt auf, was die Kunden melden.
- *Personen:* David Demir (Kundenservice), Eva Engel (IT und Datenschutz), Farid Faris (neu).
- *Bereich „Kundenservice“* als Team: David moderiert, Eva schreibt, Anna liest; Ben, Clara und Farid sehen ihn nicht;
  Ben und Clara sehen ihn nicht. So lassen sich Rechte ausprobieren.
- *Seiten:* unter dem Handbuch sechs, darunter eine für KI gesperrte; ein Projekt mit Auftrag,
  Protokoll, Entscheidungen, Risiken und einem Entwurf; im Kundenservice vier. Mit Links,
  Tabellen, Checklisten, einer Formel, Tags und einer Budgettabelle als Anhang.
- *Gespräche, Tickets, Termine:* zusammenhängende Verläufe, Tickets in jedem Zustand mit
  Kommentaren und Verweis auf Seiten, Sprintplanung, Rückblick, Kundentermin, Urlaub.
- *Agenten* (nur mit Modell für alle): ausführlichere Anweisungen und Skills, die zur Aufgabe
  passen, in der Sprache der Demo. Weiterhin ohne Lauf.

Grenze: Inhalte entstehen beim Laden, ein Verlauf über Wochen lässt sich nicht zurückdatieren.
