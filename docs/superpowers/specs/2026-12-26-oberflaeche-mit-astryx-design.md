# Oberfläche nach den Regeln von Astryx: Entwurf

Auftrag und Befunde U1 bis U18: `docs/superpowers/reviews/2026-12-26-oberflaeche-mit-astryx.md`.
Für die Version nach 1.4.0.

**Ziel:** Wer die App zum ersten Mal benutzt, sieht, was ein Knopf tut, ob eine Aktion
gelang, wie es weitergeht, wenn nichts da ist, und wer wann etwas schrieb.
**Nicht Ziel:** neues Aussehen, neue Funktionen, eine andere Bauteilbibliothek.
**Darf nicht passieren:** Tastatur oder Vorleseprogramm verlieren etwas; Fehler
verschwinden in einer flüchtigen Meldung; neue Abhängigkeiten.

## Wege

1. **Auf Astryx umsteigen.** Einheitlich, aber Beta, zweites Stilsystem, jede Ansicht neu.
2. **Einzelne Astryx-Bauteile einbinden.** Weniger Arbeit je Bauteil, aber zwei Stilsysteme
   und zwei Fokusregeln auf Dauer.
3. **Regeln übernehmen, mit Radix bauen (gewählt).** `radix-ui` ist schon da und bringt
   Tooltip und Toast mit. Gewählt von Claude nach Jans Dauerauftrag, selbstständig zu
   arbeiten; umkehrbar.

## Gemeinsame Teile

- **Tooltip:** `Button` mit `size="icon…"` und `aria-label` zeigt ihn von selbst. Er
  wiederholt den Namen nur sichtbar, nie als zweite Beschreibung. Kein Tooltip auf Touch.
- **Rückmeldung:** `notify({ text, action? })` in `features/shared/notify`. Höchstens
  drei zugleich, gleiche `id` ersetzt, 5 s, mit Aktion 10 s, Uhr steht bei Maus und Fokus.
  Nur für Gelungenes, das man sonst nicht sähe. Weg, sobald sich jemand anderes anmeldet.
- **Zeit:** `When` (`features/shared/When`), voll im `title`. Unter einer Minute „gerade
  eben“, unter einer Stunde relativ, dann „heute, 14:05“, „gestern, 14:05“, im selben Jahr
  Tag und Monat mit Uhrzeit, frühere Jahre das Datum mit Uhrzeit. Protokoll, Sicherung, Fristen,
  Ablaufdaten und Konflikte bleiben absolut.
- **Leer:** `EmptyState` nimmt `icon` und Aktionen; `FilteredEmpty` sagt „nichts passt“ und
  setzt Filter zurück.
- **Weg nach oben:** `Breadcrumbs` in `features/shared`, letzter Eintrag `aria-current`.
- **Sprungmarken:** `PageSections`, aus den Überschriften, die wirklich da sind.
- **Bestätigung:** `role="alertdialog"`, Fokus auf Abbrechen.

## Server

Nur zwei kleine Ergänzungen: der Autor einer Nachricht nennt `photo_tag`, damit sein Bild
erscheint; kein Bild für Leute ohne `directory.read`. Keine Migration.
