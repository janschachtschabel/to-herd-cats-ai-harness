"""`python -m app.stack fetch-embedding-model [--into DIR] [--optional]`
(plan M5 rest decision 17,
task 11): the pinned embedding model (`modules/search/model.py`) into the model
directory, run by the deploy (Compose's `fetch-embedding-model`, the init container of
the chart's worker). Where nobody set a model directory and one process does everything
(role `all`), an administrator fetches the same files with a button
(`modules/search/model_install.py`, through `download`).

The revision is a commit, so it names its files for good: the commit's tree at
huggingface.co lists each file's SHA-256 (LFS files) or git blob id (the small JSON
files), and every file fetched is checked against it before it is kept; `PINNED`
holds the SHA-256 values recorded after a checked fetch and checked besides
(`--print-hashes` prints them). A file is renamed into place only after its check
(`hub_files.py`); the manifest (`model.MANIFEST`) comes last,
renamed too, so a directory without it is no model (`embedder.load`) and two pods
fetching at once do each other no harm. A directory holding the manifest of this
revision and its files is left as it is. Output is a line each, names files and sizes,
never a header value. Exit 0, 1 (network, disk or check failed), 2 (a file of `FILES`
missing in the commit); with `--optional` always 0: the worker starts all the same and
the index waits for a model (review M5 RA11-13).
"""

import json
from collections.abc import Callable
from contextlib import suppress
from pathlib import Path
from typing import TextIO

import httpx

from app.modules.search import model
from app.stack.hub_files import (
    BASE,
    Expected,
    FetchFailed,
    Source,
    client,
    fetch_file,
    sayer,
    write_manifest,
)

__all__ = ["BASE", "client", "fetch"]

SOURCE = Source(model.REPOSITORY, model.REVISION)
# SHA-256 of each file at `model.REVISION`, recorded after a checked fetch
# (`--print-hashes`, workflow Models, 22 December 2026).
PINNED: dict[str, str] = {
    "onnx/model_int8.onnx": "03d923bb1850ebdccb068e2f3abd8aa43fe81c50d07d037ef103fe3d0fb78e3b",
    "tokenizer.json": "f1cc44ad7faaeec47241864835473fd5403f2da94673f3f764a77ebcb0a803ec",
    "1_Pooling/config.json": "2b1d283d4e7e9a64eef827933051d26478d271766eb234c76012f9012cd97907",
    "config.json": "2e0b386e7a826903b06c301f8d4dde2ac6279f7ccd3ea11f3911019a1ee0bc05",
}


def tree(client: httpx.Client, folder: str) -> dict[str, Expected]:
    url = f"{BASE}/api/models/{model.REPOSITORY}/tree/{model.REVISION}"
    answer = client.get(f"{url}/{folder}" if folder else url)
    if answer.status_code != 200:
        raise FetchFailed(f"the tree of {folder or '/'} answered {answer.status_code}")
    found = {}
    for entry in answer.json():
        if entry.get("type") != "file":
            continue
        lfs = entry.get("lfs") or {}
        found[entry["path"]] = Expected(
            entry["path"], int(lfs.get("size", entry.get("size", 0))), lfs.get("oid"),
            None if lfs else entry.get("oid"),
        )  # fmt: skip
    return found


def expected(client: httpx.Client) -> list[Expected]:
    folders = sorted({str(Path(name).parent) for name in model.FILES} - {"."})
    found: dict[str, Expected] = {}
    for folder in ["", *folders]:
        found |= tree(client, folder)
    missing = [name for name in model.FILES if name not in found]
    if missing:
        raise FetchFailed(f"not in revision {model.REVISION}: {', '.join(missing)}", 2)
    return [found[name] for name in model.FILES]


def _done(into: Path) -> bool:
    try:
        manifest = json.loads((into / model.MANIFEST).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return bool(manifest.get("revision") == model.REVISION) and all(
        (into / name).is_file() for name in model.FILES
    )


def download(
    into: Path,
    client: httpx.Client,
    *,
    said: Callable[[Expected], None],
    came: Callable[[int], None],
) -> dict[str, str]:
    """Every file into `into`, each checked, the manifest last; the files' SHA-256.
    `said` hears each file done, `came` every piece. Shared by the command and the
    administration's button (`modules/search/model_install.py`)."""
    hashes = {}
    for want in expected(client):
        hashes[want.path] = fetch_file(
            client, SOURCE, want, into, pinned=PINNED.get(want.path), came=came
        )
        said(want)
    manifest = {"model": model.REPOSITORY, "revision": model.REVISION, "sha256": hashes}
    write_manifest(into / model.MANIFEST, manifest)
    _drop_former(into)
    return hashes


def _drop_former(into: Path) -> None:
    for former in model.FORMER:  # 1.2 GB nobody reads any more
        (into / former).unlink(missing_ok=True)


def fetch(into: Path, *, out: TextIO, client: httpx.Client, print_hashes: bool = False) -> int:
    say = sayer("fetch-embedding-model", out)
    if _done(into):
        with suppress(OSError):  # an update that failed halfway left them
            _drop_former(into)
        say(f"{model.NAME} is in {into} already")
        return 0
    try:
        hashes = download(
            into,
            client,
            said=lambda want: say(f"{want.path}: {want.size} bytes, checked"),
            came=lambda _: None,
        )
    except FetchFailed as failed:
        say(str(failed))
        return failed.status
    except httpx.HTTPError:
        say("huggingface.co could not be reached")
        return 1
    except OSError as error:
        say(f"{into} could not be written ({type(error).__name__})")
        return 1
    except (ValueError, TypeError, KeyError, AttributeError):
        say("huggingface.co answered something else than the revision's files")
        return 1
    say(f"{model.NAME} fetched into {into}")
    if print_hashes:
        for path, digest in hashes.items():
            say(f"{path} {digest}")
    return 0
