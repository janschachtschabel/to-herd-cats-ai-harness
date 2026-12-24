# Profile und eigener Wissensbereich: Umsetzungsplan

Entwurf: `docs/superpowers/specs/2026-12-24-profile-und-wissensbereich-design.md`.
Je Aufgabe: Test zuerst, umsetzen, ruff/mypy/oxlint, commit.

- [ ] **1 Profil im Backend.** Migration `a4c6e8b0d2f7` auf `f2b4d6a8c1e3`: `app_user.position`
  varchar(120) und `introduction` varchar(2000), beide `NOT NULL DEFAULT ''`, `photo_tag`
  varchar(16) null; Tabelle `person_photo` (`user_id` PK, FK cascade; `org_id`; `data`).
  `PATCH /api/auth/me` nimmt `name`, `position`, `introduction`; `PUT|DELETE
  /api/auth/me/photo?version=`. `users/photo.py` (rein): `clean(data) -> bytes`, JPEG ohne
  Zusatzdaten. Tests `test_profile_presentation.py`, `test_profile_photo.py`.
- [ ] **2 Personen lesen.** Modul `modules/people`: `GET /api/people?q=`, `/{id}`,
  `/{id}/photo`. Tests `test_people.py`, `test_private_path_people.py`; Routentabelle,
  Aufbewahrung.
- [ ] **3 Dateien eines Bereichs.** `GET /api/spaces/{id}/attachments?q=`
  (`wiki/space_files.py`). Test `test_space_files.py`.
- [ ] **4 Oberfläche Profil und Team.** `features/people/` (Avatar, Liste, Seite,
  Formular, Bildzuschnitt), Routen `/team`, `/team/$personId`, Link an Nachrichten, Menü.
- [ ] **5 Oberfläche Mein Bereich und Dateien.** Reihenfolge der Seitenleiste, leerer
  Bereich, Reiter „Dateien“.
- [ ] **6 Demo, e2e, Rundgang, Doku** in beiden Sprachen, RELEASE-NEXT, CLAUDE.md.
- [ ] **7 Prüfung** durch einen frischen Prüfer, Korrekturen, Pull Request.
