# Bedienbarkeit der ganzen App (25.12.2026)

Jan: „generell sollte man die ganze app nochmal auf gute nutzbarkeit prüfen“. Durchgesehen
mit den Augen einer Person, die die App zum ersten Mal benutzt: der Rundgang `e2e/walk`
mit den Demo-Daten (Verwalterin, Mitglied, Leserin; 85 Bilder, auch englisch, dunkel und
390 px breit), dazu die Seiten im Code. Die Seitenleiste ist ein eigenes Paket (Entwurf
`docs/superpowers/specs/2026-12-25-seitenleiste-und-bedienbarkeit-design.md`, PR 29).

| Nr. | Befund | Behoben durch |
| --- | --- | --- |
| B1 | Ein Bereich hat zehn Reiter nebeneinander, auf dem Telefon abgeschnitten. | Sechs Reiter; „Tickets“ und „KI“ öffnen eine zweite Reihe. Die Reiter brechen um, statt abgeschnitten zu werden. |
| B2 | Der Reiter „Aufgaben“ meint automatische Aufgaben, nicht Tickets. | Er heißt „Automatische Aufgaben“ wie in der Seitenleiste. |
| B3 | „Mitglieder“ öffnet auch die Einstellungen; daneben steht der Seitenbaum des Wikis. | „Mitglieder und Einstellungen“, ohne Seitenbaum. |
| B4 | Lange Wörter brechen auf Karten mitten im Wort um. | Silbentrennung. |
| B5 | Im Kalender steht ein Sprint in jeder Tageszelle. | Nur am ersten Tag jeder Woche und am Anfang. |
| B6 | Kurze Termine zeigen eine abgeschnittene zweite Zeile. | Titel und Uhrzeit in einer Zeile. |
| B7 | Ein Termin bietet dieselbe Kalenderdatei zweimal an. | Nur noch einmal. |
| B8 | „Als Markdown verfügbar“ an Anhängen sagt Laien nichts. | „Text ist lesbar und durchsuchbar“. |
| B9 | „Aktivität“ hat einen einzigen Reiter ohne zweiten. | Der Reiter ist weg. |
| B10 | Das Protokoll zeigt rohe Wörter (`demo_load`, `skill_ids`) und lange Kennungen. | Alle Arten und Felder in Worten; Kennungen nur im Hinweistext. |
| B11 | Die KI-Verwaltung hat neun gleichrangige Reiter mit Fachwörtern. | Drei Gruppen: Modelle, Verbrauch und Limits, Externe Werkzeuge (MCP). |
| B12 | Texte für Verwaltende nennen Umgebungsvariablen, „Worker“ und „Offsite“. | In Alltagsworten; der technische Name steht auf der Seite „System“ und in der Dokumentation. Wo jemand ihn eintippen muss, bleibt er. |
| B13 | Das Profil zeigt Abschnitte für ausgeschaltete Dienste und Datumsangaben wie 2026-12-25. | Ausgeschaltetes sieht nur, wer es einschalten kann; Datum wie überall. |
| B14 | An Agenten stehen „Bearbeiten“ und „Einrichten“ nebeneinander. | Ein Knopf, der alles zeigt. |
| B15 | Knöpfe im Seitenkopf rutschen unter den Titel, obwohl daneben Platz ist. | Sie bleiben rechts, solange sie passen. |
| B16 | „Seite nicht gefunden“ steht ohne Seitenleiste da. | Mit der Seitenleiste, wenn man angemeldet ist. |
| B17 | Auf dem Telefon kommen vor den Terminen erst alle Kalenderschalter. | Dort eingeklappt. |
| B18 | „Abmelden“ in der Personenliste liest sich, als meldete man sich selbst ab. | „Überall abmelden“. |
| B19 | Der Fokusrahmen im Suchfeld ragt über den Dialog. | Nur ein ruhiger Rahmen im Feld. |

Bekannt und so gelassen: Ein Board mit sechs Spalten scrollt unterhalb von Full HD in
seinem Kasten.
