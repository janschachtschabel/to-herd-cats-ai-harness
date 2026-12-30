# Open Knowledge Format

[English](../OKF.md) · **Deutsch**

Das [Open Knowledge Format](https://github.com/open-knowledge-format/open-knowledge-format)
(OKF) ist ein offenes Format für Wissen, das Menschen und KI-Werkzeuge gleichermaßen lesen:
ein Ordner mit Markdown-Dateien, von denen jede oben sagt, was sie ist. Ein Bereich des
Wikis geht als solches Paket hinaus, und ein Paket aus einem anderen Werkzeug kommt als
Seiten an. Die App schreibt Version 0.3.

## Für Personen

### Einen Bereich mitnehmen

„Aktionen für diesen Bereich“ (die drei Punkte) → „Als Open Knowledge Format exportieren
(ZIP)“. Das kann, wer den Bereich liest, und bekommt, was er oder sie lesen darf: Lesende
bekommen keine Entwürfe.

Entpackt lässt sich das ZIP von jedem Werkzeug lesen, das OKF kennt, von einem KI-Assistenten
öffnen, der mit Dateien arbeitet, oder in einem Git-Repository aufheben. Dasselbe ZIP lässt
sich hier wieder importieren.

### Ein Paket hereinholen

1. Packe den Ordner des Pakets in ein ZIP.
2. Öffne in der App den Bereich: „Aktionen für diesen Bereich“ → „Markdown importieren …“.
   Importieren dürfen nur die Verwalter des Bereichs. Probiere es im Zweifel zuerst in einem
   eigenen Bereich aus.
3. Die App erkennt von selbst, dass das ZIP ein solches Paket ist. Am Ende sagt sie, wie
   viele Seiten und Dateien angekommen sind und was sie ausgelassen hat, mit dem Grund.

Was ankommt:

- **Konzepte** (die Markdown-Dateien) werden Seiten, **Ordner** werden Seiten mit
  Unterseiten. Ein Ordner ohne Konzept seines Namens zeigt, was seine `index.md` sagt. Die
  Reihenfolge der Seiten folgt den `index.md`-Dateien.
- **Links** zwischen Konzepten führen zur richtigen Seite, auch zu einer Überschrift. Ein
  Link auf etwas, das im Paket fehlt, bleibt stehen, wie er war.
- **Tags** werden Tags der Seite, `status: draft` macht einen Entwurf. **Alles andere am
  Anfang einer Datei** (`type`, `description`, `sources` und so weiter) steht als
  Eigenschaften über dem Text; ändern lässt es sich unter „Weitere Aktionen“ →
  „Eigenschaften …“.
- **Andere Dateien** hängen an der Seite, die sie verwendet; was keine Seite verwendet, kommt
  auf die Seite für lose Dateien („Ablage“).

Seiten, die es schon gibt, bleiben, wie sie sind; Links führen zu ihnen.

## Wie es arbeitet

- **Wann ein ZIP als Paket gilt:** Die `index.md` in seiner Wurzel (oder in seinem einzigen
  Ordner) nennt eine `okf_version`. Ein ZIP ohne sie gilt auch als Paket,
  wenn jede Markdown-Datei darin einen `type` nennt und keine mit `[[…]]` verlinkt. Alles
  andere wird als Markdown oder als Obsidian-Vault gelesen.
- **Namen:** Eine Seite ist `<Pfad>.md`, ihre Unterseiten liegen in `<Pfad>/`. OKF behält
  sich `index.md` und `log.md` vor; eine Seite mit einer dieser Adressen wird als
  `index-page.md` oder `log-page.md` geschrieben und kommt unter dieser Adresse zurück.
  Dateien liegen in `_attachments/<Pfad>/`.
- **`type`** verlangt das Format. Es ist die Eigenschaft `type` der Seite, sonst `Wiki Page`.
  Die `description` ist die gleichnamige Eigenschaft; fehlt sie, nehmen die Verzeichnisse die
  ersten Wörter der Seite.
- **`generated`** nennt, wer die gezeigte Fassung geschrieben hat und wann: `human:<ID>` für
  eine Person, `process:<ID>` für einen KI-Mitarbeiter. Nur IDs, nie ein Name oder eine
  Adresse.
- **`log.md`** führt die neuesten veröffentlichten Änderungen nach Tagen auf.
- **Die KI-Sperre geht mit dem Paket mit:** Eine gesperrte Seite sagt
  `x-to-herd-cats-ai-locked: true`. Ist eine Datei gesperrt, sagt
  `_attachments/to-herd-cats-ai.json` für jede Datei, ob sie es ist. Ein Import sperrt nur, er
  hebt nie eine Sperre auf, und sperrt im Zweifel: wenn diese Liste fehlt oder beschädigt ist
  oder eine Datei nicht kennt. Auch `no_ai` am Anfang einer Datei sperrt. Ein anderes Werkzeug kennt dieses Zeichen vielleicht nicht: Wer ein Paket weitergibt, gibt auch
  dessen gesperrte Seiten weiter.
- **Grenzen:** wie bei jedem Import 100 MiB, 200 MiB entpackt und 2.000 Einträge. Rohes HTML
  in einer Seite erscheint als Text. Tags, die länger sind, als die App erlaubt, kommen nicht
  mit.
- `[[Titel]]` und Bilder werden im Paket gewöhnliche Links, wie OKF es verlangt; sie kommen
  als Links auf die Adresse zurück.

Der Import nennt je ausgelassenem Eintrag einen Grund. „Verzeichnis oder Protokoll des
Pakets, keine Seite“ ist für diese Dateien normal, denn die App führt beides selbst.
