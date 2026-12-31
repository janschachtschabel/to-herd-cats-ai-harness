# Open Knowledge Format und von KI gepflegte Wikis

Stand 30.12.2026. Jan: „ich würde gern auch das google okf format supporten und die idee
llm wikis nach andrew karpartys empfehlungen zu ermöglichen – entweder automatisiert als teil
des wiki oder durch einen passenden ki agenten der dies automatisch pflegt für jeden user
wenn er das möchte – oder gemeinsam im unternehmen oder team.“

Das sind zwei Teile, die einzeln nutzen: **A** der Austausch im Open Knowledge Format (OKF),
**B** ein Wiki, das ein KI-Mitarbeiter pflegt. B setzt auf A nicht auf.

## A. Open Knowledge Format

Gelesen: Spezifikation v0.3 (18.11.2026, `open-knowledge-format/open-knowledge-format`). Ein
Bündel ist ein Ordnerbaum aus Markdown-Dateien; jede trägt eine YAML-Kopfzeile, in der allein
`type` Pflicht ist. `index.md` (Inhalt eines Ordners) und `log.md` (Verlauf) sind reserviert.

**Ziel.** Ein Bereich lässt sich als OKF-Bündel (ZIP) ausgeben, das der offizielle Prüfer ohne
Beanstandung annimmt, und ein OKF-Bündel (v0.1 bis v0.3, auch fremde) in einen Bereich holen.
Aus- und wieder eingeführt bleiben Baum, Reihenfolge, Texte, Links, Tags, Dateien, Entwürfe,
KI-Sperren und fremde Angaben erhalten.

**Kein Ziel.** Laufender Abgleich (dafür ist Obsidian da); Ausführen von `computation`,
`executor`, `attester`; ein Editor für OKF-Felder; Abholen von einer Adresse.

### Wege

1. **Eigenes Paket `wiki/okf/` neben Markdown und Obsidian (gewählt).** Namen und Links folgen
   OKF; Lesen und Schreiben der Seiten, Dateien, Rechte und Sperren nutzt das Vorhandene.
2. Den Markdown-Export um `type` ergänzen: weniger Code, aber seine Links (`/api/attachments/…`,
   `[[…]]`) sind in OKF keine und Ordner hätten kein Verzeichnis.
3. Alles intern auf OKF umstellen: großer Umbau ohne Nutzen für die Personen in der App.

### Ausgabe

- Rechte wie die anderen Exporte: `space.read`, Entwürfe nur, wer sie sieht; nichts sonst.
- Seite `a/b` → `a/b.md`, ihre Unterseiten in `a/b/`. Eine Seite, deren Kurzname `index` oder
  `log` ist, heißt `index-page` oder `log-page` (belegt: mit Zahl). Auch leere Seiten sind
  Konzepte.
- Kopfzeile: `type` (eigene Angabe, sonst `Wiki Page`), `title`, `description` (falls als
  Eigenschaft da), `tags`, `status: draft` bei Entwürfen, `generated`, dann alle übrigen
  Eigenschaften, wie sie geschrieben sind. `x-to-herd-cats-ai-locked: true` bei KI-Sperre (Seite
  oder Bereich). Eigenschaften, die kein YAML sind oder einen Schlüssel doppelt haben, stehen
  als Text in `x-to-herd-cats-ai-properties`.
- `generated` sagt, von wem der heutige Text stammt: letzte Version, Person `human:<Kennung>`,
  KI-Mitarbeiter `process:<Kennung>`, sonst `process:system`; Zeit in UTC. Die Kennung ist die
  undurchsichtige der App, nie Name oder Adresse. Kam der Text durch einen Import, gilt die
  mitgebrachte Angabe, ohne sie keine.
- `verified` schreibt die App nicht selbst: wer eine Seite als geprüft markiert hat, steht nicht
  an der Seite. Mitgebrachte Einträge bleiben; nach einer Änderung gelten sie nach der
  Spezifikation von selbst nicht mehr.
- Links: `/go/page/<id>`, `[[Titel#Teil|Text]]` und Dateien werden relative, prozentkodierte
  Markdown-Links. Was ins Leere oder aus dem Bereich führt, bleibt, wie es ist.
- Dateien: `_attachments/<Seitenpfad>/<Name>`; eine `.md`-Datei bekommt `.txt` angehängt (sie
  wäre sonst ein Konzept).
- `index.md` in jedem Ordner: die Seiten in ihrer Reihenfolge mit einem Satz (die
  `description`, sonst der Anfang des Textes); in der Wurzel `okf_version: "0.3"`, der Name des
  Bereichs und die gesperrten Dateien (`x-to-herd-cats-ai-locked-files`).
- `log.md` in der Wurzel: je Tag, welche Seiten entstanden und geändert wurden (höchstens die
  letzten 500 Versionen), ohne Namen von Personen.

### Einfuhr

