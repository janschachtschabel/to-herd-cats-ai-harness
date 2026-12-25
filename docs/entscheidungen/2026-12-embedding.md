# Entscheidung: das Embedding-Modell der Suche (M5-Rest, Task 10, F4 und F5)

Stand 19. Dezember 2026. Grundlage ist der Messbericht
[`2026-12-embedding-report.md`](2026-12-embedding-report.md) mit den Rohdaten in
`backend/scripts/embedding_eval/results/`. Gemessen wurde nach Entscheidung 14 des Plans
`docs/superpowers/plans/2026-12-18-m5-rest.md` mit 166 von Hand geprüften Fragen an 342
Quellen (901 Abschnitte) aus den Dokumenten des Repositorys.

## Ergebnis

- **F4 (Jan, 19.12.2026): `Snowflake/snowflake-arctic-embed-m-v2.0`**, Revision
  `95c274148085`, Apache-2.0, 305M Parameter, 768 Dimensionen, Präfix `query: ` für Fragen.
- **F5 (Jan, 19.12.2026): vorerst kein Reranker.** Der beste hebt die Rangfolge, ist auf
  einer CPU aber mehr als zehnmal zu langsam.

## Was gemessen wurde

Ein Lauf je Modell statt der geplanten drei. Jan hat den Umfang verkleinert, weil die
Vektoren auf 1 und 4 Kernen übereinstimmen (kleinster Kosinus 0,9999998), sodass weitere
Läufe nur die Zeiten wiederholt hätten. Die Trefferquoten tragen ein Bootstrap-Intervall
über die Fragen; für die Zeiten gibt es keine Spanne.

| Modell | Parameter | Hybrid R@10 | Hybrid MRR | Abfrage p50/p95, 1 Kern | Abfrage p50, 4 Kerne | Platte |
| --- | --- | --- | --- | --- | --- | --- |
| `snowflake-arctic-embed-l-v2.0` (Bezug) | 568M | 0,934 | 0,699 | – | 243 ms | – |
| **`snowflake-arctic-embed-m-v2.0`** | 305M | **0,922** | **0,696** | 114 / 164 ms | 93 ms | 1.181 MiB |
| `granite-embedding-97m-multilingual-r2` | 97M | 0,819 | 0,581 | 30 / 38 ms | 26 ms | 210 MiB |
| `granite-…-r2`, ONNX int8 | 97M | 0,759 | 0,492 | ≈ 10 ms ¹ | – ¹ | 118 MiB |
| `m2v-qwen3-4b-256-edu` (statisch) | 123M | 0,428 | 0,244 | 0,1 / 0,2 ms | 0,1 ms | 255 MiB |
| Volltext allein (die App heute) | – | 0,133 | 0,119 | – | – | – |

¹ Die ONNX-Zeiten im Bericht sind wegen eines Messfehlers zu hoch (die Threads von
onnxruntime wurden nicht begrenzt); die Gegenprobe mit Threads = Kerne ergab etwa 10 ms.

Nicht in der Tabelle: `google/embeddinggemma-2`. Jan hat es während der Messung
herausgenommen, bevor seine Qualität ausgewertet war; auf 4 Kernen brauchte es 47 Minuten
für die 901 Abschnitte (granite knapp 6).

## Die Regel aus Entscheidung 14

1. Das statische Modell liegt 51 Punkte und 0,46 MRR unter dem besten: ausgeschieden.
2. Der beste Kandidat ist `arctic-embed-l` (0,934 / 0,699). Innerhalb von 3 Punkten und 0,03
   MRR liegt `arctic-embed-m` (1,2 Punkte, 0,003 darunter); `granite` liegt 11,5 Punkte
   darunter (95 %-Intervall des Abstands zu `arctic-embed-m`: −15,7 bis −5,4 Punkte).
3. Der kleinste Kandidat innerhalb der Grenzen ist `arctic-embed-m`. **Empfehlung:
   `arctic-embed-m`**, von Jan am 19.12.2026 so gewählt.

`arctic-embed-m` ist bei jeder Art von Frage am besten: Umformulierung 0,88, Synonym 0,91,
Tippfehler 0,92, englische Frage zu deutschem Text 0,94, Fachwort 1,00 (granite 0,78, 0,68,
0,79, 0,92, 1,00).

## Was die Wahl kostet

- **Suchzeit:** p95 164 ms je Abfrage-Embedding auf 1 Kern, unter Fremdlast gemessen (der
  Bericht nennt sie). Entscheidung 17 lässt einer Abfrage 200 ms, danach sucht sie nur im
  Volltext. Das reicht, aber knapp; Task 11 misst das Embedding im API-Prozess noch einmal.
- **Speicher:** etwa 1,1 GiB je API-Prozess und bis 3 GiB im Worker beim Einbetten in großen
  Stapeln (PyTorch). Die heutigen Grenzen im Chart (Worker 512Mi) und der kleinste
  Hostinger-VPS reichen dafür nicht; Task 11 und 13 setzen Stapelgröße und Speichergrenzen
  und nennen den Bedarf in `docs/INSTALLATION.md` und im Steckbrief.
- **Platte:** 1,2 GiB im Modell-Volume.
- **Eigener Code des Modells:** `arctic-embed-m` braucht `trust_remote_code` (seine
  Architektur ist nicht in `transformers`). Die App darf ihn nur aus der festen Revision
  laden. Mit `use_memory_efficient_attention` und `unpad_inputs` auf `false` braucht er kein
  xformers und trifft die Beispielwerte der Card genau. Ob die App das Modell über PyTorch mit
  diesem Code oder über eine ONNX-Datei (ohne fremden Code, ohne PyTorch im Image) lädt,
  entscheidet Task 11. Offen dafür ist die Qualität der int8-Datei von `arctic-embed-m`: bei
  granite kostete int8 6 Punkte.

