# Visueller Wiki-Editor als Standard (Design)

Auftrag (Jan, 25.12.2026): „Das Wiki kann nur Plain-Markdown-Eingabe, was viele Nutzer
nicht können; geplant war ein Editor wie Tiptap, möglichst gemeinsam, vielleicht mit
Hocuspocus. Prüfe das oder suche eine Alternative.“

## Befund

Den Editor gibt es seit M2 (Tiptap 3, Yjs, Hocuspocus), er lag hinter „Gemeinsam
bearbeiten“. „Bearbeiten“ und jede neue Seite öffneten Markdown. Der Werkzeugleiste
fehlten Link, Bild, Datei, Tabelle und Rückgängig: Wer kein Markdown kann, kam dort nicht
weiter. War die Live-Verbindung aus oder nicht erreichbar, bot der Editor keinen Ausweg an.

## Ansätze

1. **Den vorhandenen Editor zum Standard machen und ergänzen** (gewählt): kein neuer
   Speicher, ein Schema, gemeinsames Bearbeiten bleibt.
2. Eine Werkzeugleiste über dem Markdown-Textfeld: hilft beim Tippen, zeigt aber weiter
   Markdown.
3. Ein anderer Editor (BlockNote, Lexical, Milkdown): dieselbe Arbeit an Schema,
   Markdown-Treue und Live-Betrieb noch einmal, ohne Gewinn.

## Entscheidungen

1. „Bearbeiten“ und eine neue Seite öffnen den visuellen Editor (`?view=live`). Markdown
   steht als „Als Markdown bearbeiten“ im Menü „Weitere Aktionen“ (`?view=edit`). Die
   Adressen bleiben, alte Links gelten weiter. Der Markdown-Editor führt mit einem Link
   zurück zum visuellen.
2. Neue Werkzeuge: Rückgängig, Wiederholen, Link (Seite dieses Bereichs oder
   Webadresse), Bild, Datei, Tabelle. Jede Schaltfläche nennt ihren Namen beim Zeigen.
3. Link auf eine Seite: ohne markierten Text `[[Titel]]` (überlebt Export und Import);
   mit markiertem Text, bei doppeltem Titel oder einem Titel mit `]` ein Link auf
   `/go/page/<id>`. Webadressen ohne Protokoll bekommen `https://`, E-Mail-Adressen
   `mailto:`; anderes als http, https und mailto wird abgelehnt.
4. Bild und Datei: hochladen oder einen Anhang der Seite wählen; das Bild mit
   Beschreibung (Alternativtext), vorbelegt mit dem Dateinamen. Ein eingefügter oder
   hineingezogener Bildschirmausschnitt wird hochgeladen und steht an der Stelle. Bilder
   anderer Server lädt die App weiterhin nicht.
5. Tabelle: 3 × 3 mit Kopfzeile, als eigener Block; Zeile und Spalte davor, danach,
   löschen; Tabelle löschen. Nach jedem Eingriff ist die erste Zeile die Kopfzeile und
   nur sie (anderes kennt Markdown nicht). Hinter einer Tabelle am Ende steht ein leerer
   Absatz, damit man weiterschreiben kann.
6. Kommt die Verbindung 8 s lang nicht zustande, sagt der Editor das und bietet Markdown
   an; er versucht es weiter. Auch „ausgeschaltet“ und „zu viele Verbindungen“ bieten es an.
7. Nichts davon ändert Schema, Speicherformat, API oder Migration. Jede Aktion ruft
   zuerst `markInput` (Ladewächter).

Nicht dabei: den Seitentitel im Editor ändern (über „Umbenennen“), verbundene Zellen,
Ausrichtung von Spalten, Schriftfarben (Markdown kennt sie nicht).