- Erkannt wird ein Bündel an einer `index.md` mit `okf_version` (auch in einem Unterordner: der
  ist dann die Wurzel), sonst daran, dass jede gewöhnliche `.md`-Datei einen `type` hat und
  keine `[[…]]` verwendet. Ein Obsidian-Vault mit `.obsidian` und der eigene Markdown-Export
  bleiben, was sie sind.
- Jede `.md`-Datei außer den reservierten wird eine Seite, auch ohne `type` (die Person will
  ihren Text behalten). Titel: `title`, sonst der Dateiname. Ein Ordner ohne eigenes Konzept wird
  eine Seite mit dem Text seiner `index.md`; seinen Titel nennt der Link, der auf ihn zeigt.
- Die Reihenfolge folgt den Links der `index.md`, danach dem Namen. `index.md` der Wurzel und
  `log.md` werden keine Seiten; bei fremden Bündeln steht das unter den übersprungenen Einträgen.
- `status: draft` → Entwurf, anderes bleibt als Eigenschaft (`deprecated`, `superseded_by`,
  `stale_after`, `sources`, …) und kommt bei der Ausgabe wieder heraus.
- Links von der Datei oder von der Wurzel (`/…`) aus auf Konzepte, Ordner und Dateien werden Links
  der App, mit Sprungziel. Nichts außerhalb des Bündels wird gelesen.
- Vorhandene Seiten bleiben unverändert (Grund „Seite gibt es schon“), wie bei den anderen
  Einfuhren. Es wird nur für KI gesperrt, nie entsperrt; ist eine Kopfzeile unlesbar und nennt
  die Sperre, gilt sie. Alles in einer Transaktion, Dateien vorab, Virenprüfung wie bisher.

### Bedienung

Im Menü „Aktionen für diesen Bereich“: „Als Open Knowledge Format exportieren (ZIP)“; der
Importdialog nimmt OKF ohne eigene Wahl an und sagt es. Kein neuer Schalter, keine Migration.

## B. Ein Wiki, das KI pflegt

Karpathys Muster: Quellen, die niemand umschreibt; ein Wiki, das das Modell schreibt; Regeln, die
sagen, wie. Drei Tätigkeiten: **Aufnehmen** (eine Quelle lesen, zusammenfassen, betroffene Seiten,
Verzeichnis und Protokoll nachführen), **Fragen** (aus dem Wiki antworten, mit Belegen; Gutes wird
eine Seite), **Prüfen** (Widersprüche, Veraltetes, Verwaistes, fehlende Links).

### Wege

1. **Eine fertige Einrichtung aus Vorhandenem (gewählt):** KI-Mitarbeiter, Skill, Auslöser,
   Plan, Budget, Freigaben; ein Knopf stellt sie zusammen. Alles bleibt danach auf der Seite des
   Mitarbeiters sichtbar und änderbar.
2. Eine eigene Pflege-Maschine im Wiki: zweites System für Rechte, Budgets, Protokoll.
3. Nur eine Anleitung: für Personen ohne Technikkenntnis zu weit weg.

### Was die Person erlebt

Im Menü des Bereichs „Von KI pflegen lassen …“. Der Dialog sagt in drei Sätzen, was geschieht,
fragt nach dem Umgang („selbst schreiben“ oder „vorschlagen“, wo beides geht) und richtet ein:

- **Eigener Bereich:** jede Person mit KI für sich, mit einem persönlichen KI-Mitarbeiter.
- **Team- und offene Bereiche (auch unternehmensweit):** wer KI-Mitarbeiter verwaltet und den
  Bereich verwaltet; ein KI-Mitarbeiter der Organisation wird Mitglied des Bereichs.

Angelegt werden: vier Seiten (Regeln, Verzeichnis, Protokoll, Quellen) in der Sprache der Person,
der KI-Mitarbeiter mit den drei Tätigkeiten in seinen Anweisungen (kein Skill: einen
vergibt nur, wer Agenten verwaltet), ein Auslöser „neue Datei oder neue oder
geänderte Seite“ und eine wöchentliche Prüfung. Seiten mit dem Namen, die es gibt, werden
übernommen, nie überschrieben.

### Regeln

- Quellen (Dateien und Seiten unter „Quellen“) ändert der Mitarbeiter nie; so steht es in seinen Anweisungen.
- Selbst schreiben kann er nur, wo der Bereich es erlaubt (`agent_write_policy = direct`) und
  der Schalter „selbstständig“ an ist; sonst werden es Vorschläge. Beides baut der Thread „KI-Agenten
  selbstständig arbeiten lassen“ (`create_page`, `agent.autonomous`), hier wird es verwendet.
- Seine eigenen Änderungen lösen ihn nicht wieder aus; Sperren, Budgets, Ruhezeit und Protokoll
  gelten wie für jeden KI-Mitarbeiter. Jede Änderung ist eine Version und lässt sich zurücknehmen.
- Ein Bereich wird von höchstens einem Mitarbeiter so gepflegt; der Dialog zeigt dann, von wem.