## Reranker (F5)

Gemessen mit 50 Paaren zu 512 Token je Abfrage auf der Hybridliste von `arctic-embed-m`:

| Reranker | Lizenz | Zeit je Abfrage |
| --- | --- | --- |
| `Horizon-Labs/multilingual-reranker-small` (141M, int8) | Apache-2.0 | 23–29 s auf 4 logischen Kernen, 10–13 s auf allen 16 |
| `syntriq/lupe-multilingual-reranker-base` (308M, int8) | Apache-2.0 | 42–109 s (die int8-Datei verlangt AVX-512 VNNI, das die CPU nicht hat) |

Selbst mit 10 Paaren zu 256 Token auf allen Kernen brauchte der kleine 1,1 s.

Wirkung auf die Treffer (alle 166 Fragen, Hybridliste von `arctic-embed-m`, je int8):

| Reranker sortiert neu | R@10 | MRR |
| --- | --- | --- |
| nichts (ohne Reranker) | 0,922 | 0,696 |
| `multilingual-reranker-small`, erste 10 / 20 / 50 | 0,922 / 0,952 / 0,946 | 0,752 / 0,754 / 0,752 |
| `cross-encoder/msmarco-MiniLM-L12-en-de-v1` (nur Vergleich), erste 10 / 20 / 50 | 0,922 / 0,898 / 0,825 | 0,655 / 0,615 / 0,584 |

`multilingual-reranker-small` erfüllt die Qualitätsbedingung von F5 knapp (MRR + 0,056; 95 %
Intervall des Gewinns 0,003 bis 0,107), mehr als die ersten 20 zu sortieren bringt nichts. Für
20 Treffer brauchte er 5,5 bis 5,7 s auf allen 16 logischen Kernen (auf 256 Token gekürzt 2,4
bis 2,5 s, Qualität dann nicht gemessen; auf 4 Kernen 13,5 bis 16,9 s, unter Fremdlast von 3
bis 4 Kernen), die Suche selbst rund 0,1 s. Die
Zeitbedingung (unter 500 ms auf vier Kernen) ist um mehr als eine Größenordnung verfehlt.
Jan hat am 19.12.2026 entschieden: zum Anfang ohne Reranker. Denkbar bleibt er später auf
einem Server mit GPU oder für Suchen von Agenten, bei denen Sekunden nicht stören.

`cross-encoder/msmarco-MiniLM-L12-en-de-v1` wurde auf Jans Wunsch als Vergleich gemessen; er
macht die Rangfolge schlechter, am stärksten bei Tippfehlern und Synonymen, und käme wegen der
MS-MARCO-Trainingsdaten ohnehin nicht in Frage (Entscheidung 14). Lupe ist nur auf sein Tempo
gemessen; die Messung seiner Wirkung wurde nach Jans Entscheidung nach 32 von 166 Fragen
abgebrochen.

## Nachtrag 25.12.2026: 8-Bit-Gewichte

Jan hat am 25.12.2026 entschieden, dasselbe Modell mit 8-Bit-Gewichten zu nutzen, weil es
deutlich weniger Speicher braucht. Gemessen mit denselben 166 Fragen und 901 Stücken auf
einem Runner mit 4 vCPU (Workflow „Models“, `backend/scripts/embedding_eval/variants.py` im Commit `de7d88e`):

| | Volle Gewichte (1.2.0) | 8 Bit, je ein Text |
| --- | --- | --- |
| Datei | 1.226 MB | 311 MB |
| Speicher gehalten, nach dem Laden | 1.662 MiB | 780 MiB |
| Spitze beim Laden | 2.037 MiB | 788 MiB |
| Spitze bei zwei langen Fragen zugleich | 1.743 MiB | 860 MiB |
| Spitze beim Indexieren | 2.941 MiB (Stapel von 8) | 997 MiB |
| Frage in Vektor, p50/p95 | 28/34 ms | 11/14 ms |
| 901 Stücke | 565 s (1,6 je s) | 198 s (4,6 je s) |
| Recall@10 | 91,6 % | 89,8 % |
| MRR | 0,702 | 0,687 |

Die Speicherwerte gelten für den ganzen Messprozess, der ohne Modell 89 MiB belegt. Je ein
Text statt acht auf einmal ist mit 8 Bit sparsamer (997 statt 2.024 MiB) und schneller
(4,6 statt 2,9 Stücke je Sekunde). Recall und MRR gelten für die Suche allein nach
Bedeutung; die App sucht zusätzlich nach Wörtern.

## Wie belastbar das ist

- Die Trefferquoten hängen nicht von Last oder Kernen ab.
- Die Zeiten sind grobe, eher zu hohe Werte: andere Programme belegten bei der Gegenprobe 2
  bis 3 Kerne, „4 Kerne“ sind 4 logische (2 echte) eines Ryzen 7 7730U unter Windows 11, und
  eine Messung der Nacht brach mit einem Neustart der Claude-App ab. Von `arctic-embed-l`
  fehlen die Zeiten auf 1 Kern; es war nur der Bezug.
- Datenbank: PostgreSQL 17.11 mit pgvector 0.8.6 (Compose und Chart nutzen pg17).
