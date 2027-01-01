# Plan: Word- und Excel-Dateien durch die KI

Entwurf: `docs/superpowers/specs/2027-01-01-word-und-excel-dateien-design.md`. Je Aufgabe Test
zuerst, dann der kleinste Code, dann Commit.

1. `modules/office/formulas*.py`: Zerlegen, Erlaubnisliste, Berechnung in Abhängigkeitsfolge,
   begrenzte Arbeit, Fehler mit Zelle. Tests `test_office_formulas.py`.
2. `modules/office/spreadsheet.py`: Blätter, Spaltenformate, Summenzeile, Kopfzeile. Tests mit
   dem eigenen Leser (`conversion/xlsx_text`), dazu LibreOffice von Hand.
3. `modules/office/document*.py`: Überschriften, Absätze, Hervorhebung, Links, Listen, Tabellen,
   Code, Zitat, Linie, Fußzeile. Tests mit `conversion/docx_text`; feindliche Eingaben gezählt.
4. Werkzeuge `agents/toolbox/file_writing.py` (Ziel, Rechte, Lecks, Sperre, Ablage), Katalog,
   `SpaceFiles.page(by=)`, `add_stored(by=)`, `mcp_tools/run_answer`, Chatgebiet, Anleitung des
   Chats. Tests: Rechte, Entwurf, Marken, Freigabe, Wiederholung, privater Pfad.
5. Migration auf `a3e7c1f9b5d2`: Verbote bleiben, Wiki-Pflege ohne die Werkzeuge.
6. Oberfläche: Namen, Freigabekarte, Texte de und en; e2e im Chat mit dem Stub.
7. Dokumente de und en, `RELEASE-NEXT.md`, `CLAUDE.md`; Prüfung, Nachbesserung, volle Tests, PR.
