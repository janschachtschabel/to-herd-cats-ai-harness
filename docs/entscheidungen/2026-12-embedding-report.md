# Messbericht: Embedding-Modelle und Reranker (M5-Rest, Task 10)

Gemessen am 18. und 19. Dezember 2026 nach `backend/scripts/embedding_eval/README.md`.

- **Entscheidung 14:** Empfehlung `snowflake-arctic-embed-m-v2.0` (Hybrid Recall@10 0,922, MRR 0,696).
- **F5:** Kein Reranker; Jan hat das am 19. Dezember für den Anfang so entschieden.
  `multilingual-reranker-small` hebt den MRR um 0,056, braucht auf 4 Kernen aber mindestens 23 s
  je Abfrage (50 Paare), erlaubt sind 0,5 s.

Die Tabellen unter „Auswertung“ sind die Ausgabe von `report.py` (nur die Überschriften eine
Ebene tiefer). Alles davor ist von Hand ergänzt.

## Abweichungen vom Plan

- **Ein Lauf je Modell statt drei**, auf Jans Wunsch nach einem kleineren Umfang. Die Vektoren
  auf 1 und 4 Kernen stimmen überein (kleinster Kosinus 0,9999998). Für die Zeiten gibt es
  damit keine Spanne.
- **`embeddinggemma-2` fehlt.** Jan hat es während der Messung herausgenommen, bevor seine
  Qualität ausgewertet war. Auf 4 Kernen brauchte es 2.796 s für die 901 Abschnitte.
- **`snowflake-arctic-embed-l-v2.0` (nur Referenz) fehlt in den Tabellen**, weil seine Messung
  auf 1 Kern abgebrochen ist. Aus den vollständigen Vektoren der Messung auf 4 Kernen, mit
  derselben Suche ausgewertet: Hybrid Recall@10 0,934, MRR 0,699; Vektor 0,934 und 0,694;
  Korpus 2.864 s, Abfrage p50/p95 243/289 ms. `arctic-embed-m` liegt damit 1,2 Punkte und 0,003
  MRR darunter, also innerhalb der Grenzen von Entscheidung 14. Die Empfehlung bleibt gleich.
- **Reranker nicht mit `measure.py rerank` gemessen**, deshalb ist die Tabelle „Reranker (F5)“
  unten leer. Tempo auf 4 Kernen mit wenigen Fragen, Qualität mit allen 166 Fragen auf allen
  Kernen. Die Qualität von Lupe ist nicht gemessen: nach Jans Entscheidung abgebrochen.
- **`cross-encoder/msmarco-MiniLM-L12-en-de-v1`** kam auf Jans Vorschlag dazu.
- **Postgres 17.11 mit pgvector 0.8.6** statt pg16: Docker Hub war nicht erreichbar. Compose und
  Chart nutzen ebenfalls pg17.
- `snowflake-arctic-embed-m-v2.0` läuft mit `use_memory_efficient_attention` und `unpad_inputs`
  auf `false`, sonst verlangt sein Code xformers. Die Beispielwerte der Card (0,3272 und 0,0696)
  werden genau getroffen.
- Alle Reranker sind auf 512 Token je Paar begrenzt, wie ihre Cards es nennen.

## Maschine

AMD Ryzen 7 7730U (8 Kerne, 16 logische, AVX2, kein AVX-512), 15,3 GB RAM, Windows 11 Home
10.0.26300, Netzbetrieb, Energieschema „Ausbalanciert“. Python 3.13.5, torch 2.16.0 (CPU),
transformers 4.57.6, sentence-transformers 5.7.0, onnxruntime 1.32.0, model2vec 0.9.0.

## Wie belastbar die Zeiten sind

Die Trefferquoten hängen nicht von der Auslastung ab. Die Zeiten sind nur grobe Werte, eher zu
hoch:

1. **Fremdlast.** Bei der Gegenprobe am 19. Dezember belegten andere Programme (vor allem Chrome,
   ein HP-Dienst und die Windows-Suche) rund 2 bis 3 Kerne; die gemessenen Modelle bekamen nur
   etwa 2,3 von 4 Kernen. Wie hoch die Last während der Läufe war, ist nicht aufgezeichnet.
2. **„4 Kerne“ sind hier 4 logische, also 2 echte Kerne** (`cpu_affinity` 0 bis 3).
3. **Messfehler bei ONNX.** `models.py` begrenzt die Threads von onnxruntime nicht: es startet
   mehr, als Kerne gebunden sind. Die Zeiten von `granite-…-onnx-int8` in der Kostentabelle sind
   deshalb **falsch, auf 1 Kern rund achtfach zu hoch**. Die Qualität betrifft das nicht.

Gegenprobe (je 3 Wiederholungen, unter Fremdlast, nicht Teil von `results/`):

