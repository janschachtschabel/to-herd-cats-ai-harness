# to-herd-cats-ai 1.2.0

**Vorbereitet bis vor den Tag** (25.12.2026). Den Tag `v1.2.0` setzt nur Jan (die Schritte
stehen am Ende, [„Übergabe an Jan“](#übergabe-an-jan)). Versionen, Chart und
`backend/alembic/RELEASED` (Head `a4c6e8b0d2f7`) stehen darauf; Abbilder und Chart mit
dieser Nummer erscheinen erst, wenn der Tag gesetzt ist.

Die Notiz beschreibt, was nach [`RELEASE-1.1.0.md`](RELEASE-1.1.0.md) (Tag `v1.1.0`,
Alembic-Revision `f9d5b3a7c1e4`) dazugekommen ist. Es ist 1.2.0 und nicht 2.0.0, weil
nichts Unverträgliches dazukam: Jede Migration erweitert nur.

**Das Wichtigste:**

- Text-, Markdown-, CSV- und HTML-Anhänge sind durchsuchbar, haben eine Vorschau und
  lassen sich als Seite anlegen; PDF- und Office-Dateien auch, gescannte eingeschlossen,
  wenn der Betrieb die Rolle `convert` einschaltet.
- Die Suche findet auf Wunsch auch nach Bedeutung, mit einem Modell auf der eigenen
  Maschine.
- Eine Datei aus Google Drive lässt sich als Anhang kopieren.
- Jede Person stellt sich mit einem Profil vor, „Team“ zeigt alle; jeder Bereich hat einen
  Reiter „Dateien“, und „Mein Bereich“ steht zuoberst.
- Eine Prüfung der ganzen App mit ihren Korrekturen
  ([Bericht](superpowers/reviews/2026-12-24-audit-der-app.md)).

**Was ohne Zutun läuft und was nicht:** Die Umwandlung von Text-, Markdown-, CSV- und
HTML-Anhängen läuft nach dem Update von selbst, auch für vorhandene Dateien. PDF und
Office, die Texterkennung und die Suche nach Bedeutung sind aus, bis der Betrieb sie
einschaltet; im Docker-Server-Stack gibt es sie nicht.

## Was 1.2.0 enthält

### Dateien durchsuchbar (M5 Rest)

- **Ein Register der Umwandler** (M5 Rest Task 1): Text, Markdown, CSV und HTML werden
  an einer Stelle zu Markdown (`backend/app/modules/conversion/`), für Drive und
  für Anhänge; eine Umwandlung kann in einem Kindprozess unter einer CPU- und
  Speichergrenze laufen. Sichtbar: Eine CSV-Datei aus Drive lässt sich jetzt als Seite
  übernehmen (als Tabelle, wie ein Google Sheet; getrennt durch Komma, Semikolon oder
  Tabulator, wie die erste Zeile es zeigt, so dass auch eine CSV-Datei aus einer
  deutschen Tabellenkalkulation mit Dezimalkommas richtig ankommt; eine gekürzte Zelle
  meldet die Seite als gekürzt) und von Agenten mit `read_drive_file` lesen
  ([`DRIVE.md`](de/DRIVE.md)).
- **HTML-Dateien als Anhang** (M5 Rest Task 2, bestätigt von Jan am 18.12.2026): Eine
  `.html`- oder `.htm`-Datei, deren Text ein HTML-Dokument öffnet, lässt sich an eine
  Seite hängen (bisher 415). Sie wird nur heruntergeladen, nie angezeigt: ausgeliefert
  als `application/octet-stream` mit `Content-Disposition: attachment`, `nosniff` und
  einer CSP mit `sandbox`, auch mit `?inline=1`. HTML unter einem anderen Namen
  (`bild.png`, `notiz.txt`) antwortet jetzt 415 `attachment.type_mismatch` statt
  `attachment.type_not_allowed`; SVG und anderes Markup bleiben abgelehnt. Auch ein
  Wiki-Import nimmt solche Dateien an. Eine HTML-Datei muss ein ganzes Dokument in UTF-8
  sein: XHTML mit `<?xml`-Vorspann, ein Kommentar vor dem Dokument und andere
  Kodierungen (UTF-16, windows-1252 wie die „Webseite“-Exporte von Word und Outlook)
  antworten 415 `attachment.type_not_allowed`, ein Bruchstück ohne `<html`, `<head`,
  `<body` oder `<!doctype html` am Anfang 415 `attachment.type_mismatch`
  ([`WIKI.md`](de/WIKI.md#versionen-papierkorb-tags-anhänge-suche)).
- **Anhänge werden zu Markdown** (M5 Rest Task 3): Jeder Text-, Markdown-, CSV- und
  HTML-Anhang bekommt beim Hochladen (auch beim Wiki-Import) einen Zustand
  (`attachment_conversion`, Migration `b3d5f7a9c2e4`, nur erweiternd); eine eigene
  Schleife des Workers wandelt ihn in einem Kindprozess um, einen zur Zeit, und
  hält den Text am Anhang (`queued`, `done`, `failed` mit `conversion.too_large`,
  `too_costly`, `empty`, `unavailable` oder `error`; Fehler der Ablage und unerwartete
  Fehler werden viermal wiederholt). Listen von Anhängen nennen den Zustand
  (`conversion`), nie den Text. Anhänge von vor dem Update reiht die Aufräumrunde des
  Workers nach und nach ein, höchstens 200 alle zehn Minuten; danach prüft sie
  stündlich nach und sofort nach einer Wartung (Anhänge einer API von 1.1.0 während des
  Updates oder aus einer zurückgespielten Sicherung). Neue Messwerte
  `herd_conversions_total{outcome}`, `herd_conversion_backlog`,
  `herd_conversion_lag_seconds` und der Alarm `HerdConversionLagging` (über 15 Minuten
  Wartezeit, 15 Minuten lang). Vorschau, „Neu umwandeln“ und die Suche im Text kamen mit Task 4 bis 6
  ([`WIKI.md`](de/WIKI.md#anhänge-als-markdown-seit-m5-rest)).
- **Vorschau, neu umwandeln, als Seite anlegen** (M5 Rest Task 4, die API; die
  Oberfläche in Task 6): `GET /api/attachments/{id}/markdown` gibt Zustand und, sobald
  umgewandelt, den Markdown-Text einer Datei (`Cache-Control: private, no-cache`; eine
  Datei ohne Umwandlung 404 `attachment.not_convertible`); `POST
  /api/attachments/{id}/conversion` mit `version` stößt eine fehlgeschlagene Umwandlung
  neu an (Bearbeitungsrecht der Seite; sonst 409 `attachment.conversion_state` bzw.
  `attachment.conversion_version_conflict`; Audit `attachment.conversion_retried`);
  `POST /api/attachments/{id}/page` mit `space_id`, optional `parent_id` und `title`
  legt aus dem Text einen Entwurf an (Recht, Seiten im Zielbereich anzulegen; nur
  umgewandelt, sonst 409 `attachment.not_converted`; Titel sonst der Dateiname ohne
  Endung, nur Richtungs- und Steuerzeichen entfernt, leer 422
  `attachment.title_invalid`; für KI gesperrt, wenn die Datei oder ihre Seite es ist
  oder die KI-Richtlinie ihres Bereichs `none` ist; keine Benachrichtigung aus dem
  Text; Audit `attachment.taken_over`, der Pfad der neuen Seite wie immer in
  `page.created`). Wer die Seite einer Datei nicht liest, bekommt überall
  dieselbe Antwort wie für eine unbekannte Datei; beide Schreibrouten zählen gegen die
  Schreibgrenze.
- **Dateien in der Oberfläche** (M5 Rest Task 6): Die Anhangsliste einer Seite nennt den
  Stand der Umwandlung jeder Text-, Markdown-, CSV- und HTML-Datei in Worten (mit dem
  Grund eines Fehlschlags) und fragt nach, solange eine wartet (ab drei Sekunden,
  jedes Mal doppelt so lange bis einmal in der Minute, nach einem Fehler nicht mehr); eine
  fertige Datei bietet „Vorschau“ (gerendert wie eine Seite, ohne rohes HTML, ohne
  Bilder von anderen Hosts, ohne aufgelöste Wiki-Links) und „Als Seite anlegen“
  (Bereich, Elternseite und Titel vorbelegt; sagt vorher, ob die Seite für KI gesperrt
  wird), eine fehlgeschlagene mit Bearbeitungsrecht „Neu umwandeln“. Die Suche (Strg+K)
  zeigt Dateitreffer mit Dateiname, Seite, Bereich und Ausschnitt und öffnet die Seite
  der Datei; „Nur Dateien“ sucht nur dort
  ([`WIKI.md`](de/WIKI.md#anhänge-als-markdown-seit-m5-rest)).
- **Suche und Agenten lesen Dateien** (M5 Rest Task 5, die API; die Oberfläche
  in Task 6): `GET /api/search` findet auch umgewandelte Dateien (`type` `file`, mit Seite,
  Dateiname und Ausschnitt; `types=file` allein), in einer Rangfolge und mit einem
  Cursor über alle Arten; gesucht wird im Text der Datei, nie im Namen; eine Datei
  erscheint nur, wo ihre Seite erscheinen würde, mit Schlagworten keine. Agenten
  finden Dateien mit `search` und lesen ihren Text mit dem neuen Werkzeug
  `read_attachment` (Stufe 1; der Katalog hat 38 Werkzeuge), nur wo der Lauf die Seite
  lesen darf und weder Datei noch Seite für KI gesperrt sind; eine Sperre danach
  beendet den Lauf. Eine Suche nur mit ausgeschlossenen Wörtern findet keine Datei;
  `read_attachment` und `read_drive_file` lesen bis zu 34 Teile (Review M5 RA5-3).
  Auch über `/mcp` angeboten, nach den Regeln von `read_page`
  ([`AGENTEN.md`](de/AGENTEN.md#dateien-lesen-seit-m5-rest),
  [`MCP.md`](de/MCP.md#werkzeuge)).
- **PDF- und Office-Anhänge werden durchsuchbar, auch gescannte** (M5 Rest Task 8,
  Entscheidungen 12 und 13, Jans Freigabe vom 23.12.2026; Migration `e9a1c3b5d7f2`): Die
  neue Rolle `convert` macht aus PDF-, DOCX-, XLSX- und PPTX-Anhängen Markdown mit
  Überschriften, Listen und Tabellen (Docling von IBM), Seiten ohne Text liest Tesseract,
  deutsch und englisch; alles auf der eigenen Maschine. Standardmäßig aus. Sie läuft in
  einem eigenen Abbild (`Dockerfile.convert`, `ghcr.io/<owner>/to-herd-cats-ai-convert`),
  damit das der App klein bleibt: Compose mit `compose.convert.yml` (neben S3 oder
  getrennten Datenbankrollen dazu `compose.convert.s3.yml` oder
  `compose.convert.roles.yml`), Chart mit `convert.docling.enabled`. In Compose läuft sie
  in einem Netz ohne Weg hinaus; wo der Kernel Landlock kennt, liest der Kindprozess nur
  seine eine Datei (fehlt es, meldet die Rolle `convert.landlock_missing`, lehnt der
  Kernel die Regeln ab, `convert.landlock_refused`; was dann lesbar ist, steht in
  [`SICHERHEIT.md`](de/SICHERHEIT.md)). Eine Datei, die die Rolle fünfmal mitreißt, wird aufgegeben; „Neu
  umwandeln“ bei abgeschalteter Rolle ist 409 `attachment.conversion_off`; eine Datei,
  die auf die abgeschaltete Rolle wartet, sagt das an ihrer Zeile und löst
  keinen Alarm aus (`herd_conversion_docling_lag_seconds` bleibt 0). Auch ein Scan mit Stempel oder
  Seitenzahl als einzigem Text wird erkannt (der eigene Text der Datei bleibt immer erhalten), und Wörter oder Zeilen, die Doclings
  Tabellenmodell auslässt, setzt die App zurück. Sie braucht etwa 5 GiB Speicher und zwei Modelle (etwa
  365 MiB, Apache-2.0), die beim ersten Start mit festem Hash geholt werden. Ohne sie
  ändert sich nichts. Metriken `herd_conversion_docling_backlog`,
  `herd_conversion_docling_lag_seconds`, Alarm `HerdDoclingLagging`
  ([`WIKI.md`](de/WIKI.md#pdf--und-office-dateien-die-rolle-convert)).
- **Lizenzen des Abbilds `convert`:** nur für dieses Abbild sind zusätzlich MIT-CMU
  (Pillow), BSL-1.0 (Teile von PyTorch) und die mitgelieferten Hinweise von pypdfium2
  erlaubt; auf x86-64 enthält PyTorch Intels oneMKL (Intel Simplified Software License:
  Weitergabe erlaubt, mit Hinweis und unverändert). Alle verlangen nur, ihre Texte
  mitzugeben: Sie liegen im Abbild unter `/app/licenses/convert/`, zusammengefasst in
  `NOTICE`. Der Bau bricht ab, wenn ein Text fehlt oder eine andere Lizenz hinzukommt.
- **Eine Drive-Datei als Anhang kopieren** (M5 Rest Task 9): „Als Anhang kopieren“ an
  einem Drive-Verweis, im Inhalt eines verwiesenen Ordners und an einem Treffer der
  Drive-Suche hängt die Datei, wie sie jetzt ist, an eine Seite, die man bearbeiten darf
  (`POST /api/drive/links/{id}/attachment` mit `page_id`, optional `file_id`). Von da an
  ist sie ein Anhang wie jeder andere: Wer die Seite liest, lädt sie herunter, auch ohne
  Zugang bei Google; dieselben Dateitypen, dieselbe Größe (`HERD_ATTACHMENT_MAX_BYTES`)
  und derselbe Virenscan, Umwandlung und Suche eingeschlossen. So kommen auch PDF- und
  Office-Dateien aus Drive ins Wiki, die „Als Seite übernehmen“ ablehnt; Google Docs,
  Sheets und Slides haben keine eigene Datei (422 `drive.copy_unavailable`). Ist die
  Datei irgendwo für KI gesperrt, wird es auch der Anhang; ebenso, auch bei „Als Seite
  übernehmen“, wenn der Bereich des Verweises keine KI zulässt (dann lesen Agenten diese
  Datei auch in anderen Bereichen nicht mehr; der Dialog sagt es). Neues Audit `drive.copied`
  (nur IDs und die Sperre); keine Migration, keine neue Einstellung
  ([`DRIVE.md`](de/DRIVE.md#für-personen)).
- **Keine Seite scheitert mehr an der Dichte ihres Textes** (M5 Rest Task 4, Review
  RA4-1): PostgreSQL fasst höchstens 1 MiB Wortformen in einen Suchindex; ein Text
  aus sehr vielen verschiedenen Wörtern seltener Schriftzeichen innerhalb der 200.000
  Zeichen einer Seite ging darüber, und Anlegen, Speichern, Import und Übernahmen
  antworteten 500. `page.search_tsv` ist nicht mehr berechnet, sondern wird vom Trigger
  `page_search_tsv` geschrieben (Migration `c4e6a8b0d2f5`, `contract_of` das
  Release: die Spalte, ihre Werte und ihr Index bleiben, nur `DROP EXPRESSION`; die
  Vorversion schreibt die Spalte nie, der Trigger hält sie auch für sie aktuell): der
  Titel und so viel vom Anfang des Inhalts, wie hineinpasst. Unter die Migration zurück
  wird die Spalte wieder berechnet, über höchstens die ersten 100.000 Zeichen jeder
  Seite, damit gerade solche Seiten den Rückweg nicht aufhalten (Modul-Review MA5-4)
  ([`WIKI.md`](de/WIKI.md#versionen-papierkorb-tags-anhänge-suche)).
- **Abschluss Teil A** (M5 Rest Task 7): Die Demo-Daten hängen an die Seite „Urlaub“
  (englisch „Leave“) eine Tabelle (`urlaubsplan.csv`) und eine Textdatei
  (`checkliste-vertretung.txt`), die der Worker umwandelt; die Zusammenfassung der Demo
  nennt sie. Ein Browsertest (`e2e/tests/attachments-convert.spec.mjs`) lädt CSV, HTML
  und eine leere Datei hoch, prüft Vorschau (kein Skript, kein Stil), „Als Seite
  anlegen“, die Sicht einer Leserin und die Suche in Dateien; der Rundgang zeigt die
  Vorschau als 40. Bild ([`RUNDGANG.md`](de/RUNDGANG.md#das-wiki)). Gemessen: 200
  Dateien zu 200 KiB in 26 s auf einem Worker, der dabei um 2–3 MiB wächst, ein
  Kindprozess 16 MiB; alle Ziele erreicht
  ([`STECKBRIEF.md`](STECKBRIEF.md#gemessen-umwandlung-von-anhängen-m5-rest)).

### Suchen nach Bedeutung (M5 Rest)

- **Der semantische Index** (M5 Rest Task 11, Modell nach Jans Wahl vom 19.12.2026,
  ohne Reranker): Seiten (auch Entwürfe), Tickets und umgewandelte Dateien werden in
  Stücke von 2.000 Zeichen geschnitten und mit `Snowflake/snowflake-arctic-embed-m-v2.0`
  (feste Fassung, 768 Dimensionen) lokal eingebettet, nie was KI nicht lesen darf
  (Papierkorb, KI-Sperre, Richtlinie `none` oder ohne `local`). Datenbank-Trigger stellen
  zu jeder Änderung von Titel oder Text einen Auftrag ein, der wartet, bis der Text eine
  Minute geruht hat (höchstens 10); der Worker bettet ein und schreibt nur, wenn der Text
  noch der gelesene ist. Ein Status oder das Veröffentlichen bettet nichts ein.
  Sperre und Papierkorb nehmen die Stücke in
  derselben Transaktion heraus. Verwaltung → KI → Semantischer Index zeigt Modell,
  Generationen und Fortschritt; „Neu indexieren“ baut eine neue Generation neben der in
  Gebrauch und schaltet in einer Transaktion um. Lassen sich dabei mehr als eine Quelle
  und mehr als eine von hundert, die KI lesen darf, nicht indexieren (auch, weil dem Worker
  der Speicher ausgeht), schlägt sie sichtbar fehl, und die
  Generation in Gebrauch bleibt; dort wird eine gescheiterte Quelle einen Tag lang
  stündlich erneut versucht (Migration `f2b4d6a8c1e3`). Metriken `herd_index_jobs_total`,
  `herd_index_backlog`, `herd_index_lag_seconds`, Alarm `HerdIndexLagging`
  ([`KI.md`](de/KI.md#der-semantische-index)).
- **Suchen nach Bedeutung** (M5 Rest Task 12): Ist der Index fertig, findet die Suche
  (Strg+K, das Werkzeug `search` der Agenten, `/mcp`) Seiten, Tickets und umgewandelte
  Dateien auch dann, wenn sie es mit anderen Wörtern sagen; Nachrichten weiter nur nach
  Wörtern. Volltext und die nächsten Stücke kommen nach ihren Rängen in eine Reihenfolge
  (RRF), höchstens drei Stücke je Quelle, die Rechte stehen in derselben Anweisung. Ohne Modell, bei einem
  Ticket-Schlüssel, "Anführungszeichen" oder `-wort` und wenn der Vektor nicht binnen
  0,2 Sekunden da ist, antwortet die Suche wie bisher. Metriken `herd_search_total`,
  `herd_search_nearest_total`, `herd_search_embedding_seconds`; keine neue Einstellung,
  keine Migration ([`KI.md`](de/KI.md#suchen-nach-wörtern-und-nach-bedeutung)).
- **Abschluss von M5** (M5 Rest Task 13): Die Demo-Daten nennen in ihrer Zusammenfassung
  ein Wort, das die Textdatei findet, und eine Frage mit anderen Wörtern für die Suche
  nach Bedeutung ([`SICHERUNG.md`](de/SICHERUNG.md)). Ein Browsertest
  (`e2e/tests/search-hybrid.spec.mjs`) stellt dieselbe Frage ohne Modell und mit einem
  Stellvertreter; der Smoke-Test sucht nach einem Wort einer Datei, im Workflow „Models“
  mit dem echten Modell und einem PDF. Der Docker-Server-Stack bleibt bei der Volltextsuche,
  [`DOCKER-SERVER.md`](de/DOCKER-SERVER.md#grenzen) sagt es und nennt, was ein größerer Server
  bräuchte. Vorführung mit beiden Abnahmesätzen: [`demo/m5.md`](demo/m5.md).

### Profile und Bereiche

- **Profile fürs Team:** Jede Person stellt sich unter „Profil und Einstellungen“ selbst vor,
  mit Bild, Name, Position und Vorstellung; „Team“ in der Seitenleiste zeigt alle, mit
  Suche und „Nachricht schreiben“. Gäste sehen nur sich selbst, E-Mail-Adresse und Rolle
  stehen dort nicht. Den eigenen Namen ändert man jetzt selbst; ein persönlicher Bereich,
  der noch so heißt, geht mit ([`BENUTZUNG.md`](de/BENUTZUNG.md#ihr-profil)).
- **Der eigene Bereich** („Mein Bereich“), den jede Person schon hat, steht jetzt zuoberst
  unter den Bereichen und sagt, wofür er da ist und wer ihn sieht.
- **Reiter „Dateien“ in jedem Bereich:** alle Anhänge seiner Seiten, die neuesten zuerst,
  nach Namen gefiltert; Dateien lassen sich dort an eine Seite ablegen, lose auf der Seite
  „Ablage“ ([`WIKI.md`](de/WIKI.md)).

### KI-Verbindungen

- **Denkaufwand im Verbindungsdialog:** Eine KI-Verbindung lässt den Denkaufwand
  (`reasoning_effort`: keiner, niedrig, mittel, hoch oder der Standard des Anbieters)
  einstellen; `gpt-6-luna` ruft Werkzeuge über Chat Completions nur mit „keiner“ auf.
- **`host.docker.internal`:** Alle Compose-Dateien (auch der Docker-Server-Stack) führen den
  Namen auf den Rechner, damit die App ein Ollama oder LM Studio dort erreicht.
- **KI-Verbindung auf einen anderen Server umstellen:** Dafür ist der Schlüssel neu
  anzugeben; der gespeicherte geht nie an eine neue Adresse.

### Korrekturen aus der Prüfung der ganzen App

- **Anmeldung und Sitzungsende:** Eine Anmeldung, die während eines Passwortwechsels,
  einer Deaktivierung oder des Abmeldens überall läuft, wartet die Änderung ab und wird
  nach ihr beurteilt; das alte Passwort öffnet keine Sitzung mehr, die sie überdauert.
- **Verbrauch:** Ein Modellaufruf, der beim Abbrechen eines Laufs noch läuft, wird jetzt
  gebucht und zählt für die Tagesbudgets.
- **Freigaben:** Eine Freigabe führt genau einen Aufruf aus; wird er abgelehnt oder endet
  der Lauf vorher, zeigt die Karte „Veraltet“ statt „führt es gleich aus“.
- **Liste der Freigaben:** Ohne das Recht, KI zu nutzen, ist sie leer.
- **Suche und Auswahllisten per Tastatur:** Pfeiltasten und Enter wirken erst auf die
  Treffer des getippten Textes, und der gewählte Eintrag bleibt im Bild (AU5-2, AU5-3).
- **Nichts wird mehr ungesehen überschrieben:** Hat jemand anderes inzwischen
  gespeichert, melden das jetzt auch die Eingeladenen eines Termins, ein E-Mail-Entwurf,
  die Stufe und die Skills eines Agenten und die MCP-Einstellungen (AU5-4 bis AU5-6).
  Dasselbe gilt für alle übrigen Formulare, etwa KI-Verbindungen, Anmeldeanbieter,
  Modellzuordnungen, Agenten, MCP-Server, Bereiche, Personen und Tags: Sie senden nur,
  was geändert wurde, und nennen nach einem Konflikt, was jemand anderes inzwischen
  geändert hat (AU6-2, AU7-6).
- **Automationen zur Zeitumstellung:** Eine Uhrzeit, die es am Tag der Umstellung auf
  Sommerzeit nicht gibt, rückt wie im Kalender um die Stunde vor statt zurück (AU6-3).
- **Lange Listen** (Gruppen, Tickets, Nachrichten, Kalender, Drive, Posteingang und alle
  übrigen) bleiben stehen, wenn eine weitere Seite nicht lädt; „Erneut versuchen“ holt
  nur diese Seite.
- **KI-Zuweisungen:** Die Seite zeigt auch beim zweiten Besuch den gespeicherten Stand,
  lädt mehr als 100 Gruppen und behält Eingaben, wenn das Nachladen scheitert (AU9-1).
- **Konflikte beim Speichern:** Ändert jemand nach der Meldung noch einmal denselben
  Wert, wird das erneut gemeldet statt überschrieben.
- **Kleinere Korrekturen in der Verwaltung:** Ein MCP-Server zeigt seine Verbindung oder
  OAuth-App (AU9-3); die Seite „System“ ist auf dem Telefon lesbar (AU9-6); eine neue
  Person beginnt mit der Sprache der Person, die sie anlegt.
- **Auf dem Telefon** passen Drive-Treffer, Kalender und Verwaltungsseiten in die Breite
  (AU5-7 bis AU5-9).
- **Kopieren ohne https:** Kann der Browser nicht kopieren, sagt die App das und zeigt
  den Text zum Kopieren von Hand (AU5-10).
- **Lesbarkeit und Tastatur:** Schaltflächen in Fehlermeldungen sind auch im dunklen
  Design gut lesbar; breite Code-Blöcke und Tabellen lassen sich mit der Tastatur
  verschieben (AU5-11).
- **Bilder von anderen Servern** erscheinen in einer Seite als ihr Text mit einem Link
  statt als kaputtes Bild ([`WIKI.md`](de/WIKI.md), AU5-12).
- **Die KI-Sperre geht mit Export und Import mit**: Gesperrte Seiten und Dateien kommen
  gesperrt an, das Ergebnis des Imports nennt ihre Zahl; ältere Exporte nennen keine
  Sperren ([`WIKI.md`](de/WIKI.md)).
- **E-Mails mit mehreren Textteilen** werden ganz angezeigt und ganz ins Ticket
  übernommen, etwa mit Text vor und nach einem Anhang.
- **Absender mit falsch geschriebenem Namen** (`a@b.de <a@b.de>`, `Meier, Eva <…>`)
  erscheinen mit Adresse und Name statt als „ohne Absender“; Antworten gehen an sie
  (AU8-3, [`MAIL.md`](de/MAIL.md)).
- **HTML ohne `</head>`** erscheint nicht mehr leer, in E-Mails, Anhängen und Dateien aus
  Drive (AU8-1); Eurozeichen und Anführungszeichen in E-Mails, die sich als ISO-8859-1
  ausgeben, bleiben erhalten (AU8-4). Ein Absatz aus HTML, der mit „- “ oder „1. “
  beginnt, wird keine Liste mehr.
- **Gleichzeitig anmelden:** Zwei erste Anmeldungen über einen Anbieter zugleich (zwei
  Tabs, oder zwei Personen bei einem neuen Anbieter) gelingen beide, ebenso ein neuer
  Kalender-Feed während einer Anmeldung mit zweitem Faktor (AU9-4, AU9-5).
- **Verbundene Kalender**, die tagelang nicht erreichbar waren, halten den Abgleich der
  übrigen nicht mehr auf.
- **Fehlermeldungen:** Einige Fehler, die bisher nur allgemein gemeldet wurden, nennen
  jetzt ihre Ursache.
- **Antworten auf Mails** zitieren in der Sprache der antwortenden Person („On … UTC,
  … wrote:“ in der englischen Oberfläche), nicht mehr immer deutsch.

### Betrieb

- **Mehr Speicher für den Worker im Chart** (M5 Rest Task 3): Request 320Mi, Limit 512Mi
  (bisher 256Mi/384Mi), damit neben dem Worker ein Kindprozess der Umwandlung Platz hat
  (gemessen bis 151 MiB bei 5 MiB, bis 701 MiB bei 25 MiB `convert.maxBytes`; dann ein
  Limit von mindestens 1Gi). Ein Worker ohne gemeinsamen Dateien-Speicher (S3, ohne
  `persistence`) bekommt ein `emptyDir` unter `/data` für die Kopie der Datei während
  der Umwandlung ([`KONFIGURATION.md`](de/KONFIGURATION.md#dateien-und-anhänge)).
- **Eine langsame Dateiablage hält nichts anderes mehr auf**: weder Uploads, Downloads,
  Exporte und Importe die übrige App noch das Aufräumen die Termine, Automationen und
  Erinnerungen.
- **Wiederherstellen in eine laufende Installation** löscht keine Datei des Archivs mehr
  und räumt auch die Dateien auf, die nur der alte Stand kannte
  ([`SICHERUNG.md`](de/SICHERUNG.md)).
- **Fehlt nach dem Wiederherstellen eine Datei**, weil die Ablage nicht antwortet, nennen
  Ausgabe, Audit und Log die Zahl; die übrigen werden zurückgelegt
  ([`SICHERUNG.md`](de/SICHERUNG.md)).
- **Neustart beim Schreiben:** Wird ein Container gestoppt, der API und Live-Bearbeitung
  zusammen ausführt, speichert er jetzt die letzten Eingaben, bevor er endet.
- **Lange Live-Bearbeitung mit vielen neuen Verbindungen:** Eine Seite, die lange nicht
  gespeichert werden konnte, verliert ihre Eingaben nicht mehr nach 200 Verbindungen.
- **Auslagerung mit restic:** Eine Sperre, die ein abgebrochener Lauf hinterlassen hat,
  hält die folgenden Sicherungen nicht mehr auf.
- **Ein Wiki-Import bei voller Platte** schlägt fehl, statt alle Dateien als nicht lesbar
  zu überspringen (AU8-2); wird eine gesperrte Seite übersprungen, bleiben ihre Anhänge
  gesperrt ([`WIKI.md`](de/WIKI.md)).
- **Docker-Server-Stack:** Das Profil `port` startet; bisher verweigerte Linux dem Container
  den Start (Audit AU5-1).

### Dokumentation

- **Dokumentation:** zwei neue Anleitungen, „Die App für ein Team einrichten“
  ([`VERWALTUNG.md`](de/VERWALTUNG.md)) und „Google einrichten“ für Anmeldung, Kalender,
  Drive und Gmail in einem Projekt ([`GOOGLE.md`](de/GOOGLE.md)); der Rundgang in Bildern
  zeigt mehr Ansichten, darunter die Verwaltung, Versionen, die Drive-Suche, einen
  Antwortentwurf und eine Freigabe, und die Themendokumente zeigen sie an ihrer Stelle.
- **README neu geordnet:** zuerst, was die App kann, dann ein Versuch auf dem eigenen
  Rechner mit Docker, erste Schritte (die erste Person, Rollen, ein Sprachmodell); die
  Entwicklung steht jetzt in [`ENTWICKLUNG.md`](de/ENTWICKLUNG.md). „Ein Sprachmodell
  anbinden“ ([`KI.md`](de/KI.md#ein-sprachmodell-anbinden)) führt durch OpenAI mit
  `gpt-6-luna` und ein Modell auf dem eigenen Rechner (Ollama, LM Studio, etwa Qwen 4); der
  Rundgang zeigt 54 Ansichten, darunter den Verbindungsdialog für Ollama.

## Einstellungen

Neu, nur für den Worker ([`KONFIGURATION.md`](de/KONFIGURATION.md#dateien-und-anhänge)):
`HERD_CONVERT_MAX_BYTES` (5 MiB, Chart `convert.maxBytes`) und
`HERD_CONVERT_CPU_SECONDS` (20, Chart `convert.cpuSeconds`); in beiden Compose-Dateien,
nicht im Docker-Server-Stack. Dazu für API und Worker `HERD_CONVERT_DOCLING` (`false`, Chart
`convert.docling.enabled`) und nur für die Rolle `convert`
`HERD_CONVERT_DOCLING_MAX_BYTES` (25 MiB), `HERD_CONVERT_DOCLING_SECONDS` (300),
`HERD_CONVERT_DOCLING_MEMORY_MB` (4096) und `HERD_CONVERT_OCR` (`true`), im Chart unter
`convert.docling`.

Neu für den semantischen Index ([`KONFIGURATION.md`](de/KONFIGURATION.md#ki-und-agenten)):
`HERD_MODEL_DIR` (API und Worker, leer = aus; Chart `embedding.existingClaim`, dann
`/models`) und `HERD_INDEX_BATCH` (8, Worker; Chart `embedding.indexBatch`); in beiden
Compose-Dateien mit dem Volume `models` und dem Dienst `fetch-embedding-model` (Profil
`embedding`), nicht im Docker-Server-Stack. Das Abbild enthält
die Laufzeit (onnxruntime, tokenizers, numpy), nie das Modell. Mit dem Modell braucht der
Worker ein Speicherlimit von 4 GiB (gemessen: 2.828 MiB in der Spitze); das Chart lehnt
`embedding.existingClaim` mit einem Worker-Limit unter 3,5 GiB ab. Auch jeder
API-Prozess lädt das Modell, für die Suchanfragen: Planen Sie 3 GiB (gemessen:
1.580 MiB für das Modell, dazu der eigene Bedarf); das Chart lehnt mit dem Modell ein
API-Limit unter 2,5 GiB ab.

## Aktualisieren von 1.1.0

Vorher sichern ([`BETRIEB.md`](de/BETRIEB.md#freigaben-und-updates)). Dann:

1. **Nur mit einer eigenen Datenbank** (nicht der mitgelieferten): Die Migration
   `d7f9b1c3e5a8` braucht die PostgreSQL-Erweiterung `vector` im Schema `herd_vector`; ein
   Superuser legt sie vorher an (Anweisungen in [`KI.md`](de/KI.md#der-semantische-index)),
   auch wenn die Suche nach Bedeutung aus bleibt. Sonst bricht die Migration mit
   `migrate.vector_missing` ab, und die alte Version läuft weiter. Jeder mitgelieferte
   Stack legt sie mit `python -m app.stack db-owner` selbst an.
2. **Bereitstellen.** Der Docker-Server-Stack mit leerem `HERD_IMAGE_TAG` holt 1.2.0 beim
   nächsten Bereitstellen; wer `1.1` oder `1.1.0` eingetragen hat, ändert den Wert.
   Zwei Änderungen stecken in seiner `docker-compose.yml`, nicht im Abbild (das Profil
   `port` startet, `host.docker.internal`): Wer die Datei selbst heruntergeladen hat, holt
   sie vorher neu. Die Compose-Referenz: `git checkout v1.2.0`, dann im Ordner
   `deploy/compose` `docker compose up -d --build --wait`. Helm: `helm upgrade` mit dem
   Chart 1.2.0. Die Migration läuft vor den neuen Prozessen von selbst.
3. **Wer will, danach:** PDF und Office mit der Rolle `convert`
   ([`WIKI.md`](de/WIKI.md#pdf--und-office-dateien-die-rolle-convert)), die Suche nach
   Bedeutung ([`KI.md`](de/KI.md#der-semantische-index)). Beide brauchen mehr Speicher
   (oben, „Einstellungen“).

Ein Prozess von 1.1.0 läuft gegen die neue Datenbank weiter, bis er ersetzt ist; Anhänge,
die er dabei speichert, reiht der neue Worker später ein. Geprobt am 25.12.2026 mit den
Demo-Daten: 1.1.0 lief auf dem neuen Schema weiter, danach fand 1.2.0 auch die Dateien, die
1.1.0 vor und nach der Migration gespeichert hatte. Endgültig zurück auf 1.1.0 geht
es wie immer nur mit der Sicherung von vorher. Ein Archiv lässt sich nur in eine Datenbank
mit der Erweiterung `vector` einspielen (`restore.vector_missing`).

### Migrationen

Sechs neue Revisionen nach `f9d5b3a7c1e4`, alle erweiternd; der Head ist `a4c6e8b0d2f7`.

| Revision | Was sie bringt |
|---|---|
| `b3d5f7a9c2e4` | Zustand und Text umgewandelter Anhänge |
| `c4e6a8b0d2f5` | der Suchindex einer Seite aus einem Trigger (`contract_of` `f9d5b3a7c1e4`: nur `DROP EXPRESSION`, Spalte und Werte bleiben) |
| `d7f9b1c3e5a8` | der semantische Index (Erweiterung `vector`); `page` und `work_item` bekommen `text_version`, ohne die Tabellen neu zu schreiben |
| `e9a1c3b5d7f2` | die Warteschlange der Rolle `convert` |
| `f2b4d6a8c1e3` | erneute Versuche des semantischen Index |
| `a4c6e8b0d2f7` | Profile (`position`, `introduction`, Bilder in `person_photo`) und die Ablageseite je Bereich (`space_files_page`) |

## Bekannte Grenzen

Wie in [`RELEASE-1.1.0.md`](RELEASE-1.1.0.md#bekannte-grenzen); ASVS 5.0: 198 erfüllt, 51
nicht anwendbar, 4 Lücken als dokumentierte Abweichungen
([`SICHERHEIT.md`](de/SICHERHEIT.md)). Dazu:

- Die Suche nach Bedeutung findet Verwandtes, nicht sicher eine Antwort: Gemessen gehen
  4,2 % der Antworten verloren, und 12,3 % der Texte einer anderen Frage kommen durch
  ([`STECKBRIEF.md`](STECKBRIEF.md#gemessen-hybride-suche-m5-rest)).
- Die Rolle `convert` liest rund 23 bis 37 Seiten einer PDF mit Text je Minute und 16 bis
  23 gescannte (4 vCPU, [`STECKBRIEF.md`](STECKBRIEF.md#gemessen-hybride-suche-m5-rest));
  sehr lange Scans brauchen mehr Zeit, als der Standard einer Datei gibt. Im Docker-Server-Stack
  gibt es weder sie noch das Suchmodell.
- Ein Ticket aus dem E-Mail-Eingang beginnt seine Beschreibung immer deutsch („Von …
  am …“), auch in einer englischen Installation; ebenso heißen der offene Bereich
  „Allgemein“ und sein Kanal `#allgemein` immer so.
- Eine erste Person aus `HERD_BOOTSTRAP_*` hat keine gespeicherte Sprache; die Demo lädt
  für sie deutsch, bis sie im Profil Englisch wählt (der Assistent fragt die Sprache).
- Die Monatsansicht des Kalenders zeigt einen laufenden Sprint an jedem Tag als eigenen
  Eintrag; ein durchgehender Balken wäre ruhiger (Vorschlag aus der Prüfung gegen
  „unslop“).

## Übergabe an Jan

Getaggt und veröffentlicht wird nur von Jan. Die Schritte:

1. Der Tag nennt den Commit von `main`, der diese Fassung enthält, wenn die CI dort in
   allen Jobs grün ist.
2. Unter GitHub → Releases → „Draft a new release“ den Tag `v1.2.0` auf diesem Commit
   anlegen und veröffentlichen, oder auf der Kommandozeile:

   ```bash
   git fetch origin && git tag v1.2.0 <commit> && git push origin v1.2.0
   ```

   `release.yml` veröffentlicht `ghcr.io/<owner>/to-herd-cats-ai:1.2.0`, `:1.2` und
   `:latest`, das Chart als OCI unter `ghcr.io/<owner>/charts` und, nachdem es echte Dateien
   umgewandelt hat, `ghcr.io/<owner>/to-herd-cats-ai-convert:1.2.0` und `:1.2`. Es bricht
   ab, bevor etwas erscheint, wenn Tag, `pyproject.toml`, Chart, der
   Docker-Server-Standard `latest` oder `RELEASED` nicht zusammenpassen.
3. Das Paket `to-herd-cats-ai-convert` ist bei GitHub neu und kann zuerst privat sein: Dann
   seine Sichtbarkeit in den Paket-Einstellungen auf „Public“ stellen (der Lauf warnt).
4. Die Abnahmen gegen echtes Google und echte Postfächer (J6, J1) stehen weiter aus
   ([`RELEASE-1.1.0.md`](RELEASE-1.1.0.md#gegen-stubs-belegt-gegen-google-offen)).
