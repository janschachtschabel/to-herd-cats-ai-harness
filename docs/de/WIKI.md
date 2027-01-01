# Wiki: Bedienung und Betrieb

[English](../WIKI.md) · **Deutsch**

Das Wiki ist seit Meilenstein 2 in jedem Bereich vorhanden. Diese Seite beschreibt, wer
was darf, wie der visuelle Editor und der Markdown-Editor zusammenspielen, wo die
Markdown-Abbildung des visuellen Editors Grenzen hat und wie die Live-Bearbeitung hinter einem Reverse Proxy
betrieben wird. Die Regeln selbst stehen in der Spezifikation (Abschnitte 9, 10
„Tags“, 11 „Suche“).

![Eine Seite im Wiki von „Team Nord“ mit Seitenbaum, verknüpftem Ticket, Drive-Dateien und Anhängen](../images/tour/de/08-page.webp)

![Zwei Personen auf einer Seite im visuellen Editor: Ben schreibt in einer Tabellenzelle, sein Cursor mit Namen zeigt es Anna; unter der Tabelle eine Formel](../images/tour/de/09-page-live-editing.webp)

## Bedienung

### Rechte

Was jemand sieht, entscheidet die Rolle im Bereich (`my_role`); die API prüft jede
Aktion noch einmal.

| Rolle im Bereich | darf |
|---|---|
| Leser (`viewer`) | veröffentlichte Seiten in ihrer aktuellen Fassung lesen, exportieren, suchen (keine Versionsgeschichte) |
| Autor (`editor`) | dazu Seiten anlegen, bearbeiten (Markdown und live), umbenennen, verschieben, Tags setzen, Anhänge hochladen; Versionen ansehen, vergleichen, benennen und wiederherstellen; Entwürfe aller sehen, eigene veröffentlichen |
| Moderator (`moderator`) | dazu fremde Entwürfe veröffentlichen, Seiten in den Papierkorb legen und wiederherstellen, Tags des Bereichs verwalten, Vorschläge annehmen und ablehnen |
| Verwalter (`admin`) | dazu Mitglieder, Einstellungen, Import |

Systemweit: Endgültiges Löschen aus dem Papierkorb (`page.purge`) und systemweite Tags
(`tag.manage`) haben nur Inhaber und Administratoren. Bereiche, die jemand nicht sehen
darf, und Seiten darin gibt es für ihn nicht: Die API antwortet mit 404, die Suche
zählt sie nicht mit.

### Seiten und Baum

- Links steht der Seitenbaum. Pfeiltasten bewegen, Rechts/Links klappen auf und zu,
  Pos1/Ende springen, Eingabe öffnet. Wer Seiten ändern darf, zieht sie mit
  der Maus: auf eine andere Seite, dann steht sie darunter, oder zwischen zwei Seiten.
  Bleibt man kurz über einem zugeklappten Zweig, klappt er auf. Danach sagt die App, wo die
  Seite jetzt steht, und bietet „Rückgängig“ an. Wird die Seite durch ihren neuen Platz für
  KI gesperrt, sagt die App das; „Rückgängig“ hebt die Sperre nicht auf. Solange der Baum gefiltert ist, lässt sich
  nichts ziehen. Mit der Tastatur und auf dem Telefon geht es über „Weitere Aktionen“ →
  „Verschieben“ (Ziel und Stelle).
- Ab acht Seiten filtert das Feld über dem Baum nach dem Titel. Die Seiten über einem
  Treffer bleiben stehen, damit man sieht, wohin er gehört.
- „+“ in der Zeile einer Seite legt eine Seite darunter an. Was man zuklappt, bleibt in
  diesem Browser zugeklappt; die Seite, die man öffnet, ist immer zu sehen.
- „Weitere Aktionen“ → „Link kopieren“ kopiert eine Adresse, die auch gilt, wenn die Seite
  verschoben oder umbenannt wurde.
- „Nach Tag filtern“ über dem Baum zeigt nur die Seiten mit diesem Tag; ein Klick auf
  einen Tag an einer Seite tut dasselbe.
- Eine neue Seite ist ein Entwurf. Veröffentlichen geht nur, wenn die übergeordnete
  Seite veröffentlicht ist; eine veröffentlichte Seite lässt sich nicht unter einen
  Entwurf verschieben.
- `[[Titel]]` verlinkt eine andere Seite des Bereichs nach ihrem Titel. Gibt es sie
  nicht, ist der Link als fehlend markiert, und wer Seiten anlegen darf, kann sie von
  dort anlegen.
- Höchstens 16 Ebenen, 200.000 Zeichen Markdown je Seite.

### Vorlagen für neue Seiten

„Neue Seite“ fragt nach einer Vorlage. Mitgeliefert sind Besprechung, Entscheidung, Anleitung
und Projekt, in der Sprache der Oberfläche. Eigene macht, wer die Seite ändern darf: Seite
öffnen, „Weitere Aktionen“ → „Als Vorlage verwenden“. Die Seite bleibt eine gewöhnliche Seite,
die man weiter bearbeitet; im Baum trägt sie ein Zeichen, und der Bereich bietet sie bei
„Neue Seite“ an. „Nicht mehr als Vorlage verwenden“ nimmt das zurück.

Die neue Seite bekommt eine Kopie von Text und Eigenschaften; spätere Änderungen an der Vorlage
ändern sie nicht. Tags und angehängte Dateien kommen nicht mit, ein Bild im Text bleibt eine
Datei der Vorlage. Ist die Vorlage für KI gesperrt, ist es auch die neue Seite. Vorlagen gelten
in ihrem Bereich; Ausfuhr und Einfuhr nehmen das Zeichen nicht mit.

![Der Dialog „Neue Seite“ mit der gewählten Vorlage „Besprechung“](../images/tour/de/60-page-template.webp)

### Seiten beobachten

Das Auge neben dem Titel einer Seite stellt ein, ob man von ihren Änderungen hört: „Nur diese
Seite“ oder „Mit allen Seiten darunter“. Ändert jemand anderes sie, steht es in der „Aktivität“,
mit dem Namen und dem Weg zur Seite; eine neu veröffentlichte Seite darunter zählt dazu. Bis man
den Eintrag gelesen hat, bleibt es bei dem einen, wie oft auch gespeichert wird; ändert man die Seite selbst,
verschwindet er. Eigene Änderungen, Entwürfe und Beiträge in der Diskussion melden sich nicht. Niemand sonst sieht, was
man beobachtet. Es geht in Bereichen, in denen man Mitglied ist oder die allen offen stehen, für
höchstens 200 Seiten; wer einen Bereich nicht mehr lesen darf, hört nichts mehr von ihm.

![Das geöffnete Auge neben dem Titel der Seite: sie wird mit allen Seiten darunter beobachtet](../images/tour/de/61-page-watch.webp)

### Zwei Editoren

Niemand muss Markdown können: **Bearbeiten** und jede neue Seite öffnen den visuellen
Editor. Der Markdown-Editor bleibt für alle, die ihn lieber nehmen: „Weitere Aktionen“ →
**Als Markdown bearbeiten**.

- **Der visuelle Editor** zeigt die Seite so, wie sie aussehen wird. Die Werkzeugleiste
  hat Rückgängig und Wiederholen, fett, kursiv, Überschriften, Listen, Zitate und Code,
  und sie fügt ein, was eine Seite braucht:
  - **Tabelle:** „Tabelle einfügen“ legt eine mit Kopfzeile an; steht der Cursor in einer
    Tabelle, fügt dieselbe Schaltfläche Zeilen und Spalten ein, entfernt sie oder löscht
    die Tabelle.
  - **Link:** auf eine Webadresse, eine E-Mail-Adresse oder eine Seite dieses Wikis, aus
    einer Liste gewählt. Markierter Text wird zum Link; auf einem Link ändert die
    Schaltfläche ihn.
  - **Formel:** mathematische Formeln im Text oder in einer eigenen Zeile. Der Dialog
    nimmt LaTeX und hat Bausteine (Bruch, Wurzel, hoch- und tiefgestellt, Summe, Integral
    …) und eine Vorschau. Ein Klick auf eine Formel öffnet sie zum Ändern, Rücktaste oder
    Entf löscht sie. Gerechnet wird nicht, auch nicht in Tabellen.
  - **Bild und Datei:** vom eigenen Computer oder aus den Anhängen der Seite. Ein Bild
    erscheint im Text, jede andere Datei als Link. Ein Bild einfügen (Strg+V) oder
    Dateien auf den Text ziehen tut dasselbe. Was du einfügst, wird ein Anhang der Seite.
    **Fertig** wartet, bis jede Datei im Text angekommen ist. Bilder in einem aus Word
    kopierten Text kommen nicht mit: füge sie einzeln ein. Ein Bild kann kein Link sein.

  Werkzeugleiste, Statusanzeige und **Fertig** bleiben beim Scrollen oben im Fenster. Auf
  dem Handy ist die Werkzeugleiste eine Zeile, die sich seitlich schieben lässt.
- **Er ist ein gemeinsamer Editor** (dieses Dokument nennt ihn auch Live-Editor): Alle,
  die die Seite so geöffnet haben, sehen die Änderungen der anderen sofort, dazu Namen und Cursor (Name und
  Farbe setzt der Server aus der Anmeldung; niemand kann sich als jemand anderes
  ausgeben oder den Eintrag eines anderen überschreiben). Gespeichert
  wird automatisch (höchstens alle 2 s, spätestens nach 10 s); die Statusanzeige zeigt
  „Synchronisiert“, „Speichert …“ oder „Getrennt“. **Fertig** speichert sofort und
  zeigt danach die Seite so, wie der Server sie hat; kann der Server das nicht
  bestätigen (z. B. API kurz weg), bleibt der Editor offen und sagt das. Leser bekommen
  „Bearbeiten“ nicht. Der Collab-Prozess bestätigt jeder Verbindung jeden
  gespeicherten Stand; solange eine eigene Änderung nicht in einem bestätigten Stand
  steckt, wird beim Verlassen erst gespeichert: Wer innerhalb der App weitergeht (Link,
  Seitenbaum, Zurück), dessen Änderungen speichert der Editor sofort, und gefragt wird
  nur, wenn der Server das nicht bestätigt. Die Frage sagt, warum: Änderungen nicht
  beim Server angekommen (Verbindung unterbrochen), Stand lässt sich nicht speichern
  (Hinweis), oder Speichern nicht bestätigt. Neu laden und Tab schließen können nicht
  warten; der Browser fragt dann mit seiner eigenen Meldung, solange eine Änderung
  nicht bestätigt ist (was beim Server angekommen ist, speichert er beim Trennen
  trotzdem). Ohne eigene Änderung fragt nichts, auch nicht während „Verbindet …“ oder
  des ersten Abgleichs. „Fertig“ wartet auf die Bestätigung.
- **Der Markdown-Editor** zeigt den Text als Markdown mit Vorschau daneben. Speichern mit
  Strg+S, optional mit Änderungstext. Hat jemand anderes dazwischen gespeichert, fragt
  ein Dialog: die eigene Fassung auf den aktuellen Stand setzen und erneut speichern,
  oder verwerfen.
- **Kann der visuelle Editor eine Seite nicht öffnen**, sagt er, warum, und bietet den
  Markdown-Editor an: Die Seite enthält Markdown, das er nicht unverändert zurückschreiben
  könnte, sie ist zu groß, oder die Live-Bearbeitung ist ausgeschaltet oder ausgelastet.
  Kommt die Verbindung nicht innerhalb weniger Sekunden zustande, versucht er es weiter
  und bietet solange den Markdown-Editor an.
- **Generationen:** Speichern im Markdown-Editor, Wiederherstellen einer Version,
  Verschieben und Papierkorb beenden eine laufende Live-Sitzung. Die offenen
  Live-Editoren melden „Die Seite wurde außerhalb der Live-Sitzung geändert“, laden den
  neuen Stand und arbeiten in einer neuen Sitzung weiter. Ein alter Live-Stand
  überschreibt den neuen nie; bis die offenen Editoren das Ende bemerken, vergehen bis zu
  5 s.
