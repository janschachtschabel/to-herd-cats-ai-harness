# To Herd Cats: nächste Freigabe (noch nicht veröffentlicht)

Diese Notiz sammelt, Aufgabe für Aufgabe, was nach [`RELEASE-1.3.0.md`](RELEASE-1.3.0.md)
(Alembic-Revision `a4c6e8b0d2f7`, `backend/alembic/RELEASED`) dazukommt, bis zum nächsten
Tag; dann wird daraus die Notiz der nächsten Freigabe.

Jede Revision nach `a4c6e8b0d2f7` ist nur erweiternd (`scripts/check_migrations.py`); ein
Zurückbau braucht `contract_of` einer freigegebenen Revision
([`BETRIEB.md`](de/BETRIEB.md#freigaben-und-updates)).

## Was neu ist

- **Sicherungen zusätzlich nach Google Drive.** Unter Verwaltung → Sicherung verbindet die
  Inhaberin oder der Inhaber ein Google-Konto; jede neue Sicherung wird dann von selbst
  dorthin kopiert, vorher hier verschlüsselt. Ein Wiederherstellungsschlüssel, der außerhalb
  des Servers gehört, öffnet die Kopien wieder: in der App („Zurückholen“) oder mit
  `python -m app.ops backup decrypt`. Alte Kopien räumt die App ab (14 bleiben, einstellbar).
  Die App sieht in Google Drive nur ihre eigenen Dateien (`drive.file`). Sicherungen im
  Volume und restic bleiben, wie sie sind; keine neue Einstellung, auch nicht in der
  `docker-compose.yml` ([`SICHERUNG.md`](de/SICHERUNG.md#kopien-in-google-drive)).

## Für den Betrieb

- Migration `c8d2f4a6b9e1` (nur erweiternd). Metriken
  `herd_backup_drive_last_success_timestamp_seconds` und `herd_backup_drive_failing`, Alarm
  `HerdBackupDriveFailing`.
- Ein Rückbau auf 1.3.0 braucht nichts weiter: 1.3.0 übergeht die Verbindung, das Kopieren
  ruht, und die Kopien bleiben in Google Drive.
- Gegen nachgebildete Google-Dienste geprüft; die Probe mit einem echten Google-Konto steht
  aus.