| Messung | Threads wie im Skript | Threads = Kerne | PyTorch-Fassung |
| --- | --- | --- | --- |
| granite, 40 Fragen, 1 Kern | 3,2–3,5 s (ONNX) | 0,4 s (ONNX) | 1,4–1,7 s |
| granite, 32 Abschnitte, 4 Kerne | 19,0–19,4 s (ONNX) | 14,6–15,2 s (ONNX) | 17,6–18,6 s |

Die int8-Fassung von granite ist also schneller als die PyTorch-Fassung, verliert aber 6 Punkte
Recall@10.

## Reranker

Hybridliste von `snowflake-arctic-embed-m-v2.0`, Text wie in `measure.py`, höchstens 512 Token je
Paar, int8-ONNX-Dateien.

### Qualität (alle 166 Fragen)

Neu sortiert werden nur die ersten N Treffer. In Klammern das 95-%-Intervall des Abstands zu „ohne
Reranker“ (Bootstrap wie in `report.py`).

| Reranker | N | Recall@10 | MRR@10 |
| --- | --- | --- | --- |
| ohne | – | 0,922 | 0,696 |
| `multilingual-reranker-small` | 10 | 0,922 | 0,752 (+0,008 bis +0,104) |
| `multilingual-reranker-small` | 20 | 0,952 (−0,006 bis +0,066) | 0,754 (+0,008 bis +0,107) |
| `multilingual-reranker-small` | 50 | 0,946 (−0,018 bis +0,072) | 0,752 (+0,003 bis +0,107) |
| `msmarco-MiniLM-L12-en-de-v1` | 10 | 0,922 | 0,655 (−0,092 bis +0,012) |
| `msmarco-MiniLM-L12-en-de-v1` | 20 | 0,898 (−0,072 bis +0,018) | 0,615 (−0,139 bis −0,027) |
| `msmarco-MiniLM-L12-en-de-v1` | 50 | 0,825 (−0,157 bis −0,042) | 0,584 (−0,172 bis −0,054) |

MiniLM ist auch in voller Genauigkeit schlechter als kein Reranker (24 Fragen, N = 50: MRR 0,694
ohne, 0,527 voll, 0,484 int8).

### Tempo (unter Fremdlast)

| Reranker | Paare | Kerne | Fragen | Zeit je Abfrage |
| --- | --- | --- | --- | --- |
| `multilingual-reranker-small` | 50 | 4 logische, Threads wie im Skript | 10 | 29,8–58,0 s, Median 34,6 s |
| `multilingual-reranker-small` | 50 | 4 logische, 4 Threads | 3 | 23,3–29,0 s |
| `multilingual-reranker-small` | 50 | alle 16 logischen | 166 | Median 12,3 s, p95 14,1 s |
| `multilingual-reranker-small` | 20 | 4 logische, 4 Threads | 4 | 13,5–16,9 s |
| `multilingual-reranker-small` | 20 | alle 16 logischen | 6 | 5,5–5,7 s |
| `multilingual-reranker-small`, 256 Token | 20 | alle 16 logischen | 6 | 2,4–2,5 s |
| `msmarco-MiniLM-L12-en-de-v1` | 50 | alle 16 logischen | 166 | Median 5,8 s, p95 6,4 s |
| `lupe-multilingual-reranker-base` | 50 | 4 logische, Threads wie im Skript | 3 | 42,3–108,5 s, Median 77,6 s |

Die Qualität mit 256 Token ist nicht gemessen. Die int8-Datei von Lupe ist für AVX-512 VNNI gebaut,
das diese CPU nicht hat.

## Auswertung

### Qualität (Spanne über die Läufe)

| Modell | Hybrid R@10 | Hybrid MRR | Volltext R@10 | Volltext MRR | Vektor R@10 | Vektor MRR | Vektor exakt R@10 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `granite-embedding-97m-multilingual-r2-onnx-int8` | 0.759 | 0.492 | 0.133 | 0.119 | 0.717 | 0.425 | 0.717 |
| `granite-embedding-97m-multilingual-r2` | 0.819 | 0.581 | 0.133 | 0.119 | 0.801 | 0.555 | 0.801 |
| `m2v-qwen3-4b-256-edu` | 0.428 | 0.244 | 0.133 | 0.119 | 0.319 | 0.168 | 0.319 |
| `snowflake-arctic-embed-m-v2.0` | 0.922 | 0.696 | 0.133 | 0.119 | 0.916 | 0.702 | 0.916 |

### Hybrid, Recall@10 je Art der Frage

| Modell | paraphrase | synonym | typo | english | term |
| --- | --- | --- | --- | --- | --- |
| `granite-embedding-97m-multilingual-r2-onnx-int8` | 0.68 | 0.62 | 0.67 | 0.92 | 1.00 |
| `granite-embedding-97m-multilingual-r2` | 0.78 | 0.68 | 0.79 | 0.92 | 1.00 |
| `m2v-qwen3-4b-256-edu` | 0.48 | 0.35 | 0.38 | 0.14 | 0.95 |
| `snowflake-arctic-embed-m-v2.0` | 0.88 | 0.91 | 0.92 | 0.94 | 1.00 |

