# Plan: Embedding-Modell aus der App, als int8

Konzept: [`2026-12-25-embedding-modell-aus-der-app-design.md`](../specs/2026-12-25-embedding-modell-aus-der-app-design.md).
Keine Migration, keine neue Einstellung. Jede Aufgabe mit Test zuerst.

1. **Messen** (Workflow „Models“, Job `variants`, `scripts/embedding_eval/variants.py`, beide nur im Commit `de7d88e`):
   die 8-Bit-Dateien der festen Revision gegen fp32: Trefferqualität deutsch, Spitze des
   Speichers beim Indexieren und Suchen je Prozess, Tempo; Stapelgröße und Einstellungen
   der Laufzeit.
2. **Modell umstellen**: `search/model.py` (`ONNX`, `NAME`, `EARLIER`, `FORMER`,
   `DOWNLOAD_BYTES`), `fetch_model.PINNED`, `embedder.LOAD_MEMORY`; alte Gewichte nach dem
   Wechsel löschen; ein Index mit altem Namen wird von selbst neu gebaut.
3. **Installieren im Server**: `core/memory.py`, `hub_files` mit Fortschritt,
   `search/model_install.py`, `POST|DELETE /api/ai/embedding-index/model`, Audit.
4. **Oberfläche**: `features/ai/index/ModelCard.tsx`, Texte deutsch und englisch.
5. **Betrieb und Doku**: Compose, Chart, `AI.md`/`KI.md`, `DOCKER-SERVER.md`,
   `CONFIGURATION.md`, `INSTALLATION.md`, `RELEASE-NEXT.md`, `CLAUDE.md`.
6. **Review** durch einen frischen Prüfer, Korrekturen, CI, Merge.
