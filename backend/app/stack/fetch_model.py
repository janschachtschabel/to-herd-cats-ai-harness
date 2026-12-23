"""`python -m app.stack fetch-embedding-model [--into DIR] [--optional]`
(plan M5 rest decision 17,
task 11): the pinned embedding model (`modules/search/model.py`) into the model
directory, run by the deploy (Compose's `fetch-embedding-model`, the init container of
the chart's worker), never by the app.

The revision is a commit, so it names its files for good: the commit's tree at
huggingface.co lists each file's SHA-256 (LFS files) or git blob id (the small JSON
files), and every file fetched is checked against it before it is kept; `PINNED`
holds the SHA-256 values recorded after a checked fetch and checked besides
(`--print-hashes` prints them). A file is written beside its place under a name of this
process (`<name>.<pid>-<random>.part`; one an hour old was left by a killed fetch and
goes) and renamed only after its check; the manifest (`model.MANIFEST`) comes last,
renamed too, so a directory without it is no model (`embedder.load`) and two pods
fetching at once do each other no harm. A directory holding the manifest of this
revision and its files is left as it is. Output is a line each, names files and sizes,
never a header value. Exit 0, 1 (network, disk or check failed), 2 (a file of `FILES`
missing in the commit); with `--optional` always 0: the worker starts all the same and
the index waits for a model (review M5 RA11-13).
"""

import hashlib
import json
import os
import secrets
import time
from collections.abc import Callable
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path
from typing import TextIO

import httpx

from app.modules.search import model
from app.version import app_version

BASE = "https://huggingface.co"
CHUNK = 1024 * 1024
STALE_SECONDS = 3600
# SHA-256 of each file at `model.REVISION`, recorded after a checked fetch
# (`--print-hashes`, workflow Models, 22 December 2026).
PINNED: dict[str, str] = {
    "onnx/model.onnx": "c0c53d7f49a2db60761b92b7bbf5be87a7b3cf5d92dbbd7f1b5028bd5a40aa39",
    "tokenizer.json": "f1cc44ad7faaeec47241864835473fd5403f2da94673f3f764a77ebcb0a803ec",
    "1_Pooling/config.json": "2b1d283d4e7e9a64eef827933051d26478d271766eb234c76012f9012cd97907",
    "config.json": "2e0b386e7a826903b06c301f8d4dde2ac6279f7ccd3ea11f3911019a1ee0bc05",
}


class FetchFailed(Exception):
    def __init__(self, message: str, status: int = 1) -> None:
        super().__init__(message)
        self.status = status


@dataclass(frozen=True)
class Expected:
    path: str
    size: int
    sha256: str | None  # an LFS file
    blob: str | None  # a git blob id (sha1 of "blob <size>\0" + content)


def _tree(client: httpx.Client, folder: str) -> dict[str, Expected]:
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
    tree: dict[str, Expected] = {}
    for folder in ["", *folders]:
        tree |= _tree(client, folder)
    missing = [name for name in model.FILES if name not in tree]
    if missing:
        raise FetchFailed(f"not in revision {model.REVISION}: {', '.join(missing)}", 2)
    return [tree[name] for name in model.FILES]


def _fetch(client: httpx.Client, want: Expected, into: Path) -> str:
    target = into / want.path
    target.parent.mkdir(parents=True, exist_ok=True)
    for left in target.parent.glob(f"{target.name}.*.part"):
        with suppress(FileNotFoundError):  # its own fetch renamed it meanwhile
            if time.time() - left.stat().st_mtime > STALE_SECONDS:
                left.unlink()
    part = _part(target)
    try:
        digest = _download(client, want, part)
    except BaseException:
        part.unlink(missing_ok=True)
        raise
    os.replace(part, target)
    return digest


def _part(target: Path) -> Path:
    return target.with_name(f"{target.name}.{os.getpid()}-{secrets.token_hex(4)}.part")


def _download(client: httpx.Client, want: Expected, part: Path) -> str:
    sha256 = hashlib.sha256()
    blob = hashlib.sha1(f"blob {want.size}\0".encode(), usedforsecurity=False)
    size = 0
    url = f"{BASE}/{model.REPOSITORY}/resolve/{model.REVISION}/{want.path}"
    with client.stream("GET", url) as answer, part.open("wb") as out:
        if answer.status_code != 200:
            raise FetchFailed(f"{want.path} answered {answer.status_code}")
        for piece in answer.iter_bytes(CHUNK):
            size += len(piece)
            if size > want.size:
                raise FetchFailed(f"{want.path} is larger than the commit says")
            sha256.update(piece)
            blob.update(piece)
            out.write(piece)
    digest = sha256.hexdigest()
    if size != want.size or not _matches(want, digest, blob.hexdigest()):
        raise FetchFailed(f"{want.path} does not match revision {model.REVISION}")
    return digest


def _matches(want: Expected, sha256: str, blob: str) -> bool:
    if (pinned := PINNED.get(want.path)) is not None and pinned != sha256:
        return False
    if want.sha256 is not None:
        return want.sha256 == sha256
    return want.blob == blob


def _done(into: Path) -> bool:
    try:
        manifest = json.loads((into / model.MANIFEST).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return bool(manifest.get("revision") == model.REVISION) and all(
        (into / name).is_file() for name in model.FILES
    )


def fetch(into: Path, *, out: TextIO, client: httpx.Client, print_hashes: bool = False) -> int:
    say = _say(out)
    if _done(into):
        say(f"{model.NAME} is in {into} already")
        return 0
    try:
        hashes = {}
        for want in expected(client):
            hashes[want.path] = _fetch(client, want, into)
            say(f"{want.path}: {want.size} bytes, checked")
        manifest = {"model": model.REPOSITORY, "revision": model.REVISION, "sha256": hashes}
        part = _part(into / model.MANIFEST)
        part.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        os.replace(part, into / model.MANIFEST)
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


def client() -> httpx.Client:
    return httpx.Client(
        follow_redirects=True,  # resolve/ answers with a redirect to the CDN
        timeout=httpx.Timeout(60.0),
        headers={"User-Agent": f"to-herd-cats-ai/{app_version()}"},
    )


def _say(out: TextIO) -> Callable[[str], None]:
    def say(line: str) -> None:
        print(f"fetch-embedding-model: {line}", file=out, flush=True)

    return say