### Kosten (Spanne über die Läufe)

| Modell | Parameter | Dim. | Abschn./s 1 Kern | Abschn./s 4 Kerne | Abfrage p50/p95 ms 1 Kern | Abfrage p50/p95 ms 4 Kerne | RAM API MiB | RAM Worker MiB | Kaltstart s | Platte MiB |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `granite-embedding-97m-multilingual-r2-onnx-int8` | 97M | 384 | 1.0 | 2.4 | 74.8 / 102.4 | 27.2 / 54.9 | 784 | 5411 | 15.6 | 118 |
| `granite-embedding-97m-multilingual-r2` | 97M | 384 | 1.7 | 2.6 | 29.8 / 37.7 | 25.6 / 36.8 | 1067 | 2085 | 18.2 | 210 |
| `m2v-qwen3-4b-256-edu` | 123M | 256 | 1207.3 | 1222.4 | 0.1 / 0.2 | 0.1 / 0.2 | 1048 | 1049 | 7.0 | 255 |
| `snowflake-arctic-embed-m-v2.0` | 305M | 768 | 0.5 | 0.8 | 113.8 / 163.6 | 93.0 / 124.4 | 1109 | 3073 | 34.9 | 1181 |

### Modelle

| Name | Repository | Revision | Lizenz | Trainingsdaten (Card) | Remote-Code |
| --- | --- | --- | --- | --- | --- |
| `granite-embedding-97m-multilingual-r2-onnx-int8` | `ibm-granite/granite-embedding-97m-multilingual-r2` | `d0638e6c9b1f` | apache-2.0 | – | nein |
| `granite-embedding-97m-multilingual-r2` | `ibm-granite/granite-embedding-97m-multilingual-r2` | `d0638e6c9b1f` | apache-2.0 | – | nein |
| `lupe-multilingual-reranker-base` | `syntriq/lupe-multilingual-reranker-base` | `680f237e6a7b` | apache-2.0 | sentence-transformers/miracl, wikimedia/wikipedia, HuggingFaceFW/fineweb-2, HuggingFaceFW/finepdfs, PaDaS-Lab/webfaq-retrieval, cross-encoder/ettin-reranker-v1-data | nein |
| `m2v-qwen3-4b-256-edu` | `JanSchachtschabel/m2v-qwen3-4b-256-edu` | `42d45501bd8a` | apache-2.0 | JanSchachtschabel/synthetic-german-educational-materials-50k | nein |
| `msmarco-minilm-l12-en-de-v1` | `cross-encoder/msmarco-MiniLM-L12-en-de-v1` | `6956d9226bd4` | apache-2.0 | sentence-transformers/msmarco | nein |
| `multilingual-reranker-small` | `Horizon-Labs/multilingual-reranker-small` | `71cee4be4604` | apache-2.0 | HuggingFaceFW/fineweb-2, HuggingFaceFW/fineweb, Horizon-Labs/multilingual-rerank-distill, miracl/miracl, PaDaS-Lab/webfaq | nein |
| `snowflake-arctic-embed-l-v2.0` | `Snowflake/snowflake-arctic-embed-l-v2.0` | `ac6544c8a46e` | apache-2.0 | – | nein |
| `snowflake-arctic-embed-m-v2.0` | `Snowflake/snowflake-arctic-embed-m-v2.0` | `95c274148085` | apache-2.0 | – | ja |

### Regel aus Entscheidung 14

- best hybrid: `snowflake-arctic-embed-m-v2.0` (Recall@10 0.922, MRR 0.696)
- static `m2v-qwen3-4b-256-edu` not within the margins
- smallest within the margins: `snowflake-arctic-embed-m-v2.0`
- **Empfehlung: `snowflake-arctic-embed-m-v2.0`**

- `granite-embedding-97m-multilingual-r2-onnx-int8` − `snowflake-arctic-embed-m-v2.0`: R@10 95 % [-0.223, -0.102], MRR [-0.256, -0.150]
- `granite-embedding-97m-multilingual-r2` − `snowflake-arctic-embed-m-v2.0`: R@10 95 % [-0.157, -0.054], MRR [-0.165, -0.068]
- `m2v-qwen3-4b-256-edu` − `snowflake-arctic-embed-m-v2.0`: R@10 95 % [-0.572, -0.422], MRR [-0.519, -0.387]

### Reranker (F5)

| Reranker | auf | R@10 vorher → nachher | MRR vorher → nachher | ms/Abfrage p50/p95 1 Kern | ms/Abfrage p50/p95 4 Kerne | F5 |
| --- | --- | --- | --- | --- | --- | --- |
