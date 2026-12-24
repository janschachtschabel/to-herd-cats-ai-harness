# Profile und eigener Wissensbereich: Entwurf

Jan, 24.12.2026: „ja sollte profile sollte es geben und sie sollten editierbar sein. user
könnte sich da fürs team vorstellen und ihre position beschreiben. auch sollte jeder einen
eigenen wissensbereich haben für infos und ablagen“. Jan hat freie Hand ohne Freigabe je
Schritt gegeben; was hier über seine Worte hinausgeht, ist als „gewählt“ gekennzeichnet.

## Ziel

- Jede Person stellt sich dem Team vor: Name, Position, Vorstellung, Bild. Sie ändert
  das selbst; das Team findet es an einer Stelle und dort, wo ihr Name steht.
- Jede Person hat ihren eigenen Wissensbereich für Notizen und Dateien und findet ihn
  ohne Suchen.

## Heute

- `app_user` hat den Namen, den nur Admins ändern; `/profile` zeigt nur Einstellungen.
- Jede Person hat seit ihrem Anlegen einen persönlichen Bereich (`space.kind = personal`),
  gleich auf welchem Weg sie kam. Er ist ein ganzer Bereich (Seiten, Dateien, Tickets,
  Kalender), privat außer für Admins (Jans Entscheidung vom 12.11.). In der Seitenleiste
  steht er als Letzter; Dateien hängen immer an einer Seite, eine Übersicht fehlt.

## Wege und Wahl

1. **Profil als eigene Seite im Wiki**: kein neues Datenfeld, aber kein fester Ort, keine
   Übersicht, Rechte je Bereich. Verworfen.
2. **Eigenes Profil-Modul mit eigener Tabelle und Version**: sauber getrennt, aber Name und
   Position stünden an zwei Orten mit zwei Versionen in einem Formular. Verworfen.
3. **Spalten an der Person, Bild in eigener Tabelle** (gewählt): ein Formular, eine
   Version, `PATCH /api/auth/me` bleibt der Ort für alles Eigene.

Für den Wissensbereich: **kein zweiter Bereich**, sondern der vorhandene sichtbar gemacht
und um eine Dateiübersicht ergänzt, die jedem Bereich nützt.

## Profil

1. Felder: Name (1–120, wie bisher), Position (≤ 120, eine Zeile), Vorstellung (≤ 2.000
   Zeichen, reiner Text mit Absätzen, kein Markdown). Leer ist erlaubt außer beim Namen.
   Namen und Position ohne Steuer- und Richtungszeichen; ein Name aus Leerraum wird
   abgelehnt.
2. Die eigene Person ändert den Namen selbst (gewählt; Admins können es weiterhin). Das
   Protokoll hält den Namen vorher und nachher fest; bei Position, Vorstellung und Bild
   nur, dass sie sich geändert haben (kein Inhalt im Protokoll).
3. Bild (gewählt): der Browser schneidet quadratisch zu und speichert JPEG mit 256 px;
   der Server nimmt nur JPEG bis 256 KiB und höchstens 512 px je Seite und entfernt alle
   Zusatzdaten (Ort, Kamera) selbst. In der Datenbank (`person_photo`), damit Sicherung
   und Löschung ohne Dateiablage auskommen.
4. Wer es sieht: alle mit `directory.read` (alle außer Gästen); jede Person sich selbst.
   Gästen fehlt das Recht (403, für jede Id gleich); Unbekanntes ist 404
   `people.not_found`. **Nie** die E-Mail-Adresse oder
   Rolle. Von Deaktivierten nur der Name mit dem Hinweis; wer auf Freigabe wartet,
   existiert für niemanden.
5. Orte: „Dein Profil“ zuoberst in „Profil und Einstellungen“; „Team“ in der Seitenleiste
   (Liste mit Suche nach Name und Position); eine Seite je Person mit „Nachricht
   schreiben“; der Name an Nachrichten führt dorthin; das eigene Bild im Menü oben.
6. Agenten und `/mcp` lesen Profile nicht (gewählt: niemand hat darum gebeten, und es
   sind Personendaten).

## Eigener Wissensbereich

7. „Mein Bereich“ steht in der Seitenleiste zuoberst unter den Bereichen.
8. Leer sagt er, wofür er da ist und wer ihn sieht (die Person und die Admins), mit
   „Erste Seite anlegen“ und „Datei ablegen“.
9. Jeder Bereich bekommt den Reiter „Dateien“: alle Dateien seiner sichtbaren Seiten,
   neueste zuerst, nach Name gefiltert, mit Seite, Größe, Datum, Download. Wer schreiben
   darf, legt dort eine Datei ab; sie hängt an der gewählten Seite, vorgegeben ist die
   Seite „Ablage“, die beim ersten Mal entsteht.
10. Rechte wie bei den Seiten: Dateien von Entwürfen nur, wer Entwürfe sieht; Papierkorb
    nie.

## Nicht Teil davon

Agentenprofile, Fähigkeiten-Tags, Organigramm, Bilder an jeder Nachricht, Ordner.
