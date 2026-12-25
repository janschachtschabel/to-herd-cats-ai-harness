# Backups nach Google Drive – Entwurf und Plan

**Ziel:** Jedes neue Backup liegt zusätzlich, verschlüsselt und ohne Handgriff, im Google
Drive des Eigentümers der Installation, und lässt sich von dort zurückholen, auch auf einen
neuen Server. Anlass: Jan, 25.12.2026 („backup bitte google drive als ziel ermöglichen -
zusätzliche option“). Alles Bisherige (Archive auf dem Volume, restic) bleibt.

**Ausführung:** in dieser Sitzung (superpowers:executing-plans), Test zuerst, danach ein
frischer Review je Teilpaket (Server, Oberfläche und Dokumente).

## Ansätze

1. **Die vorhandene Drive-Verbindung (M11) mitbenutzen:** sie darf nur lesen
   (`drive.readonly`), und Schreiben auf das ganze Drive wäre ein eingeschränkter Bereich
   mit Prüfung durch Google. Verworfen.
2. **restic oder rclone nach Drive:** restic kann Drive nur über rclone; ein weiteres
   Programm im Image, Einrichtung nur über Dateien und Umgebung, und der Dienst `backup`
   im mitgelieferten Stack hat absichtlich keinen Weg ins Internet. Verworfen.
3. **Gewählt: eigene Kopie durch den Worker, eigener Zugang mit `drive.file`.** Google
   zählt `drive.file` nicht zu den sensiblen Bereichen: die App sieht nur Dateien, die sie
   selbst angelegt hat. Kein neues Programm, keine neue Variable, alles in der Verwaltung.

## Regeln

- **Wer:** nur `backup.manage` (Eigentümer); alle anderen 404 `backup.not_found`.
- **Zugang:** Zweck `backup` für OAuth-App und Connector, Umfang `shared` (der Organisation,
  nicht einer Person: er bleibt, wenn sie geht), höchstens eine App und eine Verbindung.
- **Verschlüsselt vor dem Hochladen.** Ein Archiv enthält alles, auch Direktnachrichten.
  Wiederherstellungsschlüssel: 160 Zufallsbits als `XXXX-…` (Base32), beim Verbinden
  erzeugt, `enc:` gespeichert, in der Verwaltung sichtbar zu machen (Audit) und dort als
  „aufgeschrieben“ zu bestätigen; bis dahin warnt die Seite. Ohne ihn ist eine Kopie nach
  dem Verlust des Servers wertlos.
- **Dateiformat `HERDBAK1`:** Kopf 32 Byte (Kennung 8, Schlüsselkennung 8, Salz 16), dann
  Stücke von 1 MiB, je AES-256-GCM; Schlüssel je Datei HKDF-SHA-256(Schlüssel, Salz);
  Nonce = Stücknummer (11 Byte) + Kennzeichen „letztes“ (1 Byte); der Kopf ist
  mitgeprüft. Abschneiden, Vertauschen und Ändern fallen auf. An jeder Stelle lesbar,
  damit ein Hochladen dort weitergeht, wo es abriss.
- **Was:** das neueste gute Archiv, sobald es nicht das zuletzt kopierte ist. Google sieht
  Name (Zeitpunkt, Version), Größe und Anzahl, sonst nichts.
- **Wie:** eigene Worker-Schleife, Hochladen in Stücken von 8 MiB (Googles „resumable
  upload“), keine Transaktion während Google antwortet, Lease je Stück erneuert; die
  Prüfsumme von Google wird mit der eigenen verglichen. Fehler: 5 min verdoppelt bis 6 h.
- **Aufräumen:** die neuesten N Kopien bleiben (Vorgabe 14, 1–90, einstellbar), erst nach
  einer guten Kopie; nur eigene Dateien im eigenen Ordner; nie die neueste.
- **Ordner:** „To Herd Cats Backups“, von der App angelegt; fehlt er, ein neuer.
- **Zurückholen:** Liste der Kopien; „Zurückholen“ lädt, entschlüsselt, prüft und legt das
  Archiv zu den anderen; Einspielen wie bisher. Kopien mit fremdem Schlüssel (neuer
  Server) fragen nach dem Wiederherstellungsschlüssel. Befehlszeile: `python -m app.ops
  backup decrypt DATEI --out ZIEL`, der Schlüssel über die Standardeingabe.
- **Sichtbar:** Stand, Fortschritt, letzte Kopie, Fehler in Worten unter Verwaltung →
  Sicherung; Eigentümer bekommen eine Mitteilung, wenn der Zugang fehlt oder fünf Versuche
  scheiterten. Zähler, Messwert und Alarm.
- **Trennen:** Zugang widerrufen und vergessen; Kopien, Schlüssel und Einstellung bleiben.
- Namen, Datei- und Ordner-Ids, Schlüssel nie in Logs, Metriken oder `NOTIFY`; im Audit nur
  Archivnamen (wie heute) und Zahlen.

## Worauf der Review besonders achtet

1. Verbindung reißt mitten im Hochladen ab → geht am bestätigten Byte weiter.
2. Drive ist voll → eigener Code in Worten, keine alte Kopie wird dafür gelöscht.
3. Kopie von Hand in Drive gelöscht oder Ordner im Papierkorb → nächste Kopie gelingt.
4. Falscher oder vertippter Schlüssel → klare Antwort, nichts liegt halb im Verzeichnis.
5. Trennen oder Wartung während einer Kopie → sie endet, ohne etwas zu schreiben.

## Aufgaben

- [ ] 1. `app/ops/sealing.py`: `new_key() -> str`, `parse_key(text) -> bytes`
  (`KeyInvalid`), `key_id(key) -> bytes`, `Sealed(path_file, size, key, salt)` mit `size`
  und `read_at(offset, length)`, `Opener(key)` mit `feed(bytes) -> bytes` und `finish()`
  (`WrongKey`, `Damaged`); `backup decrypt` in `ops/cli_backup.py`. Tests
  `test_sealing.py`: Rundweg für 0, 1, 1 MiB, 1 MiB+1, 3 MiB; `read_at` an jeder Stelle
  gleich dem Ganzen; Abschneiden, Vertauschen, Kippen, falscher Schlüssel; CLI.
- [ ] 2. Zweck `backup`: `Purpose`, `rules.py`, Migration (Prüfungen weiter, Tabelle
  `backup_drive`, Mitteilungsgrund), `oauth/flow.py`, `purpose_hooks.py`, Aufbewahrung,
  Schlüsseltausch.
- [ ] 3. Google-Seite: `google_transport`/`google_api` (Kopfzeilen senden und `Location`,
  `Range` lesen), `modules/backup_drive/client.py` (Ordner, Hochladen, Liste, Löschen,
  Laden in Stücken), Stub `tests/support/google_upload_stub.py`.
- [ ] 4. Dienst, Routen, Schemas, Audit, Ansagen (`backup.changed`), Mitteilung.
- [ ] 5. Worker-Schleife `worker/backup_drive.py`: kopieren, aufräumen, zurückholen;
  Zähler, Messwert, Alarm; privater Pfad.
- [ ] 6. Review Server, Befunde beheben.
- [ ] 7. Oberfläche `features/backup/drive/`, Texte de/en, Tests, e2e.
- [ ] 8. Dokumente de/en (GOOGLE, BACKUP/SICHERUNG, SECURITY, Freigabenotiz), CLAUDE.md.
- [ ] 9. Review Oberfläche und Dokumente, Befunde beheben, ganze Prüfung, PR.
