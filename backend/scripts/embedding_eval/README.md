# Embedding- und Reranker-Vergleich (M5-Rest, Task 10)

Misst die Kandidaten aus Entscheidung 14 des Plans
`docs/superpowers/plans/2026-12-18-m5-rest.md` auf deutschen Texten dieses Repositorys,
damit Jan das lokale Embedding-Modell (F4) und den Reranker (F5) wählen kann. Das
Ergebnis steht in `docs/entscheidungen/2026-12-embedding.md`. Nichts hiervon ist Code
der App: die Bibliotheken der Modelle sind keine Abhängigkeit des Backends, alle Skripte
importieren sie zur Laufzeit über `importlib`.

| Datei | Inhalt |
|---|---|
| `dataset.py` | Quellen, Abschnitte (Entscheidung 15) und die Prüfung der Paare |
| `data/pairs.jsonl` | 166 von Hand geprüfte Frage-Treffer-Paare |
| `data/candidates.json` | Modelle, Revision, Präfixe aus der Model Card, `card_checked` |
| `models.py` | lädt und rechnet ein Modell in einem Kindprozess auf 1 oder 4 Kernen |
| `search.py` | Volltext wie die App, Vektor mit pgvector/HNSW, RRF (Entscheidung 18) |
| `measure.py` | `fetch`, `run`, `rerank`; schreibt `results/` |
| `query_times.py` | Suche mit dem echten Modell im Workflow „Models“: Zeit je Anfrage, Speicher, Kosinus der Antworten gegen die Untergrenze (Task 12) |
| `report.py` | Tabellen, Spannen und das Urteil nach den Regeln unten |

## Der Datensatz

- **Quellen:** die Benutzer- und Betriebsdokumente unter `docs/` (ohne Release-Notizen)
  in der festen Revision `DOCS_REV`, je `##`-Abschnitt eine Quelle (Abschnitte über
  12.000 Zeichen auch an `###`), dazu die zwei Demo-Seiten und die drei Demo-Tickets mit
  Beschreibung: 342 Quellen. Eine Quelle steht für eine Wiki-Seite oder ein Ticket; ihr
  Titel ist „Dokument – Abschnitt – Unterabschnitt“.
- **Abschnitte:** nach Entscheidung 15 (höchstens 2.000 Zeichen, geschnitten an
  Überschriften und Absätzen, dann an Sätzen und Wörtern, 200 Zeichen Überlappung): 901.
- **Paare:** 166 Fragen, jede mit den Quellen, die sie beantworten (die erste ist die
  Hauptquelle; weitere nur, wenn ihr Text die Frage ebenfalls beantwortet) und einem
  wörtlichen Beleg aus der Hauptquelle. Arten: Umformulierung (50), Synonym (34),
  Tippfehler (24), englische Frage zu deutschem Text (36), Fachwort (22).
  `python -m scripts.embedding_eval.dataset check` prüft Ids, Arten, Quellen und dass
  jeder Beleg in seiner Quelle steht; `sources --grep WORT` und `show QUELLE` helfen beim
  Schreiben neuer Paare.
- **Grenzen des Datensatzes:** Die Fragen hat Claude nach dem Lesen der Texte
  geschrieben; sie können näher an der Wortwahl der Texte liegen als echte Fragen. Die
  Dokumente sind technischer als ein typisches Firmenwiki. 166 Fragen sind wenig: ein
  Unterschied von 3 Prozentpunkten sind 5 Fragen. Darum nennt der Bericht zu jedem
  Kandidaten das 95-%-Intervall seines Abstands zum besten (Bootstrap über die Fragen).

## Vorab festgelegt (vor der ersten Messung)

- **Recall@10:** Anteil der Fragen, bei denen mindestens eine relevante Quelle unter den
  ersten 10 steht. **MRR@10:** Mittel von 1/Rang der ersten relevanten Quelle, 0 hinter
  Rang 10.
- **Volltext** genau wie die App (`app/modules/search/repository.py`, `wiki/models.py`):
  Gewichte A für den Titel (deutsch und `simple`), B für den Text,
  `websearch_to_tsquery('german', q) || websearch_to_tsquery('simple', q)`,
  `ts_rank_cd` plus 1,0, wenn der Titel mit einer Frage von höchstens 50 Zeichen
  beginnt; die besten 200, bei gleichem Wert nach Id. `websearch_to_tsquery` verknüpft
  die Wörter mit UND: lange Fragen finden im Volltext oft nichts. Das ist das Verhalten
  der App und wird so gemessen.
- **Vektor:** die 200 nächsten Abschnitte nach Kosinusabstand über einen HNSW-Index
  (pgvector, Standardwerte `m`/`ef_construction`, `hnsw.ef_search = 200`, sonst
  liefert HNSW höchstens 40 Zeilen); eine Quelle zählt mit ihrem besten Abschnitt.
  Zum Vergleich dieselbe Liste exakt ohne Index (`vector_exact`).
- **Hybrid:** Entscheidung 18, `Σ 1/(60 + Rang)`; der Rang einer Vektorquelle ist der
  Platz ihres besten Abschnitts unter den 200 Abschnitten.
- **Präfixe** aus der Model Card jedes Modells (`candidates.json`); `measure.py run`
  verweigert ein Modell, dessen Card nicht gelesen ist (`card_checked`).
