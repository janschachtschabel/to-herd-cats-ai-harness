"""The models Docling converts a PDF with (plan M5 rest, decisions 12 and 13, task 8),
pure: which files, at which commit of huggingface.co, with which size and hash, under
which licence. `app/stack/fetch_docling.py` fetches them into `HERD_MODEL_DIR/docling`,
in the folders Docling looks in (`<owner>--<name>`); the role `convert` starts only with
all of them (`missing`).

- `docling-layout-heron`: finds headings, paragraphs, lists, tables and pictures on a page.
- `TableFormerV2`: a table's rows, columns and spanned cells.

Both cards say Apache-2.0 at these commits (`licence`: what the card's head must say,
checked at every fetch). A new commit: read its card, then take its files' sizes and
hashes over (LFS files by SHA-256, the others by git's blob id). OCR's language data are
no model of this list: they come with the image (`Dockerfile.convert`)."""

import json
from dataclasses import dataclass
from pathlib import Path

FOLDER = "docling"  # below HERD_MODEL_DIR
MANIFEST = "docling-models.json"


@dataclass(frozen=True, slots=True)
class PinnedFile:
    path: str
    size: int
    sha256: str | None = None  # an LFS file
    blob: str | None = None  # a git blob id


@dataclass(frozen=True, slots=True)
class PinnedModel:
    repository: str
    revision: str
    licence: str
    files: tuple[PinnedFile, ...]

    @property
    def folder(self) -> str:
        return self.repository.replace("/", "--")


MODELS = (
    PinnedModel(
        "docling-project/docling-layout-heron",
        "8f39ad3c0b4c58e9c2d2c84a38465abf757272d8",
        "apache-2.0",
        (
            PinnedFile("README.md", 3219, blob="2c5b32c47fb9789ed49606988f58bc4741a731ab"),
            PinnedFile("config.json", 3268, blob="98434d37ace2399b824d685b0795ab7a68e53dd2"),
            PinnedFile(
                "preprocessor_config.json", 444, blob="fcdff16b42e5ebc51d28f59184490c6eff91a88b"
            ),
            PinnedFile(
                "model.safetensors",
                171658996,
                sha256="00333a43451945aaf89db8ca9c0a17e75d1537c17db60fdb91aa95f4c7929e0c",
            ),
        ),
    ),
    PinnedModel(
        "docling-project/TableFormerV2",
        "e41ba5da7ef69004f4b329168791c2987abf917c",
        "apache-2.0",
        (
            PinnedFile("README.md", 5270, blob="5315b76473b6cbfd7e8b3906aeac010614731256"),
            PinnedFile("config.json", 353, blob="03906da2503fb219bbb9af72c7496a06cc25d98f"),
            PinnedFile(
                "generation_config.json", 65, blob="21ff9678e35c694cd2d9cd98588e959d71a928fd"
            ),
            PinnedFile(
                "special_tokens_map.json", 553, blob="af17ac3ddd177784f91a2ae8d32a0092e19b06e4"
            ),
            PinnedFile("tokenizer.json", 2914, blob="448ae53380a118c32d309677f995723addd7a8c0"),
            PinnedFile(
                "tokenizer_config.json", 2477, blob="4efb724ae364f4f7da35a8c01e07d67c09ca1718"
            ),
            PinnedFile(
                "model.safetensors",
                209735468,
                sha256="8a640f1e6d4c69769e8bb968bfe29596559817bf165441e1dd5c69186663aa25",
            ),
        ),
    ),
)


def manifest() -> dict[str, str]:
    """What the fetch writes last: each model's repository and commit."""
    return {model.repository: model.revision for model in MODELS}


def missing(directory: Path) -> list[str]:
    """What `directory` lacks of the pinned models: a file that is not there or not of
    its size, or the manifest of these commits. The hashes were checked by the fetch."""
    lacking = [
        f"{model.folder}/{file.path}"
        for model in MODELS
        for file in model.files
        if not _there(directory / model.folder / file.path, file.size)
    ]
    try:
        written = json.loads((directory / MANIFEST).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        written = None
    return lacking if written == manifest() else [*lacking, MANIFEST]


def _there(path: Path, size: int) -> bool:
    try:
        return path.is_file() and path.stat().st_size == size
    except OSError:
        return False