- **Text, den der Server nie bestätigt hat** (etwa während einer Unterbrechung getippt),
  geht am Ende seiner Sitzung nicht still verloren: Was sie auch beendet hat, der Editor
  bleibt offen und bietet den Text als Markdown zum Kopieren an. Beim Verlassen wird
  gefragt, bis er kopiert ist.
- Verliert jemand während der Live-Bearbeitung das Schreibrecht (Rolle, Deaktivierung,
  Abmeldung durch einen Administrator), wird seine Verbindung getrennt und sein Editor
  schreibgeschützt; seine ungespeicherten Eingaben werden nicht gespeichert, nur zum
  Kopieren angeboten. Eine normale
  Abmeldung oder abgelaufene Sitzung ist kein Rechteentzug: Was die Person getippt hat,
  wird zuerst gespeichert, dann endet nur ihre Verbindung.

### Versionen, Papierkorb, Tags, Anhänge, Suche

![Die Versionen einer Seite: Version 3 stellt Version 1 wieder her, der Unterschied zu Version 2 rot](../images/tour/de/43-page-versions.webp)

- **Versionen:** Jede Speicherung ist eine Version mit Person, Zeit und Quelle
  (`human`, `collab`, `import`, `restore`, `agent`). Live-Speicherungen derselben Sitzung werden
  über 60 s zu einer Version zusammengefasst. Zwei Versionen lassen sich vergleichen
  (bis 20.000 Zeilen), benennen und wiederherstellen (als neue Version). Die
  Versionsgeschichte sieht nur, wer die Seite bearbeiten darf; Leser sehen nur die
  aktuelle veröffentlichte Fassung, nie Entwurfsstände oder deren Autoren.
- **Papierkorb:** In den Papierkorb gelegte Seiten nehmen ihre Unterseiten mit;
  Wiederherstellen setzt sie ans Ende ihrer Geschwister. Eine Datei, die noch eine andere
  veröffentlichte Seite zeigt, gehört ab dann zu dieser und bleibt dort zu sehen. Zeigen sie
  nur für KI gesperrte Seiten, ist auch die Datei selbst für KI gesperrt und bleibt es nach
  dem Wiederherstellen; am Anhang lässt sich die Sperre aufheben. Eine Datei, die nur noch
  Entwürfe zeigen, bleibt bei der Seite im Papierkorb: Die Entwürfe zeigen sie wieder,
  sobald die Seite wiederhergestellt ist. Eine wiederhergestellte Seite zeigt ihre Dateien
  wieder, auch wenn sie inzwischen mit einer anderen Seite in den Papierkorb gekommen sind.
- **Tags:** Systemweite Tags (Verwaltung → Tags) gibt es in allen Bereichen,
  Bereichs-Tags (Einstellungen des Bereichs) nur dort. Name und Farbe sind änderbar;
  ein gelöschter Tag verschwindet von allen Seiten.
- **Anhänge:** bis 25 MiB, erkannt am Inhalt: PNG, JPEG, GIF, WebP (inline angezeigt),
  PDF, TXT, Markdown, CSV, JSON, HTML, DOCX, XLSX, PPTX, ZIP und was ein Vault enthalten
  kann: SVG, Canvas, Base, MP3, M4A, OGG, WAV, FLAC, 3GP, MP4, MOV, WebM, MKV, AVIF, BMP
  (alle als Download). Als Text
  gilt nur gültiges UTF-8 ohne NUL. Die Regel für HTML: Der Text beginnt nach höchstens
  einem BOM und Leerraum mit `<!doctype html`, `<html`, `<head` oder `<body` (Groß- und
  Kleinschreibung gleich, der Name endet mit Leerraum, `>` oder `/`), und die Datei
  heißt `.html` oder `.htm`; unter einem anderen Namen ist es ein Widerspruch (415
  `attachment.type_mismatch`). Beginnt der Text nicht so, steht aber in den ersten
  1.024 Byte danach eine der Marken `<html`, `<svg`, `<script`, `<!doctype`, `<?xml`,
  `<body`, `<head` oder `<iframe`, wird die Datei abgelehnt (415
  `attachment.type_not_allowed`); nur ein SVG-Bild mit der Endung `.svg` wird angenommen,
  allein zum Herunterladen. Eine
  HTML-Datei muss also ein ganzes Dokument in UTF-8 sein: kein XHTML mit
  `<?xml`-Vorspann und kein Kommentar vor dem Dokument (415
  `attachment.type_not_allowed`, wenn darin oder danach eine Marke steht), keine andere
  Kodierung (UTF-16 oder windows-1252, wie die „Webseite“-Exporte von Word und Outlook:
  415 `attachment.type_not_allowed`); ein Bruchstück wie `<p>…` unter `.html` ist Text
  mit falscher Endung (415 `attachment.type_mismatch`). Die Erkennung ist kein
  Inhaltsfilter: Markup, das kein Dokument öffnet, und Markup nach den ersten 1.024 Byte
  wird als Text gespeichert. Schutz gibt die Auslieferung: Eine HTML-Datei wird nie als
  HTML ausgeliefert und nie in der App angezeigt, immer als `application/octet-stream`
  zum Speichern (`Content-Disposition: attachment`, auch mit `?inline=1`), Text als
  `text/…; charset=utf-8`, alles mit `nosniff` und einer CSP mit `sandbox`. Ein Upload
  sendet das Ereignis
  `attachment.uploaded` (nur IDs; seit M7, für Ereignis-Regeln von Agenten,
  [`AGENTEN.md`](AGENTEN.md)); ein Import sendet keines. Eine veröffentlichte Seite, die
  eine neue Fassung bekommt, wiederhergestellt oder veröffentlicht wird, sendet
  `page.changed` (nur IDs, für dieselben Regeln). Gleiche Inhalte liegen nur
  einmal in der Ablage. Wird der letzte Anhang eines Inhalts gelöscht (auch mit dem
  endgültigen Löschen einer Seite), bleibt die Datei noch 48 Stunden liegen (ein
  Grabstein, `storage_tombstone`); danach entfernt sie der Worker, wenn sie nicht
  wieder benutzt wird. So findet eine laufende Sicherung jede Datei ihres
  Datenbank-Stands (M9). Jede Datei (ein Upload, ein Import, eine Drive-Kopie) wird
  zuerst abgelegt und bekommt dabei einen solchen Grabstein; der Anhang folgt, sobald
  die Datei liegt. So wartet keine Datenbankverbindung auf eine langsame Ablage, und
  auch die Datei eines Uploads, der danach scheitert, geht nach 48 Stunden.
- **Virenscan (optional, seit M9b):** Mit `HERD_CLAMAV_ADDRESS` (`host:port` eines
  `clamd`, den der Betrieb selbst betreibt; Chart `virusScan.clamavAddress`) prüft die
  App jeden Anhang, jeden Wiki-Import (das ganze Archiv) und jeden Skill-Import vor dem
  Speichern; während des Scans hält die Anfrage keine Datenbankverbindung. Hochgeladene
  Sicherungsarchive prüft er nicht ([`SICHERUNG.md`](SICHERUNG.md)). Ein Fund lehnt
  mit 422 `attachment.rejected_by_scan` ab („Die Datei wurde vom Virenscan
  abgelehnt.“). Ist der Scanner nicht erreichbar, antwortet er mit einem Fehler oder
  braucht er länger als 120 s, wird nichts gespeichert: 503
  `attachment.scan_unavailable` (fail closed). `clamd`s `StreamMaxLength` muss
  mindestens so groß sein wie die Import-Grenze (100 MiB), sonst lehnt er große Dateien
  mit einem Fehler ab. Die Metrik `herd_virus_scans_total{outcome}` (`clean`, `found`,
  `failed`) zählt die Ergebnisse; Namen oder Inhalte landen nie in Logs oder Metriken.
  Leer (Standard) prüft nichts. Ein Beispiel-Dienst steht auskommentiert in
  `deploy/compose/compose.yml`.
- **Dateien eines Bereichs:** Der Reiter „Dateien“ zeigt alle Anhänge der Seiten, die jemand
  im Bereich lesen darf, die neuesten zuerst, und filtert nach Namen (Dateien an Entwürfen
  nur für die, die Entwürfe sehen, an Seiten im Papierkorb nie). Autoren legen dort Dateien
  ab, an eine Seite ihrer Wahl oder an die Seite „Ablage“, die mit der ersten losen Datei
  entsteht; eine veröffentlichte Seite dieses Namens (oder „Files“) ganz oben im Baum wird
  stattdessen dazu. Über die Uploads hinaus, die eine Person in der Minute hat
  (`HERD_UPLOAD_RATE_PER_MINUTE`), wartet der Browser so lange, wie der Server es sagt, und
  macht mit derselben Datei weiter: hier, bei den Anhängen einer Seite und bei Dateien im
  visuellen Editor. Meldet sich inzwischen jemand anderes an, auch in einem anderen Tab,
  geht eine wartende Datei nicht mehr hinaus.