- **Kosten:** jedes Modell läuft in zwei frischen Kindprozessen, auf 1 und auf 4 Kerne
  gepinnt (`sched_setaffinity`, `OMP_NUM_THREADS` u. a., `torch.set_num_threads`),
  ohne Netz (`HF_HUB_OFFLINE`). Kaltstart = Import, Laden und die erste Abfrage (Dateien
  im Seitencache). Abfragezeit = jede der übrigen 165 Fragen einzeln (p50, p95).
  Durchsatz = alle 901 Abschnitte in Stapeln zu 32. **RAM je API-Prozess** = Spitze des
  Prozesses nach Laden und den Abfragen auf 1 Kern; **RAM Worker** = Spitze nach dem
  Korpus auf 4 Kernen. Platte = die geladenen Dateien. Die Vektoren beider Prozesse
  werden verglichen (kleinster Kosinus).
- **Drei Läufe** je Modell, die Reihenfolge der Kerne wechselt. Die Qualität ist
  deterministisch (dieselben Vektoren); die Spannen zeigen vor allem die Zeiten.
- **Regel aus Entscheidung 14:** Nur Gewichte unter Apache-2.0 oder MIT (Lizenzfeld der
  Card) zählen. Das statische Modell, wenn seine Hybridsuche bei Recall@10 höchstens 3
  Punkte und bei MRR höchstens 0,03 unter dem besten Kandidaten liegt; sonst der
  kleinste Kandidat (Parameter) unter 600M, für den dasselbe gilt, bei Gleichstand der
  mit weniger RAM je API-Prozess (so wählt sich zwischen derselben Gewichtung als
  PyTorch und als ONNX int8); sonst der beste unter 600M Parametern.
- **Reranker (F5):** Cross-Encoder auf die ersten 50 der Hybridliste; Text je Quelle =
  Titel und ihr bester Abschnitt (der beste Vektorabschnitt, sonst der beste im
  Volltext). Eingebaut wird er nur, wenn er Recall@10 um mindestens 5 Punkte oder MRR
  um mindestens 0,05 hebt **und** p95 einer Abfrage (50 Paare) auf 4 Kernen unter
  500 ms bleibt. Gemessen auf der Hybridliste des empfohlenen Modells (und des besten,
  wenn es ein anderes ist).

## Ablauf

Auf einer Maschine, die `huggingface.co` (mit `*.huggingface.co`, `*.hf.co`) erreicht. Ein
geschütztes Modell (Lizenz auf der Hub-Seite bestätigen) braucht `HF_TOKEN`.

```bash
uv venv -p 3.13 /tmp/embed-venv
# Torch für die CPU (sonst zieht PyPI die CUDA-Pakete mit):
VIRTUAL_ENV=/tmp/embed-venv uv pip install torch --index-url https://download.pytorch.org/whl/cpu
VIRTUAL_ENV=/tmp/embed-venv uv pip install numpy "psycopg[binary]" huggingface_hub \
  model2vec "sentence-transformers[onnx]" psutil

# eine eigene Datenbank mit pgvector (der Name muss „measure“ enthalten)
createdb herd_embedding_measure && psql -d herd_embedding_measure -c 'CREATE EXTENSION vector'
export HERD_MEASURE_DATABASE_URL=postgresql://herd:…@localhost/herd_embedding_measure

cd backend
P=/tmp/embed-venv/bin/python
$P -m scripts.embedding_eval.measure fetch m2v-qwen3-4b-256-edu
#   … Model Card lesen (Pfad steht in results/models/<name>.json unter "card"),
#   Präfixe und onnx_file in data/candidates.json eintragen, revision auf den Commit
#   setzen, card_checked true, dann erneut fetch (der Eintrag muss zum Abruf passen)
for k in 1 2 3; do $P -m scripts.embedding_eval.measure run m2v-qwen3-4b-256-edu --run $k; done
$P -m scripts.embedding_eval.measure fetch multilingual-reranker-small --kind rerankers
for k in 1 2 3; do
  $P -m scripts.embedding_eval.measure rerank multilingual-reranker-small \
    --base m2v-qwen3-4b-256-edu --run $k --sample-one-core 40
done
$P -m scripts.embedding_eval.report > /tmp/report.md
```

`--sample-one-core N` misst auf einem Kern nur die ersten N Fragen (die Qualität kommt
immer aus allen Fragen auf 4 Kernen); der Bericht nennt die Zahl. `--dry-run` ersetzt das
Modell durch einen Hash-Encoder, nur um die Skripte zu prüfen: seine Dateien tragen
`"dry_run": true`, `report.py` lässt sie aus. Ergebnisse unter `results/` werden
eingecheckt, Vektoren und Aufgaben der Kindprozesse bleiben unter `--work`
(`embedding-eval` im Temp-Verzeichnis des Systems).

Unter Windows laufen die Skripte auch (ohne `/proc` und `sched_setaffinity`): Kerne
werden dann über `psutil` gebunden, der Speicher über `psutil` gelesen (`peak_wset`).
Postgres mit pgvector läuft dort am einfachsten in Docker
(`pgvector/pgvector:pg16`) oder WSL2. Jeder Lauf schreibt System und Prozessor unter
`machine` in seine Datei.
