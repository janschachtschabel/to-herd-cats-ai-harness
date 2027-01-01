# Seitenbaum: verschieben, Vorlagen, beobachten

Stand: 1. Januar 2027. Jan hat das Paket mit „Alle vorgeschlagenen Punkte“ bestellt (Punkt 3
von 3 aus `reviews/2027-01-01-bedienbarkeit-tickets-und-wiki.md`).

## Worum es geht

Wer ein Wiki pflegt, ordnet Seiten um, legt immer wieder gleich gebaute Seiten an und will
erfahren, wenn sich eine bestimmte Seite ändert. Heute geht das Umordnen nur über einen Dialog
je Seite, gleich gebaute Seiten entstehen durch Kopieren von Hand, und von Änderungen erfährt
man nur zufällig.

Nicht Ziel: ein Vorlagenkatalog für die ganze Organisation, Nachrichten per E-Mail, das
Verschieben in einen anderen Bereich.

## A. Mit der Maus verschieben

- Im vollen Baum zieht man eine Seite: auf eine andere (darunter, als letzte) oder zwischen
  zwei (davor, danach). Ein zugeklappter Zweig öffnet sich, wenn man kurz darüber bleibt.
- Nur mit dem Recht, Seiten zu ändern; nie in sich selbst oder ihre Unterseiten; nicht im
  gefilterten Baum; nicht die Gedächtnisseiten der Agenten.
- Es gilt der Weg, den es gibt (`POST /api/pages/{id}/move`), mit allen seinen Regeln. Die
  Fassung der Seite wird beim Loslassen gelesen. Gesagt wird, wohin die Seite kam, mit
  „Rückgängig“; eine Absage in Worten.
- Tastatur und Touch: der Dialog „Verschieben“ bleibt der Weg dafür.

## B. Vorlagen

- Eine Vorlage ist eine gewöhnliche Seite des Bereichs mit einer Markierung
  (`page.is_template`): sie wird wie jede Seite geschrieben, versioniert und gefunden.
  Erwogen und verworfen: eine eigene Tabelle mit eigenem Editor (doppelte Pflege, zweiter
  Editor) und Vorlagen nur im Code (niemand könnte eigene machen).
- „Als Vorlage verwenden“ / „Nicht mehr als Vorlage verwenden“ im Seitenmenü, mit dem Recht,
  die Seite zu ändern. Der Baum zeigt ein Zeichen daran.
- Der Dialog „Neue Seite“ fragt nach der Vorlage: leere Seite, die Vorlagen des Bereichs, vier
  mitgelieferte (Besprechung, Entscheidung, Anleitung, Projekt) in der Sprache der Oberfläche.
- Text und Eigenschaften kopiert der Server (`PageCreate.template_id`): nur aus einer Seite
  desselben Bereichs, die die Person sieht und die eine Vorlage ist, sonst 422
  `page.template_not_found`. Ist die Vorlage für KI gesperrt, ist es auch die neue Seite.
- Grenzen: Bilder bleiben Dateien der Vorlage; Ausfuhr und Einfuhr nehmen die Markierung nicht
  mit; Schlagwörter werden nicht übernommen.

## C. Beobachten

- „Beobachten“ steht beim Stern der Seite, mit der Wahl „nur diese Seite“ oder „mit allen Seiten
  darunter“. `page_watch` (Person, Seite, mit Unterseiten), nur für die Person selbst sichtbar,
  nicht im Protokoll, höchstens 200.
- Gesagt wird in „Aktivität“: wer die Seite zuletzt geändert hat und wo sie steht. Nur
  veröffentlichte Seiten, nur wer den Bereich jetzt als Mitglied liest, nie die eigene Änderung.
  Auch eine neu veröffentlichte Seite unter einem beobachteten Zweig.
- Solange ein Eintrag ungelesen ist, bleibt er der eine; erst nach dem Lesen bringt eine
  weitere Änderung einen neuen. So meldet eine lange Sitzung sich einmal.
- Technisch: Grund `page_watch`, Ziel `notification.page_id`; ausgelöst vom vorhandenen Ereignis
  `page.changed`. Angezeigt wird der Eintrag, solange die Seite veröffentlicht, nicht im
  Papierkorb und in einem ihrer Bereiche ist.
- Kommentare in der Diskussion gehören nicht dazu: dafür gibt es Erwähnungen.

## Nachweise

Je Teil Tests im Backend (Rechte, fremde Bereiche, Entwürfe, Sperre, Fassung), der Weg eines
Ereignisses bis in die Aktivität, `test_private_path_page_watch.py`; Vitest für die Ablage im
Baum; e2e `page-tree.spec.mjs` mit allen dreien.
