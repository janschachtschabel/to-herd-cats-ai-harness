# Bedienoberfläche auf eigenen Bauteilen, zweite Durchsicht (26.12.2026)

Jan wies auf die Tailwind-Brücke von Astryx hin und entschied danach: „wenn es probleme
macht dann bleibt auf unserem system und verbessere usability und ux und ui mit unslop
skill und ähnlichen verfahren wie astryx aber ohne es zu nutzen“. Diese Notiz hält den
Versuch fest, was geprüft und geändert wurde und was mit Absicht blieb. Sie setzt die
Prüfung [mit den Regeln von Astryx](2026-12-26-oberflaeche-mit-astryx.md) fort.

## Astryx erprobt und wieder ausgebaut

Eingebaut wurden `@astryxdesign/core` 0.7.36 mit Theme, Tailwind-Brücke und nur einem
Bauteil, dem Knopf.

| Frage | Ergebnis |
| --- | --- |
| Farben und Ecken | Die Brücke belegt Namen, die unsere Oberfläche schon anders benutzt: `text-primary` wird zur Textfarbe von Astryx, `bg-secondary` zu dunklem Grau, `rounded-lg` zum Radius von Behältern. Die Anleitung von Astryx rät für solche Apps selbst davon ab, sie zu laden. |
| Erstes Laden (gzip) | CSS 17.802 → 75.035 Byte, JavaScript 449.519 → 533.231 Byte, zusammen rund 30 % mehr. |
| Tests | Mit nur dem Knopf fielen in einem vorzeitig beendeten Lauf mindestens 52 Tests in 31 Dateien. |
| Umfang eines Umstiegs | Rund 317 Dateien benutzen unseren Knopf, 91 das Eingabefeld, 87 den Dialog; die Bauteile von Astryx haben andere Schnittstellen. |
| Reife | Noch Beta. |

Entscheidung nach Jans Vorgabe: eigenes System. Keine Abhängigkeit ist geblieben.

**Material Design 3** nannte Jan als frühere Alternative. Die offizielle Umsetzung fürs Web
(`@material/web`) wird nur noch gewartet und besteht aus Web Components statt aus
React-Bauteilen. Ein zweiter Versuch mit einer Bibliothek lohnt darum nicht. Als Regel
deckt sich mit unslop und mit dieser Durchsicht: je Ansicht eine betonte Hauptaktion.

## Verfahren

Nach dem Skill unslop von Damir Sokolovsky (<https://github.com/heydamir/unslop>,
CC BY 4.0; Verfahren angewandt, kein Text und kein Code übernommen): Bilder aller 55
Ansichten des Rundgangs ansehen, dazu Verwaltung, Handy (390 px), breiter Bildschirm und
dunkles Design; dann Abstände, Farbe, Zeichen, Worte, Aufbau und Einzelheiten der Reihe
nach. Urteil: kein Umbau, Feinschliff.

## Befunde

| Nr. | Befund | Behoben durch |
| --- | --- | --- |
| T1 | Kopf eines Bereichs: bis zu fünf Knöpfe und Marken in zwei Zeilen vor dem Inhalt. | Marken an der Überschrift, ein Knopf, der Rest im Menü „Aktionen für diesen Bereich“ (auch der Papierkorb). |
| T2 | Ticket: Die Diskussion stand unter allen Feldern, breite Fläche blieb leer. | Diskussion links unter dem Ticket, Felder rechts daneben; am Handy zuerst die Felder. |
| T3 | Ticketfelder: jede Zeile mit Textknopf. | Zeichen an der Beschriftung; „Übernehmen“ bleibt in Worten. |
| T4 | „Normal“ stand als Marke an fast jedem Ticket und sagte nichts. | Nur Abweichungen von „Normal“ tragen eine Marke. |
| T5 | Ticketliste eines Bereichs nannte den Bereich in jeder Zeile. | Nur noch bei mehreren Bereichen. |
| T6 | Aktivität: gefüllte Knöpfe in jeder Zeile, „Ungelesen“ schwer zu erkennen. | Punkt und kräftigere Schrift, leise Aktionen. |
| T7 | Der Hinweis zur Tastatur stand dauernd unter jedem Schreibfeld. | Nur, während man schreibt. |
| T8 | Mehrere gefüllte Knöpfe je Ansicht: Profil, Verwaltung, erste Schritte. | Eine betonte Aktion; bei den ersten Schritten der nächste offene. |
| T9 | Anhänge: Name, Größe und Zustand drängten sich in einer Zeile. | Name zuerst, Angaben darunter. |
| T10 | Einrichtung: Überschrift mit Rahmen, sobald sie den Fokus bekam. | Fokus bleibt für Vorleseprogramme, ohne Rahmen. |

## Mit Absicht geblieben

Violett für Agenten, die acht Kalendertöne, die Karten der Verwaltungsübersicht,
Sprintmarken und „Niemand“ bei der Zuweisung: Sie tragen Bedeutung.

## Nachgesehen: die vier übrigen Ansichten

Beim ersten Durchgang fehlten vier Ansichten als Bild. Sie sind am selben Tag nachgeholt,
breit und, beim Agentenlauf und beim KI-Chat, auch mit 390 px.

- Laufender KI-Chat: ruhig, nichts geändert.
- Agentenlauf: „Abgeschlossen“ stand dreimal da, dazu „0 Wiederaufnahmen“ und „Keine: eine
  Person hat gefragt“. Stopgrund, Versuche, Zwischenspeicher und Übergaben stehen jetzt nur
  da, wenn sie abweichen. Ein Pfad statt eines Knopfs führt zurück, Argumente und Ergebnis
  haben erst geöffnet einen Rahmen, am Handy stehen die Angaben zu zweit nebeneinander.
- Obsidian-Dialog: Die Kopierknöpfe saßen höher als ihr Feld, ebenso bei Zugangstoken und
  Kalender-Feeds. Sie stehen nun auf einer Linie.
- KI-Reiter: Eine betonte Aktion, klare Zeilen. „Skills“ steht dort als Reiter, Überschrift
  und Unterreiter; das bleibt, weil „Vorschläge“ daneben einen Gegenpart braucht.
