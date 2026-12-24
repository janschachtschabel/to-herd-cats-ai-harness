# Audit der ganzen App (24.12.2026)

Auftrag: nach dem Abschluss aller Module (M1 bis M11, Schlusspaket, Einrichtungsassistent,
M5-Rest) noch einmal über alle Module gehen und die Befunde beheben. Zuvor bekamen die
Teile B (Docling) und C (Embeddings, Suche nach Bedeutung) ihr Modulreview. Jeder Prüfer
fing neu an, las den Code und belegte wichtige Befunde mit einem Test, der erst nach der
Behebung grün ist. Die Nachprüfung machten andere als die Behebung.

**Ergebnis: 0 kritische Befunde, 23 wichtige und 41 kleine; alle behoben, bis auf die
unten genannten Grenzen.**

| Durchgang | Kritisch | Wichtig | Klein |
| --- | --- | --- | --- |
| Modulreview Teil B (MB5-1 bis MB5-6) | 0 | 2 | 4 |
| Modulreview Teil C (MC5-1 bis MC5-4) | 0 | 1 | 3 |
| Audit, Runde 1 (AU1 bis AU5) | 0 | 13 | 20 |
| Audit, Runde 2: was Runde 1 nicht las (AU6, AU7) | 0 | 3 | 8 |
| Nachprüfung der Behebungen (AU8, AU9) | 0 | 4 | 6 |

## Die wichtigen Befunde

**Teile B und C**
- MB5-1: Das Tabellenmodell ließ Wörter und ganze Zeilen einer PDF-Tabelle ohne Zeichen
  weg; sie kommen jetzt zurück (`conversion/table_words.py`).
- MB5-2: Nach dem Abschalten von Docling blieb ein Alarm für immer an.
- MC5-1: Ein misslungener Neuaufbau ersetzte den Suchindex durch einen leeren.

**Rechte und Sitzungen**
- AU2-1: Eine für KI gesperrte Seite kam nach Export und Import offen zurück.
- AU2-2: Eine Anmeldung während eines Passwortwechsels konnte ihn überdauern.
- AU4-1: Ein Modellaufruf, währenddessen ein Lauf abgebrochen wurde, zählte nicht zum
  Verbrauch.

**Daten und Betrieb**
- AU1-1: Eine falsch gelesene Texterkennung ersetzte den genauen Text eines PDFs.
- AU1-5: Ein beim Einbetten getöteter Worker zählte keinen Versuch; der Aufbau stand für
  immer auf „läuft“.
- AU3-1, AU3-2: Das Aufräumen von Dateien lief in die Wartung hinein und hielt bei
  langsamer Ablage Automationen und Erinnerungen auf.
- AU3-3: Anhänge hielten eine Datenbankverbindung, während die Ablage antwortete.
- AU3-5: Archive wurden im Ereignisloop gelesen; der Prozess antwortete solange nicht.
- AU5-1: Das Hostinger-Profil `port` konnte nicht starten.
- AU7-1: Beim Neustart des einzelnen Containers gingen die letzten Sekunden einer
  Live-Bearbeitung verloren.
- AU7-2: Ein getöteter restic-Lauf ließ eine Sperre zurück, die das Ausdünnen für immer
  aufhielt.
- AU7-3, AU8-1, AU8-3: Text oder Absender mancher E-Mails fehlte ohne Hinweis.
- AU8-2: Ein Import bei voller Platte meldete Erfolg.

**Oberfläche**
- AU5-2, AU5-3: Treffer der Suche per Tastatur (nicht im Bild; alter Treffer geöffnet).
- AU5-4, AU5-5, AU9-1: Eingeladene, E-Mail-Entwürfe und Modellzuweisungen überschrieben
  still, was jemand anderes gespeichert hatte. Alle Formulare merken sich jetzt die
  Fassung, mit der sie geöffnet wurden.

## Entscheidungen

- AU1-3: Bei der Übernahme einer Drive-Datei folgt die KI-Sperre dem Inhalt, auch wenn
  damit die Datei organisationsweit für Agenten gesperrt ist; Dialog und Dokument sagen es.
- AU7-7: Eine neue Adresse einer KI-Verbindung verlangt ihren Schlüssel noch einmal.
- AU8-4: ISO-8859-1 wird wie in Browsern als Windows-1252 gelesen; US-ASCII als UTF-8, wo
  die Bytes so lesbar sind.
- AU5-15: `RELEASED` bleibt auf 1.1.0; der Stand mit M5-Rest kommt erst nach dem Tag auf
  `main`.

## Bekannte Grenzen

- Eine Anmeldung über einen Anbieter, während ein anderer Aufruf dessen gewechselte
  Schlüssel holt, kann abgelehnt werden; ein zweiter Versuch geht.
- Ein Upload im kurzen Fenster während eines Einspielens kann eine Datei hinterlassen,
  die niemand entfernt (`docs/BACKUP.md`).
- `SubscriptionDialog`, `AgentToolsForm` und `ExternalAgentTools` melden nach einem
  Konflikt eine weitere, dritte Änderung nicht.
- Nicht geprüft: echte Google-, IMAP-, SMTP- und S3-Dienste, ein echtes Kubernetes,
  Firefox, Safari und Vorleseprogramme.

## Nachgetragen

`tests/test_review_m5_task8.py::test_what_a_dead_child_started_ends_with_it` war in der CI
rot: Sein Hilfsprogramm schrieb an einen Ort, den der Schutz des Kernels (Landlock) dort
sperrt. Seit dem 24.12.2026 schreibt es, mit Jans Freigabe, in das Verzeichnis des
Auftrags; geprüft wird dasselbe.
