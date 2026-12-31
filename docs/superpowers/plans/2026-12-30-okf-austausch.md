# OKF-Austausch: Umsetzungsplan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Ein Bereich lässt sich als OKF-Bündel (v0.3) ausgeben und ein OKF-Bündel (v0.1–0.3) einführen.

**Architecture:** Neues Paket `backend/app/modules/wiki/okf/` neben `vault/`. Reine Teile (Konzept,
Pfade, Links, Verzeichnis, Erkennung) ohne Datenbank; Ausgabe und Einfuhr nutzen `VaultRepository`,
`AttachmentService`, `PageService`. Keine Migration.

**Tech Stack:** Python 3.13, FastAPI, SQLAlchemy async, PyYAML; React, i18next.

**Spec:** `docs/superpowers/specs/2026-12-30-okf-und-ki-wikis-design.md`, Teil A. Teil B hat einen eigenen Plan.

## Global Constraints

- Dateien ≤ 300 Zeilen; SQL nur in `okf/repository.py`; kein Inhalt in Log, Audit, Outbox.
- `okf_version: "0.3"`; `type` ohne eigene Angabe `Wiki Page`; Schlüssel der App `x-to-herd-cats-ai-*`.
- Eine Einfuhr sperrt nur; Rechte wie bei Markdown und Obsidian.
- Texte in `de` und `en`; Dokumente zweisprachig.

## Review Focus

- Eigenschaften einer Seite sind kaputtes YAML oder haben doppelte Schlüssel → Ausgabe bleibt gültig, Rückweg verlustfrei.
- Seite mit Kurznamen `index`/`log`, auch mit Unterseiten → nie eine reservierte Datei.
- Bündel liegt in einem Unterordner oder im ZIP-Ordner → Wurzel wird gefunden, `/links` stimmen.
- Titel mit `[`, `]`, `|`, Umlauten, Leerzeichen → Links in `index.md` und Text bleiben Links.
- Obsidian-Vault mit `type`-Eigenschaften → bleibt ein Vault.

### Task 1: Konzept (Kopfzeile ↔ Seite)
Files: `okf/concept.py`, `vault/notes.py` (`mapping`, `repeated`), Test `tests/test_okf_concept.py`.
Produces: `Concept(title, type, draft, no_ai, tags, description, properties, body)`,
`read_concept(text, stem) -> Concept`, `write_concept(title, body, *, properties, tags, draft, locked, generated) -> str`.
- [ ] Tests: Hin und zurück gleich; Standardtyp fällt weg; `status: deprecated` bleibt; Skalar-Tag ist ein Tag; kaputte Eigenschaften; `generated` ersetzt nur, wenn gegeben; unlesbare Kopfzeile sperrt nur, wenn sie die Sperre nennt.
- [ ] Umsetzen, grün, Commit.

### Task 2: Pfade und Links
Files: `okf/paths.py`, `okf/links.py`, Test `tests/test_okf_links.py`.
Produces: `Paths.of(pages, files)` mit `page[id]`, `file[id]`; `to_okf(markdown, at, paths) -> str`;
`Targets(pages, files)`, `from_okf(markdown, at, targets) -> str`, `resolved(at, target) -> str | None`.
- [ ] Tests: relativ, Wurzel, `..` hinaus bleibt, Prozentkodierung, Sprungziel, Code bleibt, Verweis-Definitionen, `index`/`log`, `.md`-Datei.
- [ ] Umsetzen, grün, Commit.

### Task 3: Verzeichnis, Verlauf, Erkennung
Files: `okf/index.py`, `okf/bundle.py`, Test `tests/test_okf_bundle.py`.
Produces: `folder_index(...)`, `root_index(...)`, `log(...)`, `entries_in(text, folder) -> list[(path, title)]`;
`bundle_of(zipped) -> Bundle | None` (`root`, `version`, `own`, `locked`).
- [ ] Tests nach dem Review Focus; Umsetzen; Commit.

### Task 4: Ausgabe
Files: `okf/repository.py`, `okf/exporting.py`, `export.py`, `transfer_router.py`, Test `tests/test_okf_export.py`, `tests/support/okf_check.py` (die Muss-Regeln der Spezifikation).
Produces: `PageExport.export_space(actor, space_id, *, form: Form)`; `GET …/export?format=okf`.
- [ ] Tests: Baum, Entwürfe, Sperren, `generated` je Autor, Dateien; Prüfer. Commit.

### Task 5: Einfuhr
Files: `import_pages.py` (`PageMaker`, aus `transfer.py` gelöst), `okf/importing.py`, `transfer.py`, Test `tests/test_okf_import.py`, `tests/test_okf_round_trip.py`.
- [ ] Tests: fremdes Bündel, Rundreise, vorhandene Seiten, Sperren, übersprungene Einträge. Commit.

### Task 6: Oberfläche und Links auf Seiten
Files: `SpaceMenu.tsx`, `ImportDialog`-Texte, `queries.ts`, `MarkdownContent.tsx`, `routes.tsx` (`/go/page/<id>#teil`), Locales, Typen.
- [ ] Tests, Commit.

### Task 7: Dokumente, offizieller Prüfer, Review
`docs/OKF.md`, `docs/de/OKF.md`, `PAIRS`, Website, `RELEASE-NEXT.md`, `CLAUDE.md`.
