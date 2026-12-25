# Formeln im Wiki – Entwurf und Plan

**Ziel:** Mathematische Formeln im visuellen Editor einfügen, ansehen und ändern, ohne
Markdown zu kennen; dieselbe Formel in der Seitenansicht, der Markdown-Vorschau und im
Export. Anlass: Jan, 25.12.2026 („supportet es Tabellen Formeln usw?“).

## Ansätze

1. **`$…$` und `$$…$$`** (remark-math): gewohnt, aber „5 $ und 10 $“ in vorhandenen Seiten
   würde zur Formel. Verworfen.
2. **Eigener Formel-Knoten im Editor-Schema:** sauber zu bedienen, aber ein Browser-Tab mit
   dem alten Stand verwirft unbekannte Knoten, und Schema, Schreiber, Leser und
   Speicherprüfung im Collab-Prozess ändern sich. Verworfen.
3. **Gewählt: die eindeutige Schreibweise von GitHub und GitLab.** Im Text `` $`x^2`$ ``,
   als eigene Zeile ein Codeblock mit der Sprache `math`. Beides ist schon heute
   gültiges Markdown und unverändert speicherbar; neu ist nur, wie es gezeigt wird.

## Regeln

- Formel im Text: ein Code-Stück, vor dem unmittelbar ein `$` steht und nach dem
  unmittelbar ein `$` folgt, alle drei gleich hervorgehoben; von links nach rechts, ein
  `$` gehört zu höchstens einer Formel (`formula/find.ts`, eine Regel für Seite und Editor).
- Der Editor ändert das Dokument nicht: ein Plugin blendet den Quelltext aus und zeichnet
  die Formel (Dekorationen). Steht der Cursor im Quelltext, ist er zu sehen.
- Bedienung: Knopf „Formel einfügen oder ändern“, Dialog mit Eingabe, Bausteinen
  (Bruch, Wurzel, …) und Vorschau; Klick auf eine Formel öffnet ihn zum Ändern.
  Rücktaste und Entf nehmen eine Formel als Ganzes, die Pfeiltasten markieren sie.
- KaTeX (MIT, Schriften OFL-1.1) wird erst geladen, wenn eine Formel zu sehen ist; ohne
  `trust`, mit Grenzen für Größe, Makros und Länge. Die CSP bleibt: Schriften kommen als
  Dateien, nie als `data:`.

## Aufgaben

- [x] 1. Regel (`find.ts`) und Anzeige (`render.ts`, `remarkFormulas.ts`, `Formula.tsx`)
  in `MarkdownContent`; Rundweg-Fälle in `collab/test/constructs.mjs`.
- [x] 2. Editor: Plugin, Befehle, Dialog, Knopf; Texte de/en.
- [x] 3. e2e (einfügen, weiterschreiben, ändern, löschen, zweite Person, Seite),
  Anleitung de/en, NOTICE, Freigabenotiz.
