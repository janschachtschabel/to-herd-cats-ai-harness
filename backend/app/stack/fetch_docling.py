"""`python -m app.stack fetch-docling-models [--into DIR]` (plan M5 rest, decisions 12
and 13, task 8): the pinned models of `conversion/docling_models.py` into `DIR/docling`,
run by the deploy (Compose's `fetch-docling-models`, the chart's Job), never by the role
`convert`, which has no way out to the network.

Each file is checked against its pinned size and hash before it is kept
(`hub_files.py`). A model's card (`README.md`) comes first: its head must say the pinned
licence, which is printed with the commit, or nothing else of the model is fetched. The
manifest comes last. What is there already is left as it is. Exit 0, 1 (network, disk or
a check failed), 3 (another licence)."""

import re
from pathlib import Path
from typing import TextIO

import httpx

from app.modules.conversion import docling_models
from app.modules.conversion.docling_models import FOLDER, MANIFEST, PinnedModel
from app.stack.hub_files import (
    Expected,
    FetchFailed,
    Source,
    client,
    fetch_file,
    sayer,
    write_manifest,
)

__all__ = ["client", "fetch"]

CARD = "README.md"
_HEAD = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)
_LICENCE = re.compile(r"^license:[ \t]*([^\s#]+)[ \t]*$", re.MULTILINE)


def card_licence(card: str) -> str | None:
    """The licence a model card's head names (None: no head, or none in it)."""
    head = _HEAD.match(card.replace("\r\n", "\n"))
    found = _LICENCE.search(head[1]) if head else None
    return found[1].strip("\"'").lower() if found else None


def fetch(into: Path, *, out: TextIO, client: httpx.Client) -> int:
    say = sayer("fetch-docling-models", out)
    directory = into / FOLDER
    try:
        if not docling_models.missing(directory):
            say(f"the models are in {directory} already")
            return 0
        for model in docling_models.MODELS:
            _fetch_model(client, model, directory / model.folder)
            say(f"{model.repository} at {model.revision}: licence {model.licence}, checked")
        write_manifest(directory / MANIFEST, docling_models.manifest())
    except FetchFailed as failed:
        say(str(failed))
        return failed.status
    except httpx.HTTPError:
        say("huggingface.co could not be reached")
        return 1
    except OSError as error:
        say(f"{directory} could not be written ({type(error).__name__})")
        return 1
    say(f"the models are in {directory}")
    return 0


def _fetch_model(client: httpx.Client, model: PinnedModel, into: Path) -> None:
    source = Source(model.repository, model.revision)
    for file in sorted(model.files, key=lambda file: file.path != CARD):
        fetch_file(client, source, Expected(file.path, file.size, file.sha256, file.blob), into)
        if file.path == CARD:
            said = card_licence((into / CARD).read_text(encoding="utf-8", errors="replace"))
            if said != model.licence:
                raise FetchFailed(
                    f"{model.repository}: its card names the licence {said or 'none'},"
                    f" expected {model.licence}",
                    3,
                )