- **Suche:** Strg+K (oder das Suchfeld oben) durchsucht Titel und Inhalt
  aller Seiten, die man lesen darf, optional nur im aktuellen Bereich; mit dem
  semantischen Index auch nach Bedeutung ([KI.md](KI.md#suchen-nach-wörtern-und-nach-bedeutung)). Entwürfe findet
  nur, wer sie sehen darf. Erfasst wird der ganze Inhalt, außer wenn PostgreSQL ihn
  nicht in einen Suchindex fasst (über 1 MiB Wortformen, etwa sehr viele verschiedene
  Wörter aus seltenen Schriftzeichen): dann der Titel und vom Inhalt so viel vom Anfang,
  wie hineinpasst (der Trigger `page_search_tsv`, seit M5-Rest). Die Seite wird in jedem
  Fall gespeichert.
- **Import und Export:** „Aktionen für diesen Bereich“ (die drei Punkte) im Kopf des Bereichs. Export als ZIP mit einer
  `.md` je Seite (Front Matter `title`, `status`, `tags`) und den Anhängen; Import
  desselben Formats (Verwalter des Bereichs, bis 100 MiB, 2.000 Einträge). Jede Seite
  lässt sich auch einzeln als `.md` herunterladen. Während ein Export Dateien liest oder
  ein Import sie ablegt, ist keine Datenbankverbindung belegt; die Seiten eines Imports
  erscheinen danach alle auf einmal oder gar nicht. Eine Datei, die das Archiv nicht
  hergibt, wird als `unreadable` übersprungen; kann die Ablage nicht schreiben (etwa bei
  voller Platte), schlägt der Import fehl. Die Datei heißt wie der Bereich; `-obsidian` oder
  `-okf` am Ende nennt die beiden anderen Formen des Exports.
- **Obsidian:** Das ZIP eines Obsidian-Vaults wird importiert, wie es ist, „Für Obsidian
  exportieren (ZIP)“ gibt einen Bereich als Vault heraus, und ein Plugin hält einen Ordner
  und einen Bereich gleich ([OBSIDIAN.md](OBSIDIAN.md)).
- **Open Knowledge Format:** Ein Bereich geht als Paket hinaus, das andere KI-Werkzeuge
  lesen, und ein solches Paket kommt als Seiten an ([OKF.md](OKF.md)).
- **KI-Pflege**: Ein Agent kann das Wiki eines Bereichs aus seinen Quellen pflegen
  ([WIKI-PFLEGE.md](WIKI-PFLEGE.md)).
- **Eigenschaften:** Eine Seite kann Eigenschaften tragen wie eine Notiz
  (`status: aktiv`). Sie kommen mit einer Notiz aus Obsidian, stehen über dem Text und
  werden unter „Weitere Aktionen“ → „Eigenschaften …“ geändert; eine Seite ohne
  Eigenschaften bietet den Eintrag nicht an.
- **Die KI-Sperre geht mit dem Export mit:** Eine für KI gesperrte Seite trägt
  `no_ai: true` im Front Matter, und `_attachments/manifest.json` nennt unter `no_ai` die
  IDs der gesperrten Dateien. In einem Bereich mit der KI-Richtlinie „keine“ gilt jede
  Seite und jede Datei als gesperrt. Ein Import übernimmt diese Sperren und hebt nie eine
  auf. Im Zweifel sperrt er: bei einem `no_ai` mit einem anderen Wert als `false`, bei
  allen Dateien, wenn das Verzeichnis nicht lesbar ist, und bei einer Datei, die das
  Verzeichnis nicht nennt, sobald es Sperren nennt. Wird die eigene Datei einer
  gesperrten Seite übersprungen (etwa weil sie zu groß ist) oder ist sie nicht lesbar,
  kommen ihre Anhänge und die leere Seite für ihre Unterseiten gesperrt an. Das Ergebnis sagt, wie viele Seiten
  und Dateien gesperrt ankamen. Was ein Import unter eine schon gesperrte Seite legt, kommt
  auf jeder Ebene ebenfalls gesperrt an. Ein Export aus der Zeit vor dieser Änderung nennt keine
  Sperren: Prüfen Sie die Seiten nach dem Import selbst.
- **Versionen von Agenten:** Schreibt ein Agent (oder wird sein Vorschlag angenommen),
  hat die Version die Quelle `agent`, den Agenten als Autor, den Lauf (`run_id`) und
  das KI-Kennzeichen (`ai`); die Person, mit deren Rechten der Lauf schrieb, steht
  nicht in der Version.

### Anhänge als Markdown (seit M5-Rest)

Der Worker wandelt Text-, Markdown-, CSV-, HTML-, PDF-, DOCX-, XLSX- und PPTX-Anhänge in
Markdown um, damit die Suche, der KI-Chat und Agenten ihren Text lesen können. Gescannte
Seiten und die Tabellen eines PDFs brauchen die wahlfreie Rolle `convert`
([unten](#pdf--und-office-dateien-die-rolle-convert)); wo der Betrieb sie laufen lässt,
liest sie alle PDF- und Office-Dateien anstelle des Workers. Bilder, ZIP-Dateien und die
alten Formate `.doc`, `.xls` und `.ppt` bekommen keinen Zustand: Anhänge ohne Text.

**Was der Worker allein liest:**

- **PDF:** den Text Seite für Seite und die ausgefüllten Felder eines Formulars. Eine
  Tabelle kommt als Textzeilen an. Eine Seite ohne Text (ein Scan) fehlt.
- **Word:** Überschriften, Listen mit ihren Nummern und Tabellen; nicht den Text, den die
  Änderungsverfolgung gelöscht hat.
- **Excel:** jedes sichtbare Blatt unter seinem Namen als Tabelle, mit den zuletzt
  gespeicherten Werten, Datum und Beträge lesbar: höchstens 2.000 Zeilen und 50 Spalten je
  Blatt. Formeln rechnet die App nicht selbst.
- **PowerPoint:** jede sichtbare Folie unter ihrem Titel, mit Tabellen und Notizen.
- **Was fehlt, wird gesagt:** Wo eine Seite ein Scan ist, ein Diagramm oder eine nicht
  berechnete Formel keinen Text hat oder die Datei mehr Text hat, als die App speichert, ist der Text als
  unvollständig gekennzeichnet. Bilder werden nie beschrieben, Makros und Links einer Datei
  nie ausgeführt oder verfolgt.

- **Zustand:** Jeder solche Anhang bekommt beim Hochladen (auch beim Wiki-Import) einen
  Zustand: `queued` (wartet), `done` (Text gespeichert, höchstens 200.000 Zeichen;
  länger: gekürzt, `truncated`) oder `failed` mit einem Code: `conversion.too_large`
  (größer als `HERD_CONVERT_MAX_BYTES`, 5 MiB; bei PDF und Office größer als 25 MiB, eine
  Office-Datei auch mit mehr als 200 MiB entpackt oder 5.000 Einträgen),
  `conversion.too_costly` (die Umwandlung brauchte mehr als `HERD_CONVERT_CPU_SECONDS`
  Rechenzeit, zweimal so viel Laufzeit oder 1 GiB Adressraum, bei PDF und Office 256 MiB,
  oder ihr Prozess endete anders, etwa an einer beschädigten Datei),
  `conversion.protected` (die Datei verlangt ein Kennwort), `conversion.empty` (kein Text;
  bei einem PDF meist ein Scan),
  `conversion.unavailable` (die Ablage war fünfmal nicht lesbar) oder
  `conversion.error` (fünfmal ein unerwarteter Fehler). Listen von Anhängen nennen den
  Zustand (`conversion`), nie den Text. Anhänge von vor dem Update reiht die
  Aufräumrunde des Workers nach und nach ein (höchstens 200 alle zehn Minuten, bis
  keiner mehr fehlt); danach prüft sie stündlich nach, und sofort, wenn eine Wartung
  endet, sodass auch Dateien, die eine API von 1.1.0 während des Updates gespeichert
  oder eine Wiederherstellung zurückgebracht hat, eingereiht werden.
- **Wann:** Ein Upload weckt die Schleife des Workers sofort; Dateien eines Imports
  nimmt sie beim nächsten Blick (alle 15 Sekunden). Jeder Worker wandelt eine Datei
  zugleich um, in einem eigenen Kindprozess ohne Einstellungen und Geheimnisse; während
  er läuft, hält der Worker keine Datenbankverbindung. Ein Fehler der Ablage und jeder
  unerwartete Fehler werden nach 1, 2, 4 und 8 Minuten wiederholt, der fünfte beendet
  die Datei als `failed`; eine fehlschlagende Datei rückt dabei hinter die anderen, hält
  also keine auf. Sind alle Plätze für Kindprozesse belegt, kommt die Datei nach einer
  Minute wieder dran, ohne Fehlversuch.
- **In der Oberfläche** (M5-Rest Task 6): Die Anhangsliste einer Seite nennt bei
  jeder solchen Datei ihren Zustand in Worten neben einem Zeichen („Text wird lesbar
  gemacht …“, „Text ist lesbar und durchsuchbar“, „… aber gekürzt“, „Umwandlung fehlgeschlagen“
  mit dem Grund: zu groß, zu aufwendig, kein Text, Ablage nicht erreichbar); solange
  eine Datei wartet, fragt die Liste nach, zuerst nach drei Sekunden, dann jedes Mal
  doppelt so lange bis höchstens einmal in der Minute; nach einer fehlgeschlagenen
  Abfrage fragt sie nicht weiter, bis „Erneut versuchen“ oder ein Neuladen wieder eine
  Antwort bringt. Fertige Dateien bieten
  **Vorschau** (der Text wird erst beim Öffnen geladen und wie eine Seite gezeigt, aber
  ohne rohes HTML, ohne `javascript:`-Links, ohne Bilder von anderen Hosts, die nur als
  „[Bild von außen: …]“ erscheinen, ohne Alternativtext als „[Bild von außen]“, ohne
  Sprungmarken an den Überschriften und ohne aufgelöste Wiki-Links oder Erwähnungen;
  geschlossen bleibt nichts vom Text im Browser, erneut geöffnet wird er neu geladen)
  und, wer in einem Bereich Seiten anlegen darf, **Als Seite anlegen** (Bereich,
  Elternseite und Titel, vorbelegt mit dem Bereich und der Seite der Datei und dem
  Dateinamen ohne Endung; der Bereich der Datei steht immer zuerst zur Wahl; angelegt
  wird unter der Elternseite, die das Feld zeigt: solange die Seiten des Bereichs
  laden, wartet die Schaltfläche, und lassen sie sich nicht laden, sagt der Dialog das
  und legt die Seite auf der obersten Ebene an; leer gelassen nimmt der Server den
  Dateinamen; der Dialog sagt vorher, ob die neue Seite für KI gesperrt wird und ob der
  Text gekürzt ist, lässt sich während des Anlegens nicht schließen und sagt danach,
  was angelegt wurde, mit „Seite öffnen“). Mit dem Bearbeitungsrecht der Seite bietet
  eine fehlgeschlagene Datei **Neu umwandeln**. Eine Ablehnung steht in Worten da (ein
  409 beim Neu-Umwandeln mit dem Grund der Umwandlung); ein 409 lädt die Liste neu und
  behält die Eingaben. Auf schmalen Bildschirmen steht der Dateiname in einer eigenen
  Zeile, Größe, Datum und Schaltflächen darunter.
- **Vorschau, „Neu umwandeln“, „Als Seite anlegen“** (M5-Rest Task 4, die API): Wer die Seite einer Datei liest, bekommt mit `GET
  /api/attachments/{id}/markdown` Zustand und, sobald umgewandelt, den Text (eine Datei
  ohne Umwandlung: 404 `attachment.not_convertible`). Mit dem Bearbeitungsrecht der
  Seite stößt `POST /api/attachments/{id}/conversion` (`version`) eine fehlgeschlagene
  Umwandlung neu an (sonst 409 `attachment.conversion_state` oder
  `attachment.conversion_version_conflict`). `POST /api/attachments/{id}/page`
  (`space_id`, optional `parent_id`, `title`) legt aus dem umgewandelten Text einen
  Entwurf an, wo sie Seiten anlegen darf (unsichtbarer Bereich: 404 `space.not_found`;
  noch nicht umgewandelt: 409 `attachment.not_converted`): Titel ist `title` oder der
  Dateiname ohne letzte Endung (Richtungszeichen entfernt, Steuerzeichen und
  Zeilentrenner als Leerzeichen; Verbinder wie in Emoji-Familien oder im Persischen,
  Varianten-Selektoren und neue Emoji bleiben; höchstens 200 Zeichen; leer 422
  `attachment.title_invalid`); gesperrt für KI, wenn die Datei oder ihre Seite gesperrt
  ist oder die KI-Richtlinie ihres Bereichs `none` ist (die Sperre folgt dem Inhalt,
  im Zweifel gesperrt; gelesen, nachdem der Zielbereich für Seitenänderungen gesperrt
  ist); die Version zählt als Import, Erwähnungen im Text benachrichtigen niemanden.
  Jeder Aufruf legt eine neue Seite an; die Datei bleibt an ihrer Seite. Das
  Protokoll nennt bei `attachment.taken_over` nur Kennungen und die Sperre; der
  Eintrag `page.created` der neuen Seite nennt wie bei jeder Seite ihren Pfad, und
  dessen Kürzel kommt aus dem Titel, also meist aus dem Dateinamen (wie bei der
  Übernahme einer Drive-Datei). Wer die Seite der Datei nicht liest (Entwurf ohne Bearbeitungsrecht,
  Papierkorb, fremder Bereich), bekommt dieselbe Antwort wie für eine unbekannte Datei;
  eine Verwalterin außerhalb des Bereichs erreicht sie wie den Download, protokolliert.
- **Suche und Agenten** (M5-Rest Task 5; in der Suche mit Strg+K seit Task 6: eine
  Dateizeile nennt Dateiname, Seite, Bereich und Ausschnitt und öffnet die Seite der
  Datei, „Nur Dateien“ sucht nur in Dateien):
  `GET /api/search` findet umgewandelte Dateien (`type` `file`: Datei-ID, Seite,
  Dateiname, Bereich, Ausschnitt mit `⟦…⟧`) mit Seiten, Nachrichten und Tickets in
  einer Rangfolge; `types=file` sucht nur Dateien, mit Tags (`tag`) kommen
  keine. Gesucht wird im Text, nie im Dateinamen; eine Datei erscheint nur, wo ihre
  Seite erscheinen würde (kein Entwurf ohne Bearbeitungsrecht, kein Papierkorb, kein
  fremder Bereich, mit `space_id` nur dieser). Erfasst wird der ganze Text, außer wenn
  er nahe an das kommt, was PostgreSQL in einen Suchindex fasst (über 3/4 seiner 1 MiB
  Wortformen, bei sehr vielen verschiedenen kurzen Wörtern; der Abstand bewahrt eine
  Wiederherstellung unter einer anderen PostgreSQL-Version vor dem Scheitern): dann nur
  sein Anfang, so viel innerhalb davon bleibt, und der Ausschnitt kommt aus diesem
  Anfang. Eine Suche nur mit ausgeschlossenen Wörtern
  (`-wort`) findet keine Datei (der Suchindex könnte sie nicht bedienen); gewertet
  wird eine Datei erst, wenn feststeht, dass die Person sie sehen darf. Agenten lesen den Text mit `read_attachment`
  ([AGENTEN.md](AGENTEN.md#dateien-lesen-seit-m5-rest)).
- **Betrieb:** Die Einstellungen stehen in
  [KONFIGURATION.md](KONFIGURATION.md#dateien-und-anhänge), samt der Regel für den
  Speicher des Workers (Worker plus ein Kindprozess bei `HERD_CONVERT_MAX_BYTES`:
  gemessen 151 MiB bei 5 MiB, 701 MiB bei 25 MiB; für eine PDF- oder Office-Datei nie mehr
  als 256 MiB). Die Datei wird während der
  Umwandlung nach `HERD_DATA_DIR/tmp` kopiert; im Chart hat der Worker dafür ohne
  gemeinsamen Dateien-Speicher ein `emptyDir` unter `/data`. Mit lokaler Ablage auf
  einem `ReadWriteOncePod`-Speicher kann der Worker die Dateien nicht lesen: ihre
  Umwandlungen enden als `conversion.unavailable` (dafür `ReadWriteMany` oder S3).
  Messwerte: `herd_conversions_total{outcome}` (`done`, `too_large`, `too_costly`,
  `empty`, `unavailable`, `error`, `retried`), `herd_conversion_backlog` (wartende
  Dateien), `herd_conversion_lag_seconds` (wie lange die am längsten wartende schon
  fällig ist); der Alarm `HerdConversionLagging` meldet über 15 Minuten Wartezeit,
  15 Minuten lang. Unerwartete Fehler schreibt das Log als `conversion.unexpected` (nur
  die Fehlerklasse), nie Name oder Inhalt einer Datei.
- **Wie schnell:** Ein Worker wandelte 200 Dateien zu je 200 KiB (Text, Markdown, CSV,
  HTML) in rund 26 Sekunden um und wuchs dabei um 2 bis 3 MiB; jeder Kindprozess
  brauchte rund 16 MiB (gemessen am 18.12.2026,
  [Steckbrief](../STECKBRIEF.md#gemessen-umwandlung-von-anhängen-m5-rest)). Fast die
  ganze Zeit ist der Start der Kindprozesse, einer zur Zeit.

#### PDF- und Office-Dateien: die Rolle `convert`

Den Text von PDF- und Office-Dateien liest der gewöhnliche Worker
([oben](#anhänge-als-markdown-seit-m5-rest)). Für Scans, für Tabellen in PDFs und für
mehrspaltige Seiten gibt es einen gründlicheren Weg: Mit `HERD_CONVERT_DOCLING` reiht die
App PDF-, DOCX-, XLSX- und PPTX-Anhänge in einer eigenen Bahn ein, die nur die Rolle
`convert` nimmt, nie der Worker: ein Prozess in einem eigenen Abbild
(`Dockerfile.convert`, etwa 2 GB) mit [Docling](https://github.com/docling-project/docling)
von IBM. Alles läuft auf der eigenen Maschine; keine Datei geht an einen Dienst außerhalb.

- **Was herauskommt:** Überschriften, Listen und Tabellen als Markdown (ein Blatt einer
  Arbeitsmappe als Tabelle, eine Folie unter ihrem Titel). PDF-Seiten gehen durch
  Doclings Modelle für Seitenaufbau und Tabellen; eine Seite **ohne Text** (ein Scan)
  liest Tesseract, deutsch und englisch (`HERD_CONVERT_OCR`, standardmäßig an: sonst
  endete ein gescanntes PDF als `conversion.empty`). Ebenso eine Seite
  mit kaum eigenem Text (unter 200 Zeichen) und einem Bild, das mindestens 60 % von ihr
  bedeckt: ein Scan mit Stempel oder Seitenzahl. Liest die Texterkennung dort nicht
  jedes Wort genau so, wie es in der Datei selbst steht, steht deren eigener Text vor dem
  erkannten; einige Wörter können also doppelt vorkommen. Jede andere
  Seite mit Text liest die Texterkennung nie, Bilder werden nicht beschrieben, Makros und
  Skripte einer Datei laufen nie. Erkannter Text kann Fehler enthalten; das Original bleibt die Datei selbst.
  Lässt Doclings Tabellenmodell Wörter oder ganze Zeilen einer PDF-Tabelle aus, setzt die
  App sie in ihre Zellen und Zeilen zurück, und wo ihr Platz nicht sicher ist, als Absatz
  hinter die Tabelle; geht das bei einer Tabelle nicht, ist der Text als gekürzt
  gekennzeichnet.
- **Grenzen:** 25 MiB je Datei (`HERD_CONVERT_DOCLING_MAX_BYTES`) und 200 PDF-Seiten,
  Folien oder Blätter, sonst `conversion.too_large`. Eine Word-Datei hat keine
  Seitengrenze, denn Seiten entstehen erst, wenn ein Programm sie umbricht: Größe, Zeit,
  Speicher und die Länge des Textes begrenzen sie. 5 Minuten je Datei
  (`HERD_CONVERT_DOCLING_SECONDS`) und 4 GiB Adressraum
  (`HERD_CONVERT_DOCLING_MEMORY_MB`), sonst `conversion.too_costly`. Ein langes PDF, vor
  allem ein gescanntes, kann mehr als 5 Minuten brauchen (gemessen mit 4 CPUs: 23 bis 37
  Seiten mit Text je Minute, 16 bis 23 gescannte): die Sekunden erhöhen oder der
  Rolle mehr CPUs geben (sie nutzt bis zu 4). Auch eine beschädigte Datei
  und eine mit Passwort enden als `conversion.too_costly`. Lassen sich nur einzelne Seiten
  eines PDFs nicht lesen, werden die übrigen zu Text, und der Text ist als gekürzt
  gekennzeichnet.
- **Versuche:** eine Datei zugleich. Ein Versuch zählt, sobald er beginnt; eine Datei, die
  die ganze Rolle mitreißt, wird darum nach dem fünften aufgegeben (`conversion.error`)
  und kommt nicht endlos wieder. Das Anhalten der Rolle gibt den laufenden Versuch zurück.
- **Was eine bösartige Datei erreicht:** Jede Datei liest ein eigener Kindprozess ohne
  Einstellungen und Geheimnisse in seiner Umgebung. Kennt der Linux-Kernel Landlock (ab 5.13, nicht vom
  Seccomp-Profil des Containers gesperrt), liest das Kind außerdem nur die Programme, die
  Modelle und seine eigene Kopie der Datei und schreibt nur in sein eigenes Verzeichnis;
  ab Linux 6.7 öffnet es auch keine TCP-Verbindung. **Ohne Landlock** sagt die Rolle das
  einmal beim Start (`convert.landlock_missing`) und wandelt trotzdem um; eine Datei, die
  das Kind übernimmt, könnte dann lesen, was die Rolle lesen kann: jeden Anhang, ein
  eingehängtes Datenbankpasswort und über den ersten Prozess des Containers (`tini`) und
  seine Gesundheitsprüfung die Einstellungen der Rolle, darunter den geheimen Schlüssel
  der Ablage. Kennt der Kernel Landlock, lehnt aber die Regeln ab, schreibt die Rolle beim
  Start den Fehler `convert.landlock_refused` ins Log, und jede Datei endet als
  `conversion.too_costly`, bis das behoben ist.
- **Ihr Netz:** Compose stellt die Rolle in ein Netz ohne Weg hinaus (`internal`), in dem
  die Datenbank und die Ablage aus `compose.s3.yml` liegen. Eine S3-Ablage außerhalb
  dieser Dateien liegt jenseits davon und braucht zusätzlich das gewöhnliche Netz und
  damit den Weg ins Internet; die nötigen Zeilen stehen in der
  [Compose-README](../../deploy/compose/README.md#pdf-and-office-files).
  Im Chart ist der Pod **nur mit `networkPolicy.enabled=true`** (standardmäßig aus) und
  einem Clusternetz, das NetworkPolicies durchsetzt, auf Datenbank und Ablage beschränkt;
  sonst erreicht er, was der Cluster ihm lässt.
- **Einschalten:** Compose: `docker compose -f compose.yml -f compose.convert.yml up -d
  --build --wait` in `deploy/compose/` (der erste Bau übersetzt Tesseract und dauert
  einige Minuten; beide Dateien auch bei jedem späteren Befehl nennen; mit
  `compose.s3.yml` oder `compose.roles.yml` kommt `compose.convert.s3.yml` oder
  `compose.convert.roles.yml` dazu). Chart: `convert.docling.enabled=true`. Beide holen
  die zwei festgelegten Modelle (etwa 365 MiB) einmal von huggingface.co, jede Datei an
  ihrem Hash geprüft; ohne Internetzugang holt man sie anderswo mit
  `deploy/scripts/fetch-docling-models.sh`. Ohne die Modelle endet die Rolle mit
  `convert.models_missing` (Exit 5) und wandelt nichts um. Die Aufräumrunde des
  Workers (alle zehn Minuten, je 200 Dateien) übergibt der Rolle, was noch wartet, was der
  Worker nicht lesen konnte, etwa Scans, und was er unvollständig gelesen hat; ein ganz
  gelesener Text bleibt, wie er ist. Nicht im Docker-Server-Stack: Die Rolle braucht
  etwa 5 GiB Speicher neben der App.
- **Ausschalten:** Schon umgewandelte Dateien behalten ihren Text; wartende gehen mit
  der nächsten Aufräumrunde an den gewöhnlichen Worker, der auch neue liest. Der Verzug
  unten steht dann auf 0, damit kein Alarm meldet.
- **Beobachten:** `herd_conversion_docling_backlog` und
  `herd_conversion_docling_lag_seconds`, gelesen vom gewöhnlichen Worker, damit sie auch
  eine fehlende Rolle zeigen; der Alarm `HerdDoclingLagging` meldet über eine Stunde
  Wartezeit, 30 Minuten lang. `herd_conversions_total{outcome}` am eigenen Port der Rolle
  zählt ihre Dateien.
- **Lizenzen:** Docling steht unter MIT, seine Modelle und Tesseract unter Apache-2.0. Das
  Abbild enthält weitere Bibliotheken unter freizügigen Lizenzen, die verlangen, dass
  ihre Texte mitgegeben werden; sie liegen im Abbild unter `/app/licenses/convert/`
  (`INDEX.txt` nennt jede) und stehen zusammengefasst in [`NOTICE`](../../NOTICE). Wer das
  Abbild weitergibt, gibt sie damit mit; mehr ist nicht verlangt, auch nicht bei
  gewerblicher Nutzung.

### Vorschläge (seit M6)

Agenten schreiben Seiten zunächst nicht selbst, sondern schlagen Änderungen vor. Ein
Vorschlag ist entweder eine **Änderung** einer Seite (vorgeschlagener Inhalt, bezogen
auf den Stand der Seite, als er entstand: Basisversion) oder eine **neue Seite** unter
einer Seite oder auf oberster Ebene (Titel und Inhalt). Dazu kommt immer eine kurze
Begründung, die beim Annehmen zum Änderungstext der Version wird.

- **Wer sieht Vorschläge:** wer im Bereich Seiten bearbeiten darf (ab `editor`).
  Leser sehen sie nicht: Ein Vorschlag zeigt unveröffentlichten Inhalt und den
  früheren Stand der Seite, wie Entwürfe und Versionen. Vorschläge zu Seiten im
  Papierkorb sind ausgeblendet. Die Liste je Bereich (`GET
  /api/spaces/{id}/proposals`, Filter `state`) zeigt die neuesten zuerst, ein
  Vorschlag (`GET /api/proposals/{id}`) zeigt den Unterschied zur Basis und, wenn die
  Seite inzwischen geändert wurde, ihren aktuellen Inhalt und den Drei-Wege-Abgleich.
- **Wer entscheidet:** Moderatoren (`page.moderate`) nehmen an oder lehnen ab (mit
  optionaler Begründung); ein Agent entscheidet nie, auch nicht über eigene Vorschläge.
  Jede Entscheidung nennt die `version` des Vorschlags (veraltet: 409).
- **Annehmen** schreibt die Seite wie Speichern im Markdown-Editor: eine neue Version
  (Quelle `agent` bei Vorschlägen von Agenten), eine neue Generation (offene
  Live-Editoren laden neu). Nie in eine Seite im Papierkorb, nie in eine Seite mit
  KI-Sperre, wenn ein Agent den Vorschlag gemacht hat (409 `proposal.page_no_ai`). Eine
  neue Seite entsteht als Entwurf unter ihrer übergeordneten Seite, die noch existieren
  muss (409 `proposal.parent_gone`).
- **Seite inzwischen geändert:** Dann wird nichts übernommen. Die Antwort 409
  `proposal.base_outdated` enthält den Drei-Wege-Abgleich (Basis, Vorschlag, aktueller
  Stand; zeilenweise): bei sauberem Abgleich den zusammengeführten Text, sonst die
  Konfliktstellen. Übernommen wird erst, wenn der Moderator den Text ausdrücklich
  bestätigt (erneut annehmen mit `merged_content` und der aktuellen `page_version` der
  Seite). Hat sich die Seite bis dahin wieder geändert, kommt erneut 409. Texte über
  20.000 Zeilen (zusammen) werden nicht verglichen (`too_large`).
- **Mitteilungen:** Neue Vorschläge erscheinen in der Aktivität der Moderatoren des
  Bereichs (über ihre Mitgliedschaft, direkt oder über eine Gruppe; Administratoren ohne
  Mitgliedschaft nicht), Entscheidungen in der Aktivität einer Person, die selbst
  vorgeschlagen hat. Der Thread der Seite (bei neuen Seiten: der übergeordneten Seite)
  bekommt je Vorschlag und Entscheidung einen Systemeintrag ohne Inhalt. Neue Seiten auf
  oberster Ebene haben keinen solchen Thread: Sie stehen nur in der Liste des Bereichs.
  Live geht jede Änderung als `proposal.changed` (nur Bereich und Vorschlag) an alle,
  die im Bereich Seiten bearbeiten dürfen. In Kanälen erscheint nichts.
- **Einstellung „Schreiben durch Agenten“** (`agent_write_policy`, Einstellungen des
  Bereichs, `space.manage`): `propose` (Voreinstellung, Agenten schlagen vor) oder
  `direct` (Agenten auf Stufe 3 dürfen Seiten mit `update_page` direkt schreiben). Die
  Gedächtnisseite eines Agenten schreibt er in beiden Fällen selbst
  (`update_memory`). Agenten, Stufen und Werkzeuge:
  [`AGENTEN.md`](AGENTEN.md#stufen-und-werkzeugfreigaben).

Vorschläge von Menschen (`human_review`) gibt es noch nicht; der Dienst nimmt sie an,
eine Oberfläche oder Route dafür nicht.

### Prüffrist: veraltete Seiten (seit M7)

Ein Bereich kann eine **Prüffrist** haben (`review_interval_days`, 7 bis 730 Tage;
Voreinstellung: aus). Sie wird in den Einstellungen des Bereichs gesetzt (`PATCH
/api/spaces/{id}` mit der `version` des Bereichs, veraltet: 409; nur wer den Bereich
verwaltet, `space.manage`; `null` schaltet sie aus). Die Änderung steht im
Prüfprotokoll (`space.updated`).

- **Geprüft** ist eine Seite, wenn sie veröffentlicht wird und wenn jemand, der sie
  bearbeiten darf (`page.edit`), sie **als geprüft markiert** (`POST
  /api/pages/{id}/reviewed`, Prüfprotokoll `page.reviewed`). Das Markieren ändert die
  Seite nicht: keine neue Version, `version` und `updated_at` bleiben, es braucht
  keine `version`. Entwürfe lassen sich nicht markieren (409 `page.not_published`);
  eine Seite, die man nicht sieht, antwortet 404 `page.not_found`. Seiten, die vor M7
  veröffentlicht wurden, gelten als zuletzt bei ihrer Veröffentlichung geprüft.
- **Fällig** ist eine veröffentlichte Seite außerhalb des Papierkorbs, wenn seit ihrer
  letzten Prüfung die Frist vergangen ist, gezählt in ganzen UTC-Tagen: am Tag D
  geprüft, bei 30 Tagen fällig ab 0 Uhr UTC am Tag D + 30, gleich zu welcher Uhrzeit.
  Nie fällig sind Entwürfe, Seiten im Papierkorb, Seiten in Bereichen ohne Frist und
  das Gedächtnis von Agenten (die Gedächtnisseiten und die Ordner `_agenten/…`).
- **Anzeige:** Eine fällige Seite trägt das Kennzeichen „Prüfung fällig“ (an der Seite
  und im Seitenbaum) und nennt, wann sie zuletzt geprüft wurde; wer sie bearbeiten darf,
  sieht „Als geprüft markieren“. Der Seitenbaum hat den Filter „Nur Seiten mit fälliger
  Prüfung“. In der API hat jede Seite `reviewed_at` und `review_due`, die Einträge des
  Seitenbaums `review_due`; der Baum filtert mit `?review_due=true` (paginiert wie der
  Baum, nur was man sieht).
- **Täglicher Durchlauf im Worker:** Die Fälligkeits-Schleife des Workers (dieselbe,
  die Aufgaben auslöst, alle 5 Sekunden) geht einmal je UTC-Tag durch jeden Bereich mit
  Frist und meldet jede fällige Seite **einmal je Frist** mit dem Ereignis
  `page.review_due` (nur IDs). Bleibt eine Meldung unbeantwortet, kommt die nächste
  erst nach einer weiteren Frist; Markieren oder Veröffentlichen setzt die Uhr zurück.
  Ein Bereich wird immer nur von einem Worker bearbeitet (Sperre auf der Zeile des
  Bereichs, andere Worker überspringen ihn), in Schritten von höchstens 100 Seiten je
  Transaktion; erst nach dem letzten Schritt ist er für den Tag erledigt
  (`space.review_checked_on`). **Höchstens 20 Seiten je Bereich und Tag** werden
  gemeldet, die am längsten nicht geprüften zuerst; die übrigen folgen an den nächsten
  Tagen. Wer einem Bereich mit vielen alten Seiten zum ersten Mal eine Frist gibt,
  bekommt also nicht alle Meldungen auf einmal; der Filter des Seitenbaums zeigt
  trotzdem sofort jede fällige Seite. Scheitert der Schritt eines Bereichs, übergeht
  der Worker ihn für den Rest der Runde und versucht es in der nächsten wieder. Das gilt bei beliebig vielen Worker-Replikas genau
  einmal. Wird die Frist geändert, schaut der nächste Durchlauf sofort wieder hin: Eine
  kürzere Frist macht Seiten noch am selben Tag fällig.
- **Mitteilung:** Zu jedem `page.review_due` bekommt der Thread der Seite einen
  Systemeintrag „Prüfung fällig“ ohne Inhalt, und die Moderatoren des Bereichs (über
  ihre Mitgliedschaft, direkt oder über eine Gruppe; Administratoren ohne Mitgliedschaft
  nicht) bekommen einen Eintrag in ihrer Aktivität (Grund `review_due`), nur wenn sie
  die Seite sehen. Ist die Seite inzwischen geprüft oder im Papierkorb, entsteht nichts.
  In Kanälen erscheint nichts. Ereignis-Regeln für Agenten können auf `page.review_due`
  reagieren ([`AGENTEN.md`](AGENTEN.md#aufgaben-agenten-arbeiten-ohne-anstoß-seit-m7)),
  etwa um eine fällige Seite zusammenzufassen oder zu prüfen; der Agent liest sie mit
  seinen eigenen Rechten.
- **Betrieb:** `herd_wiki_review_reminders_total` zählt die gemeldeten Seiten,
  `herd_wiki_review_spaces_unchecked` die Bereiche, die der Durchlauf heute noch nicht
  gesehen hat (tagsüber 0; bleibt die Zahl stehen, läuft kein Worker oder der Durchlauf
  scheitert: `automations.pass_failed` im Log). Gemessen (Steckbrief, lokal): 10.000
  fällige Seiten in 10 Bereichen meldet ein Worker in rund 6 s; die Einträge und
  Aktivitäten dazu arbeitet die Outbox in knapp 3 Minuten ab.
- **Rolling Update:** Ein Pod des vorigen Release, der eine Aktivität mit Grund
  `review_due` liest, scheitert daran, bis er ersetzt ist (wie bei anderen neuen
  Gründen eines Release).

## Grenzen der Markdown-Abbildung im Live-Editor

Markdown ist das gespeicherte Format; der Live-Editor arbeitet auf einem Dokumentbaum
(Tiptap/Yjs), den der Collab-Prozess beim Speichern wieder in Markdown schreibt. Der
Markdown-Editor speichert genau, was dasteht. Im Live-Editor gilt:

- **Darstellbar und bearbeitbar:** Überschriften, Absätze, fett, kursiv,
  durchgestrichen, Inline-Code, Links (nur `http`, `https`, `mailto` und relative
  Ziele), Bilder, Aufzählungen, nummerierte Listen, Aufgabenlisten (auch
  verschachtelt), Zitate, Codeblöcke, Tabellen, Trennlinien, Wiki-Links `[[Titel]]`.
- **Links beim Tippen:** Zum Link wird beim Tippen oder Einfügen nur, was mit
  `http://`, `https://` oder `www.` beginnt, wie die Seitenansicht es verlinkt;
  Dateinamen und Wörter mit Punkt (`README.md`, `app.py`, `example.com`) bleiben Text.
  Die Link-Schaltfläche der Werkzeugleiste verlinkt jeden Text und ergänzt bei einer
  Adresse ohne `https://` dieses. Einen Link nimmt „Link entfernen“ daneben wieder weg (der
  Text bleibt); aus dem Text erreicht man sie mit Umschalt+Tab.
- **Formeln** stehen im Markdown wie bei GitHub und GitLab: im Text als Code zwischen
  zwei Dollarzeichen (`` $`x^2`$ ``), in einer eigenen Zeile als Codeblock mit der Sprache
  `math`. Nur das ist eine Formel; Beträge wie „5 $ und 10 $“ und die Schreibweise
  `$x^2$` bleiben Text. Der Export enthält dieselbe Schreibweise; in Nachrichten und
  Tickets erscheint sie als Code. Was die Anzeige (KaTeX) nicht versteht, steht als
  Quelltext da, ebenso eine Formel über 5.000 Zeichen, eine mit eigenen Definitionen
  (`\def`, `\newcommand` und Ähnliches), eine sehr tief verschachtelte und auf einer Seite
  mit sehr vielen Formeln (etwa 900 kurzen) alle weiteren. So kann keine Formel den Browser
  aufhalten; sie malt auch nicht über die Seite um sie herum. Eine Formel, aus einer Seite
  kopiert, wird im visuellen Editor wieder zur Formel, im Markdown-Editor zu ihrem
  Quelltext; ein Doppelklick wählt sie ganz aus.
- **Unverändert durchgereicht:** Was der Editor nicht darstellen kann (rohes HTML,
  Referenzlinks, Fußnoten, verlinkte Bilder und Ähnliches), erscheint dort als
  Codeblock und wird beim Speichern genau so zurückgeschrieben, wie es kam. Ebenso jeder
  Block, den der Editor sonst anders zurückschreiben würde, als er gemeint war.
- **Umgeschrieben, aber gleichbedeutend:** Nach einer Live-Speicherung kann das Markdown
  anders aussehen als vorher: Tabellen stehen kompakt (eine Leerstelle um jede Zelle,
  kein Auffüllen auf Spaltenbreite), Listen- und Hervorhebungszeichen werden
  vereinheitlicht (`*` → `-` bei Listen, `*kursiv*` → `_kursiv_`, `__fett__` →
  `**fett**`; folgt eine Liste direkt auf eine andere, nimmt sie das andere Zeichen,
  damit es zwei bleiben), Setext- werden ATX-Überschriften, eingerückter Code wird zum
  Codeblock mit Zäunen, lockere Listen werden eng, wo der Inhalt das zulässt, benannte
  Zeichen wie `&copy;` stehen als Zeichen (`©`), Adressen im Text als `<https://…>` bzw.
  `<name@example.org>`, Zeichen mit Markdown-Bedeutung im Text werden maskiert (aus
  `[x]` wird `\[x\]`, Wiki-Links ausgenommen). Die Seitenansicht zeigt danach dasselbe;
  der Diff der Versionen zeigt die Schreibweise als Änderung, aber erst, wenn jemand
  live etwas geändert hat. Offene Vorschläge zu dieser Seite muss danach vielleicht
  jemand von Hand zusammenführen, denn sie werden Zeile für Zeile verglichen.
- **Wiki-Links** `[[Titel]]` gelten nur im Text, wie die Seitenansicht sie liest: in
  Code, Codeblöcken und in Link-Texten sind sie keine. Ein `(` direkt nach `]]` wird
  maskiert, damit kein Link daraus wird.
- **Tabellen** sind, wie GFM sie kennt: Zellen halten eine Zeile Text (Markdown hat
  keine Zeilenumbrüche in Zellen), Enter, Umschalt+Enter und Strg+Enter fügen dort
  nichts ein. Wird in eine Zelle mehr als eine Zeile eingefügt (Text, Absätze, Zeilen
  oder Spalten einer Tabellenkalkulation), kommt alles in diese Zelle, Zeilen und
  Tabulatoren durch je ein Leerzeichen getrennt; die Tabelle bleibt eine. Die erste Zeile ist die Kopfzeile. Jede Zeile ist so breit wie die
  breiteste: eine kürzere bekommt leere Zellen am Ende, und hat eine Zeile mehr Zellen
  als die Kopfzeile, bekommt die Kopfzeile leere Zellen am Ende (jede Zelle bleibt über
  ihrer Überschrift; die Seitenansicht zeigte die überzähligen Zellen nicht).
  Verbundene Zellen gibt es nicht: eine eingefügte Tabelle mit `colspan`/`rowspan` wird
  vorher aufgeteilt, der Inhalt steht in der ersten Zelle. Eine Spalte hat eine
  Ausrichtung, die ihrer Kopfzelle; eine mit Tab angefügte Zeile übernimmt sie.
- **Bilder** stehen im Text wie in Markdown; `![Alt](adresse)` getippt wird zum Bild.
  Wie Links nur mit `http`-, `https`- und relativen Adressen, wie die Seitenansicht sie
  zeigt: ein eingefügtes oder getipptes Bild aus `blob:`, `file:` oder `data:` nimmt der
  Editor nicht an, und ein solches Bild im gespeicherten Markdown erscheint als
  Codeblock (die Seitenansicht zeigt es nicht). Schickt ein anderer Client trotzdem ein
  solches Bild in den gemeinsamen Stand, lädt der Editor es nicht (er zeigt nur die
  Stelle), und speichern lässt sich dieser Stand nicht. **Geladen werden nur Bilder
  dieser App** (die Adresse eines Anhangs, wie „Markdown kopieren“ sie gibt): Der Browser
  darf keinen anderen Server fragen, so erfährt niemand sonst, wer die Seite liest. Ein
  Bild mit einer `https`-Adresse eines anderen Servers zeigt die Seitenansicht als
  seinen Text mit einem Link, „[Bild von außen: …]“; im Live-Editor erscheinen nur die
  Stelle und der Alternativtext. Soll es in der Seite stehen, hängen Sie die Datei an
  und nehmen deren Adresse.
- **Speicherprüfung:** Vor jeder Live-Speicherung liest der Collab-Prozess das Markdown,
  das er schreiben will, wieder ein und vergleicht es mit dem Dokument im Editor;
  außerdem muss es die Prüfung beim Öffnen (unten) bestehen. Fällt eine der beiden
  durch, wird dieser Stand nicht gespeichert: das zuletzt gespeicherte Markdown bleibt,
  `herd_collab_saves_total{result="unrepresentable"}` zählt mit, und alle im Editor
  sehen einen Hinweis („Der aktuelle Stand lässt sich so nicht als Markdown
  speichern …“), die Sitzung läuft weiter. Der Hinweis nennt die Art der Ursache
  (würde als Markdown anders gelesen; ließe sich live nicht wieder öffnen; Aufbau
  ungültig) und, soweit die Prüfung es weiß, den Block (Nummer und Textanfang): den
  ersten, der auch allein durchfällt, sonst die ersten zwei Nachbarn, die nur zusammen
  durchfallen. Bei „würde anders gelesen“ nennt er, wenn bekannt, die Art (Code mit
  Backslash in einer Tabellenzelle; eine Adresse, die die Seite anders verlinkt; eine
  Liste, die als anderer Block gelesen würde) mit einem passenden Beispiel, sonst keins.
  Wer den Editor so verlässt, wird gefragt.
  Sobald ein späterer Stand gespeichert ist, verschwindet der Hinweis. Bekannter Fall:
  Code in einer Tabellenzelle mit einem Backslash direkt vor `|` (GFM liest `\|` dort
  als maskierten Strich und `\\|` als Zellenende; kein Markdown sagt das). Geprüft
  wird das mit erzeugten Dokumenten (`collab/test/generative.test.mjs`, 2.000 je Lauf;
  ein Lauf über 20.000 fand nach den Korrekturen keinen weiteren Fall).
- **Sicherheitsnetz:** Bevor eine Seite live geöffnet wird, liest der Collab-Prozess
  ihr Markdown mit demselben Parser wie die Seitenansicht (micromark mit GFM), wandelt
  es in den Editor und zurück und vergleicht beide Syntaxbäume (Leerraum innerhalb von
  Text und eng/locker bei Listen zählen nicht). Weichen sie ab, wird der betroffene
  Block als Codeblock unverändert durchgereicht; geht auch das nicht, öffnet der
  Live-Editor die Seite nicht (Close-Code 4422) und bietet den Markdown-Editor an. Das
  betrifft nur Ausgefallenes, etwa einen eingerückten Codeblock direkt vor einer mit 0
  beginnenden nummerierten Liste aus HTML. Als Codeblock bleiben unter anderem
  nummerierte Aufgabenlisten (`1. [ ] …`), die der Editor nicht kennt, und Listen, die
  Aufgaben und gewöhnliche Punkte mischen (`- [ ] eins` / `- zwei`): Der Editor hat
  dafür zwei Listenarten, aus einer Liste würden zwei. Eine Listenart mit wahlweisem
  Kästchen würde das beheben, ist aber eine Änderung am gespeicherten Live-Format und
  steht noch aus. Ebenso bleiben fettgedruckte oder verlinkte Bilder Codeblöcke.
- **Öffnen ohne Ändern ändert nichts:** Wer den Live-Editor öffnet und ohne Eingabe
  wieder schließt, erzeugt weder eine Version noch ein anderes Markdown. Auch eine
  Änderung, die wieder zurückgenommen wurde, lässt das gespeicherte Markdown, wie es war.
  Dafür lässt der Collab-Prozess den Editor des Browsers ohne Oberfläche über das
  Dokument laufen, bevor er es ausliefert (`collab/settle.mjs`): was dessen Erweiterungen
  beim Laden ändern würden (Tabellen ausgleichen, Adressen verlinken …), steckt schon im
  ausgelieferten Dokument, sofern es die Bedeutung nicht ändert; sonst wird der Block
  ein Codeblock bzw. ein gespeicherter Live-Stand nicht geöffnet (4422). Als letztes Netz
  schickt der Browser keine Änderung, die nicht aus einer Eingabe stammt (Tastatur,
  Einfügen, Ziehen, Werkzeugleiste): Ändert sein Editor das Dokument trotzdem von
  selbst, beendet er die Sitzung mit dem Hinweis, dass er die Seite nicht unverändert
  darstellen kann, und meldet das (`herd_collab_load_mutations_total`, soll 0 sein).
- **Leerraum:** Mehrere Leerzeichen, Leerzeichen am Zeilenanfang und leere Absätze zeigt
  der Editor, die Seitenansicht nicht: Markdown fasst sie zusammen, und die
  Speicherprüfung vergleicht, was die Seitenansicht zeigt.
- **Adressen ohne Leerzeichen danach:** Eine Adresse, die direkt am Ende eines Absatzes,
  mitten in einem Wort oder mit einem Satzzeichen direkt danach getippt wird
  (`(https://example.org/x).`), und eine E-Mail-Adresse sind im Editor Text, auf der
  Seite aber ein Link (GFM verlinkt sie). Beim nächsten Öffnen zeigt auch der Editor den Link, und die
  nächste Speicherung schreibt `<https://…>`. Markdown kann „nicht verlinkt“ dort nicht
  ausdrücken (`collab/autolink.mjs`).
- **Nicht vorhanden:** Unterstreichen (kein Markdown dafür), eigene Größen oder
  Farben, eingebettete Inhalte.
- Ein Live-Zustand hat höchstens 5 MiB und 200.000 Zeichen Markdown, ein
  WebSocket-Frame höchstens einen ganzen Zustand (5 MiB + 64 KiB: wer einer Seite
  beitritt, bekommt den Zustand in einer Nachricht; die API reicht genau so viel durch
  wie der Collab-Prozess annimmt, beide aus derselben Zustandsgrenze). Eine Seite, deren
  Zustand schon beim Öffnen darüber läge, öffnet der Live-Editor nicht (4413). Nahe der Grenze misst der Collab-Prozess vor jeder
  Änderung genau, wie groß die Seite damit würde (höchstens einmal je Sekunde und
  Seite; eine weitere Änderung in derselben Sekunde wartet bis zur nächsten Messung);
  eine Änderung darüber wird abgelehnt, nur für die Person, die sie geschickt hat
  (4413), die anderen arbeiten weiter. Größere Seiten bearbeitet man im
  Markdown-Editor; der Live-Editor sagt das dann.
- **Große Seiten:** Das Öffnen und die Speicherprüfung einer Seite von 200.000 Zeichen
  dauern einige Sekunden. Sie laufen in eigenen Threads des Collab-Prozesses
  (`HERD_COLLAB_CHECK_WORKERS`, Standard 1), damit alle anderen Live-Seiten
  währenddessen flüssig bleiben; bereits geprüfte Blöcke werden nicht erneut geprüft.
  Ein Thread prüft eine Seite nach der anderen; wartende Prüfungen kommen nach Größe
  dran, die kleinste zuerst, damit eine kleine Seite nicht hinter großen wartet. Eine
  große Prüfung wird höchstens viermal überholt, dann ist sie dran (sie wartet also nie
  endlos). Jeder dieser Threads hat höchstens 192 MB Heap (im Speicherlimit
  eingeplant, siehe „Speicher des Collab-Prozesses“). Braucht eine Prüfung mehr, endet
  nur diese Prüfung, und sie wird nicht wiederholt: Die Seite ist dann zu groß für die
  Live-Bearbeitung (4413, Markdown-Editor), bzw. ein solcher Stand wird nicht
  gespeichert und alle sehen den Hinweis (Ursache unbekannt). Der Thread wird ersetzt,
  und die Prüfungen, die auf ihn warteten, laufen auf dem neuen; andere Seiten merken
  davon nur die Wartezeit. Jeder weitere Thread braucht bis zu rund 250 MB mehr.
- **Zeitlimit der Prüfung:** Eine Prüfung darf höchstens
  `HERD_COLLAB_CHECK_TIMEOUT_SECONDS` dauern (Standard 10). Danach wird ihr Thread
  beendet und ersetzt, wie beim Speichermangel: Beim Öffnen ist die Seite „zu groß oder
  zu aufwendig“ für die Live-Bearbeitung (4413, Markdown-Editor, nichts gespeichert,
  dieselbe Seite wird danach sofort abgelehnt, ohne neue Prüfung); beim Speichern wird
  der Stand nicht gespeichert, und alle sehen den Hinweis „Prüfung hat zu lange
  gedauert“. Die Prüfungen, die warteten, laufen auf dem neuen Thread; eine kleine Seite
  wartet so höchstens das Zeitlimit und den Start eines Threads (gemessen: Limit + rund
  0,3 s). Solange die Seite einer Verbindung noch geöffnet wird, schließt der
  Collab-Prozess sie nicht wegen des Handshake-Timeouts (10 s), höchstens zwei Zeitlimits
  länger. Aufwendig sind vor allem sehr viele Hervorhebungen in einem einzigen Absatz:
  Der Markdown-Parser (micromark, wie in der Seitenansicht) braucht dafür Zeit, die mit
  ihrer Zahl quadratisch wächst (40.000 `*a*` in einem Absatz: rund 8 s je Lesen, das
  Öffnen liest die Seite mehrmals).
- **Speicher des Collab-Prozesses:** Eine live geöffnete Seite kostet den
  Collab-Prozess ein Vielfaches ihres gespeicherten Umfangs. Gemessen (RSS, ein
  Prüf-Thread, 1 bis 12 Seiten zugleich geöffnet): 190.000 Zeichen Text rund 18 MB je
  Seite, 5.000 Tabellenzellen rund 25 MB, 9.600 Zellen rund 45 MB; dazu einmal der
  Prozess mit leerem Prüf-Thread (rund 130 MB) und der Prüf-Thread nach einer großen
  Prüfung (bis rund 250 MB, sein Heap ist auf 192 MB begrenzt). Der Collab-Prozess
  schätzt je geladener Seite 0,5 MB + 30 × Bytes des Live-Zustands + 3 KB je
  Tabellenzelle (etwas über dem Gemessenen; vor dem Laden aus dem gespeicherten Zustand
  oder 4 Bytes je Markdown-Zeichen + 100 je Zelle) und lädt keine weitere Seite, wenn
  die Summe `HERD_COLLAB_MEMORY_BUDGET_MB` (Standard 400) überschritte: Wer sie dann
  öffnet, sieht „Der visuelle Editor ist gerade ausgelastet … Versuche es gleich noch
  einmal, oder bearbeite die Seite im Markdown-Editor“ (Close-Code 4507; der Browser
  verbindet sich nicht von selbst neu, „Neu laden“ und der Markdown-Editor werden
  angeboten; gespeichert wird nichts). Die erste Seite wird immer geladen. Verlässt die
  letzte Person eine Seite, wird sie entladen, sobald gespeichert ist, und ihre
  Schätzung freigegeben. Metriken am Port des
  Collab-Prozesses (`/metrics`, im Chart über den ServiceMonitor; in Rolle `all` am
  internen Port 9090 der App mit ausgegeben): `herd_collab_memory_estimate_bytes`,
  `herd_collab_memory_budget_bytes`, `herd_collab_memory_refusals_total`,
  `herd_collab_documents`.
  **Faustregel für das Speicherlimit:** Limit ≥ (130 MB + 250 MB × Prüf-Threads +
  Budget) / 0,8. Mit den Standards (ein Thread, Budget 400) sind das 975 MB: Chart und
  `compose.nodes.yml` setzen 1Gi. Wer das Budget erhöht, erhöht das Limit mit.
  In Rolle `all` (Compose mit einem Container) ist der Collab-Prozess ein Kindprozess;
  endet er (etwa weil der Kernel ihn wegen Speichermangels beendet), beendet sich die
  ganze App mit Code 3, und der Orchestrator (`restart: unless-stopped`, Kubernetes)
  startet sie neu. Das ist gewollt: Ohne Collab-Prozess wäre die Live-Bearbeitung
  still aus.
- **Tabellenzellen:** Die Tabellen einer Seite dürfen live zusammen höchstens 5.000
  Zellen haben (jede Zelle kostet im Live-Zustand rund hundert Bytes und im Speicher des
  Collab-Prozesses rund 1,5 KB, solange die Seite offen ist; die Prüfung sehr großer
  Tabellen sprengte den Thread, und wenige offene Seiten mit 9.600 Zellen brachten den
  Prozess über 512 MiB). Größere Tabellen bearbeitet man als Markdown-Quelltext im
  Markdown-Editor. Gezählt wird vor jeder Prüfung, ohne
  Thread: Eine Seite darüber öffnet der Live-Editor nicht (4413, „zu groß“, mit dem
  Angebot des Markdown-Editors); ein Stand darüber wird nicht gespeichert, alle sehen
  „zu groß für die Live-Bearbeitung“ mit dem betroffenen Block, und die Sitzung läuft
  weiter, damit man Zeilen wieder herausnehmen kann. Im Markdown-Editor gilt nur die
  Grenze von 200.000 Zeichen.
- **Abmelden:** Eine offene Live-Verbindung endet mit der nächsten Prüfung, also bis zu
  5 s nach dem Abmelden; was in diesen Sekunden noch ankommt, wird unter dem Namen der
  Person gespeichert. Sie hatte das Recht dazu (sonst wäre es ein Rechteentzug und
  würde verworfen); das ist so entschieden (Prüfung M2, S9).

## Berechtigungen des Collab-Prozesses

Das Sitzungs-Cookie verlässt die API nicht (seit M9, R14). Nach ihren Prüfungen stellt
die API für jede Live-Verbindung eine eigene, kurzlebige Berechtigung aus
(`herd_cg_…`, 256 Bit Zufall) und reicht nur sie dem Collab-Prozess weiter
(`Authorization: Bearer`). Sie gilt für genau eine Seite und eine Generation:

- **Was sie erlaubt:** Laden, Speichern und Prüfen dieser Seite in dieser Generation
  über die interne API, als die Person, deren Anmeldung sie ausgestellt bekam, und nur,
  solange diese die Seite bearbeiten darf. Für eine andere Seite oder eine andere
  Generation wird sie nicht gefunden. Ein kompromittierter Collab-Prozess erreicht so
  nur die Seiten, die gerade offen sind, und keine Anmeldung; mit einer erfundenen oder
  fremden Berechtigung beendet er auch keine Generation.
- **Ablauf:** zehn Minuten; jede Prüfung des offenen Dokuments (alle 5 s) verlängert
  sie. Läuft sie ab (etwa weil die API länger als zehn Minuten nicht erreichbar war),
  wird die Verbindung mit 4403 getrennt und der Editor verbindet sich nicht von selbst
  neu („Neu laden“).
- **Abmelden** ist weiterhin kein Rechteentzug: Neue Verbindungen nimmt die
  Berechtigung nicht mehr an, aber was die Person getippt hat, wird unter ihrem Namen
  gespeichert (bis die beendete Anmeldung nach einer Stunde aufgeräumt ist).
- **Mit der Anmeldung:** Wird eine Anmeldung gelöscht (Abmeldung durch einen
  Administrator, Deaktivierung, Passwortänderung, eine Stunde nach Abmeldung oder
  Ablauf), verliert jede ihrer Berechtigungen sofort jede Wirkung. Die Zeile bleibt
  noch bis eine Stunde nach dem Ablauf stehen, nur damit die Prüfung erkennt, dass
  ungespeicherte Änderungen über sie kamen, und die Generation beendet. Abgelaufene
  Berechtigungen räumt die API beim Ausstellen neuer in Stapeln auf.
- **Nach einer Wiederherstellung** gilt keine Berechtigung mehr (der Schritt nach dem
  Einspielen löscht sie mit den Sitzungen).
- Gespeichert wird nur der SHA-256 (`collab_grant`). Die Berechtigung steht in keinem
  Log, keiner URL, keinem Audit-Eintrag und keiner Fehlermeldung; die interne API
  nimmt sie beim Laden im Kopf `X-Herd-Grant`, sonst im Rumpf.
- Die Grenzen je Anmeldung (3 Verbindungen je Seite, 10 insgesamt) zählt der
  Collab-Prozess über eine undurchsichtige Kennung der Anmeldung (`session_ref`), die
  ihm die API zur Berechtigung nennt; mit ihr kann er nichts tun.
- Es gibt keine Übergangsschicht für ältere Collab-Prozesse: API und Collab-Prozess
  kommen aus demselben Image und werden zusammen ausgerollt; ein Collab-Prozess, der
  noch Cookies erwartet, lehnt jede Verbindung mit 4401 ab, bis er ersetzt ist.

### Internes Token wechseln

Der Collab-Prozess weist sich bei der internen API zusätzlich mit `HERD_INTERNAL_TOKEN`
aus. Es lässt sich ohne Ausfall wechseln (seit M9b): Die API nimmt während des Wechsels
auch `HERD_INTERNAL_TOKEN_PREVIOUS`, der Collab-Prozess sendet immer nur
`HERD_INTERNAL_TOKEN`.

1. Neues Token erzeugen (`openssl rand -hex 32`). Bei der API das alte als
   `HERD_INTERNAL_TOKEN_PREVIOUS` (oder `…_PREVIOUS_FILE`) und das neue als
   `HERD_INTERNAL_TOKEN` setzen und die API-Prozesse neu starten; sie nehmen beide.
2. Die Collab-Prozesse mit dem neuen `HERD_INTERNAL_TOKEN` neu starten.
3. `HERD_INTERNAL_TOKEN_PREVIOUS` entfernen und die API-Prozesse noch einmal neu
   starten; das alte Token gilt dann nicht mehr.

Im Chart steht das Token im Secret `collab.internalToken.existingSecret` (oder dem
erzeugten `<release>-internal-token`) unter `token`; für den Wechsel kommt das alte unter
den Schlüssel `previous` (optional, nur die API-Pods lesen ihn), dann folgen ein Neustart
der API- und der Collab-Pods (`kubectl rollout restart`) und das Entfernen von
`previous`. In Rolle `all` (Compose) startet der eine Prozess beide Seiten zugleich neu;
dort genügt es, das Token zu ersetzen.

## Mehrere Collab-Instanzen (seit M9b)

Der Collab-Prozess hält das Live-Dokument einer Seite im Speicher. Damit mehrere
Collab-Prozesse nebeneinander laufen können (Chart `collab.replicas`, Compose
`compose.nodes.yml` mit `collab-a` und `collab-b`), wird **jede Seite in PostgreSQL an
genau eine Instanz gebunden** (Plan M9, Entscheidung 17; ohne Redis):

- **Anmelden:** Jede Instanz wählt beim Start eine eigene Kennung und meldet sich alle
  5 s bei der internen API (`POST /internal/collab/instances`) mit der Adresse, unter der
  die API sie erreicht: `HERD_COLLAB_ADVERTISE_URL` (`ws://host:port`, ohne Pfad; Pflicht,
  ohne sie startet der Prozess nicht). In Rolle `all` setzt die App selbst
  `ws://127.0.0.1:<HERD_COLLAB_PORT>` (eine Instanz, der Kindprozess); das Chart nimmt
  die Pod-IP (`ws://$(HERD_COLLAB_POD_IP):1234`, Downward-API); in Compose der Name des
  Containers. Eine Instanz, die 15 s schweigt, gilt als weg (gemessen an der Uhr des
  Datenbankservers, so dass API-Knoten mit abweichender Uhr sich einig sind); nach einer Stunde Schweigen
  räumt die Fälligkeits-Schleife ihre Zeile auf (`collab_instance`).
- **Binden:** Das Relay der API schickt jede Verbindung einer Seite an ihre Besitzerin
  (`collab_page_owner`). Hat die Seite keine gültige Besitzerin (Bindung abgelaufen oder
  Instanz weg), bindet es sie an die lebende, nicht auslaufende Instanz mit den
  wenigsten Seiten und erhöht dabei die `epoch` der Seite atomar. Die Bindung gilt 30 s
  und wird mit jedem Aufruf der Besitzerin verlängert (die Prüfung jedes offenen
  Dokuments alle 5 s). So landen alle Bearbeitenden einer Seite in einer Instanz, und die
  Speicherlogik (Generationen, Rechte je Sitzung, Zusammenfassen der Versionen) bleibt,
  wie sie ist.
- **Schutz vor zwei Schreibenden:** Laden, Speichern und Prüfen nennen die Instanz,
  Speichern und Prüfen dazu die `epoch`, mit der sie die Seite geladen hat. Wer nicht
  (mehr) Besitzerin ist, bekommt 409 `collab.not_owner`, verwirft das Dokument und
  schließt seine Verbindungen mit 4409; die Browser holen die Seite neu und verbinden sich
  über das Relay mit der neuen Besitzerin. Der gespeicherte Inhalt der neuen Besitzerin
  bleibt; was in der alten Instanz seit ihrer letzten Speicherung getippt wurde (höchstens
  etwa 10 s), geht verloren. Das passiert nur, wenn eine Instanz 30 s lang die API nicht
  erreicht hat oder 15 s lang als tot galt, während sie noch lief.
- **Auslaufen (SIGTERM):** Eine Instanz, die beendet wird (Rollout, Knoten leeren,
  `docker compose stop`), meldet sich als auslaufend (keine neuen Seiten mehr), speichert
  alle offenen Dokumente, schließt die Verbindungen mit 1012 und gibt dann ihre Seiten
  frei (`DELETE /internal/collab/instances/<id>`). Die Browser verbinden sich von selbst
  neu und landen auf einer anderen Instanz, ohne Verlust; bis zur Freigabe (meist unter
  einer Sekunde) bekommen sie 4502 und versuchen es weiter. Das Chart rollt bei
  `collab.replicas` ≥ 2 je einen Pod (`maxSurge` 1, `maxUnavailable` 0) und legt ein
  PodDisruptionBudget an; mit einer Replika bleibt es bei `Recreate`. Wird eine Instanz
  hart beendet (SIGKILL, Absturz), sind ihre Seiten frei, sobald ihr letzter Herzschlag
  15 s alt ist, also 10 bis 15 s nach dem Absturz; dazu kommt die Wartezeit des
  Browsers bis zum nächsten Verbindungsversuch. Was sie nicht mehr speichern konnte, ist
  verloren (wie bisher beim einen Collab-Prozess). Vorgeführt ([`demo/m9.md`](../demo/m9.md),
  Abschluss M9b): nach SIGTERM die Seite nach 1,1 s auf der anderen Instanz, nach
  SIGKILL nach 11,7 s und in einem Probelauf nach 17,7 s; Messung mit 40 Editoren im
  [Steckbrief](../STECKBRIEF.md).
- **Keine Instanz:** Meldet sich keine lebende Instanz (etwa kurz nach dem Start, bevor
  der Collab-Prozess sich angemeldet hat), schließt das Relay mit 4502
  `collab.unavailable`; der Editor versucht es weiter.
- **Wartungsmodus:** Während des Einspielens eines Archivs nimmt die interne API weder
  Anmeldungen noch Freigaben von Instanzen an (503 `maintenance.active`; auch der
  Herzschlag schreibt in die Datenbank, die gerade ersetzt wird). Die Instanzen laufen
  weiter, gelten nach 15 s als weg und melden sich nach dem Wartungsmodus innerhalb von
  5 s wieder an; bis dahin schließt das Relay mit 4502, und der Editor versucht es weiter.
- **Bemessung:** Jede Instanz hat ihr eigenes Speicherbudget
  (`HERD_COLLAB_MEMORY_BUDGET_MB`) und Limit (Faustregel oben). Die Instanzen teilen sich
  die Seiten, nicht die Bearbeitenden einer Seite: Eine einzelne sehr gefragte Seite
  liegt immer in einer Instanz.
- **Aktualisieren von 1.0.0:** Ein Collab-Prozess von 1.0.0 nennt keine Instanz. Die
  API bedient ihn wie bisher, solange keine Instanz die Seite besitzt (so gehen seine
  letzten Speicherungen beim Beenden nicht verloren); sobald eine neue Instanz die Seite
  besitzt, gilt er als veraltete Besitzerin (409). Er meldet sich nicht an, also leitet
  das Relay keine neuen Verbindungen zu ihm: Bis der neue Collab-Prozess läuft, sehen
  Browser kurz „Getrennt – neuer Versuch …“.
- **Nur über IPv4 geprüft:** Die Adresse aus der Pod-IP ist eine IPv4-Adresse; ein
  reiner IPv6-Cluster braucht eine Adresse in eckigen Klammern, die das Chart heute
  nicht bildet.
- Metrik: `herd_collab_saves_total{result="not_owner"}` zählt abgewiesene Speicherungen
  einer veralteten Besitzerin; `herd_collab_documents` je Instanz zeigt die Verteilung.

## Betrieb hinter einem Reverse Proxy

Die Live-Bearbeitung ist ein WebSocket auf `/collab/<seiten-id>?generation=<n>` am
öffentlichen Port (8080) der API, also am selben Host und Service wie alles andere. Die
API prüft Origin, Sitzungs-Cookie, Rechte und Generation und reicht erst dann an den
Collab-Prozess weiter (siehe „Berechtigungen des Collab-Prozesses“). Daraus folgt für
Proxy und Ingress:

1. **Upgrade durchreichen** (`Upgrade`- und `Connection`-Header, HTTP/1.1 zum
   Backend). Ein eigener Pfad für `/collab` ist nicht nötig.
2. **Origin:** `HERD_PUBLIC_URL` auf die Adresse setzen, unter der Browser die App
   öffnen (`https://wiki.example`). Ohne den Wert muss die Origin zum `Host` passen,
   den die App sieht; schreibt der Proxy den Host um, scheitert jede Live-Verbindung
   mit HTTP 403. Das Chart nimmt ohne `publicUrl` den ersten Ingress-Host.
3. **Leerlauf:** Die API schickt alle 20 s einen WebSocket-Ping. Jedes
   Leerlauf-Timeout ab 30 s genügt. Ein Limit für die gesamte Dauer einer Verbindung
   (GKE) beendet dagegen auch aktive Sitzungen: Der Editor verbindet sich dann neu,
   ohne Datenverlust, aber mit kurzem „Getrennt“.
   Leerlaufende HTTP-Verbindungen (Keep-Alive) hält die App `HERD_KEEP_ALIVE_SECONDS`
   lang offen (Standard 150, erlaubt 5 bis 3600; ein anderer Wert ist ein Startfehler).
   Regel: **länger als das Leerlauf-Timeout des Proxys zu seinen Upstreams.** Ein
   Proxy, der Verbindungen zur App wiederverwendet, muss sie früher schließen als die
   App, sonst trifft eine Anfrage gelegentlich eine Verbindung, die die App gerade
   schließt (502 vom Proxy). Ab Werk passen mit 150 s nginx und ALB (60 s), Traefik
   (90 s) und Caddy (120 s). Google-Load-Balancer halten Backend-Verbindungen 600 s:
   dort etwa `HERD_KEEP_ALIVE_SECONDS=620`; wer das Leerlauf-Timeout eines ALB
   hochsetzt, setzt den Wert darüber.
4. **Größen:** Anhänge bis 25 MiB, Importe bis 100 MiB; der Proxy muss das
   durchlassen (sonst 413 vom Proxy). Alle anderen Anfragen höchstens 1 MiB.
5. **Client-Adresse und Schema:** `HERD_FORWARDED_ALLOW_IPS` auf die Adresse des
   Proxys setzen (Audit, Anmeldelimits, `Secure`-Cookie bei https).

Die folgenden Beispiele folgen den Dokumentationen der jeweiligen Controller; in diesem
Projekt geprüft sind nur der direkte Zugriff, Compose und `helm template`.

**ingress-nginx** (Upgrade ohne Einstellung; `proxy-read-timeout` 60 s passt):

```yaml
ingress:
  enabled: true
  className: nginx
  annotations:
    nginx.ingress.kubernetes.io/proxy-body-size: 100m
```

**Traefik:** WebSocket ohne Einstellung. Größenlimits setzt Traefik ab Werk keine;
wer eine Buffering-Middleware nutzt, stellt `maxRequestBodyBytes` auf mindestens
104857600.

**HAProxy** (haproxy-ingress, HAProxy Kubernetes Ingress Controller): Für WebSockets
gilt `timeout tunnel` (nicht `timeout client`/`server`); mindestens 30 s, üblich 1 h.

**AWS Load Balancer Controller (ALB):** Leerlauf-Timeout 60 s ab Werk, passt. Größer
nur bei Bedarf:

```yaml
annotations:
  alb.ingress.kubernetes.io/load-balancer-attributes: idle_timeout.timeout_seconds=120
```

**GKE-Ingress (GCLB):** `timeoutSec` der BackendConfig begrenzt die gesamte Dauer
einer WebSocket-Verbindung (Standard 30 s). Eine BackendConfig mit `timeoutSec: 3600`
anlegen und am Service `<release>` mit der Annotation `cloud.google.com/backend-config`
verknüpfen (das Chart hat dafür keinen eigenen Wert; der Service lässt sich nachträglich
annotieren).

**nginx vor Compose:**

```nginx
location / {
    proxy_pass http://127.0.0.1:8080;
    proxy_http_version 1.1;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection $connection_upgrade;  # map $http_upgrade → "upgrade"/"close"
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_read_timeout 120s;
    client_max_body_size 100m;
}
```

Dazu in `.env`: `HERD_PUBLIC_URL=https://wiki.example`, `HERD_FORWARDED_ALLOW_IPS` auf
die Adresse des nginx, `HERD_COOKIE_SECURE=true`.

### Woran man Probleme erkennt

- Der Live-Editor bleibt bei „Verbindet …“ oder „Getrennt – neuer Versuch …“: Das
  Upgrade kommt nicht durch, oder der Collab-Prozess läuft nicht (`/health` auf Port
  1234 im Collab-Pod; in Compose ein Kindprozess der App). Endet der Aufbau dreimal in
  Folge mit 1011 (Serverfehler, etwa eine Nachricht, die ein Proxy dazwischen nicht
  durchlässt), hört der Editor auf und bietet den Markdown-Editor an („bricht beim
  Laden immer wieder mit einem Serverfehler ab“). Ohne `HERD_INTERNAL_TOKEN`
  meldet der Editor, dass die Live-Bearbeitung ausgeschaltet ist.
- Im Browser HTTP 403 beim WebSocket: Origin passt nicht zu `HERD_PUBLIC_URL` bzw. zum
  Host.
- Close-Codes (in den Entwicklerwerkzeugen des Browsers): 4401 Sitzung ungültig, 4403
  kein Schreibrecht (oder die Berechtigung der Verbindung ist abgelaufen), 4404 Seite nicht sichtbar, 4409 Generation beendet, 4413 Zustand
  zu groß, 4422 Seite nicht verlustfrei live bearbeitbar, 4429 zu viele Verbindungen
  (je Anmeldung 3 je Seite und 10 insgesamt, je Person 20 über alle Anmeldungen, nie
  mehr als ein Viertel aller), 4507 Live-Editor ausgelastet (Speicherbudget des
  Collab-Prozesses, siehe oben), 4408/4504 Verbindungsaufbau zu langsam oder 15 Minuten
  nichts gesendet (der Browser verbindet sich neu),
  4502/4503 keine Collab-Instanz erreichbar (der Browser versucht es weiter) bzw.
  Live-Bearbeitung aus; 4503 mit Grund `maintenance` bzw. `maintenance.active`: die
  Installation ist im Wartungsmodus (Einspielen eines Archivs,
  [`SICHERUNG.md`](SICHERUNG.md#einspielen-in-eine-laufende-installation-wartungsmodus)),
  das Dokument wird ungespeichert verworfen. 4409 kommt auch, wenn eine andere
  Collab-Instanz die Seite übernommen hat (siehe „Mehrere Collab-Instanzen“).
- Metriken auf Port 9090: `herd_collab_connections` (offene Verbindungen),
  `herd_collab_saves_total{result}` (Speicherungen: `saved`, `generation_ended`,
  `revoked`, `too_large`, `not_owner`, `refused`, `unrepresentable`: ein Stand, der sich nicht als
  Markdown speichern ließ), `herd_collab_load_mutations_total` (Editoren im Browser,
  die ein gerade geladenes Dokument von selbst geändert hätten und deshalb beendet
  wurden; jeder Wert über 0 ist ein Fehler im Editor). Am Port 1234 des
  Collab-Prozesses (`/metrics`; in Rolle `all` mit auf 9090): das Speicherbudget
  (`herd_collab_memory_estimate_bytes`, `…_budget_bytes`, `…_refusals_total`,
  `herd_collab_documents`). Steigen die Ablehnungen, ist das Budget zu klein für die
  Nutzung: Budget und Speicherlimit gemeinsam erhöhen (Faustregel oben).
