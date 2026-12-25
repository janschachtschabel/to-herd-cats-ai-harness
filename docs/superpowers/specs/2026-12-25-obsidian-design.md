# Obsidian vollständig anbinden: Entwurf

Stand 25. Dezember 2026. Auftrag (Jan, 25.12.): „obsidian bitte vollständig integrieren“.
Den Weg des laufenden Abgleichs wählt Claude; kommt in die Version nach 1.3.0.

## Was Personen danach können

1. **Vault importieren.** Das ZIP eines Obsidian-Vaults kommt vollständig an: Notizen
   mit ihren Ordnern, Bilder, PDFs und andere Anhänge von überall im Vault,
   Einbettungen (`![[Bild.png|300]]`), Links mit Alias und Überschrift, Tags aus den
   Eigenschaften und aus dem Text, Eigenschaften.
2. **Für Obsidian exportieren.** Ein Bereich wird zu einem ZIP, das man in Obsidian als
   Vault öffnet, und das sich ohne Verlust wieder importieren lässt.
3. **Laufend abgleichen.** Ein eigenes kleines Obsidian-Plugin hält einen Ordner des
   Vaults und einen Bereich in beide Richtungen gleich. Man lädt es in der App herunter.
4. **Obsidian-Schreibweisen sehen.** Alias-Links, Einbettungen, Callouts,
   Hervorhebungen; Kommentare und Block-Marken stehen nicht im gelesenen Text.
   Eigenschaften stehen als eigene Liste über der Seite und lassen sich ändern.

## Wege des Abgleichs

- **Eigenes Plugin (gewählt).** Kennt Versionen, Umbenennen, Papierkorb und Rechte; nichts
  geht still verloren; läuft auch auf dem Handy. Kostet ein Plugin, das wir pflegen.
- WebDAV mit einem fremden Plugin: kein Umbenennen, der spätere Stand überschreibt den
  früheren, fremder Code bestimmt das Verhalten.
- Git: verlangt ein weiteres System und Kenntnisse, die viele nicht haben.

## Regeln

### Eine Sicht „Bereich als Vault“
Import, Export und Abgleich benutzen dieselbe Abbildung (`wiki/vault/`).

- Seite = `<Titel>.md`, Unterseiten in `<Titel>/`. Der Dateiname ist der Titel ohne die
  Zeichen, die Dateisysteme oder Obsidian-Links nicht erlauben, höchstens 200 Bytes;
  weicht er vom Titel ab, steht `title` in den Eigenschaften. Gleiche Namen
  unter Geschwistern (Groß- und Kleinschreibung zählt nicht) bekommen ` 2`, ` 3` …
- Ein Ordner ohne eigene Notiz ist eine leere Seite; sie erscheint im Vault nur als
  Ordner. Wird eine Notiz gelöscht, unter der noch etwas liegt, bleibt der Ordner.
- Anhänge haben einen Ort im Vault (`attachment.vault_path`). In der App hochgeladene
  liegen unter `_attachments/`.
- In der Seite bleibt ein Bild `![Text](/api/attachments/<id>)`, damit der visuelle
  Editor es zeigt; im Vault wird daraus `![[Bild.png|Text]]` und zurück. Andere Dateien:
  `[x.pdf](/api/attachments/<id> "embed")` ist `![[x.pdf]]`, ohne `"embed"` `[[x.pdf]]`.
  Was sich nicht auflösen lässt, bleibt, wie es geschrieben wurde. In Code wird nichts
  ersetzt.
- Eigenschaften bleiben als Text, wie sie geschrieben wurden (`page.properties`, höchstens
  20.000 Zeichen), ohne die Schlüssel, die die App selbst führt: `tags`, `title`
  (nur wenn der Dateiname aus ihm entstand), `status: draft`/`published`, `no_ai`.
- Tags der Seite = Tags der Eigenschaften und `#tags` im Text. Leerzeichen in Namen
  werden im Vault `-`. Wer keine Tags anlegen darf, behält unbekannte in den
  Eigenschaften.
- Import und Abgleich sperren für KI, sie entsperren nie.

### Abgleich
- Verbindung: eine Person, ein Bereich, ein Schlüssel `herd_obs_…` (nur als SHA-256
  gespeichert, einmal gezeigt, jederzeit zu beenden). Er kann, was die Person in diesem
  Bereich darf, sonst nichts. Er endet, wenn sie deaktiviert oder Gast wird und wenn die
  Verwaltung den Schalter „Obsidian“ ausschaltet. Der Schalter ist wie bei Drive und
  E-Mail zuerst aus: Ein Update öffnet nichts.
- Jeder Schreibzugriff nennt die gelesene Version; eine andere ist 409.
- Haben beide Seiten geändert, gewinnt der Stand der App am Ort, und der eigene liegt als
  `Name (Konflikt JJJJ-MM-TT HHMM).md` daneben; diese Kopie wird nicht abgeglichen.
- Löschen heißt auf beiden Seiten Papierkorb. Würde ein Lauf mehr als zehn und mehr als
  die Hälfte der Dateien löschen, hält er an und fragt. Ein Fehler der Verbindung löscht nie.
- Das Plugin gleicht einen Ordner ab, vorgeschlagen ist der Name des Bereichs, damit
  nicht versehentlich ein ganzer privater Vault in einem Team-Bereich landet.
- Der Schlüssel liegt im lokalen Speicher des Geräts, nie in einer Datei des Vaults.

### Dateiarten
Dazu kommen, nur als Download: SVG, Canvas, Base, MP3, M4A, OGG, WAV, FLAC, 3GP, MP4, MOV,
WebM, MKV, AVIF, BMP. Sie gehen immer als `application/octet-stream` heraus.

## Nicht dabei
Eintrag im Verzeichnis der Community-Plugins (Jans Schritt), Abgleich von `.obsidian/`,
Vollansicht eingebetteter Notizen (sie werden Links), automatisches Zusammenführen von
Zeilen, Dataview und andere Plugin-Sprachen (sie bleiben als Text erhalten).
