"""The one embedding model (Jan's choice of 19 December 2026, plan M5 rest decision 14,
`docs/entscheidungen/2026-12-embedding.md`): `Snowflake/snowflake-arctic-embed-m-v2.0`
(Apache-2.0, 768 dimensions, queries prefixed `query: `, documents as they are, the
CLS token pooled and normalised), at a pinned revision; no reranker. Its weights in
8 bits (Jan, 25 December 2026: less memory; measured by `scripts/embedding_eval/
variants.py`), as the publisher exported them.

`NAME` (model, revision and the weights' form, whose vectors differ) is what an index
generation records
(`embedding_index.model`): an index is served only by the model that built it. `FILES` are what
`python -m app.stack fetch-embedding-model` fetches; `MANIFEST` the file it writes
into the model directory beside them (`fetch_model.py`), which `embedder.load` reads.
`EARLIER`: what former releases built their indexes with (1.2.0: full weights, whose
file is `FORMER`): the worker replaces such an index by itself (`indexer.replace`).
"""

REPOSITORY = "Snowflake/snowflake-arctic-embed-m-v2.0"
REVISION = "95c2741480856aa9666782eb4afe11959938017f"
EARLIER = (f"{REPOSITORY}@{REVISION}",)
NAME = f"{REPOSITORY}@{REVISION}/int8"
DIMENSION = 768
QUERY_PREFIX = "query: "
DOCUMENT_PREFIX = ""
PADDING = "<pad>"
MAX_TOKENS = 1_024  # a chunk of 2,000 characters stays well below
ONNX = "onnx/model_int8.onnx"
FORMER = ("onnx/model.onnx",)
TOKENIZER = "tokenizer.json"
POOLING = "1_Pooling/config.json"
FILES = (ONNX, TOKENIZER, POOLING, "config.json")
MANIFEST = "herd-model.json"
DOWNLOAD_BYTES = 1_300_000_000  # FILES together
